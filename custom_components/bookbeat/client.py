"""Read the same per-profile allowances as BookBeat's German My Hours page."""

from dataclasses import dataclass
import uuid

import aiohttp
from yarl import URL

WEB = URL("https://www.bookbeat.com")
API = URL("https://api.bookbeat.com")
HOURS = API / "api/views/web/account/myhours"
EDGE = URL("https://edge.bookbeat.com")
SEARCH = URL("https://search-api.bookbeat.com")
TOKENS = ("bb_token", "bb_refreshtoken")


class BookBeatError(Exception):
    """No reliable reading was available."""


class LoginRequired(BookBeatError):
    """The login or refresh token was rejected."""


class VerificationRequired(BookBeatError):
    """BookBeat requires an interactive challenge."""


@dataclass(frozen=True)
class Profile:
    name: str
    remaining: int
    allowance: int
    used: int
    paid_until: str | None


def number(value):
    if type(value) not in (int, float) or not 0 <= value <= 10_000_000:
        raise ValueError
    return value


def profiles(rows):
    """Never infer zero consumption from a broken response."""
    result = {}
    try:
        if not isinstance(rows, list) or not rows:
            raise ValueError
        for row in rows:
            key = row["userId"]
            if type(key) not in (str, int) or not str(key).strip() or str(key) in result:
                raise ValueError
            allowed = round(60 * number(row["hourLimit"]))
            used = round(60 * number(row["totalHours"]) + number(row["totalMinutes"]))
            result[str(key)] = Profile(
                str(row.get("firstName") or "").strip(),
                max(0, allowed - used), allowed, used, row.get("paidUntil")
            )
    except (TypeError, KeyError, ValueError):
        raise BookBeatError("Invalid profile data") from None
    return result


def consumption_url(view):
    try:
        item = next(i for i in view["_embedded"]["items"] if i["type"] == "Consumption")
        link = item["_links"]["self"]
        if isinstance(link, dict):
            if str(link.get("method") or "GET").upper() != "GET":
                raise ValueError
            link = link["href"]
        url = API.join(URL(link))
        if (url.origin() != API or url.user is not None
                or not url.path.startswith("/api/")):
            raise ValueError
        return url
    except (KeyError, TypeError, StopIteration, ValueError, AttributeError):
        raise BookBeatError("Invalid consumption link") from None


class BookBeat:
    def __init__(self, session, tokens=None):
        self.session = session
        self.catalog = {}
        self.tokens = dict(tokens or {})
        self.session_id = str(uuid.uuid4())

    async def request(self, url, payload=None, *, auth=False):
        headers = {
            "bb-client": "bookbeatweb", "bb-market": "de",
            "bb-session-id": self.session_id, "bb-trace-id": str(uuid.uuid4()),
            "Origin": str(WEB), "Referer": str(WEB / "de/account/consumption"),
            "Accept": "application/json, application/hal+json",
        }
        cookies = {"bb_market": "de", "bb-session-id": self.session_id}
        if url.origin() in (API, EDGE):
            headers["bb-follow"] = "true"
            headers["api-version"] = "20"
        elif url.origin() == SEARCH:
            cookies = {}
        elif url.origin() != WEB:
            raise BookBeatError("Unexpected origin")
        for key in TOKENS:
            if url.origin() != SEARCH and key in self.tokens and (key == "bb_token" or auth):
                cookies[key] = self.tokens[key]
        try:
            async with self.session.request(
                "GET" if payload is None else "POST", url, headers=headers,
                cookies=cookies, json=payload, allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=18),
            ) as response:
                if response.status == 401 or (auth and response.status in (400, 403, 422)):
                    raise LoginRequired
                if not 200 <= response.status < 300:
                    raise BookBeatError(f"BookBeat HTTP {response.status}")
                if auth:
                    for key in TOKENS:
                        cookie = response.cookies.get(key)
                        if cookie and cookie.value:
                            self.tokens[key] = cookie.value
                    if not response.cookies.get("bb_token"):
                        raise LoginRequired
                    return None
                return await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise BookBeatError("BookBeat request failed") from None

    async def login(self, email, password):
        if await self.request(WEB / "api/next/user/verifyIp") is not True:
            raise VerificationRequired
        await self.request(
            WEB / "api/next/login",
            {"username": email.strip(), "password": password, "recaptchaToken": None},
            auth=True,
        )

    async def read(self):
        for attempt in range(2):
            try:
                view = await self.request(HOURS)
                rows = await self.request(consumption_url(view))
                readings = profiles(rows)
                self.catalog = {str(r["userId"]): r.get("books") for r in rows}
                return readings
            except LoginRequired:
                if attempt or not self.tokens.get("bb_refreshtoken"):
                    raise
                await self.request(WEB / "api/next/login/refresh", {}, auth=True)
