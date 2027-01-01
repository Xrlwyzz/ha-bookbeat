"""Optional account data and per-profile calendar calculations."""
import asyncio
import math
from dataclasses import dataclass
from datetime import date, timedelta
from time import monotonic

from yarl import URL

from .client import API, EDGE, SEARCH, BookBeatError, Profile


def as_date(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def mapping(value):
    return value if isinstance(value, dict) else {}


def objects(values):
    return [v for v in values if isinstance(v, dict)] if isinstance(values, list) else []


def linked(item, *, book=False):
    link = mapping(mapping(item).get("_links")).get("self")
    if isinstance(link, dict):
        if str(link.get("method") or "GET").upper() != "GET":
            return None
        link = link.get("href")
    if not isinstance(link, str) or not link:
        return None
    try:
        url = API.join(URL(link))
        allowed = (API, EDGE, SEARCH) if book else (API,)
        if url.origin() in allowed and url.user is None:
            return url
    except (ValueError, TypeError):
        pass
    return None


@dataclass(frozen=True)
class Account:
    tariff: str | None = None
    active: bool | None = None
    payment: date | None = None
    price: float | None = None
    start: date | None = None
    end: date | None = None

    @property
    def status(self):
        if self.active is None:
            return None
        return "active" if self.active else "not_renewing"


@dataclass(frozen=True)
class Reading:
    profile: Profile
    today: date
    account: Account
    renewal: bool | None
    books: tuple | None

    @property
    def end(self):
        return as_date(self.profile.paid_until)

    @property
    def boundary(self):
        """Treat paidUntil as inclusive unless the next charge is on that date."""
        if not self.end:
            return None
        if self.account.payment == self.end:
            return self.end
        return self.end + timedelta(days=1)

    @property
    def start(self):
        if not self.end:
            return None
        if self.account.start and self.account.start < self.end and self.end == self.account.end:
            return self.account.start
        return self.boundary - timedelta(days=30)

    @property
    def days(self):
        return max(0, (self.boundary - self.today).days) if self.end else None

    @property
    def average(self):
        if not self.start or not self.start <= self.today < self.boundary:
            return None
        return self.profile.used / ((self.today - self.start).days + 1)

    @property
    def budget(self):
        return self.profile.remaining / self.days if self.days else None

    @property
    def percent(self):
        if self.profile.allowance:
            return min(100, round(100 * self.profile.used / self.profile.allowance, 1))
        return None

    @property
    def projection(self):
        if not self.profile.remaining:
            return "exhausted"
        if not self.average:
            return None
        # The average includes today. The next daily allocation starts tomorrow.
        days = math.ceil(self.profile.remaining / self.average)
        if days >= self.days:
            return "through_period"
        return (self.today + timedelta(days=days)).isoformat()


class Details:
    def __init__(self, client):
        self.client = client
        self.titles = {}
        self.account = Account()
        self.renewals = {}
        self.refresh_at = 0
        self.cycle = None
        self.limit = asyncio.Semaphore(3)

    async def get(self, url):
        if url is None:
            return {}
        try:
            async with self.limit:
                return mapping(await asyncio.wait_for(self.client.request(url), timeout=9))
        except (BookBeatError, TimeoutError, ValueError, TypeError):
            return {}

    async def subscription(self):
        overview, payment, account, profiles = await asyncio.gather(*(
            self.get(API / path) for path in (
                "api/views/web/account/subscription/v2", "api/my/products/nextpayment",
                "api/my/account", "api/my/profiles",
            )
        ))
        items = objects(mapping(overview.get("_embedded")).get("items"))
        links = {item["type"]: linked(item) for item in items if isinstance(item.get("type"), str)}
        period = await self.get(links.get("MyCurrentPeriod"))
        if not payment:
            payment = await self.get(links.get("MyNextPayment"))
        plan = period.get("subscriptiontypedisplayname") or period.get("displayname")
        plan = plan or account.get("subscriptionDisplayName")
        amount = payment.get("nextpaymentamount")
        active = account.get("hasActiveSubscription")
        self.account = Account(
            plan if isinstance(plan, str) else None,
            active if isinstance(active, bool) else None,
            as_date(payment.get("nextpaymentdate")),
            amount if type(amount) in (float, int) and amount >= 0 else None,
            as_date(period.get("validfrom")), as_date(period.get("validto")),
        )
        self.renewals = {
            # The primary profile is covered by the account subscription.
            str(p.get("id")): (self.account.active if p.get("isprimary")
                               else p.get("hasactivesubscription"))
            for p in objects(mapping(profiles.get("_embedded")).get("profiles"))
            if p.get("isprimary") or isinstance(p.get("hasactivesubscription"), bool)
        }

    async def lookup(self, url):
        book = await self.get(url)
        title = book.get("title")
        if isinstance(title, str) and title.strip():
            self.titles[url] = " ".join(title.split())[:220]

    async def enrich(self, readings, today):
        cycle = tuple(sorted((k, p.paid_until) for k, p in readings.items()))
        if cycle != self.cycle:
            self.titles.clear()
            self.refresh_at = 0
            self.cycle = cycle
        if monotonic() >= self.refresh_at:
            try:
                await asyncio.wait_for(self.subscription(), timeout=20)
            except TimeoutError:
                self.account, self.renewals = Account(), {}
            self.refresh_at = monotonic() + (7200 if self.account.tariff else 1800)
        by_profile = {}
        pending = set()
        for key in readings:
            rows = self.client.catalog.get(key)
            if not isinstance(rows, list):
                continue
            by_profile[key] = []
            for item in objects(rows):
                if str(item.get("format", "audiobook")).lower() == "ebook":
                    continue
                link = linked(item, book=True)
                if link and link not in self.titles:
                    pending.add(link)
                by_profile[key].append((link, str(item.get("duration") or "–")[:40]))
        if pending:
            try:
                await asyncio.wait_for(asyncio.gather(*(self.lookup(u) for u in pending)), 18)
            except TimeoutError:
                pass
        result = {}
        for key, profile in readings.items():
            books = None
            if key in by_profile:
                # Leave fallback labels to the presentation layer.
                books = tuple((self.titles.get(link), duration)
                              for link, duration in by_profile[key])
            result[key] = Reading(profile, today, self.account, self.renewals.get(key), books)
        return result
