"""Prometheus metrics for the bot."""
from prometheus_client import Counter, Gauge, Histogram

bot_events_total = Counter(
    "bot_events_total",
    "Processed bot events",
    ["handler"],
)

vk_requests_total = Counter(
    "vk_requests_total",
    "VK API requests",
    ["method", "status"],
)

vk_request_duration_seconds = Histogram(
    "vk_request_duration_seconds",
    "VK API request duration in seconds",
    ["method"],
)

active_users = Gauge(
    "active_users",
    "Active users held in memory",
)
