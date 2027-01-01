from unittest.mock import MagicMock, patch

import pytest

from infra.db.check_db import CheckDb


class TestCheckDb:
    @pytest.fixture
    def check_db(self):
        return CheckDb()

    @patch('infra.db.check_db.get_engine')
    @patch('infra.db.check_db.database_exists')
    def test_exists_db_true(self, mock_database_exists, mock_get_engine, check_db):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine
        mock_database_exists.return_value = True

        result = check_db.exists_db()

        assert result is True
        mock_database_exists.assert_called_once_with(mock_engine.url)

    @patch('infra.db.check_db.get_engine')
    @patch('infra.db.check_db.database_exists')
    def test_exists_db_false(self, mock_database_exists, mock_get_engine, check_db):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine
        mock_database_exists.return_value = False

        result = check_db.exists_db()

        assert result is False

    @patch('infra.db.check_db.get_engine')
    @patch('infra.db.check_db.database_exists')
    @patch('infra.db.check_db.create_database')
    def test_create_db_when_not_exists(self, mock_create_database, mock_database_exists, mock_get_engine, check_db):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine
        mock_database_exists.return_value = False

        check_db.create_db()

        mock_create_database.assert_called_once_with(mock_engine.url)
        assert check_db.error is None

    @patch('infra.db.check_db.get_engine')
    @patch('infra.db.check_db.database_exists')
    @patch('infra.db.check_db.create_database')
    def test_create_db_when_exists(self, mock_create_database, mock_database_exists, mock_get_engine, check_db):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine
        mock_database_exists.return_value = True

        check_db.create_db()

        mock_create_database.assert_not_called()
        assert check_db.error is None

    @patch('infra.db.check_db.sq.inspect')
    @patch('infra.db.check_db.get_engine')
    def test_exists_tables(self, mock_get_engine, mock_inspect):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine

        mock_inspector = MagicMock()
        mock_inspector.has_table.return_value = True
        mock_inspect.return_value = mock_inspector

        check_db = CheckDb()
        result = check_db.exists_tables('test_table')

        assert result is True
        mock_inspect.assert_called_once_with(mock_engine)
        mock_inspector.has_table.assert_called_once_with('test_table')

    @patch('infra.db.check_db.form_tables')
    @patch('infra.db.check_db.get_engine')
    def test_create_tables_success(self, mock_get_engine, mock_form_tables):
        check_db = CheckDb()
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine

        with patch.object(check_db, 'exists_tables', return_value=True):
            check_db.create_tables()

        mock_form_tables.assert_called_once_with(mock_engine)
        assert check_db.error is None

    @patch('infra.db.check_db.session_scope')
    def test_fill_tables_seeds_reference_data(self, mock_session_scope):
        check_db = CheckDb()
        mock_session = MagicMock()
        mock_session_scope.return_value.__enter__.return_value = mock_session
        mock_session.query.return_value.all.return_value = []

        check_db.fill_tables()

        assert mock_session.add_all.call_count == 2
        assert check_db.error is None

    def test_check_db_success(self):
        check_db = CheckDb()
        with patch.object(check_db, 'create_db'), \
                patch.object(check_db, 'create_tables'), \
                patch.object(check_db, 'fill_tables'):
            result = check_db.check_db()

        assert result is True
