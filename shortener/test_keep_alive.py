import threading
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from shortener import keep_alive


def _env(**values):
    """Entorno limpio con solo las variables de keep-alive indicadas."""
    return mock.patch.dict("os.environ", values, clear=True)


class KeepAliveUrlTests(SimpleTestCase):
    def test_disabled_without_any_url(self):
        with _env():
            self.assertIsNone(keep_alive.keep_alive_url())

    def test_uses_render_external_url(self):
        with _env(RENDER_EXTERNAL_URL="https://example.onrender.com"):
            self.assertEqual(
                keep_alive.keep_alive_url(), "https://example.onrender.com/health/live"
            )

    def test_explicit_url_wins_and_trailing_slash_is_dropped(self):
        with _env(
            KEEP_ALIVE_URL="https://short.example.com/",
            RENDER_EXTERNAL_URL="https://example.onrender.com",
        ):
            self.assertEqual(
                keep_alive.keep_alive_url(), "https://short.example.com/health/live"
            )

    def test_interval_zero_disables(self):
        with _env(RENDER_EXTERNAL_URL="https://x.onrender.com", KEEP_ALIVE_INTERVAL="0"):
            self.assertIsNone(keep_alive.keep_alive_url())

    def test_non_http_scheme_is_rejected(self):
        with _env(KEEP_ALIVE_URL="file:///etc/passwd"):
            self.assertIsNone(keep_alive.keep_alive_url())


class IntervalTests(SimpleTestCase):
    def test_default_is_600(self):
        with _env():
            self.assertEqual(keep_alive.interval(), 600)

    def test_capped_below_render_idle_timeout(self):
        with _env(KEEP_ALIVE_INTERVAL="3600"):
            self.assertEqual(keep_alive.interval(), 840)

    def test_invalid_value_falls_back_to_default(self):
        with _env(KEEP_ALIVE_INTERVAL="diez"):
            self.assertEqual(keep_alive.interval(), 600)


class RunLoopTests(SimpleTestCase):
    def test_pings_and_survives_failures_until_stopped(self):
        stop = threading.Event()
        calls = []

        def fake_ping(url):
            calls.append(url)
            if len(calls) == 1:
                raise OSError("red caída")
            stop.set()
            return 200

        with mock.patch.object(keep_alive, "_ping", side_effect=fake_ping):
            keep_alive.run("https://x/health/live", 0, stop)

        self.assertEqual(calls, ["https://x/health/live"] * 2)

    def test_start_returns_none_when_disabled(self):
        with _env():
            self.assertIsNone(keep_alive.start())

    def test_start_launches_daemon_thread(self):
        with _env(RENDER_EXTERNAL_URL="https://x.onrender.com"), mock.patch.object(
            keep_alive, "run"
        ) as run:
            thread = keep_alive.start()
            thread.join(timeout=1)

        self.assertTrue(thread.daemon)
        run.assert_called_once_with("https://x.onrender.com/health/live", 600)


class HealthEndpointTests(TestCase):
    def test_health_live_returns_ok_without_touching_links(self):
        response = self.client.get(reverse("health-live"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
