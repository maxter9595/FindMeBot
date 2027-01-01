"""Regression tests for the VK bot entry-point logic (app.bot.VKBot)."""
from unittest.mock import MagicMock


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
