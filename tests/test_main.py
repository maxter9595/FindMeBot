"""Regression tests for main.py entry-point logic.

VK long-poll is mocked via the `main_module` fixture so importing `main`
does not perform real network calls.
"""
from unittest.mock import MagicMock


def test_handle_start_error_path_uses_existing_message_function(main_module, monkeypatch):
    """Bug: `get_hello_mmessage_error` (typo) raised AttributeError."""
    main_module.users_list = {}
    main_module.vk_srv = MagicMock()
    main_module.vk_srv.get_users_info.return_value = None

    sent = {}

    def fake_send_message(message):
        sent['message'] = message

    monkeypatch.setattr(main_module, 'send_message', fake_send_message)

    main_module.handle_start(123)

    assert 123 in main_module.users_list
    assert sent['message']['user_id'] == 123
    assert sent['message']['message']
