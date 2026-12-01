"""Genere tools/tests/golden_cases.json : cas de reference (texte -> note, evenementiel, annees, etc.) calcules par collect.py.

Le meme fichier est rejoue par l'extension navigateur (JobRadar Watcher, scoring.js) et par l'appli : une seule verite pour les regles.
    python tools/gen_golden.py          -> reecrit le fichier
    pytest tools/tests/test_golden.py   -> verifie qu'il est a jour
Aucune donnee personnelle : textes d'exemple inventes.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import collect  # noqa: E402

NOW = datetime(2026, 11, 18, 9, 0)
OUT = HERE / "tests" / "golden_cases.json"

# (texte, date, job_site)
SAMPLES: list[tuple[str, str, bool]] = [
    ("Agence événementielle recrute 5 animateurs et hôtesses pour le salon SAFEX, Pins Maritimes, débutants acceptés. Contact 0555 12 34 56", "", False),
    ("Recrute hôtesses d'accueil pour salon à Alger du 20 au 25 novembre, tenue fournie, envoyer CV à rh@agence-event.dz", "hier", False),
    ("نوظف مضيفات ومنشطات لمعرض في الصفائح البحرية الجزائر العاصمة، للتواصل 0661 22 33 44", "", False),
    ("Recrutement animateur(trice) de stand, salon des Pins Maritimes, Alger, expérience 1 à 2 ans", "", False),
    ("Event manager confirmé, 5 ans d'expérience minimum, Alger, recrute immédiatement", "", False),
    ("Chef de projet événementiel, recrute, Confirmé / Expérimenté (3 À 5 Ans), Alger", "", False),
    ("Chef de projet événementiel, recrute, Débutant / Junior (1 À 2 Ans), Alger", "", False),
    ("Recrute serveur et serveuse pour restaurant à Bab Ezzouar, CDD, contact 0770 11 22 33", "", False),
    ("Cherche vendeur en magasin d'électroménager, Alger centre, urgent, 0550 99 88 77", "", False),
    ("Centre d'appels recrute téléconseillers à Alger, débutants acceptés, salaire fixe + primes", "", False),
    ("Offre de stage animateur community manager, animation des réseaux sociaux, Alger", "", False),
    ("Animation de l'équipe de vente : responsable des ventes recrute à Alger, 5 ans d'expérience", "", False),
    ("Salon de coiffure recrute coiffeuse à Hydra, expérience 2 ans", "", False),
    ("Stand up comedy ce soir à Alger, venez nombreux, entrée libre", "", False),
    ("Vente de voiture à Alger, état neuf, prix à débattre 0555 00 11 22", "", False),
    ("Recrute personnel pour travail à domicile, gain facile, payer frais d'inscription 2000 DA avant de commencer", "", False),
    ("Recrute 10 hôtesses pour événement à Oran, tenue fournie", "", False),
    ("Recrute animateur pour salon à Djelfa, 4 jours, hébergement assuré", "", False),
    ("Hôtesse d'accueil recherchée pour congrès à l'hôtel Sofitel Alger, 2 jours", "il y a 2 jours", False),
    ("Hôtesse d'accueil recherchée pour congrès à l'hôtel Sofitel Alger, 2 jours", "il y a 20 jours", False),
    ("Hôtesse d'accueil recherchée pour congrès à l'hôtel Sofitel Alger, 2 jours", "2026-11-17", False),
    ("Hôtesse d'accueil recherchée pour congrès à l'hôtel Sofitel Alger, 2 jours", "2026-09-01", False),
    ("Promoteur(trice) des ventes pour street marketing à Alger, dégustation en grande surface", "", False),
    ("Brand ambassador pour lancement de produit, Alger, 18 à 30 ans", "", False),
    ("Wedding planner débutante, formation assurée, Alger", "", False),
    ("نوظف نادلا خبرة سنتين على الأقل في مطعم بالجزائر العاصمة", "", False),
    ("مطلوب موظفة استقبال بمعرض الجزائر الدولي، خبرة لا تقل عن 3 سنوات", "", False),
    ("تنشيط الدورات التكوينية: مكتب تكوين يوظف مكونا بالجزائر", "", False),
    ("Annonce : promotion sur les téléphones, venez au magasin à Alger", "", False),
    ("Besoin d'une personne pour garder mon enfant à Alger, 3 jours par semaine", "", False),
    ("Poste ouvert : Animateur(trice) de stand, ville Alger, source emploi", "", True),
    ("Technicien de maintenance, Alger, 3 ans d'expérience", "", True),
    ("Rejoignez notre équipe d'hôtesses événementielles : candidature à recrutement@event-pro.dz ou au +213 661 22 33 44", "", False),
    ("Recrute caissier(ère) pour supérette à Bab Ezzouar, 0771 22 33 44, expérience 6 ans", "", False),
    ("Recrute livreur avec permis B, moto fournie, Alger, 0555 11 22 33", "", False),
    ("Hôtesses et stewards recherchés pour le salon SILA, du 28 octobre au 7 novembre, Pins Maritimes", "", False),
    ("Recrutement massif sans diplôme, inbox pour plus d'infos, gain 100000 DA par semaine", "", False),
    ("Recherche développeur web, télétravail, 4 ans d'expérience, entreprise basée à Alger", "", False),
    ("Evénementiel : recrute régisseur et animateurs pour festival à Béjaïa", "", False),
    ("SAFEX salon : on recrute des hôtesses, merci d'envoyer photo et CV, Alger", "", False),
    ("Recrute assistante administrative débutante, Alger, urgent, 0550 12 12 12", "", False),
    ("Recruiting event hostesses for exhibition in Algiers, experience not required, send CV to hr@fair-dz.com", "", False),
    # regles v2 : darija / arabizi, anciennete d'entreprise, fourchettes, villes, frais nies, penalites
    ("Rah nkhdmou animatris f stand tae cosmetique f dar el beida, 2500 da, 0770 40 50 60", "", False),
    ("khasna hotess l salon f safex had semana 0555 70 80 90", "", False),
    ("salam khawti n7awes 3la khedma serveur wela vendeur f bab ezzouar", "", False),
    ("راني نحوس على خدمة كمنشط في العاصمة", "", False),
    ("Agence forte de 10 ans d'expérience recrute des hôtesses pour un congrès à El Harrach", "", False),
    ("Nous recrutons un assistant événementiel à Mohammadia, entre 1 et 3 ans d'expérience", "", False),
    ("Recrute hôtesses pour foire à Gué de Constantine, 2 jours", "", False),
    ("On recrute serveurs à Bab El Oued, temps partiel soir, étudiants acceptés", "", False),
    ("مطلوب منشطين لمعسكر شتوي للأطفال بالعاصمة", "", False),
    ("مطلوب منشطين لمعرض في وهران، الجزائر", "", False),
    ("محل في الحراش يوظف بائعة بدوام جزئي، بدون رسوم التسجيل، 0664 33 55 77", "", False),
    ("Recrute hôtesses salon SAFEX, envoyez la copie de votre carte d'identité", "", False),
    ("مطلوب موظفين للعمل من المنزل، ادفع مبلغ التسجيل", "", False),
    ("Recrute téléconseiller en télétravail, société basée à Oran, débutant accepté", "", False),
    ("مطلوب منشطين خبرة خمس سنوات بالعاصمة", "", False),
    ("Medecin généraliste recherché pour clinique privée à Kouba 0562 33 44 55", "", False),
    ("مطلوب سرفور في باب الزوار ٠٥٥٠١٢٣٤٥٦", "", False),
    ("Société recrute inventoristes pour inventaire de 3 jours à Rouiba, 0554 55 77 99", "", False),
    # plan v4c (W3) : annonces hotesse, mots ambigus, experience, penalites, pages de navigation
    ("Recrute hôtesses pour salon à Alger, pour filles uniquement, 0555 12 34 56", "", False),
    ("Recrute vendeuse à Alger, pour filles uniquement", "", False),
    ("مطلوب مضيفات للمعرض بالعاصمة، للبنات فقط، 0555 12 34 56", "", False),
    ("Société multinationale recrute vendeur à Bab Ezzouar, 0555 12 34 56", "", False),
    ("Recrute hôtesses pour dégustation à Alger, plus d'infos en inbox", "", False),
    ("Banque d'investissement recrute réceptionniste à Hydra, rh@banque-demo.dz", "", False),
    ("Cherche serveur pour restaurant à Kouba, retraité accepté, 0770 11 22 33", "", False),
    ("Plateforme crypto recrute téléconseillers à Alger", "", False),
    ("Recrute commerciaux, travail à domicile, revenu passif", "", False),
    ("Recrute animateur pour salon à Alger, expérience 10 ans", "", False),
    ("Ingénieur systèmes d'information, ETAC, Oued Smar, El Harrach, Alger", "", True),
    ("Évènementiel, hôte(sse), accueil (2) Apply Évènementiel, hôte(sse), accueil filter", "", False),
    ("Tous les emplois Emplois Management Emplois IT Emplois Commercial", "", False),
    ("Compétences clés : Contentieux - Droit - Droit Commercial - Droit des Contrats - Droit Fiscal - Fiscalité", "", False),
    ("Recrutons des hôtes et hôtesses pour le salon SAFEX", "", False),
    ("Commercial, vente (31) Apply Commercial, vente filter\n\n🔗 https://exemple.dz/offres", "", True),
    ("Compétences clés : Contentieux - Droit - Droit Commercial - Droit Fiscal - Fiscalité\n\n🔗 https://exemple.dz/offres", "", True),
    ("Hôte(sse) d'accueil (H/F), Rouiba, recrute", "", False),
    ("Hôtesse de caisse pour supermarché à Alger, recrute", "", False),
    ("Air Algérie recrute des hôtesses de l'air", "", False),
    ("مطلوب مضيفين ومضيفات لمعرض بالعاصمة", "", False),
    ("مطلوب هوتيسة للمعرض", "", False),
    ("Promoteur immobilier recrute des hôtesses d'accueil à Hydra", "", False),
    ("Hôtesse : accueil des hôtes VIP, recrute à Alger", "", False),
    ("الدولة المضيفة للمعرض تبحث عن سائقين", "", False),
    ("Nous cherchons des hôtesses, pas de frais d'inscription, 0555 12 34 56", "", False),
    ("Recrute hôtesses, frais de formation pris en charge, Alger", "", False),
    ("مطلوب منشطين لمعرض بالعاصمة، ادفع 2000 دج للتسجيل", "", False),
    ("مطلوب منشطين لمعرض بالعاصمة، رسوم ٣٠٠٠ دج", "", False),
    ("مطلوب منشطين لتنشيط حصص رسوم متحركة للأطفال بالعاصمة", "", False),
    ("competences cles : a - b - c - d - e", "", True),
    ("Agence forte de plus de 12 ans d'expérience dans l'événementiel recrute des animateurs à Alger", "", False),
]


def build() -> dict:
    rules = json.loads((HERE / "rules.json").read_text(encoding="utf8"))
    cases = []
    for text, date, job_site in SAMPLES:
        r = collect.score_offer(text, date, rules, NOW, job_site=job_site)
        cases.append({
            "text": text, "date": date, "job_site": job_site,
            "expect": {
                "score": r["score"], "event": r["event"], "years": r["years"], "scam": r["scam"], "reasons": r["reasons"],
                "keep": collect.is_kept(r, rules), "warn": r["warn"], "hostess": collect.is_hostess(text, rules),
                "mobiles": collect.mobiles(text), "emails": collect.emails(text),
                "is_event": collect.is_event(text), "required_years": collect.required_years(text),
                "normalized": collect.normalize(text),
            },
        })
    return {"now": NOW.strftime("%Y-%m-%dT%H:%M"), "cases": cases}


def main() -> int:
    data = json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    OUT.write_text(data, encoding="utf8")
    print(f"{len(SAMPLES)} cas ecrits dans {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
