"""VK bot: event loop and dialog logic, with state held in a single class."""
import json
from io import BytesIO
from typing import Any, Optional

import requests
import vk_api
from vk_api import VkUpload
from vk_api.longpoll import VkEventType, VkLongPoll
from vk_api.utils import get_random_id

import services.vk.texts as ms
from app.config import Settings
from core.entities import Card, User
from infra.db.repository import Repository
from infra.logging import get_logger, set_correlation_id
from infra.metrics import active_users, bot_events_total
from services.vk.vk_service import VKService

logger = get_logger(__name__)


class VKBot:
    """Holds all bot state and VK/dialog logic (replaces the module-level globals)."""

    def __init__(self, settings: Settings, repository: Repository) -> None:
        self.settings = settings
        self.repository = repository
        self.token = settings.vk_group_token
        self.token_api = settings.vk_user_token
        self.vk_session = vk_api.VkApi(token=self.token, api_version=settings.api_long_poll_version)
        self.upload = VkUpload(self.vk_session)
        self.vk_srv = VKService()
        self.users_list = repository.get_users()
        active_users.set(len(self.users_list))

    # --- messaging ---------------------------------------------------------

    def send_message(self, message: dict) -> Any:
        """Send a pre-built message payload via VK API."""
        return self.vk_session.method('messages.send', message)

    # --- registration / profile flow ---------------------------------------

    def handle_start(self, user_id: int) -> None:
        """Handle the start command: load profile from VK and greet, or resume registration."""
        if user_id not in self.users_list:
            user = User(user_id)
            self.users_list[user_id] = user
            users_info = self.vk_srv.get_users_info(token=self.token_api, user_id=user.get_user_id())
            if users_info is not None:
                user.set_first_name(users_info['first_name'])
                user.set_last_name(users_info['last_name'])
                user.set_gender(users_info['sex'])
                if users_info.get('bdate'):
                    user.set_age(self.vk_srv.determine_age(users_info['bdate']))
                if users_info.get('city') is None:
                    users_info['city'] = {'id': 1, 'title': 'Москва'}
                user.set_city({'id': users_info['city']['id'], 'name': users_info['city']['title']})
                hello_message = ms.get_hello_message(user.get_user_id(), user.get_first_name())
                self.send_message(hello_message)
            else:
                hello_message_error = ms.get_hello_message_error(user.get_user_id())
                self.send_message(hello_message_error)
        else:
            message_id = self.handle_registration(self.users_list[user_id])
            self.users_list[user_id].set_id_msg_edit_id(message_id)

    def handle_registration(self, user: User) -> Any:
        """Handle the "register" button: delete old edit message, send registration form."""
        if user.get_id_msg_edit_id() > -1:
            self.vk_session.method(
                'messages.delete',
                {'message_ids': user.get_id_msg_edit_id(), 'delete_for_all': 1},
            )
        message_registration = ms.get_registration_message(user)
        return self.send_message(message_registration)

    def send_ask_edit_anketa(self, user: User, str_arg: str) -> None:
        """Ask the user to edit one profile field and set the current step."""
        user.set_step('anketa_' + str_arg)
        message_edit = ms.get_edit_message(user.get_user_id(), str_arg)
        self.send_message(message_edit)

    def set_param(self, user: User, text: str) -> None:
        """Store the current profile/criteria field based on the user's active step."""
        if user.get_step() == 'anketa_first_name':
            user.set_first_name(text)
        elif user.get_step() == 'anketa_last_name':
            user.set_last_name(text)
        elif user.get_step() == 'anketa_age':
            try:
                age = int(text)
                user.set_age(age if 1 <= age <= 120 else 18)
            except (ValueError, TypeError):
                user.set_age(18)
        elif user.get_step() == 'anketa_gender':
            try:
                user.set_gender(int(text))
            except (ValueError, TypeError):
                user.set_gender(2)
        elif user.get_step() == 'anketa_city':
            city = self.vk_srv.get_city_by_name(token=self.token_api, text=text)
            if city is None:
                city = {'id': 1, 'name': 'Москва'}
            user.set_city(city)
        else:
            if user.get_step() == 'criteria_gender':
                try:
                    user.get_criteria().gender_id = int(text)
                except (ValueError, TypeError):
                    user.get_criteria().gender_id = 2
            elif user.get_step() == 'criteria_age':
                try:
                    age_range = text.split('-')
                    if len(age_range) == 2:
                        age_from = int(age_range[0].strip())
                        age_to = int(age_range[1].strip())
                        if age_from > age_to:
                            raise ValueError("Начальный возраст не может быть больше конечного")
                        user.get_criteria().age_from = age_from
                        user.get_criteria().age_to = age_to
                    else:
                        raise ValueError("Invalid format")
                except (ValueError, TypeError, IndexError):
                    user.get_criteria().age_from = 18
                    user.get_criteria().age_to = 28
            elif user.get_step() == 'criteria_status':
                try:
                    user.get_criteria().status = int(text)
                except (ValueError, TypeError):
                    user.get_criteria().status = 2
            elif user.get_step() == 'criteria_has_photo':
                try:
                    user.get_criteria().has_photo = int(text)
                except (ValueError, TypeError):
                    user.get_criteria().has_photo = 0
            elif user.get_step() == 'criteria_city':
                city = self.vk_srv.get_city_by_name(token=self.token_api, text=text)
                if city is None:
                    city = {'id': 1, 'name': 'Москва'}
                user.get_criteria().city = city

    def save_anketa(self, user: User) -> None:
        """Persist the user profile and delete the edit message."""
        self.repository.add_user(user)
        self.vk_session.method(
            'messages.delete',
            {'message_ids': user.get_id_msg_edit_id(), 'delete_for_all': 1},
        )
        user.set_id_msg_edit_id(-1)

    def main_menu(self, user: User) -> None:
        """Reset navigation state and show the main menu."""
        user.set_list_cards(None)
        user.set_index_view(-1)
        user.set_id_msg_edit_id(-1)

        message_main_menu = ms.get_main_menu_message(user)
        self.send_message(message_main_menu)

    def _upload_photo(self, url: str) -> dict:
        try:
            if url:
                img = requests.get(str(url), timeout=10).content
                f = BytesIO(img)

                response = self.upload.photo_messages(f)[0]

                return {
                    'owner_id': response['owner_id'],
                    'photo_id': response['id'],
                    'access_key': response['access_key'],
                }
            else:
                return {}
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout error when loading photo: {url}")
            return {}
        except requests.exceptions.RequestException as e:
            logger.error(f"Error loading photo {url}: {e}")
            return {}
        except (vk_api.exceptions.VkApiError, KeyError, IndexError) as e:
            logger.error(f"Unexpected error in _upload_photo: {e}")
            return {}

    # --- search / card navigation flow -------------------------------------

    def find_users(self, user: User) -> None:
        try:
            list_cards = self.vk_srv.users_search(user.get_criteria(), self.token_api)
            if list_cards:
                user.set_list_cards(list_cards)
                user.set_index_view(-1)
                self.view_next_card(user)
            else:
                self.send_message(ms.get_message_error_search(user.get_user_id()))
        except Exception as e:  # noqa: BLE001 - resilience: keep the bot alive on any search error
            logger.error(f"Error in find_users: {e}")
            self.send_message(ms.get_message_error_search(user.get_user_id()))
            self.main_menu(user)

    def view_next_card(self, user: User) -> None:
        try:
            if user.get_size_list_cards() > 0:
                next_index = user.get_index_view() + 1
                if next_index == user.get_size_list_cards():
                    next_index = next_index - 1
                user.set_index_view(next_index)

                photos = user.get_list_cards()[next_index].photos
                attachment = []
                for photo in photos or []:
                    try:
                        photo_struct = self._upload_photo(photo)
                        if photo_struct:
                            attachment.append(
                                f'photo{photo_struct["owner_id"]}_{photo_struct["photo_id"]}_{photo_struct["access_key"]}'
                            )
                    except (KeyError, IndexError) as e:
                        logger.error(f"Error processing photo {photo}: {e}")
                        continue

                message_view = ms.get_message_view(','.join(attachment) if attachment else '', user.get_card(), user)
                self.send_message(message_view)
                if not attachment:
                    logger.warning(f"No photos loaded for user {user.get_card().id}")

                if user.get_size_list_cards() - 1 > next_index:
                    try:
                        if not user.get_list_cards()[next_index + 1].photos:
                            self.vk_srv.add_photos(user.get_list_cards()[next_index + 1], self.token_api)
                    except vk_api.exceptions.VkApiError as e:
                        logger.error(f"Error preloading next card: {e}")
            else:
                self.main_menu(user)
        except Exception as e:  # noqa: BLE001 - resilience: keep the bot alive
            logger.error(f"Critical error in view_next_card: {e}")
            self.main_menu(user)

    def view_back_card(self, user: User) -> None:
        try:
            next_index = user.get_index_view() - 1
            if next_index < 0:
                next_index = 0
            user.set_index_view(next_index)

            photos = user.get_list_cards()[next_index].photos
            attachment = []
            for photo in photos or []:
                try:
                    photo_struct = self._upload_photo(photo)
                    if photo_struct:
                        attachment.append(
                            f'photo{photo_struct["owner_id"]}_{photo_struct["photo_id"]}_{photo_struct["access_key"]}'
                        )
                except (KeyError, IndexError) as e:
                    logger.error(f"Error processing photo {photo}: {e}")
                    continue

            message_view = ms.get_message_view(','.join(attachment) if attachment else '', user.get_card(), user)
            self.send_message(message_view)
        except Exception as e:  # noqa: BLE001 - resilience: keep the bot alive
            logger.error(f"Error in view_back_card: {e}")
            self.main_menu(user)

    def check_user(self, user_id: int) -> Optional[User]:
        """Load a known user from DB and show menu, or invite an unknown user."""
        user = self.repository.get_user(user_id)
        if user is None:
            self.send_message(ms.get_message_invitation(user_id))
        else:
            self.main_menu(user)
        return user

    # --- criteria / favorites / exceptions flow ----------------------------

    def handle_criteria(self, user: User) -> Any:
        if user.get_criteria() is None:
            user.set_criteria(self.repository.open_criteria(user.get_user_id()))
        message_criteria = ms.get_message_criteria(user)
        if user.get_id_msg_edit_id() > -1:
            self.vk_session.method(
                'messages.delete',
                {'message_ids': user.get_id_msg_edit_id(), 'delete_for_all': 1},
            )
        return self.send_message(message_criteria)

    def send_ask_edit_criteria(self, user: User, str_arg: str) -> None:
        user.set_step('criteria_' + str_arg)
        message_edit = ms.get_edit_message(user.get_user_id(), str_arg)
        self.send_message(message_edit)

    def add_favorites(self, user: User) -> None:
        self.repository.add_favorites(user)

    def go_to_favorites(self, user: User) -> None:
        list_cards = self.repository.get_favorites(user.get_user_id())
        if list_cards is not None:
            user.set_list_cards(list_cards)
            user.set_index_view(-1)
            self.view_next_card(user)
        else:
            self.send_message(ms.get_message_error_search(user.get_user_id()))

    def delete_from_list(self, user: User) -> None:
        if len(user.get_list_cards()) > 0:
            if user.get_list_cards()[0].kind == Card.FAVORITE:
                self.repository.delete_favorites(user.get_user_id(), user.get_card().id)
            elif user.get_list_cards()[0].kind == Card.EXCEPTION:
                self.repository.delete_exceptions(user.get_user_id(), user.get_card().id)

        user.delete_card()
        self.view_next_card(user)

    def save_criteria(self, user: User) -> None:
        self.repository.save_criteria(user)
        self.vk_session.method(
            'messages.delete',
            {'message_ids': user.get_id_msg_edit_id(), 'delete_for_all': 1},
        )
        user.set_id_msg_edit_id(-1)
        self.send_message(ms.get_message_done_registration(user.get_user_id()))
        self.main_menu(user)

    def go_to_exceptions(self, user: User) -> None:
        list_cards = self.repository.get_exceptions(user.get_user_id())
        if list_cards is not None:
            user.set_list_cards(list_cards)
            user.set_index_view(-1)
            self.view_next_card(user)
        else:
            self.send_message(ms.get_message_error_search(user.get_user_id()))

    def add_exceptions(self, user: User) -> None:
        self.repository.add_exceptions(user)

    # --- event loop --------------------------------------------------------

    def run(self) -> None:
        logger.info('Bot is running...')
        for event in VkLongPoll(self.vk_session).listen():
            self._handle_event(event)

    def _handle_event(self, event: Any) -> None:
        set_correlation_id(f"{event.user_id}:{getattr(event, 'message_id', '')}")
        bot_events_total.labels(handler="message").inc()
        try:
            if event.type == VkEventType.MESSAGE_NEW and event.to_me and event.text:
                text = event.text.lower()
                payload = event.extra_values.get('payload')

                if text == 'start' or text == 'начать':
                    self.handle_start(event.user_id)

                elif text == 'хочу зарегистрироваться':
                    message_id = self.handle_registration(self.users_list[event.user_id])
                    self.users_list[event.user_id].set_id_msg_edit_id(message_id)

                elif payload:
                    self._handle_payload(event, json.loads(payload))

                elif (
                    self.users_list.get(event.user_id) is not None
                    and self.users_list[event.user_id].get_step() is not None
                ):
                    self.set_param(self.users_list[event.user_id], text)
                    if 'anketa' in self.users_list[event.user_id].get_step():
                        message_id = self.handle_registration(self.users_list[event.user_id])
                    else:
                        message_id = self.handle_criteria(self.users_list[event.user_id])
                    self.users_list[event.user_id].set_id_msg_edit_id(message_id)

                else:
                    if event.user_id not in self.users_list:
                        user = self.check_user(event.user_id)
                        if user:
                            self.users_list[event.user_id] = user

        except Exception as e:  # noqa: BLE001 - resilience: never crash on a single event
            logger.error(f"Error processing event: {e}")
            self.send_message({
                'user_id': event.user_id,
                'message': 'Произошла ошибка. Попробуйте еще раз.',
                'random_id': get_random_id(),
            })

    def _handle_payload(self, event: Any, payload: dict) -> None:
        user_id = event.user_id

        if payload.get('action_edit_anketa'):
            self.send_ask_edit_anketa(self.users_list[user_id], payload.get('action_edit_anketa'))  # type: ignore[arg-type]

        elif payload.get('action_edit_criteria'):
            self.send_ask_edit_criteria(self.users_list[user_id], payload.get('action_edit_criteria'))  # type: ignore[arg-type]

        elif payload.get('action_save_criteria'):
            self.save_criteria(self.users_list[user_id])

        elif payload.get('action_save_anketa'):
            self.save_anketa(self.users_list[user_id])
            message_id = self.handle_criteria(self.users_list[user_id])
            self.users_list[user_id].set_id_msg_edit_id(message_id)

        elif payload.get('action_cancel'):
            action = payload.get('action_cancel')
            if action == 'cancel_edit_anketa':
                self.users_list[user_id].set_step(None)
                message_id = self.handle_registration(self.users_list[user_id])
                self.users_list[user_id].set_id_msg_edit_id(message_id)

        elif payload.get('action_main_manu'):
            action = payload.get('action_main_manu')
            if action == 'go_to_main_manu':
                self.main_menu(self.users_list[user_id])
            elif action == 'find_users':
                self.find_users(self.users_list[user_id])
            elif action == 'go_to_favorites':
                self.go_to_favorites(self.users_list[user_id])
            elif action == 'go_to_exception':
                self.go_to_exceptions(self.users_list[user_id])
            elif action == 'criteria':
                message_id = self.handle_criteria(self.users_list[user_id])
                self.users_list[user_id].set_id_msg_edit_id(message_id)

        elif payload.get('action_view'):
            action = payload.get('action_view')
            if action == 'go_to_next':
                self.view_next_card(self.users_list[user_id])
            elif action == 'go_to_back':
                self.view_back_card(self.users_list[user_id])
            elif action == 'add_favorites':
                self.add_favorites(self.users_list[user_id])
            elif action == 'delete_from_list':
                self.delete_from_list(self.users_list[user_id])
            elif action == 'add_exceptions':
                self.add_exceptions(self.users_list[user_id])
