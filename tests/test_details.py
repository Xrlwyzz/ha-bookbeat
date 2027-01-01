"""Synthetic fixtures. Never use real account data in tests."""
from datetime import date
from pathlib import Path
import sys
import types
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

# Load the pure client without starting Home Assistant.
package = types.ModuleType("bbtest")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/bookbeat")]
sys.modules["bbtest"] = package

from bbtest.client import API, BookBeat, BookBeatError, Profile
from bbtest.details import Account, Details, Reading, linked


def ref(href):
    return {"_links": {"self": {"href": href}}}


class TestDetails(IsolatedAsyncioTestCase):
    def test_calendar(self):
        r = Reading(Profile("A", 600, 1200, 600, "2026-03-30T00:00:00"),
                    date(2026, 3, 10), Account(), True, ())
        self.assertEqual(r.days, 21)
        self.assertEqual(r.start, date(2026, 3, 1))
        self.assertEqual(r.average, 60)
        self.assertEqual(r.percent, 50)
        self.assertAlmostEqual(r.budget, 600 / 21)
        self.assertEqual(r.projection, "2026-03-20")

    def test_exhausted_and_renewed(self):
        r = Reading(Profile("B", 0, 1200, 1203, "2026-03-30"),
                    date(2026, 3, 31), Account(), False, ())
        self.assertIsNone(r.budget)
        self.assertIsNone(r.average)
        self.assertEqual(r.percent, 100)
        self.assertEqual(r.projection, "exhausted")
        fresh = Reading(Profile("B", 1200, 1200, 0, "2026-04-29"),
                        r.today, Account(), True, ())
        self.assertEqual(fresh.days, 30)
        self.assertEqual(fresh.budget, 40)
        self.assertIsNone(fresh.projection)

    def test_paid_through_last_day(self):
        profile = Profile("A", 600, 1200, 600, "2026-03-31")
        account = Account(payment=date(2026, 4, 1))
        last = Reading(profile, date(2026, 3, 31), account, True, ())
        self.assertEqual(last.days, 1)
        self.assertEqual(last.budget, 600)
        self.assertEqual(last.average, 20)
        self.assertEqual(last.start, date(2026, 3, 2))
        self.assertEqual(last.projection, "through_period")

    def test_subscription_states(self):
        self.assertEqual(Account(active=True).status, "active")
        self.assertEqual(Account(active=False).status, "not_renewing")
        self.assertIsNone(Account().status)

    def test_no_external_book_links(self):
        for url in ("//example.org/a", "https://api.bookbeat.com@other.org/a", "http://api.bookbeat.com"):
            self.assertIsNone(linked(ref(url), book=True))
        self.assertIsNone(linked({"_links": {"self": {"method": "POST", "href": "/api/x"}}}))

    async def test_complete(self):
        sample = {
            "/api/views/web/account/subscription/v2": {"_embedded": {"items": [
                {"type": "MyCurrentPeriod", **ref("/api/period")}]}},
            "/api/period": {"subscriptiontypedisplayname": "Test", "validfrom": "2026-03-02",
                            "validto": "2026-03-31"},
            "/api/my/products/nextpayment": {"nextpaymentdate": "2026-04-01", "nextpaymentamount": 1.99},
            "/api/my/account": {"hasActiveSubscription": True},
            "/api/my/profiles": {"_embedded": {"profiles": [
                {"id": 2, "hasactivesubscription": False}, {"id": 1, "isprimary": True, "hasactivesubscription": False}]}},
            "/api/books/1": {"title": "Sample Book"},
        }
        client = BookBeat(None)
        client.request = AsyncMock(side_effect=lambda url: sample[url.path])
        client.catalog = {"1": [dict(format="audiobook", duration="10 min", **ref("/api/books/1")),
                                dict(format="ebook")], "2": []}
        details = Details(client)
        readers = {key: Profile(key, 1, 1200, 1199, "2026-03-31") for key in ["1", "2"]}
        first = await details.enrich(readers, date(2026, 3, 10))
        self.assertTrue(first["1"].renewal)
        self.assertFalse(first["2"].renewal)
        self.assertEqual(first["2"].books, ())
        self.assertEqual(first["1"].books, (("Sample Book", "10 min"),))
        self.assertEqual(first["1"].account.price, 1.99)
        self.assertEqual(first["2"].account.payment, date(2026, 4, 1))
        self.assertEqual(first["2"].start, date(2026, 3, 2))
        self.assertEqual(first, await details.enrich(readers, date(2026, 3, 10)))
        self.assertEqual(client.request.await_count, len(sample))

    async def test_partial_outage(self):
        client = BookBeat(None)
        client.request = AsyncMock(side_effect=BookBeatError())
        client.catalog = {"1": [ref("/api/book")]}
        result = await Details(client).enrich({"1": Profile("A", 3, 10, 7, None)}, date.today())
        self.assertIsNone(result["1"].account.payment)
        self.assertEqual(result["1"].profile.remaining, 3)
        self.assertIsNone(result["1"].days)
        self.assertIsNone(result["1"].books[0][0])
