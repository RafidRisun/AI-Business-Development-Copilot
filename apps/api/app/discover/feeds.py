"""Read-only, bounded feeds. Never request a URL from a listing or a user."""

import asyncio
import html
import json
import math
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Literal
from urllib.parse import urlsplit

import httpx

from app.core.settings import settings
from app.prospects.schemas import Website

Source = Literal["Himalayas", "Freelancer", "YC-OSS", "Find a Tender"]
Kind = Literal["job", "project", "client"]


@dataclass(frozen=True)
class Query:
    keyword: str
    country: str


@dataclass(frozen=True)
class Listing:
    kind: Kind
    source: Source
    title: str
    url: str
    organization: str = ""
    host: str = ""
    regions: tuple[str, ...] = ()
    keywords: str = ""
    detail: str = ""
    pay: str = ""
    published: datetime | None = None
    deadline: datetime | None = None


@dataclass
class Feed:
    source: Source
    rows: list[Listing]
    unavailable: bool = False
    checked: datetime = field(default_factory=lambda: datetime.now(UTC))


def clean(value, size=180):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Text required")
    return " ".join(html.unescape(value).split())[:size]


def labels(values):
    if not isinstance(values, list):
        raise TypeError("Expected a list")
    return tuple(clean(item, 90) for item in values[:200])


def instant(value):
    if type(value) in (int, float):
        return datetime.fromtimestamp(value, UTC)
    stamp = datetime.fromisoformat(value)
    if not stamp.tzinfo:
        raise ValueError("Missing time zone")
    return stamp.astimezone(UTC)


def host(value):
    url = urlsplit(value)
    if url.scheme not in ("http", "https") or not url.netloc:
        raise ValueError("Missing website")
    domain = Website(website=value).website
    if domain.endswith((".local", ".internal", ".localhost", ".onion")):
        raise ValueError("Not a public company")
    return domain


def link(value, origin, prefix):
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or url.netloc != origin
        or not url.path.startswith(prefix)
        or len(value) > 1024
        or re.search(r"[\s\\\x00-\x1f]", value)
        or ".." in url.path
    ):
        raise ValueError("Unexpected listing URL")
    return value


def money(row, project):
    if project:
        low, high = row["budget"]["minimum"], row["budget"]["maximum"]
        code = row["currency"]["code"]
        suffix = " / hour" if row["type"] == "hourly" else " fixed"
    else:
        low, high = row.get("minSalary"), row.get("maxSalary")
        code = row.get("currency")
        period = row.get("salaryPeriod")
        if not period:
            return ""
        unit = clean(period, 24)
        suffix = " / " + {
            "annual": "year",
            "hourly": "hour",
            "monthly": "month",
            "weekly": "week",
        }.get(unit, unit)
    if not isinstance(code, str) or not re.fullmatch("[A-Z]{3}", code):
        return ""
    if (
        not all(
            type(v) in (int, float) and math.isfinite(v) and 0 < v < 1e12
            for v in (low, high)
        )
        or low > high
    ):
        return ""
    minimum = f"{low:,}".removesuffix(".0")
    maximum = f"{high:,}".removesuffix(".0")
    amount = minimum if high == low else f"{minimum}–{maximum}"
    return f"{code} {amount}{suffix}"


def job(row):
    employment = clean(row["employmentType"], 35)
    title = clean(row["title"])
    if employment.casefold() in {"contract", "freelance", "contractor"} or re.search(
        r"\bfreelanc(?:e|er)\b", title, re.IGNORECASE
    ):
        kind = "project"
    else:
        kind = "job"
    return Listing(
        kind,
        "Himalayas",
        title,
        link(row["applicationLink"], "himalayas.app", "/companies/"),
        organization=clean(row["companyName"], 100),
        regions=labels(row["locationRestrictions"]),
        keywords=" ".join(labels(row.get("categories", []))),
        detail=employment,
        pay=money(row, False),
        published=instant(row["pubDate"]),
        deadline=instant(row["expiryDate"]),
    )


def project(row):
    if (
        row["status"] != "active"
        or row["frontend_project_status"] != "open"
        or row["deleted"] is not False
        or row["nonpublic"] is not False
        or row.get("local")
        or row["type"] not in ("fixed", "hourly")
    ):
        return None
    slug = row["seo_url"]
    if not re.fullmatch(r"[\w-]+/[\w-]+", slug):
        raise ValueError("Bad project slug")
    published = instant(row["time_submitted"])
    days = row.get("bidperiod")
    country = ((row.get("location") or {}).get("country") or {}).get("name")
    return Listing(
        "project",
        "Freelancer",
        clean(row["title"]),
        "https://www.freelancer.com/projects/" + slug,
        keywords=" ".join(clean(j["name"], 70) for j in row["jobs"][:35]),
        regions=(clean(country),) if country else (),
        detail="Hourly" if row["type"] == "hourly" else "Fixed price",
        pay=money(row, True),
        published=published,
        deadline=published + timedelta(days=days)
        if type(days) is int and 0 < days < 365
        else None,
    )


