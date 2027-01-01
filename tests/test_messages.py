"""Tests for VK message builders (pure functions, no network)."""
from core.entities import Card, Criteria, User
from services.vk import texts as ms


def _make_user():
    user = User(123)
    user.set_first_name("Test")
    user.set_last_name("User")
    user.set_age(25)
    user.set_gender(1)
    user.set_city({'id': 1, 'name': 'Moscow'})
    return user


def _make_card(kind=Card.FIND):
    card = Card(kind=kind, id=7, first_name="A", last_name="B", photos=[])
    card.gender = 2
    return card


def test_get_hello_message():
    msg = ms.get_hello_message(123, "Test")
    assert msg['user_id'] == 123
    assert "Test" in msg['message']
    assert 'keyboard' in msg
    assert 'random_id' in msg


def test_get_hello_message_error():
    msg = ms.get_hello_message_error(123)
    assert msg['user_id'] == 123
    assert msg['message']


def test_get_registration_message():
    user = _make_user()
    msg = ms.get_registration_message(user)
    assert msg['user_id'] == 123
    assert 'keyboard' in msg


def test_get_edit_message_first_name():
    msg = ms.get_edit_message(123, 'first_name')
    assert msg['user_id'] == 123
    assert 'имя' in msg['message']


def test_get_edit_message_gender():
    msg = ms.get_edit_message(123, 'gender')
    assert msg['user_id'] == 123
    assert 'Женщина' in msg['message']


def test_get_edit_message_status():
    msg = ms.get_edit_message(123, 'status')
    assert msg['user_id'] == 123


def test_get_edit_message_has_photo():
    msg = ms.get_edit_message(123, 'has_photo')
    assert msg['user_id'] == 123


def test_get_edit_message_age():
    msg = ms.get_edit_message(123, 'age')
    assert msg['user_id'] == 123


def test_get_main_menu_message():
    user = _make_user()
    msg = ms.get_main_menu_message(user)
    assert msg['user_id'] == 123
    assert 'keyboard' in msg


def test_get_message_invitation():
    msg = ms.get_message_invitation(123)
    assert msg['user_id'] == 123
    assert msg['message']


def test_get_message_done_registration():
    msg = ms.get_message_done_registration(123)
    assert msg['user_id'] == 123


def test_get_message_error_search():
    msg = ms.get_message_error_search(123)
    assert msg['user_id'] == 123


def test_get_message_view_find_card():
    user = _make_user()
    card = _make_card(Card.FIND)
    user.set_list_cards([card])
    user.set_index_view(0)
    msg = ms.get_message_view('', card, user)
    assert msg['user_id'] == 123
    assert 'keyboard' in msg


def test_get_message_view_favorite_card():
    user = _make_user()
    card = _make_card(Card.FAVORITE)
    user.set_list_cards([card])
    user.set_index_view(0)
    msg = ms.get_message_view('', card, user)
    assert msg['user_id'] == 123
    assert 'keyboard' in msg


def test_get_message_criteria():
    user = _make_user()
    criteria = Criteria()
    criteria.gender_id = 1
    criteria.status = 1
    criteria.age_from = 18
    criteria.age_to = 28
    criteria.city = {'id': 1, 'name': 'Moscow'}
    criteria.has_photo = 1
    user.set_criteria(criteria)
    msg = ms.get_message_criteria(user)
    assert msg['user_id'] == 123
    assert 'keyboard' in msg
