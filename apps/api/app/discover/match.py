"""Explain search order with shared terms. None of these are fit scores."""

import re
from datetime import datetime, timedelta
from uuid import UUID

from app.discover.feeds import Feed, Kind, Query, Source
from app.prospects.schemas import Contract, Profile

# Only these broad categories and country codes can reach external search fields.
CATEGORIES = {
    "QA": {"testing", "regression", "qa", "selenium", "playwright"},
    "ecommerce": {"ecommerce", "checkout", "shopify"},
    "React": {"react", "reactjs", "nextjs"},
    "Python": {"python", "django", "fastapi"},
    "JavaScript": {"javascript", "typescript", "nodejs"},
    "DevOps": {"devops", "kubernetes", "aws"},
    "mobile": {"android", "ios", "flutter", "mobile"},
    "data": {"data", "analytics", "sql"},
    "design": {"ui", "ux", "figma", "designer", "design"},
    "marketing": {"marketing", "seo"},
    "WordPress": {"wordpress", "woocommerce"},
    "Java": {"java", "spring"},
    "PHP": {"php", "laravel"},
    "security": {"cybersecurity", "security"},
    "accounting": {"accounting", "accountant", "bookkeeping"},
    "support": {"support", "helpdesk"},
    "writing": {"writing", "copywriting", "copywriter", "writer"},
    "translation": {"translation", "translator"},
    "sales": {"sales", "selling"},
    "video": {"video", "videography"},
    "software": {"software", "development", "developer", "web"},
}
COUNTRIES = {
    "GB": ("uk", "united kingdom", "great britain"),
    "US": ("usa", "united states", "united states of america"),
    "BD": ("bangladesh",),
    "IN": ("india",),
    "CA": ("canada",),
    "AU": ("australia",),
    "DE": ("germany",),
    "IE": ("ireland",),
    "NL": ("netherlands",),
    "FR": ("france",),
    "PK": ("pakistan",),
    "SG": ("singapore",),
    "AE": ("uae", "united arab emirates"),
}
STOP = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "your",
    "you",
    "our",
    "their",
    "have",
    "help",
    "work",
    "services",
    "service",
    "team",
    "head",
    "manager",
    "lead",
    "chief",
    "business",
    "company",
    "provide",
    "offer",
    "when",
    "what",
    "only",
    "into",
    "are",
    "how",
    "after",
    "new",
    "existing",
    "complete",
    "purchase",
    "build",
    "change",
    "changes",
    "method",
    "methods",
    "options",
    "check",
    "each",
    "can",
    "still",
    "also",
    "product",
    "products",
    "using",
    "customers",
    "shoppers",
    "add",
    "website",
    "site",
    "online",
    "first",
    "any",
    "all",
    "remote",
    "senior",
    "looking",
    "need",
    "they",
    "these",
    "platform",
    "through",
    "will",
    "make",
    "experience",
    "years",
    "every",
}
ALIASES = {
    "test": "testing",
    "tests": "testing",
    "tester": "testing",
    "testers": "testing",
    "retailers": "retail",
    "retailer": "retail",
    "payments": "payment",
    "engineers": "engineer",
    "developers": "developer",
    "reactjs": "react",
}


def terms(*parts):
    text = " ".join(p for p in parts if p).casefold()
    text = re.sub(r"\be[ -]?commerce\b", "ecommerce", text)
    text = text.replace("quality assurance", "qa").replace(".js", "js")
    return {
        ALIASES.get(token, token)
        for token in re.findall(r"[a-z][a-z0-9]*[+#]*", text)
        if token not in STOP
        and (
            len(token) >= 3 or token in {"qa", "ui", "ux", "ai", "go", "bi", "ml", "c#"}
        )
    }


def country(region):
    name = region.strip().casefold()
    return next(
        (
            code
            for code, names in COUNTRIES.items()
            if code.casefold() == name or name in names
        ),
        name,
    )


def public_query(profile, proofs, everywhere):
    choices = [
        terms(profile.service, *profile.use_cases, *profile.required_technologies),
        terms(*(row["wording"] for row in proofs)),
        terms(profile.buyer_role, *profile.industries),
    ]
    keyword = next(
        (
            key
            for group in choices
            for key, values in CATEGORIES.items()
            if group & values
        ),
        "",
    )
    region = country(profile.regions[0]) if len(profile.regions) == 1 else ""
    return Query(keyword, region if region in COUNTRIES and not everywhere else "")


