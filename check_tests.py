"""Run every word in tests/tests.csv through kh_phonemizer and report any change.

Usage:
    python3 check_tests.py
If a new rule breaks an old word, it is listed here.
"""
import csv
import os

from kh_phonemizer import phonemize_word

HERE = os.path.dirname(os.path.abspath(__file__))

passed, failed = 0, []
with open(os.path.join(HERE, "tests", "tests.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        got = phonemize_word(row["word"])
        if got == row["expected"]:
            passed += 1
        else:
            failed.append((row["word"], row["expected"], got))

lines = ["Passed: %d   Failed: %d" % (passed, len(failed))]
for word, expected, got in failed:
    lines.append("%s   expected: %s   got: %s" % (word, expected, got))
print("\n".join(lines))
with open(os.path.join(HERE, "tests", "test_results.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
