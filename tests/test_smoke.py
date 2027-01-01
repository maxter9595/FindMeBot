"""Smoke tests: verify the app's core modules import and produce valid output.

No real network or database access is performed.
"""


def test_entities_work():
    from VK.Classes.Criteria import Criteria
    from VK.Classes.User import User

    user = User(123)
    user.set_city({'id': 1, 'name': 'Moscow'})
    assert user.get_user_id() == 123
    assert user.get_city()['name'] == 'Moscow'

    criteria = Criteria()
    assert criteria.has_photo == 1


def test_message_builders_return_valid_payload():
    from VK import messages as ms

    invitation = ms.get_message_invitation(123)
    assert invitation['user_id'] == 123
    assert invitation['message']
    assert 'random_id' in invitation


def test_service_repository_checkdb_importable():
    from CheckDb.Classes.CheckDb import CheckDb
    from Repository.repository import Repository
    from VK.Classes.VKService import VKService

    assert hasattr(VKService, 'users_search')
    assert hasattr(Repository, 'add_user')
    assert hasattr(CheckDb, 'check_db')


def test_app_entry_point_imports(main_module):
    """The entry point must import cleanly (with VK long-poll mocked)."""
    assert main_module.vk_session is not None
    assert main_module.longpoll is not None