def company(row):
    if row["status"] not in ("Active", "Public"):
        return None
    return Listing(
        "client",
        "YC-OSS",
        clean(row["name"]),
        link(row["url"], "www.ycombinator.com", "/companies/"),
        host=host(row["website"]),
        regions=labels(row["regions"]),
        keywords=" ".join(
            labels(row.get("tags", [])) + labels(row.get("industries", []))
        ),
        detail=clean(row["one_liner"]),
    )


def tender(row):
    data = row["tender"]
    if data["status"] != "active" or not re.fullmatch(r"\d{6}-\d{4}", row["id"]):
        return None
    buyer = row["buyer"]
    party = next(
        (p for p in row["parties"] if p["id"] == buyer["id"] and "buyer" in p["roles"]),
        None,
    )
    if not party:
        return None
    return Listing(
        "client",
        "Find a Tender",
        clean(buyer["name"]),
        "https://www.find-tender.service.gov.uk/Notice/" + row["id"],
        host=host(party["details"]["url"]),
        regions=("United Kingdom",),
        detail=clean(data["title"]),
        published=instant(row["date"]),
        deadline=instant(data["tenderPeriod"]["endDate"]),
    )


def parse(source, data):
    match source:
        case "Himalayas":
            records, adapt = data["jobs"], job
        case "Freelancer":
            records, adapt = data["result"]["projects"], project
        case "YC-OSS":
            records, adapt = data, company
        case "Find a Tender":
            records, adapt = data["releases"], tender
        case _:
            raise ValueError("Unknown feed")
    if not isinstance(records, list):
        raise TypeError("Invalid response")
    rows = []
    invalid = 0
    for record in records[:10000]:
        try:
            listing = adapt(record)
        except (
            KeyError,
            AttributeError,
            ValueError,
            TypeError,
            OverflowError,
            OSError,
        ):
            invalid += 1
            continue
        if listing is not None:
            rows.append(listing)
    if invalid and invalid == len(records):
        raise ValueError("Invalid listings")
    return rows


# Only parsed public feed data is reused. Never cache a personal ranking or profile.
_cache: dict[tuple, tuple[datetime, Feed]] = {}
_locks: dict[str, asyncio.Lock] = {}


async def _fetch(client, url, params):
    async with client.stream("GET", url, params=params) as response:
        response.raise_for_status()
        content = bytearray()
        async for chunk in response.aiter_bytes(65536):
            if len(content) + len(chunk) > 16 * 1024 * 1024:
                raise ValueError("Oversized feed")
            content.extend(chunk)
    return await asyncio.to_thread(json.loads, content)


async def _read(client, source, url, params):
    if settings.app_env != "local":
        return Feed(source, [], True)
    key = (source, *params.items())
    async with _locks.setdefault(source, asyncio.Lock()):
        now = datetime.now(UTC)
        if key in _cache and _cache[key][0] > now:
            return _cache[key][1]
        lifetime = 3600 if source == "YC-OSS" else 900
        try:
            async with asyncio.timeout(12):
                payload = await _fetch(client, url, params)
                result = Feed(source, await asyncio.to_thread(parse, source, payload))
        except (
            httpx.HTTPError,
            TimeoutError,
            ValueError,
            KeyError,
            TypeError,
            RecursionError,
        ) as exc:
            lifetime = 60
            if (
                isinstance(exc, httpx.HTTPStatusError)
                and exc.response.status_code == 429
            ):
                retry = exc.response.headers.get("retry-after", "")
                lifetime = (
                    max(60, int(retry)) if re.fullmatch(r"[0-9]{1,7}", retry) else 900
                )
            result = Feed(source, [], True)
        if len(_cache) >= 24:
            del _cache[min(_cache, key=lambda k: _cache[k][0])]
        _cache[key] = (result.checked + timedelta(seconds=lifetime), result)
        return result


async def load(query: Query) -> list[Feed]:
    jobs = {"sort": "recent"}
    projects = {"limit": "100", "job_details": "true"}
    if query.keyword:
        jobs["q"] = query.keyword
        projects["query"] = (
            "software testing" if query.keyword == "QA" else query.keyword
        )
    if query.country:
        jobs["country"] = query.country
    async with httpx.AsyncClient(
        headers={
            "Accept": "application/json",
            "User-Agent": "BD-Copilot/1.0 (local search)",
        },
        timeout=9,
        follow_redirects=False,
        trust_env=False,
    ) as client:
        return await asyncio.gather(
            _read(client, "Himalayas", "https://himalayas.app/jobs/api/search", jobs),
            _read(
                client,
                "Freelancer",
                "https://www.freelancer.com/api/projects/0.1/projects/active/",
                projects,
            ),
            _read(
                client, "YC-OSS", "https://yc-oss.github.io/api/companies/all.json", {}
            ),
            _read(
                client,
                "Find a Tender",
                "https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages",
                {"stages": "tender", "limit": "100"},
            ),
        )
