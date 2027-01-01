"""Regression tests for the VK bot entry-point logic (app.bot.VKBot)."""
from unittest.mock import MagicMock

from core.entities import Criteria, User


def test_handle_start_error_path_uses_existing_message_function(bot, monkeypatch):
    """Bug: `get_hello_mmessage_error` (typo) raised AttributeError."""
    bot.vk_srv = MagicMock()
    bot.vk_srv.get_users_info.return_value = None

    sent = {}

    def fake_send_message(message):
        sent['message'] = message

    monkeypatch.setattr(bot, 'send_message', fake_send_message)

    bot.handle_start(123)

    assert 123 in bot.users_list
    assert sent['message']['user_id'] == 123
    assert sent['message']['message']


def test_handle_registration_sends_form(bot):
    bot.vk_session = MagicMock()
    user = User(123)
    user.set_first_name("A")
    user.set_last_name("B")
    user.set_city({'id': 1, 'name': 'Moscow'})

    result = bot.handle_registration(user)

    assert result is not None
    bot.vk_session.method.assert_called_with('messages.send', bot.vk_session.method.call_args[0][1])


def test_set_param_first_name(bot):
    user = User(123)
    user.set_step('anketa_first_name')

    bot.set_param(user, 'John')

    assert user.get_first_name() == 'John'


def test_save_anketa_calls_repository(bot):
    bot.vk_session = MagicMock()
    user = User(123)
    user.set_id_msg_edit_id(-1)

    bot.save_anketa(user)

    bot.repository.add_user.assert_called_once_with(user)


def test_save_criteria_calls_repository(bot, monkeypatch):
    bot.vk_session = MagicMock()
    monkeypatch.setattr(bot, 'main_menu', lambda u: None)
    user = User(123)
    user.set_id_msg_edit_id(-1)

    bot.save_criteria(user)

    bot.repository.save_criteria.assert_called_once_with(user)


def test_check_user_existing(bot, monkeypatch):
    user = User(123)
    bot.repository.get_user.return_value = user
    monkeypatch.setattr(bot, 'main_menu', lambda u: None)

    result = bot.check_user(123)

    assert result is user


def test_check_user_unknown(bot, monkeypatch):
    bot.repository.get_user.return_value = None
    sent = {}
    monkeypatch.setattr(bot, 'send_message', lambda m: sent.setdefault('m', m))

    result = bot.check_user(123)

    assert result is None
    assert sent['m']['user_id'] == 123


def test_handle_criteria_opens_when_none(bot):
    bot.vk_session = MagicMock()
    user = User(123)
    user.set_id_msg_edit_id(-1)
    user.set_criteria(None)
    bot.repository.open_criteria.return_value = Criteria()

    bot.handle_criteria(user)

    bot.repository.open_criteria.assert_called_once_with(123)
