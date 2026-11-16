"""Checklist-ul de nuntă generat automat: sarcinile, cu termenul relativ la data nunții.

(luni înainte, zile înainte, titlu[, detalii]). Termen = data nunții − luni − zile; zile negative = după nuntă.
Lista e conținut: se poate edita aici fără schimbări de cod (testele verifică doar forma ei).
Aprobată de Laurențiu (2026-11-16), cu corecturile lui pentru Starea Civilă și cununia religioasă.

Actele de stare civilă se socotesc față de CUNUNIA CIVILĂ, care la mulți e în altă zi decât nunta; până la
un câmp separat pentru data ei, termenul e calculat din data nunții și explicat în detalii.
"""

NOTA_CIVILA = ("Termenul e socotit din data nunții. Dacă cununia civilă e în altă zi, "
               "socotiți-l față de data ei și mutați sarcina.")

SARCINI = [
    # ── 12–10 luni ───────────────────────────────────────────────────────────
    (12, 0, "Stabiliți bugetul total și cine contribuie"),
    (12, 0, "Rezervați locația petrecerii"),
    (12, 0, "Alegeți nașii și vorbiți cu ei"),
    (11, 0, "Rezervați biserica pentru cununia religioasă"),
    (11, 0, "Faceți lista preliminară de invitați"),
    (10, 0, "Contractați fotograful și videograful"),
    (10, 0, "Contractați formația sau DJ-ul"),
    # ── 9–6 luni ─────────────────────────────────────────────────────────────
    (9, 0, "Alegeți rochia de mireasă"),
    (8, 0, "Trimiteți save-the-date invitaților"),
    (8, 0, "Alegeți floristul și decorul"),
    (7, 0, "Programați degustarea meniului"),
    (6, 0, "Programați cununia civilă la Starea Civilă",
     "Sâmbetele se ocupă repede în orașele mari. " + NOTA_CIVILA),
    (6, 0, "Alegeți costumul mirelui"),
    (6, 0, "Comandați verighetele"),
    (6, 0, "Rezervați luna de miere"),
    # ── 5–3 luni ─────────────────────────────────────────────────────────────
    (5, 0, "Alegeți tortul și cofetăria"),
    (5, 0, "Rezervați cazare pentru invitații din alte orașe"),
    (5, 0, "Lumânările și ce e nevoie pentru cununia religioasă, stabilite cu nașii"),
    (4, 0, "Comandați mărturiile și cadourile pentru nași și părinți"),
    (4, 0, "Programați machiajul și coafura (cu probă)"),
    (3, 0, "Publicați invitația digitală și trimiteți linkul invitaților"),
    (3, 0, "Stabiliți meniul final și băuturile"),
    # ── 2–1 luni ─────────────────────────────────────────────────────────────
    (2, 0, "Confirmați cu fiecare furnizor programul, plățile și persoana de contact"),
    (2, 0, "Alegeți melodiile pentru dansul mirilor și momentele importante"),
    (2, 0, "Cereți parohiei lista actelor pentru cununia religioasă"),
    (1, 14, "Termenul limită pentru confirmări (RSVP)"),
    (1, 0, "Urmăriți confirmările și sunați invitații care n-au răspuns"),
    (1, 0, "Faceți proba finală a rochiei și a costumului"),
    # ── ultimele 3 săptămâni ─────────────────────────────────────────────────
    (0, 21, "Faceți planul de mese"),
    (0, 14, "Analizele prenupțiale și depunerea dosarului la Starea Civilă",
     "Între 14 și 11 zile înainte de cununia civilă. Certificatul e valabil 14 zile, inclusiv ziua cununiei. "
     "Verificați la primăria voastră actele și programul."),
    (0, 14, "Comunicați restaurantului numărul final de invitați și planul de mese"),
    (0, 7, "Trimiteți desfășurătorul zilei nașilor, fotografului și formației"),
    (0, 7, "Pregătiți plicurile cu plățile pentru furnizori"),
    (0, 1, "Pregătiți verighetele, actele și tot ce duceți la Starea Civilă și la biserică"),
    # ── după nuntă ───────────────────────────────────────────────────────────
    (0, -14, "Mulțumiți invitaților și adunați pozele în galerie"),
]
