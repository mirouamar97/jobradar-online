import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect as c  # noqa: E402

RULES = json.loads((c.HERE / "rules.json").read_text(encoding="utf8"))
NOW = datetime(2026, 11, 10, 12, 0, tzinfo=c.ALGIERS)


def score(text, date=""):
    return c.score_offer(text, date, RULES, NOW)


def item(text, url="https://x.dz/1", platform="web", date=""):
    return {"text": text, "url": url, "platform": platform, "date": date}


def test_event_offer_scores_high_and_is_flagged():
    r = score("Nous recrutons des animateurs et hôtesses pour un stand au salon SILA, SAFEX Pins Maritimes. "
              "Envoyez votre CV au 0550 12 34 56")
    assert r["score"] >= 7 and r["event"]


def test_exhibition_ad_without_hiring_is_rejected():
    assert score("Venez visiter le salon Dentex à la Safex d'Alger jusqu'au 5 Juin")["score"] < 0


def test_job_seeker_and_girls_only_are_excluded():
    assert score("Bonjour, je cherche un emploi comme vendeur à Alger, merci")["score"] < 0
    assert score("Recrute vendeuse en magasin, pour filles uniquement")["score"] < 0


def test_far_city_is_penalised():
    assert score("Recrute technicien de maintenance, Oran, Algérie. Envoyer CV")["score"] < RULES["min_score"]


def test_look_alikes_are_not_events():
    assert not c.is_event("Créateur et animateur de contenu visuel 60 000 DA Bab Ezzouar")
    assert not c.is_event("nouveau stand up de l'humoriste")
    assert not c.is_event("Salon de coiffure recrute une coiffeuse")
    assert not c.is_event("Recrute vendeur, éventuellement avec expérience, standardiste accepté")
    assert c.is_event("CHEF DE PROJET ÉVÉNEMENTIEL")
    assert c.is_event("مطلوب منشطات لمعرض")


def test_required_years():
    assert c.required_years("Débutant / Junior (1 À 2 Ans)") == 1
    assert c.required_years("Confirmé / Expérimenté (3 À 5 Ans)") == 3
    assert c.required_years("Expérience minimum 5 ans") == 5
    assert c.required_years("Recrute hôtesse, âge 18 à 30 ans, sans expérience") == 0


def test_senior_event_offer_is_shown_and_flagged_above_two_years():
    rec = c.build_record(item("Chef de projet événementiel recrute, Confirmé / Expérimenté (3 À 5 Ans), Alger"),
                         "Emploitic", RULES, NOW)
    assert rec and rec["senior"] and rec["years_required"] == 3      # D2 : visible, classee un peu plus bas


def test_scam_and_low_scores_are_dropped():
    assert c.build_record(item("Recrutement commercial à Alger, payez les frais d'inscription avant de commencer"),
                          "S", RULES, NOW) is None
    assert c.build_record(item("Vente appartement F3 à Bab Ezzouar, appelez 0550123456"), "S", RULES, NOW) is None


def test_phones_and_emails():
    assert c.mobiles("٠٥٥٥ ١٢ ٣٤ ٥٦ و 00213 661 22 33 44") == ["0555 12 34 56", "0661 22 33 44"]
    assert c.mobiles("+213 (0) 770 11 22 33 / 0770-11-22-33") == ["0770 11 22 33"]
    assert c.mobiles("05551234567") == []
    assert c.emails("rh@event.dz NOREPLY@x.dz pub@x.dz logo@site.png rh@event.dz") == ["rh@event.dz"]


def test_personal_data_and_ui_noise_are_removed():
    t = c.clean_text("RECRUTEMENT URGENT Agent commercial situ… See more See translation Comment as Amar Himeur "
                     "Facebook Facebook Facebook")
    assert "Amar" not in t and "Himeur" not in t and "Comment as" not in t and "Facebook Facebook" not in t
    assert "RECRUTEMENT URGENT" in t
    # des mots normaux contenant Like / Share / Active ne sont pas abimes
    assert c.clean_text("shareholder unlike active") == "shareholder unlike active"


