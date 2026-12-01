"""Plan v4c, W3 : mots ambigus en simple alerte, annonces hotesse (D1), experience > 2 ans visible (D2), pages de navigation."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect as c  # noqa: E402

RULES = json.loads((c.HERE / "rules.json").read_text(encoding="utf8"))
NOW = datetime(2026, 11, 18, 9, 0)


def score(text, job_site=False):
    return c.score_offer(text, "", RULES, NOW, job_site=job_site)


def kept(text, job_site=False):
    return c.is_kept(score(text, job_site), RULES)


BASE = "Recrute vendeur pour magasin à Bab Ezzouar, 0555 12 34 56."


# ----------------------------------------------------------------------------- mots ambigus : alerte seulement


@pytest.mark.parametrize("extra,word", [
    ("Société multinationale.", "multinationale"),
    ("Plus d'infos en inbox.", "inbox"),
    ("Retraité accepté.", "retraité"),
    ("Banque d'investissement.", "investissement"),
    ("Plateforme crypto.", "crypto"),
    ("Courtier forex.", "forex"),
    ("Travail à domicile possible.", "travail à domicile"),
    ("Femme au foyer acceptée.", "femme au foyer"),
    ("راسلني في الخاص", "راسلني في الخاص"),
    ("العمل من المنزل", "العمل من المنزل"),
    ("Argent facile.", "argent facile"),
])
def test_ambiguous_words_only_warn(extra, word):
    plain, warned = score(BASE), score(BASE + " " + extra)
    assert word in warned["warn"] and warned["scam"] == []
    assert warned["score"] == plain["score"] > 0
    assert c.is_kept(warned, RULES)


@pytest.mark.parametrize("text", [
    "Recrute hôtesses salon, frais d'inscription 2000 DA",
    "Recrute hôtesses salon, frais de dossier à payer",
    "Recrute hôtesses salon SAFEX, envoyez la copie de votre carte d'identité",
    "مطلوب موظفين، ادفع مبلغ التسجيل",
])
def test_money_or_documents_stay_hard(text):
    r = score(text)
    assert r["scam"] and not c.is_kept(r, RULES)


def test_strong_and_ambiguous_lists_do_not_overlap():
    assert not set(RULES["scam_flags"]) & set(RULES["warn_flags"])


# ----------------------------------------------------------------------------- D1 : annonces hotesse


@pytest.mark.parametrize("text", [
    "Recherche hôtesse d'accueil pour le salon SAFEX",
    "RECRUTE DES HOTESSES pour un stand",
    "Animatrices et hôtesses pour dégustation",
    "مطلوب مضيفة استقبال للمعرض",
    "مطلوب هوستس للتظاهرة",
    "Hôtesse : accueil des hôtes VIP",
    "Recrute hotess pour salon",
])
def test_hostess_detected(text):
    assert c.is_hostess(text, RULES)


@pytest.mark.parametrize("text", [
    "Recrutons des hôtes et hôtesses pour le salon",
    "Hôte(sse) d'accueil",
    "Hôtesse d'accueil (H/F)",
    "Animateurs et hôtesses pour le salon SAFEX",
    "مطلوب مضيفين ومضيفات",
    "مضيف/مضيفة استقبال",
    "Hôtesse de caisse pour supermarché",
    "Air Algérie recrute des hôtesses de l'air",
    "الدولة المضيفة للمعرض تبحث عن سائقين",
    "Serveurs demandés à Alger",
])
def test_not_hostess(text):
    assert not c.is_hostess(text, RULES)


@pytest.mark.parametrize("text", [
    "Recrute hôtesses pour salon à Alger, pour filles uniquement, 0555 12 34 56",
    "Agence cherche hôtesses, pour filles uniquement, stand SAFEX",
    "مطلوب مضيفات للمعرض، للبنات فقط، 0555 12 34 56",
])
def test_hostess_for_women_is_kept(text):
    r = score(text)
    assert c.is_kept(r, RULES), r
    assert r["event"]


def test_other_women_only_offers_stay_excluded():
    r = score("Recrute vendeuse à Alger, pour filles uniquement")
    assert r["score"] == -100 and r["reasons"][0].startswith("exclu")


def test_hostess_is_worth_as_much_as_host():
    host = score("Recrute hôte d'accueil à Kouba, 0555 12 34 56")
    hostess = score("Recrute hôtesse d'accueil à Kouba, 0555 12 34 56")
    assert hostess["score"] >= host["score"]
    for pair in (("animateur", "animatrice"), ("serveur", "serveuse"), ("vendeur", "vendeuse"), ("promoteur", "promotrice")):
        assert RULES["roles"][pair[0]] <= RULES["roles"][pair[1]], pair


# ----------------------------------------------------------------------------- D2 : experience > 2 ans


@pytest.mark.parametrize("years", [3, 5, 10])
def test_experience_is_shown_with_the_same_fit(years):
    plain = score("Recrute animateur pour salon à Alger, expérience 1 an")
    senior = score(f"Recrute animateur pour salon à Alger, expérience {years} ans")
    assert senior["years"] == years
    assert senior["score"] == plain["score"] and c.is_kept(senior, RULES)


def test_senior_record_is_flagged_and_ranked_just_below():
    now = datetime(2026, 11, 18, 9, 0, tzinfo=c.ALGIERS)
    items = [
        {"text": "Recrute animateur pour salon à Alger, expérience 5 ans, 0555 12 34 56", "url": "https://ex.dz/senior", "date": "", "platform": "web"},
        {"text": "Recrute animateur pour salon à Alger, débutant accepté, 0555 12 34 57", "url": "https://ex.dz/junior", "date": "", "platform": "web"},
    ]
    recs = [c.build_record(i, "s", RULES, now) for i in items]
    assert recs[0]["senior"] and not recs[1]["senior"] and recs[0]["score"] == recs[1]["score"]
    assert [o["url"] for o in c.merge([], recs, now)] == ["https://ex.dz/junior", "https://ex.dz/senior"]


def test_record_carries_warnings_and_no_new_personal_field():
    now = datetime(2026, 11, 18, 9, 0, tzinfo=c.ALGIERS)
    item = {"text": BASE + " Société multinationale.", "url": "https://ex.dz/a", "date": "", "platform": "web"}
    rec = c.build_record(item, "s", RULES, now)
    assert rec["warnings"] == ["multinationale"]
    assert set(rec) == {"uid", "found_at", "source", "platform", "score", "url", "phones", "emails", "text", "status", "salary",
                        "whatsapp_url", "gig_badge", "event", "years_required", "senior", "warnings"}


# ----------------------------------------------------------------------------- penalites : le rang baisse, l'offre reste


def test_penalty_never_removes_a_hiring_offer():
    r = score("Ingénieur systèmes d'information, ETAC SPA, Oued Smar, El Harrach, Alger", job_site=True)
    assert c.is_kept(r, RULES) and r["score"] == RULES["min_score"]


def test_penalty_still_lowers_the_score():
    with_it = score("Recrute ingénieur commercial à Bab Ezzouar, 0555 12 34 56")
    without = score("Recrute commercial à Bab Ezzouar, 0555 12 34 56")
    assert with_it["score"] < without["score"]


# ----------------------------------------------------------------------------- pages de navigation d'un site d'emploi


@pytest.mark.parametrize("text", [
    "Évènementiel, hôte(sse), accueil (2) Apply Évènementiel, hôte(sse), accueil filter",
    "Commercial, vente (31) Apply Commercial, vente filter",
    "Tous les emplois Emplois Management Emplois IT Emplois Commercial",
    "Compétences clés : Contentieux - Droit - Droit Commercial - Droit des Contrats - Droit Fiscal - Fiscalité",
])
def test_navigation_blocks_are_not_offers(text):
    r = score(text, job_site=True)
    assert r["reasons"] == ["annonce sans recrutement"] and not c.is_kept(r, RULES)


def test_navigation_block_with_its_link_is_still_not_an_offer():
    assert not kept("Commercial, vente (31) Apply Commercial, vente filter\n\n🔗 https://exemple.dz/offres", job_site=True)


@pytest.mark.parametrize("text", [
    "Recrute commercial, apply now, filtre à huile, Alger",
    "Compétences clés : sourire. Nous recrutons un vendeur à Alger",
])
def test_navigation_filter_is_narrow(text):
    assert kept(text, job_site=True)


def test_site_shows_warnings_escaped():
    html = (c.ROOT / "index.html").read_text(encoding="utf8")
    assert "esc(o.warnings.join(" in html
