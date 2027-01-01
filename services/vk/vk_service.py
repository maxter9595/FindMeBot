import time
from datetime import datetime
from typing import Optional

import requests
from dateutil.relativedelta import relativedelta

from core.entities import Card, Criteria
from infra.logging import get_logger
from infra.metrics import vk_request_duration_seconds, vk_requests_total
from services.vk.result import Result

logger = get_logger(__name__)

VK_TIMEOUT = 10
VK_RATE_LIMIT_CODE = 6
VK_MAX_RETRIES = 3
VK_RETRY_DELAY = 0.5


def _vk_get(url: str, params: dict) -> requests.Response:
    """Perform a GET with a timeout and retry on VK rate-limit (error code 6)."""
    method = url.rsplit('/', 1)[-1]
    logger.info("vk_request", extra={"method": method})
    for attempt in range(VK_MAX_RETRIES + 1):
        start = time.time()
        response = requests.get(url, params=params, timeout=VK_TIMEOUT)
        vk_request_duration_seconds.labels(method=method).observe(time.time() - start)
        if response.status_code == 200 and attempt < VK_MAX_RETRIES:
            try:
                error = response.json().get('error')
            except (ValueError, AttributeError):
                error = None
            if error and error.get('error_code') == VK_RATE_LIMIT_CODE:
                vk_requests_total.labels(method=method, status="retry").inc()
                time.sleep(VK_RETRY_DELAY * (attempt + 1))
                continue
        status = "ok" if response.status_code == 200 else "error"
        vk_requests_total.labels(method=method, status=status).inc()
        return response
    return response


class VKService:
    """
    VKService предоставляет методы для работы с api vk
    """

    def get_users_info(self, token: str, user_id: int) -> Optional[dict]:
        """
        Выполняет get-запрос к vk api users.get с информацией о пользователе
        :param user_id:
        :return:
        """

        url = 'https://api.vk.com/method/users.get'

        params = {
            'user_ids': user_id,
            'fields': 'bdate,sex,city',
            'access_token': token,
            'v': '5.199'
        }

        response = _vk_get(url, params)
        if response.status_code == 200:
            return response.json()['response'][0]
        else:
            return None

    def users_search(self, criteria: Criteria, token: str) -> Optional[list]:

        """
        Выполняет get-запрос к vk api users.search с поиском пользователей
        :param criteria_dict: словарь критерий поиска
        :return: результат запроса в виде экземпляра класса Result
        """
        assert criteria.city is not None
        url = 'https://api.vk.com/method/users.search'
        criteria_dict = {
            'sex': criteria.gender_id,
            'status': criteria.status,
            'age_from': criteria.age_from,
            'age_to': criteria.age_to,
            'has_photo': criteria.has_photo,
            'city': criteria.city['id'],
            'count': 100,
            'access_token': token,
            'fields': 'city, bdate, sex',
            'v': '5.199'
        }

        response = _vk_get(url, criteria_dict)
        if response.status_code == 200:
            users_list = []
            items = response.json().get('response').get('items')
            for item in items:
                if not item.get('city'):
                    item['city'] = {'id': criteria.city['id'], 'title': criteria.city['name']}
                temp = Card.from_search(item)
                if item.get('bdate'):
                    temp.age = self.determine_age(item.get('bdate'))
                users_list.append(temp)

            if len(users_list) > 0:
                self.add_photos(users_list[0], token)
                return users_list
            else:
                return None
        else:
            return None


    def add_photos(self, card: Card, token: str) -> Card:
        """
        Выполняет добавление информации о фото пользователей
        :param users_list: список пользователей
        :return: users_list дополненный список пользователей
        """
        card.photos = self.get_user_photo(card.id, token)
        return card


    def get_user_photo(self, user_id: int, token: str) -> list:
        result = self.users_photos(user_id, token)
        photo_dict_likes = {}
        if result.success:
            try:
                photo_items = result.value.get('response').get('items')
                for item in photo_items:
                    sizes = item.get('sizes') or []
                    if not sizes:
                        continue
                    url = sizes[-1].get('url')
                    if not url:
                        continue
                    likes = (item.get('likes') or {}).get('user_likes')
                    photo_dict_likes[url] = likes if likes is not None else 0
            except (KeyError, TypeError, IndexError, AttributeError) as e:
                logger.error(f'Ошибка в получании данных из результата - {str(e)}')
        else:
            logger.error(f'Ошибка в результате запроса - {result.error}')

        sorted_items = sorted(photo_dict_likes.items(), key=lambda x: x[1], reverse=True)
        photo_list = [url for url, _ in sorted_items]

        if len(photo_list) < 3:
            return photo_list
        else:
            return photo_list[:3]

    def users_photos(self, user_id: int, token: str) -> Result:
        """
        Получить ссылки на фото пользователя
        :param user_id:
        :param token:
        :return:
        """
        url = 'https://api.vk.com/method/photos.get'
        params = {'owner_id': user_id,
                  'access_token': token,
                  'v': '5.199',
                  'extended': 1,
                  'album_id': 'profile',
                  'photo_sizes': 1}
        response = _vk_get(url, params)

        if response.status_code == 200:
            if response.json().get('error'):
                return Result(False, response.json().get('error'), str(response.json().get('error')))
            else:
                return Result(True, response.json(), "")
        else:
            return Result(False, response.json(), response.json())

    def determine_age(self, bdate: str) -> int:
        birth_date = datetime.strptime(bdate, "%d.%m.%Y")

        return int(relativedelta(datetime.now(), birth_date).years)

    def get_city_by_name(self, token: str, text: str) -> Optional[dict]:
        """
        Поиск кода города по имени города
        :param token:
        :param text:
        :return:
        """
        url = 'https://api.vk.com/method/database.getCities'

        params = {
            'q': text,
            'access_token': token,
            'v': '5.199'
        }
        city: Optional[dict] = None
        response = _vk_get(url, params)
        if response.status_code == 200:
            for item in response.json()['response']['items']:
                if item['title'].lower() == text:
                    city = {'id': item['id'], 'name': item['title']}
                    break
            return city
        else:
            return None
