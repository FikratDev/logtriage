"""
Turns a flat list of LogEntry into something a human can actually triage:
  - counts by level
  - hourly buckets (where's the spike?)
  - top recurring messages, normalized so "timeout to 10.0.0.5" and
    "timeout to 10.0.0.7" count as the same incident instead of two.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime

from logtriage.parser import LogEntry, Level

# Strip IPs, UUIDs, and standalone numbers so similar messages collapse
# into one bucket instead of being counted as unrelated one-offs.
_IP_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b")
_UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
_NUM_RE = re.compile(r"\b\d+\b")


def normalize(message: str) -> str:
    msg = _IP_RE.sub("<ip>", message)
    msg = _UUID_RE.sub("<uuid>", msg)
    msg = _NUM_RE.sub("<n>", msg)
    return msg


@dataclass
class TriageReport:
    total: int
    by_level: dict[str, int]
    hourly: dict[str, int]
    top_patterns: list[tuple[str, int]]
    unparsed_count: int
    sample_by_pattern: dict[str, str] = field(default_factory=dict)


def analyze(entries: list[LogEntry], top_n: int = 10, min_level: Level = Level.WARN) -> TriageReport:
    level_order = [Level.DEBUG, Level.INFO, Level.WARN, Level.ERROR]
    threshold = level_order.index(min_level)

    by_level: Counter[str] = Counter()
    hourly: Counter[str] = Counter()
    pattern_counts: Counter[str] = Counter()
    sample_by_pattern: dict[str, str] = {}
    unparsed = 0

    for entry in entries:
        by_level[entry.level.value] += 1

        if entry.level == Level.UNPARSED:
            unparsed += 1
            continue

        if entry.timestamp:
            bucket = entry.timestamp.strftime("%Y-%m-%d %H:00")
            hourly[bucket] += 1

        if level_order.index(entry.level) >= threshold:
            pattern = normalize(entry.message)
            pattern_counts[pattern] += 1
            sample_by_pattern.setdefault(pattern, entry.message)

    top_patterns = pattern_counts.most_common(top_n)

    return TriageReport(
        total=len(entries),
        by_level=dict(by_level),
        hourly=dict(sorted(hourly.items())),
        top_patterns=top_patterns,
        unparsed_count=unparsed,
        sample_by_pattern=sample_by_pattern,
    )
