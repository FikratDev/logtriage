"""
Parses log lines into a common LogEntry shape.

Two formats are supported out of the box:
  - nginx combined access log
  - generic syslog-style lines ("LEVEL message...")

Anything that doesn't match either pattern is kept as an UNPARSED entry
rather than dropped — silently losing lines is how you miss the actual
incident during a postmortem.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Level(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    UNPARSED = "UNPARSED"


@dataclass(frozen=True)
class LogEntry:
    timestamp: datetime | None
    level: Level
    message: str
    raw: str


# nginx combined log format:
# 10.0.0.1 - - [12/Jun/2026:14:32:01 +0000] "GET /api/orders HTTP/1.1" 502 312
_NGINX_RE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) \S+" '
    r'(?P<status>\d{3}) (?P<size>\d+)'
)
_NGINX_TS_FMT = "%d/%b/%Y:%H:%M:%S %z"

# syslog-ish: "2026-06-12 14:32:01 ERROR Connection refused to 10.0.0.5:443"
_SYSLOG_RE = re.compile(
    r'(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) '
    r'(?P<level>DEBUG|INFO|WARN|WARNING|ERROR)\s+'
    r'(?P<message>.*)'
)
_SYSLOG_TS_FMT = "%Y-%m-%d %H:%M:%S"


def _status_to_level(status: int) -> Level:
    if status >= 500:
        return Level.ERROR
    if status >= 400:
        return Level.WARN
    return Level.INFO


def parse_line(line: str) -> LogEntry:
    line = line.rstrip("\n")

    m = _NGINX_RE.search(line)
    if m:
        try:
            ts = datetime.strptime(m.group("ts"), _NGINX_TS_FMT)
        except ValueError:
            ts = None
        status = int(m.group("status"))
        message = f'{m.group("method")} {m.group("path")} -> {status}'
        return LogEntry(timestamp=ts, level=_status_to_level(status), message=message, raw=line)

    m = _SYSLOG_RE.match(line)
    if m:
        try:
            ts = datetime.strptime(m.group("ts"), _SYSLOG_TS_FMT)
        except ValueError:
            ts = None
        level_raw = m.group("level")
        level = Level.WARN if level_raw == "WARNING" else Level(level_raw)
        return LogEntry(timestamp=ts, level=level, message=m.group("message"), raw=line)

    return LogEntry(timestamp=None, level=Level.UNPARSED, message=line, raw=line)


def parse_lines(lines: list[str]) -> list[LogEntry]:
    return [parse_line(line) for line in lines if line.strip()]
