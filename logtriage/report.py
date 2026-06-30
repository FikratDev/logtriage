"""Renders a TriageReport as plain text or JSON. No formatting library — argparse + stdlib is enough."""

import json
from logtriage.analyzer import TriageReport


def to_json(report: TriageReport) -> str:
    return json.dumps(
        {
            "total": report.total,
            "by_level": report.by_level,
            "hourly": report.hourly,
            "top_patterns": [
                {"pattern": p, "count": c, "sample": report.sample_by_pattern.get(p, "")}
                for p, c in report.top_patterns
            ],
            "unparsed_count": report.unparsed_count,
        },
        indent=2,
    )


def to_text(report: TriageReport) -> str:
    lines = []
    lines.append(f"Total lines parsed: {report.total}")
    if report.unparsed_count:
        lines.append(f"  ({report.unparsed_count} did not match a known format)")

    lines.append("")
    lines.append("By level:")
    for level, count in sorted(report.by_level.items(), key=lambda x: -x[1]):
        lines.append(f"  {level:<10} {count}")

    if report.hourly:
        lines.append("")
        lines.append("Hourly volume:")
        max_count = max(report.hourly.values())
        for hour, count in report.hourly.items():
            bar_len = int((count / max_count) * 30) if max_count else 0
            lines.append(f"  {hour}  {'#' * bar_len:<30} {count}")

    if report.top_patterns:
        lines.append("")
        lines.append(f"Top {len(report.top_patterns)} recurring patterns:")
        for pattern, count in report.top_patterns:
            sample = report.sample_by_pattern.get(pattern, "")
            lines.append(f"  [{count:>4}x] {pattern}")
            if sample != pattern:
                lines.append(f"           e.g. \"{sample}\"")

    return "\n".join(lines)
