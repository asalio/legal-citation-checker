"""Tests for the automatic update of the official texts. No internet needed: downloads are stubbed."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build_corpus as bc  # noqa: E402


def test_outdated_lists_only_texts_older_than_the_catalogue():
    have = bc.current_celex("ai_act", "en")
    assert ("ai_act", "en") in bc.outdated({"ai_act": "02024R1689-20991231"})   # a newer version exists
    assert ("ai_act", "en") not in bc.outdated({"ai_act": have})               # already the newest
    assert bc.outdated({}) == []                                                # catalogue not reached


def test_failed_download_leaves_the_text_untouched(monkeypatch):
    path = ROOT / "data" / "corpus_ai_act_en.json"
    before = path.read_bytes()

    def no_internet(*a, **k):
        raise RuntimeError("offline")

    monkeypatch.setattr(bc, "download", no_internet)
    r = bc.update("ai_act", "en", ["02024R1689-20991231", bc.CELEX["ai_act"]])
    assert r["status"] == "newer version listed but not downloadable yet"
    assert path.read_bytes() == before


def test_incomplete_download_is_refused_and_nothing_is_written(tmp_path):
    out = tmp_path / "corpus_ai_act_en.json"
    r = bc.build("Article 1\nSubject matter\nThis Regulation applies.", "ai_act", "en", out=str(out))
    assert "error" in r
    assert not out.exists() and not list(tmp_path.glob("*.tmp"))


def test_consolidation_markers_are_removed_and_titles_kept():
    raw = ("<p>Article 75</p><p>▼M1</p><p>Mutual assistance</p>"
           "<p>1. The AI Office ▼B shall ►C1 cooperate ◄ with ▼M12 authorities.</p>")
    arts, _ = bc.parse(bc.to_lines(raw), "en")
    assert arts[75]["title"] == "Mutual assistance"
    assert arts[75]["text"] == "1. The AI Office shall cooperate with authorities."