class DiscoveryItem(Contract):
    kind: Kind
    source: Source
    title: str
    url: str
    organization: str
    host: str
    location: str
    detail: str
    pay: str
    published: datetime | None
    deadline: datetime | None
    profile_terms: list[str]
    portfolio_terms: list[str]
    chunk_id: UUID | None
    prospect_id: UUID | None


def match(feeds: list[Feed], profile: Profile, proofs, prospects, now, everywhere):
    skills = terms(profile.service, *profile.use_cases, *profile.required_technologies)
    sector = terms(*profile.industries, *profile.required_domains)
    role = terms(profile.buyer_role)
    catalog = [
        (row["id"], terms(row["wording"], *row["use_cases"], *row["tech_stack"]))
        for row in proofs
    ]
    required = terms(*profile.required_technologies)
    domains = terms(*profile.required_domains)
    regions = {country(r) for r in profile.regions} - {
        "global",
        "worldwide",
        "anywhere",
    }
    blocked = {h for h, value in prospects.items() if value is None}
    groups = {"job": {}, "project": {}, "client": {}}
    for feed in feeds:
        for row in feed.rows:
            if row.deadline and row.deadline <= now:
                continue
            if row.published and not now - timedelta(days=90) <= row.published <= now:
                continue
            if row.host and any(
                row.host == h
                or row.host.endswith("." + h)
                or h.endswith("." + row.host)
                for h in blocked
            ):
                continue
            places = {country(r) for r in row.regions}
            if (
                regions
                and not everywhere
                and places
                and not (regions & places or "worldwide" in places)
            ):
                continue
            # Employment type and billing terms aren't skill descriptions.
            words = terms(
                row.title, row.detail if row.kind == "client" else "", row.keywords
            )
            if not required <= words or domains and not words & domains:
                continue
            common = words & (skills | sector | role)
            portfolio, chunk_id = max(
                ((words & tags, key) for key, tags in catalog),
                key=lambda pair: len(pair[0]),
                default=(set(), None),
            )
            if not common and not portfolio:
                continue
            # A directory describes what a company does. Without a buying
            # signal, a shared skill alone can easily identify a competitor.
            if row.source == "YC-OSS" and sector and not (words & sector):
                continue
            # A buyer's title is a preference, not the service being sold.
            if (
                row.source != "YC-OSS"
                and (skills or catalog)
                and not (
                    words & skills
                    or portfolio
                    or ("testing" in skills and {"qa", "engineer"} <= terms(row.title))
                )
            ):
                continue
            if row.source == "Find a Tender" and skills and not words & skills:
                continue
            score = (
                4 * len(words & skills)
                + 3 * len(portfolio)
                + 2 * len(words & sector)
                + len(words & role)
                + 2 * bool(places & regions)
                + 3 * (row.source == "Find a Tender")
            )
            # Collapse repeated notices for a company, preserving the closest match.
            key = row.host or row.url
            rank = (score, row.published.timestamp() if row.published else 0)
            group = groups[row.kind]
            if key in group and group[key][0] >= rank:
                continue
            location = ", ".join(row.regions[:2])
            if len(row.regions) > 2:
                first = next(
                    (place for place in row.regions if country(place) in regions),
                    row.regions[0],
                )
                location = f"{first} + {len(row.regions) - 1} more"
            group[key] = (
                rank,
                DiscoveryItem(
                    kind=row.kind,
                    source=row.source,
                    title=row.title,
                    url=row.url,
                    organization=row.organization,
                    host=row.host,
                    location=location
                    or (
                        "Worldwide"
                        if row.source == "Himalayas"
                        else "Location unlisted"
                    ),
                    detail=row.detail,
                    pay=row.pay,
                    published=row.published,
                    deadline=row.deadline,
                    profile_terms=sorted(common)[:4],
                    portfolio_terms=sorted(portfolio)[:4],
                    chunk_id=chunk_id if portfolio else None,
                    prospect_id=prospects.get(row.host),
                ),
            )
    return [
        item
        for group in groups.values()
        for _, item in sorted(group.values(), key=lambda pair: pair[0], reverse=True)[
            :30
        ]
    ]