def test_extract_links_emploitic_style():
    html = """<a href="/offres-d-emploi/region">Offres d'emploi par région</a>
      <a href="/entreprises/x/offres-d-emploi/ventes/vendeur-abc">Vendeur showroom X Alger, Algérie Hier Débutant
      &lt;p&gt;&lt;strong&gt;X recrute un vendeur pour Bab Ezzouar&lt;/strong&gt;</a>"""
    cards = c.extract_links(html, "https://emploitic.com/offres", "/offres-d-emploi/")
    assert len(cards) == 1 and "<strong>" not in cards[0]["text"] and cards[0]["date"].lower() == "hier"
    assert cards[0]["url"].startswith("https://emploitic.com/entreprises/")


def test_extract_blocks_from_listing():
    html = """<html><body><nav>menu</nav>
      <div class="offer-card"><a href="/o/1"><h3>Animateur stand salon - Alger</h3></a>
        <p>Agence événementielle recrute 5 animateurs pour SAFEX. il y a 2 jours</p></div>
      <div class="offer-card"><a href="/o/2"><h3>Comptable senior</h3></a><p>10 ans d'expérience, Oran</p></div>
      </body></html>"""
    cards = c.extract_blocks(html, "https://site.dz/emploi")
    assert len(cards) == 2 and cards[0]["url"] == "https://site.dz/o/1" and cards[0]["date"] == "il y a 2 jours"


def test_parse_ddg_skips_ads_and_decodes_urls():
    html = """<div class="results">
      <div class="result result--ad"><h2><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fpub.example.com%2F">Pub</a></h2></div>
      <div class="result"><h2 class="result__title"><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.facebook.com%2Fgroups%2F1%2Fposts%2F2&amp;rut=a">Recrutement animateurs salon</a></h2>
        <a class="result__snippet" href="x">il y a 2 jours · Agence recrute animateurs SAFEX Alger</a></div>
      <div class="result"><h2><a class="result__a" href="https://example.dz/offre">Offre hôtesse Alger</a></h2></div></div>"""
    r = c.parse_ddg(html)
    assert [x["url"] for x in r] == ["https://www.facebook.com/groups/1/posts/2", "https://example.dz/offre"]
    assert "2 jours" in r[0]["date"]


def test_parse_telegram():
    html = """<div class="tgme_widget_message"><div class="tgme_widget_message_text">Recrute serveur Bab Ezzouar 0550123456</div>
      <a class="tgme_widget_message_date" href="https://t.me/Jobs_dz7/100"><time datetime="2026-10-29T10:00:00+00:00"></time></a></div>"""
    p = c.parse_telegram(html, "https://t.me/s/Jobs_dz7")
    assert len(p) == 1 and p[0]["url"].endswith("/100") and p[0]["date"].startswith("2026-10-29")


def test_ages():
    now = datetime(2026, 10, 27, 12)
    assert c.age_days("3 h", now) < 1
    assert c.age_days("il y a 2 jours", now) == 2
    assert c.age_days("hier", now) == 1
    assert 4.4 < c.age_days("22/10/2026", now) < 5.6
    assert c.age_days("", now) is None


def test_old_posts_are_rejected():
    assert score("Recrute serveur Bab Ezzouar envoyer cv", date="il y a 9 jours")["score"] < 0


def test_uid_is_stable_per_url_and_per_text():
    a = c.uid_of(item("texte a", url="https://x.dz/1"))
    assert a == c.uid_of(item("texte b", url="https://x.dz/1"))
    assert c.uid_of(item("Recrute animateur SAFEX", url="")) == c.uid_of(item("RECRUTE animateur  SAFEX !", url=""))


def _rec(uid, found, score=5, event=False):
    return {"uid": uid, "found_at": found, "score": score, "event": event, "text": uid}


