"""Tests for Prometheus metrics registration and increments."""
from prometheus_client import REGISTRY

from infra.metrics import active_users, bot_events_total, vk_requests_total


def test_bot_events_counter_increments():
    before = REGISTRY.get_sample_value("bot_events_total", {"handler": "test"}) or 0
    bot_events_total.labels(handler="test").inc()
    after = REGISTRY.get_sample_value("bot_events_total", {"handler": "test"})
    assert after == before + 1


def test_vk_requests_counter_increments():
    before = REGISTRY.get_sample_value("vk_requests_total", {"method": "users.get", "status": "ok"}) or 0
    vk_requests_total.labels(method="users.get", status="ok").inc()
    after = REGISTRY.get_sample_value("vk_requests_total", {"method": "users.get", "status": "ok"})
    assert after == before + 1


def test_active_users_gauge():
    active_users.set(5)
    assert REGISTRY.get_sample_value("active_users") == 5
    active_users.set(0)
