import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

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
def bot():
    """A VKBot with an in-memory mock repository (no network, no DB)."""
    from app.bot import VKBot
    from app.config import Settings

    settings = Settings(
        vk_group_token='vk_group_token',
        vk_user_token='vk_user_token',
        api_long_poll_version='5.199',
        db_name='test_db',
        db_user='test_user',
        db_password='test_password',
        db_host='localhost',
        db_port=5432,
    )
    repository = MagicMock()
    repository.get_users.return_value = {}
    return VKBot(settings, repository)