def test_merge_keeps_first_seen_drops_old_and_puts_events_first():
    old = [_rec("a", "2026-11-09T10:00"), _rec("old", "2026-10-01T10:00"), _rec("b", "2026-11-09T11:00", score=9)]
    new = [_rec("a", "2026-11-10T12:00", score=6), _rec("ev", "2026-11-10T12:00", score=4, event=True)]
    out = c.merge(old, new, NOW)
    ids = [o["uid"] for o in out]
    assert "old" not in ids
    assert ids[0] == "ev"                      # evenementiel d'abord, meme avec une note plus basse
    assert ids.index("b") < ids.index("a")     # puis par note
    assert next(o for o in out if o["uid"] == "a")["found_at"] == "2026-11-09T10:00"   # premiere vue conservee
    assert len(c.merge([], [_rec(str(i), "2026-11-10T12:00") for i in range(400)], NOW)) == c.MAX_OFFERS


def test_run_survives_a_broken_source_and_keeps_old_data_when_all_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "DATA", tmp_path)
    monkeypatch.setattr(c, "PAUSE", (0, 0))
    good = [item("Agence recrute 5 animateurs pour le salon SAFEX Alger, envoyez CV rh@event.dz", url="https://x.dz/ok")]

    def fake(kind, src):
        if src["id"] == "emploitic":
            raise RuntimeError("HTTP 403")
        return [dict(g, platform="web") for g in good] if src["id"] == "algeriejob" else []

    monkeypatch.setattr(c, "collect_source", fake)
    assert c.run(NOW) == 0
    offers = json.loads((tmp_path / "offers.json").read_text(encoding="utf8"))
    status = json.loads((tmp_path / "status.json").read_text(encoding="utf8"))
    assert len(offers) == 1 and offers[0]["event"] and offers[0]["emails"] == "rh@event.dz"
    bad = next(s for s in status["sources"] if s["id"] == "emploitic")
    assert not bad["ok"] and "403" in bad["error"]
    assert status["events"] == 1

    # Toutes les sources en panne : on garde les anciennes offres au lieu d'ecraser le fichier.
    monkeypatch.setattr(c, "collect_source", lambda kind, src: (_ for _ in ()).throw(RuntimeError("offline")))
    c.run(NOW + timedelta(hours=1))
    assert len(json.loads((tmp_path / "offers.json").read_text(encoding="utf8"))) == 1


def test_published_files_contain_no_personal_data():
    data = c.DATA / "offers.json"
    if data.exists():
        text = data.read_text(encoding="utf8")
        for forbidden in ("Himeur", "Comment as", "himeuramar", "app_password"):
            assert forbidden not in text


@pytest.mark.parametrize("name", ["rules.json", "sources.json"])
def test_config_files_are_valid_json(name):
    assert json.loads((c.HERE / name).read_text(encoding="utf8"))


def test_reject_reason_explains_why_a_card_is_dropped():
    assert c.reject_reason(item("Agence recrute 5 animateurs pour le salon SAFEX Alger, envoyez CV"), RULES, NOW) == ""
    assert c.reject_reason(item("court"), RULES, NOW) == "texte trop court"
    assert c.reject_reason(item("Venez visiter le salon Dentex à la Safex d'Alger jusqu'au 5 Juin"), RULES, NOW) \
        == "annonce sans recrutement"


def test_disabled_sources_are_skipped_and_rejections_are_counted(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "DATA", tmp_path)
    monkeypatch.setattr(c, "PAUSE", (0, 0))
    called = []

    def fake(kind, src):
        called.append(src["id"])
        if src["id"] == "emploitic":
            return [item("Agence recrute 5 animateurs pour le salon SAFEX Alger, envoyez CV rh@event.dz"),
                    item("Venez visiter le salon Dentex à la Safex d'Alger jusqu'au 5 Juin")]
        return []

    monkeypatch.setattr(c, "collect_source", fake)
    assert c.run(NOW) == 0
    status = json.loads((tmp_path / "status.json").read_text(encoding="utf8"))
    sources = json.loads((c.HERE / "sources.json").read_text(encoding="utf8"))
    disabled = {s["id"] for k in sources for s in sources[k] if s.get("enabled", True) is False}
    assert disabled and not (disabled & set(called))
    assert all(s.get("skipped") for s in status["sources"] if s["id"] in disabled)
    em = next(s for s in status["sources"] if s["id"] == "emploitic")
    assert em["kept"] == 1 and em["rejected"] == {"annonce sans recrutement": 1}


