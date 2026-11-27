import sys
sys.path.insert(0, '.')
from services.doc_theme import extract_numeric

tests = [
    "$1.5M - $2.5M",
    "$906 million",
    "$908.5 Billion",
    "$1.25 Trillion",
    "$300 Million",
    "13.1% CAGR",
    "200k",
    "Not disclosed",
    "Not found in research",
    "Publicly Traded (NASDAQ: ACCD)"
]

print("--- Parser Tests ---")
for t in tests:
    print(f"'{t}' -> {extract_numeric(t)}")
