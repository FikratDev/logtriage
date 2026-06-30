from logtriage.parser import parse_line, parse_lines, Level


def test_parses_nginx_5xx_as_error():
    line = '10.0.0.1 - - [12/Jun/2026:14:32:01 +0000] "GET /api/orders HTTP/1.1" 502 312'
    entry = parse_line(line)
    assert entry.level == Level.ERROR
    assert "GET /api/orders -> 502" == entry.message
    assert entry.timestamp.year == 2026
    assert entry.timestamp.hour == 14


def test_parses_nginx_4xx_as_warn():
    line = '10.0.0.1 - - [12/Jun/2026:14:32:01 +0000] "GET /missing HTTP/1.1" 404 0'
    entry = parse_line(line)
    assert entry.level == Level.WARN


def test_parses_nginx_2xx_as_info():
    line = '10.0.0.1 - - [12/Jun/2026:14:32:01 +0000] "GET /health HTTP/1.1" 200 12'
    entry = parse_line(line)
    assert entry.level == Level.INFO


def test_parses_syslog_style_error():
    line = "2026-06-12 14:32:01 ERROR Connection refused to 10.0.0.5:443"
    entry = parse_line(line)
    assert entry.level == Level.ERROR
    assert entry.message == "Connection refused to 10.0.0.5:443"
    assert entry.timestamp.minute == 32


def test_normalizes_warning_to_warn():
    line = "2026-06-12 14:32:01 WARNING disk usage above threshold"
    entry = parse_line(line)
    assert entry.level == Level.WARN


def test_unmatched_line_is_unparsed_not_dropped():
    line = "some random line that matches nothing in particular"
    entry = parse_line(line)
    assert entry.level == Level.UNPARSED
    assert entry.message == line


def test_parse_lines_skips_blank_lines():
    lines = ["2026-06-12 14:32:01 INFO ok\n", "\n", "   \n", "2026-06-12 14:32:02 INFO ok2\n"]
    entries = parse_lines(lines)
    assert len(entries) == 2
