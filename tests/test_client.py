"""Tests with synthetic accounts only."""
from pathlib import Path
import sys
import unittest
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bookbeat"))
from client import API, WEB, HOURS, BookBeat, BookBeatError, LoginRequired, consumption_url, profiles


def row(key, limit, hours, minutes):
    return dict(firstName="Test", userId=key, hourLimit=limit, totalHours=hours,
                totalMinutes=minutes, books=[{"title": "private"}])


def view(href):
    return {"_embedded": {"items": [{"type": "Consumption",
                                     "_links": {"self": {"href": href}}}]}}


class TestReadings(unittest.IsolatedAsyncioTestCase):
    def test_two_profiles(self):
        rows = [row(3, 100, 25, 55), row(2, 50, 49, 59)]
        readings = profiles(rows)
        self.assertEqual(readings["3"].remaining, 74 * 60 + 5)
        self.assertEqual(readings["2"].remaining, 1)
        self.assertEqual(readings, profiles(rows[::-1]))
        self.assertNotIn("private", repr(readings))

    def test_allowance_changes(self):
        for limit, hours, minutes, expected in [
            (20, 20, 0, 0), (20, 20, 2, 0), (20, 0, 0, 1200), (40, 0, 1, 2399)
        ]:
            self.assertEqual(profiles([row(1, limit, hours, minutes)])["1"].remaining, expected)

    def test_missing_and_invalid(self):
        sample = row(1, 20, 1, 0)
        for data in [None, [], {}, [{}], [sample, sample], [row(1, 20, -1, 0)],
                     [row(1, 20, None, 1)], [row(1, 20, 0, True)]]:
            with self.assertRaises(BookBeatError):
                profiles(data)

    def test_only_bookbeat(self):
        for link in ["https://example.org/api/x", "//example.org/api/x",
                     "http://api.bookbeat.com/api/x", "/other", "https://api.bookbeat.com:85/api/x"]:
            with self.assertRaises(BookBeatError):
                consumption_url(view(link))
        self.assertEqual(consumption_url(view("/api/test")), API / "api/test")

    async def test_session_refresh(self):
        client = BookBeat(None, {"bb_refreshtoken": "example"})
        client.request = AsyncMock(side_effect=[
            LoginRequired(), None, view("/api/test"), [row(1, 20, 2, 0)]
        ])
        self.assertEqual((await client.read())["1"].remaining, 1080)
        self.assertEqual([c.args[0] for c in client.request.await_args_list],
                         [HOURS, WEB / "api/next/login/refresh", HOURS, API / "api/test"])

    async def test_no_retry_loop(self):
        client = BookBeat(None, {"bb_refreshtoken": "example"})
        client.request = AsyncMock(side_effect=[LoginRequired(), None, LoginRequired()])
        with self.assertRaises(LoginRequired):
            await client.read()
        self.assertEqual(client.request.await_count, 3)
