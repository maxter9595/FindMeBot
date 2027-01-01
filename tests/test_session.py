"""Tests for the shared session_scope context manager."""
from unittest.mock import MagicMock, patch

import pytest

from infra.db.session import session_scope


def test_session_scope_commits_on_success():
    mock_session = MagicMock()
    with patch('infra.db.session.get_session_factory') as mock_factory:
        mock_factory.return_value.return_value = mock_session

        with session_scope() as session:
            session.add('x')

    mock_session.commit.assert_called_once()
    mock_session.rollback.assert_not_called()
    mock_session.close.assert_called_once()


def test_session_scope_rolls_back_on_exception():
    """On exception the session must roll back (no data persisted)."""
    mock_session = MagicMock()
    with patch('infra.db.session.get_session_factory') as mock_factory:
        mock_factory.return_value.return_value = mock_session

        with pytest.raises(RuntimeError):
            with session_scope() as session:
                session.add('x')
                raise RuntimeError('boom')

    mock_session.rollback.assert_called_once()
    mock_session.commit.assert_not_called()
    mock_session.close.assert_called_once()
