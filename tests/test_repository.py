from unittest.mock import MagicMock, patch

import pytest

from infra.db.models import Criteria as DbCriteria
from infra.db.repository import Repository
from core.entities import Card, Criteria, User


class TestRepository:
    @pytest.fixture
    def repository(self):
        return Repository()

    @pytest.fixture
    def test_user(self):
        user = User(123)
        user.set_first_name("Test")
        user.set_last_name("User")
        user.set_age(25)
        user.set_gender(1)
        user.set_city({'id': 1, 'name': 'Moscow'})
        user.set_about_me("Test about me")
        return user

    @patch('infra.db.session.get_session_factory')
    def test_add_user_new_user_new_city(self, mock_factory, repository, test_user):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        
        user_query_mock = MagicMock()
        city_query_mock = MagicMock()
        criteria_query_mock = MagicMock()
        
        user_query_mock.filter.return_value.first.return_value = None
        city_query_mock.filter.return_value.first.return_value = None
        criteria_query_mock.filter.return_value.all.return_value = []
        
        mock_session.query.side_effect = [
            user_query_mock,
            city_query_mock,
            criteria_query_mock
        ]

        repository.add_user(test_user)
        
        assert mock_session.add.call_count == 3
        mock_session.commit.assert_called()

    @patch('infra.db.session.get_session_factory')
    def test_add_user_existing_user(self, mock_factory, repository, test_user):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        
        existing_user = MagicMock()
        mock_session.query.return_value.filter.return_value.first.return_value = existing_user

        repository.add_user(test_user)

        mock_session.add.assert_not_called()
        mock_session.commit.assert_called()

    @patch('infra.db.session.get_session_factory')
    def test_get_user_exists(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        
        mock_user = MagicMock()
        mock_city = MagicMock()
        mock_user.id = 123
        mock_user.first_name = "Test"
        mock_user.last_name = "User"
        mock_user.age = 25
        mock_user.gender_id = 1
        mock_user.about_me = "Test about me"
        mock_city.id = 1
        mock_city.name = "Moscow"
        
        mock_session.query.return_value.join.return_value.filter.return_value.all.return_value = [
            (mock_user, mock_city)
        ]

        with patch.object(repository, 'open_criteria') as mock_open_criteria:
            mock_criteria = Criteria()
            mock_open_criteria.return_value = mock_criteria

            result = repository.get_user(123)

            assert result is not None
            assert result.get_user_id() == 123
            assert result.get_first_name() == "Test"

    @patch('infra.db.session.get_session_factory')
    def test_get_user_not_exists(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        mock_session.query.return_value.join.return_value.filter.return_value.all.return_value = []

        result = repository.get_user(999)

        assert result is None

    @patch('infra.db.session.get_session_factory')
    def test_open_criteria_preserves_gender(self, mock_factory, repository):
        """Bug: `1 if item.gender_id == 2 else 1` always forced gender to 1."""
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session

        row = MagicMock()
        row.id = 1
        row.gender_id = 2
        row.status = 2
        row.age_from = 20
        row.age_to = 30
        row.has_photo = 1
        city = MagicMock()
        city.id = 1
        city.name = 'Moscow'

        mock_session.query.return_value.join.return_value.filter.return_value.all.return_value = [(row, city)]

        result = repository.open_criteria(123)

        assert result.gender_id == 2

    @patch('infra.db.session.get_session_factory')
    def test_add_user_uses_autoincrement_for_criteria_id(self, mock_factory, repository, test_user):
        """Bug: manual len()+1 PK raced under concurrency; criteria.id must be auto-generated."""
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session

        user_query_mock = MagicMock()
        city_query_mock = MagicMock()
        user_query_mock.filter.return_value.first.return_value = None
        city_query_mock.filter.return_value.first.return_value = None
        mock_session.query.side_effect = [user_query_mock, city_query_mock]

        repository.add_user(test_user)

        added = [call.args[0] for call in mock_session.add.call_args_list]
        criteria = next(obj for obj in added if isinstance(obj, DbCriteria))
        assert criteria.id is None

    @pytest.fixture
    def user_with_card(self):
        user = User(123)
        card = Card(kind=Card.FIND, id=7, first_name="A", last_name="B", photos=["p1"], city_id=1)
        card.gender = 2
        user.set_list_cards([card])
        user.set_index_view(0)
        return user

    @patch('infra.db.session.get_session_factory')
    def test_add_favorites_creates_new(self, mock_factory, repository, user_with_card):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        mock_session.query.return_value.filter_by.return_value.first.return_value = None

        repository.add_favorites(user_with_card)

        assert mock_session.add.called

    @patch('infra.db.session.get_session_factory')
    def test_add_exceptions_creates_new(self, mock_factory, repository, user_with_card):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        mock_session.query.return_value.filter_by.return_value.first.return_value = None

        repository.add_exceptions(user_with_card)

        assert mock_session.add.called

    @patch('infra.db.session.get_session_factory')
    def test_delete_favorites_removes(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        existing = MagicMock()
        mock_session.query.return_value.filter_by.return_value.first.return_value = existing

        repository.delete_favorites(123, 7)

        mock_session.delete.assert_called_once_with(existing)

    @patch('infra.db.session.get_session_factory')
    def test_get_favorites_returns_cards(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        item = MagicMock()
        item.id = 7
        item.first_name = "A"
        item.last_name = "B"
        item.age = 25
        item.gender_id = 2
        item.profile = "profile"
        item.photo1 = "p1"
        item.photo2 = ""
        item.photo3 = ""
        city = MagicMock()
        city.id = 1
        city.name = "Moscow"
        mock_session.query.return_value.join.return_value.filter.return_value.all.return_value = [(item, city)]

        result = repository.get_favorites(123)

        assert len(result) == 1
        assert result[0].kind == Card.FAVORITE

    @patch('infra.db.session.get_session_factory')
    def test_save_criteria_updates_existing(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session

        user = User(123)
        criteria = Criteria()
        criteria.id = 1
        criteria.gender_id = 2
        criteria.status = 2
        criteria.age_from = 20
        criteria.age_to = 30
        criteria.city = {'id': 1, 'name': 'Moscow'}
        criteria.has_photo = 1
        user.set_criteria(criteria)

        mock_session.query.return_value.filter_by.return_value.first.return_value = MagicMock()

        repository.save_criteria(user)

        mock_session.commit.assert_called()

    @patch('infra.db.session.get_session_factory')
    def test_get_exceptions_returns_cards(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        item = MagicMock()
        item.id = 7
        item.first_name = "A"
        item.last_name = "B"
        item.age = 25
        item.gender_id = 2
        item.profile = "profile"
        item.photo1 = "p1"
        item.photo2 = ""
        item.photo3 = ""
        city = MagicMock()
        city.id = 1
        city.name = "Moscow"
        mock_session.query.return_value.join.return_value.filter.return_value.all.return_value = [(item, city)]

        result = repository.get_exceptions(123)

        assert len(result) == 1
        assert result[0].kind == Card.EXCEPTION

    @patch('infra.db.session.get_session_factory')
    def test_get_users_returns_dict(self, mock_factory, repository):
        mock_session = MagicMock()
        mock_factory.return_value.return_value = mock_session
        user_obj = MagicMock()
        user_obj.id = 123
        user_obj.first_name = "A"
        user_obj.last_name = "B"
        user_obj.age = 25
        user_obj.gender_id = 1
        user_obj.about_me = "me"
        city = MagicMock()
        city.id = 1
        city.name = "Moscow"
        mock_session.query.return_value.join.return_value.all.return_value = [(user_obj, city)]

        with patch.object(repository, 'open_criteria', return_value=Criteria()):
            result = repository.get_users()

        assert 123 in result
        assert result[123].get_user_id() == 123
