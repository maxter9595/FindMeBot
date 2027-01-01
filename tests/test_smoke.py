"""Smoke tests: verify the app's core modules import and produce valid output.

No real network or database access is performed.
"""


def test_entities_work():
    from core.entities import Criteria, User

    user = User(123)
    user.set_city({'id': 1, 'name': 'Moscow'})
    assert user.get_user_id() == 123
    assert user.get_city()['name'] == 'Moscow'

    criteria = Criteria()
    assert criteria.has_photo == 1


def test_message_builders_return_valid_payload():
    from services.vk import texts as ms

    invitation = ms.get_message_invitation(123)
    assert invitation['user_id'] == 123
    assert invitation['message']
    assert 'random_id' in invitation


def test_service_repository_checkdb_importable():
    from infra.db.check_db import CheckDb
    from infra.db.repository import Repository
    from services.vk.vk_service import VKService

    assert hasattr(VKService, 'users_search')
    assert hasattr(Repository, 'add_user')
    assert hasattr(CheckDb, 'check_db')


def test_app_package_imports_without_network():
    import app.bot
    import app.config
    import app.main

    assert hasattr(app.bot, 'VKBot')
    assert hasattr(app.config, 'Settings')


def test_bot_instantiates_without_network(bot):
    assert bot.vk_session is not None
    assert bot.vk_srv is not None
    assert bot.users_list == {}


def test_card_kind_distinguishes_variants():
    from core.entities import Card

    find = Card.from_search({
        'id': 1, 'first_name': 'A', 'last_name': 'B', 'sex': 2,
        'city': {'id': 5, 'title': 'Moscow'},
    })
    assert find.kind == Card.FIND
    assert find.gender == 2
    assert find.city_name == 'Moscow'

    fav = Card(kind=Card.FAVORITE, id=7)
    assert fav.kind == Card.FAVORITE
    assert fav.photos is None

    exc = Card(kind=Card.EXCEPTION, id=8)
    assert exc.kind == Card.EXCEPTION

