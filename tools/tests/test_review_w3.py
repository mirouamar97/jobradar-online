"""Revue W3 : l'alerte tient dans les 90 premiers caracteres (F2), formes d'argent (F5), longs textes (N3, N4)."""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect as c  # noqa: E402

RULES = json.loads((c.HERE / "rules.json").read_text(encoding="utf8"))
SOURCES = json.loads((c.HERE / "sources.json").read_text(encoding="utf8"))
NOW = datetime(2026, 11, 18, 9, 0, tzinfo=c.ALGIERS)

WARNED = ("Recrute animateurs et hotesses pour salon SAFEX a Alger, contact 0555123456. "
          "Nous sommes une societe multinationale, plus d'infos en inbox.")
SENIOR = ("Recrute animateurs et hotesses pour le salon SAFEX des Pins Maritimes a Alger, tenue fournie, "
          "contact 0555123456. Exigence : experience 8 ans.")
PLAIN = "Recrute animateurs et hotesses pour salon SAFEX a Alger, contact 0555123456."


def item(text, url="https://ex.dz/a"):
    return {"text": text, "url": url, "date": "", "platform": "web"}


def record(text, url="https://ex.dz/a"):
    return c.build_record(item(text, url), "s", RULES, NOW)


# ----------------------------------------------------------------------------- F2 : l'appli ne garde que 90 caracteres


def test_warning_words_come_first():
    rec = record(WARNED)
    head = rec["text"][:90]
    assert head.startswith("⚠️ ") and "multinationale" in head and "inbox" in head
    assert rec["text"].endswith(WARNED)


def test_experience_comes_first():
    rec = record(SENIOR)
    assert rec["senior"] and rec["text"][:90].startswith("⚠️ experience 8 ans — ")
    assert c.required_years(rec["text"][:90]) == 8


def test_experience_and_many_warnings_fit_in_the_first_90_characters():
    text = SENIOR + " Societe multinationale, inbox, gain facile, argent facile, revenu passif, travail à domicile, forex, crypto."
    rec = record(text)
    prefix = rec["text"][:rec["text"].index(" — ") + 3]
    assert len(prefix) <= 90 and "experience 8 ans" in prefix
    assert any(w in prefix for w in rec["warnings"])


def test_no_prefix_without_reason_and_nothing_else_changes():
    assert record(PLAIN)["text"] == PLAIN
    rec = record(WARNED)
    assert rec["uid"] == c.uid_of(item(WARNED))
    assert rec["score"] == c.score_offer(WARNED, "", RULES, NOW)["score"]
    root = record(WARNED, url="https://t.me")
    assert root["uid"] == c.uid_of(item(WARNED, url="https://t.me"))


@pytest.mark.parametrize("text", [WARNED, SENIOR])
def test_repeated_merges_never_double_the_prefix(text):
    merged = c.merge([], [record(text)], NOW)
    for _ in range(3):
        merged = c.merge([dict(o, text=c.clean_text(o["text"])) for o in merged], [], NOW)
        merged = c.merge(merged, [record(text)], NOW)
    assert len(merged) == 1 and merged[0]["text"].count("⚠️") == 1


def test_old_senior_record_gets_the_prefix_on_merge():
    old = dict(record(PLAIN), senior=True, years_required=5)
    old.pop("warnings")
    merged = c.merge([old], [], NOW)
    assert merged[0]["text"].startswith("⚠️ experience 5 ans — ")
    assert c.merge(merged, [], NOW)[0]["text"] == merged[0]["text"]


def test_alert_shows_the_warnings():
    assert "⚠️ تحقّق: inbox · multinationale" in c.alert_text(record(WARNED)).splitlines()
    assert "تحقّق" not in c.alert_text(record(PLAIN))


# ----------------------------------------------------------------------------- F5 : demandes d'argent


@pytest.mark.parametrize("extra", [
    "ادفع 2000 دج للتسجيل", "رسوم 3000 دج", "رسوم ٣٠٠٠ دج", "رسوم التسجيل 500", "رسوم الملف", "رسوم تسجيل",
])
def test_arabic_money_requests_are_strong(extra):
    r = c.score_offer("مطلوب منشطين لمعرض بالعاصمة. " + extra, "", RULES, NOW)
    assert r["scam"] and not c.is_kept(r, RULES)


@pytest.mark.parametrize("text", [
    "مطلوب منشطين لتنشيط حصص رسوم متحركة للأطفال بالعاصمة",
    "مطلوب منشطين لمعرض بالعاصمة بدون رسوم التسجيل",
])
def test_harmless_fees_wording_is_not_strong(text):
    r = c.score_offer(text, "", RULES, NOW)
    assert r["scam"] == [] and c.is_kept(r, RULES)


# ----------------------------------------------------------------------------- sources, longs textes


def test_job_sites_of_the_app_are_exact_collector_source_names():
    boards = {c.normalize(s["name"]) for s in SOURCES["pages"] if s.get("job_site")}
    names = set(RULES["reliability"]["job_sites"])
    # « Emploitic teleconseiller » : page lue par l appli seulement
    assert "jobradar online" in names and names - {"jobradar online", "emploitic teleconseiller"} <= boards
    assert names == {c.normalize(n) for n in names}


def test_long_menu_like_text_does_not_blow_up():
    text = "competences cles : " + "a - " * 2000
    r = c.score_offer(text, "", RULES, NOW, job_site=True)
    assert r["reasons"] == ["annonce sans recrutement"]
    assert all("{3,}" not in rx for rx in RULES["not_offer"])


def test_many_year_mentions_are_read_quickly():
    text = "experience 3 ans, " * 5000
    start = time.perf_counter()
    assert c.required_years(text) == 3
    assert time.perf_counter() - start < 2.0
    assert c.required_years("Agence forte de 10 ans d'experience recrute") == 0