def test_only_mode_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(c, "DATA", tmp_path)
    monkeypatch.setattr(c, "PAUSE", (0, 0))
    monkeypatch.setattr(c, "collect_source", lambda kind, src: [item("Agence recrute animateurs SAFEX Alger, CV")])
    assert c.run(NOW, only="emploitic", verbose=True) == 0
    assert not (tmp_path / "offers.json").exists()
    assert "GARDEE" in capsys.readouterr().out


def test_team_management_and_training_are_not_events():
    assert not c.is_event("Responsable de magasin : animation de l'équipe de vente, atteinte des objectifs")
    assert not c.is_event("مكوّن تقني، قدرة على تنشيط الدورات التدريبية")
    assert c.is_event("Recrute animateurs pour animation commerciale en grande surface, Alger")
    assert c.is_event("نبحث عن منشطين ومضيفات لمعرض في قصر المعارض")


def test_far_south_and_highlands_are_penalised():
    for city in ("Djelfa", "Laghouat", "حاسي الرمل"):
        assert score(f"Recrute responsable de magasin, {city}. Envoyer CV")["score"] < RULES["min_score"], city


def test_ambiguous_city_names_do_not_penalise():
    # « جميلة » (belle) ne doit pas etre lu comme la wilaya de Mila
    assert score("مطلوب مضيفة ذات هيئة جميلة لمعرض في قصر المعارض، باب الزوار. ارسل cv")["score"] >= RULES["min_score"]


def test_event_alerts_are_sent_once_and_not_on_first_run(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "DATA", tmp_path)
    sent = []
    fake = lambda token, chat, text: sent.append(text) or ""
    ev = {"uid": "e1", "event": True, "score": 8, "text": "Recrute animatrices SAFEX", "source": "JOBS DZ", "phones": "0555 12 34 56"}
    plain = {"uid": "p1", "event": False, "score": 9, "text": "Recrute vendeur", "source": "X"}
    weak = {"uid": "w1", "event": True, "score": 3, "text": "animation ?", "source": "X"}
    assert c.alert_new_offers([ev], "t", "c", fake) == 0          # premier passage : memorise seulement
    ev2 = dict(ev, uid="e2")
    # main (0940e4b) : une offre non evenementielle tres bien notee est aussi signalee ; une offre faible ne l'est pas
    assert c.alert_new_offers([ev, ev2, plain, weak], "t", "c", fake) == 2
    assert len(sent) == 2 and "8/10" in sent[0] and "0555 12 34 56" in sent[0] and "9/10" in sent[1]
    assert c.alert_new_offers([ev, ev2], "t", "c", fake) == 0     # deja signale
    assert c.alert_new_offers([dict(ev, uid="e3")], "", "", fake) == 0   # sans secrets : rien n'est envoye


def test_fast_run_keeps_status_of_other_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "DATA", tmp_path)
    monkeypatch.setattr(c, "PAUSE", (0, 0))
    monkeypatch.setattr(c, "collect_source", lambda kind, src: [item("Agence recrute 5 animateurs pour le salon SAFEX Alger, CV")])
    assert c.run(NOW) == 0
    full = {s["id"] for s in json.loads((tmp_path / "status.json").read_text(encoding="utf8"))["sources"]}
    called = []
    monkeypatch.setattr(c, "collect_source", lambda kind, src: called.append(kind) or [])
    assert c.run(NOW, kinds="telegram") == 0
    assert set(called) == {"telegram"}
    after = {s["id"] for s in json.loads((tmp_path / "status.json").read_text(encoding="utf8"))["sources"]}
    assert after == full


def test_job_site_cards_count_as_recruitment():
    title = "Chef de projet événementiel junior - Sarl Events Alger, Algérie"
    assert c.reject_reason(item(title), RULES, NOW) == "annonce sans recrutement"
    assert c.reject_reason(dict(item(title), job_site=True), RULES, NOW) == ""
    assert c.score_offer(title, "", RULES, NOW, job_site=True)["event"]


def test_page_sources_are_flagged_as_job_sites():
    sources = json.loads((c.HERE / "sources.json").read_text(encoding="utf8"))
    assert all(s.get("job_site") for s in sources["pages"])
    assert not any(s.get("job_site") for s in sources["telegram"])
