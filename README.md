# logtriage

A small CLI tool that reads a log file and tells you what's actually worth looking at — instead of scrolling through 40k lines after something breaks.

Born out of doing exactly that by hand during an internship: grepping for `ERROR`, eyeballing timestamps to find the spike, manually noticing that twelve different error lines were really the same connection-refused issue with a different IP each time. This automates that triage.

## What it does

- Parses nginx access logs and generic syslog-style lines (`TIMESTAMP LEVEL message`)
- Buckets events by hour so you can see *when* something started going wrong
- Normalizes messages — strips IPs, UUIDs, and numbers — so `"timeout to 10.0.0.5"` and `"timeout to 10.0.0.7"` count as the same recurring pattern instead of two unrelated one-offs
- Lines that don't match either format aren't dropped silently — they're counted as `UNPARSED` so you know your coverage isn't 100%

## Usage

```bash
pip install -e .
logtriage sample_logs/app.log
```

```
Total lines parsed: 14

By level:
  ERROR      4
  INFO       6
  WARN       3

Hourly volume:
  2026-06-12 09:00  ##############################  6
  2026-06-12 10:00  ###############                3
  2026-06-12 11:00  ##############################  2

Top 5 recurring patterns:
  [   3x] Connection refused to <ip>
  [   3x] Order <uuid> failed: insufficient stock
  [   1x] retrying connection to <ip> (attempt <n>)
  [   1x] disk usage above threshold: <n>%
```

Pipe from anywhere:
```bash
tail -n 5000 /var/log/nginx/access.log | logtriage - --min-level WARN
```

JSON output for scripting:
```bash
logtriage app.log --json | jq '.top_patterns[0]'
```

## Flags

| Flag | Default | Description |
|---|---|---|
| `--top N` | 10 | how many top patterns to show |
| `--min-level` | WARN | minimum level included in pattern analysis (DEBUG/INFO/WARN/ERROR) |
| `--json` | off | machine-readable output |

## Tests

```bash
pip install -e ".[dev]"  # or just: pip install pytest
pytest
```

## Limitations

- Only two log formats are supported. A `--format` plugin system would be the natural next step if this needed to handle JSON-structured logs or custom application formats.
- Normalization is regex-based and intentionally simple — it'll over-merge in edge cases (e.g. a literal port number that happens to look like an ID). Good enough for triage, not for anything that needs to be exact.
- No timezone handling beyond what's in the nginx timestamp — syslog-style entries are parsed as naive datetimes.

## Stack

Python 3.10+ · stdlib only (argparse, re, dataclasses, collections) · pytest
