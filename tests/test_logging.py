"""Tests for structured JSON logging and correlation id."""
import json
import logging

from infra.logging import (
    JsonFormatter,
    get_correlation_id,
    set_correlation_id,
    setup_logging,
)


def _make_record(message: str = "hello") -> logging.LogRecord:
    return logging.LogRecord(
        name="test.logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )


def test_json_formatter_outputs_valid_json():
    formatter = JsonFormatter()
    data = json.loads(formatter.format(_make_record()))
    assert data["level"] == "INFO"
    assert data["message"] == "hello"
    assert data["logger"] == "test.logger"
    assert "ts" in data
    assert "correlation_id" in data


def test_json_formatter_includes_correlation_id():
    set_correlation_id("123:456")
    try:
        formatter = JsonFormatter()
        data = json.loads(formatter.format(_make_record()))
        assert data["correlation_id"] == "123:456"
    finally:
        set_correlation_id(None)


def test_json_formatter_includes_extra_fields():
    formatter = JsonFormatter()
    record = _make_record()
    record.method = "users.get"  # simulates logger.info(..., extra={"method": ...})
    data = json.loads(formatter.format(record))
    assert data["method"] == "users.get"


def test_correlation_id_set_and_get():
    set_correlation_id("u1:e1")
    assert get_correlation_id() == "u1:e1"
    set_correlation_id(None)
    assert get_correlation_id() is None


def test_setup_logging_idempotent():
    setup_logging()
    root = logging.getLogger()
    before = len(root.handlers)
    setup_logging()
    after = len(root.handlers)
    assert before == after
