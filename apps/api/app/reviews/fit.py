"""Deterministic evidence ledger. The task runner has no business write access."""

from datetime import UTC, datetime, timedelta

from app.ai.contracts import Ref
from app.ai.matching import match
from app.ai.qualification import qualify
from app.ai.retrieval import recheck, search
from app.core.session import Problem
from app.prospects.signals import assess, conflicts, signals
from app.reviews.ledger import REASONS, Citation, Factor, Review

# No configured transport. Only isolated tests may inject a recorded response.
provider = None

SUPPORTED = {
    "M": "The verified region and industry both match the target.",
    "T": "A verified event published within 90 days shares a target use case.",
    "P": "The prospect and approved seller passages share a target use case.",
    "R": "A verified public page covers the target buyer role.",
}
EXCLUDED = {
    "disputed": "Evidence is disputed.",
    "incompatible": "The evidence does not meet the target or source requirements.",
    "stale": "The publication or verification is over 90 days old.",
    "unverified": "The source is unverified.",
    "revoked": "Permission was withdrawn.",
    "future": "A source date is in the future.",
    "undated": "The publication date is unknown.",
}


def ledger(support, missing):
    factors = []
    for key, prompt in REASONS.items():
        refs = support.get(key, [])
        gap = None if refs else missing.get(key, "missing")
        reason = (
            SUPPORTED[key] if refs else (EXCLUDED.get(gap, "") + " " + prompt).strip()
        )
        factors.append(
            Factor(
                key=key,
                weight=1,
                points=int(bool(refs)),
                refs=refs,
                reason=reason,
                gap=gap,
            )
        )
    total = sum(f.points for f in factors)
    return (
        factors,
        total,
        ("review" if total == 4 else "research" if total >= 2 else "park"),
    )


def evaluate(db, account, target):
    if target.rubric != "v1" or target.weights != [1, 1, 1, 1]:
        raise Problem(503, "unsupported_review", "Check the rubric.")
    result, _ = search(db, account, target)
    facts = signals(db, account["id"])
    disputed = conflicts(facts)
    valid = {}
    excluded = {}
    until = {}
    chosen = {}
    profile = None
    for s in facts:
        reason, expiry = assess(s, target, result.reviewed_at, disputed)
        if reason:
            excluded.setdefault(s.kind, reason)
            if reason == "disputed":
                excluded[s.kind] = reason
            if s.kind == "profile" and reason == "incompatible" and profile is None:
                profile = s
                until[s.id] = datetime.combine(
                    s.reviewed_at.date(), datetime.min.time(), UTC
                ) + timedelta(days=91)
            continue
        valid[s.id] = s
        until[s.id] = expiry
        key = {"profile": "M", "event": "T", "route": "R"}.get(s.kind)
        if key and (
            key not in chosen
            or (key == "T" and s.published_on > chosen[key].published_on)
        ):
            chosen[key] = s
    if any(p.signal_id not in valid for p in result.matches):
        raise Problem(412, "stale", "Evidence changed during review.")
    profile = chosen.get("M", profile)
    solution = match(result, target, valid, excluded, provider)
    support = {k: [Ref(kind="signal", id=s.id)] for k, s in chosen.items()}
    if result.matches:
        pair = result.matches[0]
        support["P"] = [
            Ref(kind="signal", id=pair.signal_id),
            Ref(kind="proof", id=pair.proof_id),
        ]
    missing = {
        k: excluded.get(kind, "missing")
        for k, kind in (("M", "profile"), ("T", "event"), ("R", "route"))
    }
    if "no_eligible_signal" in result.gaps:
        missing["P"] = excluded.get("need", missing["T"])
    factors, total, action = ledger(support, missing)
    conflict = "disputed" in excluded.values()
    if conflict and action == "review":
        action = "research"
    qualification = qualify(result, target, valid, excluded, factors, provider)
    tasks = [solution, qualification]
    used = {s.id for s in chosen.values()} | {p.signal_id for p in result.matches}
    if profile:
        used.add(profile.id)
    manifest = [
        Citation(
            ref=Ref(kind="signal", id=s.id),
            supports=[key for key, selected in chosen.items() if selected.id == s.id]
            + (["P"] if result.matches and s.id == result.matches[0].signal_id else []),
            source_id=s.source_id,
            checksum=s.checksum,
            version=s.version,
            start=0,
            end=len(s.excerpt),
            expires_at=until[s.id],
        )
        for s in facts
        if s.id in used
    ]
    manifest.extend(
        Citation(
            ref=Ref(kind="proof", id=p.proof_id),
            supports=["P"] if p == result.matches[0] else [],
            source_id=p.revision_id,
            checksum=p.content_hash,
            version=p.revision,
            start=p.start,
            end=p.end,
            expires_at=p.expires_at,
        )
        for p in result.matches
    )
    calls = sum(t.invoked for t in tasks)
    return Review(
        id=result.id,
        target_id=target.id,
        reviewed_at=result.reviewed_at,
        rubric=target.rubric,
        factors=factors,
        total=total,
        next_action=action,
        gaps=[f.key for f in factors if not f.points],
        matches=result.matches,
        retrieval=result.retrieval,
        configuration=result.configuration,
        search_gaps=result.gaps,
        model_calls=calls,
        generation="test_replay" if calls else "disabled",
        region=profile.region if profile else None,
        industry=profile.industry if profile else None,
        event_date=chosen["T"].published_on if "T" in chosen else None,
        first_expiry=min(
            (c.expires_at for c in manifest if c.expires_at), default=None
        ),
        conflict=conflict,
        exclusions=excluded,
        manifest=manifest,
        tasks=tasks,
    )


def verify(db, report, account, target):
    recheck(db, report, account, target)
    now = datetime.now(UTC)
    if (
        now.date() != report.reviewed_at.date()
        or report.first_expiry
        and report.first_expiry <= now
    ):
        raise Problem(412, "stale", "Evidence expired during review.")
    facts = {s.id: s for s in signals(db, account["id"])}
    for c in report.manifest:
        if c.ref.kind == "signal":
            s = facts.get(c.ref.id)
            if (
                not s
                or s.state != "verified"
                or (s.source_id, s.checksum, s.version)
                != (c.source_id, c.checksum, c.version)
            ):
                raise Problem(412, "stale", "Evidence changed during review.")
