from logtriage.analyzer import analyze, normalize
from logtriage.parser import parse_lines, Level


def test_normalize_collapses_ips_and_numbers():
    a = normalize("Connection timeout to 10.0.0.5:443 after 30 retries")
    b = normalize("Connection timeout to 10.0.0.7:443 after 12 retries")
    assert a == b


def test_normalize_collapses_uuids():
    a = normalize("Order 3fa85f64-5717-4562-b3fc-2c963f66afa6 failed")
    b = normalize("Order 9c858901-8a57-4791-81fe-4c455b099bc9 failed")
    assert a == b


def test_analyze_groups_similar_errors_under_one_pattern():
    lines = [
        "2026-06-12 14:00:00 ERROR Connection refused to 10.0.0.5:443",
        "2026-06-12 14:01:00 ERROR Connection refused to 10.0.0.7:443",
        "2026-06-12 14:02:00 ERROR Connection refused to 10.0.0.9:443",
    ]
    entries = parse_lines(lines)
    report = analyze(entries, min_level=Level.WARN)

    assert len(report.top_patterns) == 1
    pattern, count = report.top_patterns[0]
    assert count == 3


def test_analyze_respects_min_level():
    lines = [
        "2026-06-12 14:00:00 INFO request handled",
        "2026-06-12 14:00:01 WARN slow query detected",
        "2026-06-12 14:00:02 ERROR connection lost",
    ]
    entries = parse_lines(lines)

    report_error_only = analyze(entries, min_level=Level.ERROR)
    assert len(report_error_only.top_patterns) == 1

    report_warn_up = analyze(entries, min_level=Level.WARN)
    assert len(report_warn_up.top_patterns) == 2


def test_analyze_buckets_by_hour():
    lines = [
        "2026-06-12 14:05:00 ERROR a",
        "2026-06-12 14:45:00 ERROR b",
        "2026-06-12 15:10:00 ERROR c",
    ]
    entries = parse_lines(lines)
    report = analyze(entries, min_level=Level.ERROR)

    assert report.hourly["2026-06-12 14:00"] == 2
    assert report.hourly["2026-06-12 15:00"] == 1


def test_unparsed_lines_counted_separately():
    lines = ["this is not a log line at all", "2026-06-12 14:00:00 INFO fine"]
    entries = parse_lines(lines)
    report = analyze(entries)

    assert report.unparsed_count == 1
    assert report.total == 2
