import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

root_dir = Path(__file__).parent
sys.path.insert(0, str(root_dir))

os.environ['DB_NAME'] = 'test_db'
os.environ['USER_NAME_DB'] = 'test_user'
os.environ['USER_PASSWORD_DB'] = 'test_password'
os.environ['DB_HOST'] = 'localhost'
os.environ['DB_PORT'] = '5432'
os.environ['VK_GROUP_TOKEN'] = 'vk_group_token'
os.environ['VK_USER_TOKEN'] = 'vk_user_token'
os.environ['API_LONG_POLL_VERSION'] = '5.199'


@pytest.fixture
def main_module():
    """
    Import main.py with VkLongPoll mocked.

    `main.py` creates `VkLongPoll(vk_session)` at module level, which performs a
    real network call (`messages.getLongPollServer`) at import time. Mocking the
    class lets tests import the entry point without any network access.
    """
    with patch('vk_api.longpoll.VkLongPoll'):
        import main
        return main
