"""Classify failure log lines into coarse categories (mirrors test-failure triage work)."""

import re
from collections import Counter

RULES = [
    ("timeout", re.compile(r"time(d)?[ -]?out|deadline exceeded", re.IGNORECASE)),
    ("assertion", re.compile(r"assertion|assert(?:ed)? |expected .* but", re.IGNORECASE)),
    ("connection", re.compile(r"connection (refused|reset|error)|unreachable|name resolution", re.IGNORECASE)),
    ("resource", re.compile(r"out of memory|\boom\b|no space left|disk full", re.IGNORECASE)),
    ("crash", re.compile(r"segfault|segmentation fault|core dumped|panic|traceback", re.IGNORECASE)),
    ("permission", re.compile(r"permission|permission denied|403 forbidden", re.IGNORECASE)),
]


def classify(line: str) -> str:
    for name, pattern in RULES:
        if pattern.search(line):
            return name
    return "other"


def triage(lines: list[str]) -> dict[str, int]:
    return dict(Counter(classify(line) for line in lines if line.strip()))
