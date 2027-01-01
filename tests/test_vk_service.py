from unittest.mock import MagicMock, patch

import pytest

from core.entities import Criteria
from services.vk.result import Result
from services.vk.vk_service import VKService


class TestVKService:
    @pytest.fixture
    def vk_service(self):
        return VKService()

    @pytest.fixture
    def test_criteria(self):
        criteria = Criteria()
        criteria.gender_id = 1
        criteria.status = 1
        criteria.age_from = 20
        criteria.age_to = 30
        criteria.city = {'id': 1, 'name': 'Moscow'}
        criteria.has_photo = 1
        return criteria

    @patch('services.vk.vk_service.requests.get')
    def test_get_users_info_success(self, mock_get, vk_service):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'response': [{
                'first_name': 'Test',
                'last_name': 'User',
                'sex': 1,
                'city': {'id': 1, 'title': 'Moscow'},
                'bdate': '01.01.1990'
            }]
        }
        mock_get.return_value = mock_response

        result = vk_service.get_users_info('test_token', 123)

        assert result is not None
        assert result['first_name'] == 'Test'

    @patch('services.vk.vk_service.requests.get')
    def test_get_users_info_failure(self, mock_get, vk_service):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response

        result = vk_service.get_users_info('test_token', 123)

        assert result is None

    @patch('services.vk.vk_service.requests.get')
    def test_users_search_success(self, mock_get, vk_service, test_criteria):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'response': {
                'items': [{
                    'id': 123,
                    'first_name': 'Test',
                    'last_name': 'User',
                    'sex': 1,
                    'city': {'id': 1, 'title': 'Moscow'},
                    'bdate': '01.01.1995'
                }]
            }
        }
        mock_get.return_value = mock_response

        with patch.object(vk_service, 'add_photos') as mock_add_photos:
            mock_add_photos.return_value = MagicMock()

            result = vk_service.users_search(test_criteria, 'test_token')

            assert result is not None
            assert len(result) > 0

    def test_determine_age_valid_date(self, vk_service):
        test_date = "01.01.1990"

        age = vk_service.determine_age(test_date)

        assert isinstance(age, int)
        assert age > 0

    def test_determine_age_invalid_date(self, vk_service):
        test_date = "invalid-date"

        with pytest.raises(ValueError):
            vk_service.determine_age(test_date)

    def test_get_user_photo_sorts_desc_by_likes_and_tolerates_few_sizes(self, vk_service):
        """Bug: `sizes[3]` IndexError + `sorted(...)` result was discarded."""
        vk_service.users_photos = MagicMock(return_value=Result(True, {
            'response': {'items': [
                {'sizes': [{'url': 'small_A'}, {'url': 'url_A'}], 'likes': {'user_likes': 5}},
                {'sizes': [{'url': 'url_B_only'}], 'likes': {'user_likes': 10}},
            ]}
        }, ""))

        result = vk_service.get_user_photo(1, 'token')

        assert result == ['url_B_only', 'url_A']

    def test_get_users_info_does_not_print_response(self, capsys, vk_service):
        """Bug: `print(response.json())` leaked PII to stdout."""
        with patch('services.vk.vk_service.requests.get') as mock_get:
            mock_get.return_value = MagicMock(
                status_code=200,
                json=lambda: {'response': [{
                    'first_name': 'Secret', 'last_name': 'User', 'sex': 1,
                    'city': {'id': 1, 'title': 'Moscow'}, 'bdate': '01.01.1990'
                }]}
            )
            vk_service.get_users_info('token', 123)

        captured = capsys.readouterr()
        assert 'Secret' not in captured.out

    def test_users_search_does_not_print_response(self, capsys, vk_service, test_criteria):
        """Bug: `print(response.json())` leaked PII to stdout."""
        with patch('services.vk.vk_service.requests.get') as mock_get:
            mock_get.return_value = MagicMock(
                status_code=200,
                json=lambda: {'response': {'items': []}}
            )
            vk_service.users_search(test_criteria, 'token')

        captured = capsys.readouterr()
        assert captured.out == ''

    def test_vk_get_retries_on_rate_limit(self):
        from services.vk.vk_service import _vk_get

        rate_limited = MagicMock()
        rate_limited.status_code = 200
        rate_limited.json.return_value = {'error': {'error_code': 6}}
        ok = MagicMock()
        ok.status_code = 200
        ok.json.return_value = {'response': []}

        with patch('services.vk.vk_service.requests.get', side_effect=[rate_limited, ok]) as mock_get, \
                patch('services.vk.vk_service.time.sleep'):
            result = _vk_get('http://example.com', {})

        assert mock_get.call_count == 2
        assert result.json() == {'response': []}

    def test_add_photos_sets_photos(self, vk_service):
        card = MagicMock()
        card.id = 7
        vk_service.get_user_photo = MagicMock(return_value=['url1'])

        result = vk_service.add_photos(card, 'token')

        assert result is card
        assert card.photos == ['url1']

    def test_users_photos_success(self, vk_service):
        with patch('services.vk.vk_service._vk_get') as mock_get:
            mock_get.return_value = MagicMock(status_code=200, json=lambda: {'response': []})
            result = vk_service.users_photos(123, 'token')
        assert result.success is True

    def test_users_photos_vk_error(self, vk_service):
        with patch('services.vk.vk_service._vk_get') as mock_get:
            mock_get.return_value = MagicMock(status_code=200, json=lambda: {'error': {'error_code': 1}})
            result = vk_service.users_photos(123, 'token')
        assert result.success is False

    def test_users_photos_http_error(self, vk_service):
        with patch('services.vk.vk_service._vk_get') as mock_get:
            mock_get.return_value = MagicMock(status_code=500, json=lambda: {'error': 'x'})
            result = vk_service.users_photos(123, 'token')
        assert result.success is False

    def test_get_city_by_name_found(self, vk_service):
        with patch('services.vk.vk_service._vk_get') as mock_get:
            mock_get.return_value = MagicMock(
                status_code=200,
                json=lambda: {'response': {'items': [{'id': 5, 'title': 'Москва'}]}},
            )
            result = vk_service.get_city_by_name('token', 'москва')
        assert result == {'id': 5, 'name': 'Москва'}

    def test_get_city_by_name_not_found(self, vk_service):
        with patch('services.vk.vk_service._vk_get') as mock_get:
            mock_get.return_value = MagicMock(status_code=200, json=lambda: {'response': {'items': []}})
            result = vk_service.get_city_by_name('token', 'xyz')
        assert result is None

    def test_get_user_photo_on_error_result(self, vk_service):
        vk_service.users_photos = MagicMock(return_value=Result(False, None, 'err'))

        result = vk_service.get_user_photo(123, 'token')

        assert result == []
