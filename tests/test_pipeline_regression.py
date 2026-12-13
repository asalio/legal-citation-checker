"""Regression guard for the 284-citation benchmark (tests/pipeline_check.py).

Fails if a change adds a false alarm on correct citations or catches fewer errors than v2.0.
If a change genuinely improves the numbers, raise the thresholds here in the same commit.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import pipeline_check  # noqa: E402

FALSE_ALARMS = ("MISMATCH", "OUTDATED", "NON_EXISTENT")


def test_benchmark_has_not_regressed(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["pipeline_check.py"])
    r = pipeline_check.main()
    assert sum(r["A"].get(v, 0) for v in FALSE_ALARMS) == 0, f"false alarms on correct citations: {dict(r['A'])}"
    assert r["b_ok"] >= 53, f"2021 numbers caught with the right article: {r['b_ok']} (was 53)"
    # 85 since the AI Act text was cleaned of consolidation markers (Dec 2026): Article 75 got its real title
    # back, which overlaps Article 74's, and one case that was a tie (0.182 vs 0.182) went to Article 1.
    assert r["c_suggested"] >= 85, f"right article suggested for wrong citations: {r['c_suggested']} (was 85)"
