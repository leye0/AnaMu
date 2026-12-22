"""Porte unique contenu r52 — reconnaissance préalable, patterns obligatoires,
batterie, anti-recyclage dur, WAV Timidity sha-vérifié.

Usage :
  timeout 900 python3 analysis/validation/r52_contenu_guard.py [--json OUT] [--skip-prior]
  timeout 900 python3 analysis/validation/r52_contenu_guard.py --countercase

Étend r51 sans desserrement. Rouge nommé si :

- reconnaissance préalable absente ou refusée : ``genre_r52`` absent/``none``/
  hors ``GENRE_R52_ALIASES`` du moteur (recontrôlé par
  ``_genre_r52_problem`` : tout genre sans profil validé — ``pop`` sans
  témoin MIDI, swing perçu, genre hors profils — est refusé
  « style non identifiable »), profil absent de ``GENRE_R52_PROFILES``,
  du ``profils.json`` r52-style-study ou des taux publiés du classifieur
  (``scores-temoins.json``), ou genre routé ≠ genre attendu de la pièce ;
- pattern obligatoire absent du MIDI committé, relu depuis les octets
  (mido) et concordant avec la mesure publiée : clave/montuno samba,
  grille blues12/walking publié+approches/comping/swing écrit/AABA
  jazz-blues, riff varié/batterie complète/basse pontée rock,
  solo+forme chanson+signature 3/4 moderne, points de synchro et
  programmes distincts film, tessitures/respirations/relais voix,
  forme sonate/reprise thème 1/queue de cadence classique ;
- batterie à une seule touche, touches exigées absentes, canal 9
  mélodique, ou piste drums absente alors que la pièce publiée en a une ;
- deux genres différents partageant >80 % de suite de degrés
  (troncature, positions relatives ou SequenceMatcher) — recyclage ;
- ``generic_unproven`` >25 % du corps pour une pièce promue (et pour la
  tentative samba) ;
- pièce promue sans WAV Timidity committé, ou sha d'entrée du mix ≠
  sha du MIDI committé, ou sha de sortie ≠ sha du WAV committé ;
- samba promue par erreur (elle est tentative_non_promue publiée, avec
  écarts nommés obligatoires non vides) ;
- promotion sans preuve au sens de la clôture r52
  (`PROMOTION_SANS_PREUVE`) : une ligne du §1 de
  ``analysis/examples/r52-promotion-usage.md`` sans fragment exact
  (chemin `.md` + heading « … » retrouvé dans le fichier cité), sans
  mesure relue publiée, ou sans unité d'accueil non vide — le document
  de clôture est relu par la porte à chaque rejeu, et le contre-cas
  synthétique committé injecte une telle ligne en mémoire.

Le verdict du classifieur de style relu sur le MIDI de sortie est
publié par pièce et confronté au genre routé : la promotion r52 repose
sur la reconnaissance *préalable* (profil validé routé par le moteur,
issu des témoins du classifieur), jamais sur le verdict de sortie —
les divergences de sortie sont nommées (``ecarts_classifieur``), jamais
absorbées. Le benchmark figé avant reconnaissance
(``r52-benchmark-avant-contenu.json``, série 20 styles + pièces r51 +
r48) est relu et comparé avant/après dans le rapport de porte.

Mode normal : relit les sept MIDI r52 committés (six campagnes),
rejoue séquentiellement les portes précédentes vertes
(``r51_contenu_guard`` nu — qui rejoue lui-même la porte r50 intégrale —
+ les quinze sous-gardes r46–r50,
sauf ``--skip-prior``). ``--countercase`` : après base verte, injecte
neuf contre-cas nommés en mémoire et exige le rouge nommé pour chacun
(dont une promotion sans preuve injectée dans le texte de clôture relu).
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
EX = ANALYSIS / "examples"
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r52-contenu-guard"

import mido  # noqa: E402

PPQ = 480
MEAS = 4 * PPQ  # 1920 ticks, mesure 4/4 de référence

# Seuils publiés (repris de r51 et des campagnes r52 commitées, jamais desserrés)
SEUIL_CLAVE = 0.80
SEUIL_MONTUNO = 0.75
SEUIL_RIFF = 0.80
SEUIL_GENERIQUE = 0.25
SEUIL_SQUELETTE = 0.80
SEUIL_REPRISE_CLASSIQUE = 0.5  # publié au run-report classique (budgets_publies)

# Genre routé attendu (kind moteur) et genre classifieur associé, par pièce.
PIECES = {
    "samba": {
        "genre": "samba/bossa", "kind": "samba_bossa",
        "midi": EX / "r52-samba" / "samba.mid",
        "wav": EX / "r52-samba" / "samba-mix.wav",
        "report": EX / "r52-samba" / "run-report.json",
    },
    "jazz-blues": {
        "genre": "jazz/blues", "kind": "jazz_blues",
        "midi": EX / "r52-jazz-blues" / "jazz-blues.mid",
        "wav": EX / "r52-jazz-blues" / "jazz-blues-mix.wav",
        "report": EX / "r52-jazz-blues" / "run-report.json",
    },
    "rock": {
        "genre": "rock/funk", "kind": "rock_funk",
        "midi": EX / "r52-rock" / "rock.mid",
        "wav": EX / "r52-rock" / "rock-mix.wav",
        "report": EX / "r52-rock" / "run-report.json",
    },
    "moderne": {
        "genre": "moderne/film/voix", "kind": "moderne_film_voix",
        "midi": EX / "r52-moderne-film-voix" / "moderne.mid",
        "wav": EX / "r52-moderne-film-voix" / "moderne-mix.wav",
        "report": EX / "r52-moderne-film-voix" / "run-report.json",
    },
    "film": {
        "genre": "moderne/film/voix", "kind": "moderne_film_voix",
        "midi": EX / "r52-moderne-film-voix" / "film.mid",
        "wav": EX / "r52-moderne-film-voix" / "film-mix.wav",
        "report": EX / "r52-moderne-film-voix" / "run-report.json",
    },
    "voix": {
        "genre": "moderne/film/voix", "kind": "moderne_film_voix",
        "midi": EX / "r52-moderne-film-voix" / "voix.mid",
        "wav": EX / "r52-moderne-film-voix" / "voix-mix.wav",
        "report": EX / "r52-moderne-film-voix" / "run-report.json",
    },
    "classique": {
        "genre": "classique", "kind": "classique_personnel",
        "midi": EX / "r52-classique" / "classique.mid",
        "wav": EX / "r52-classique" / "classique-mix.wav",
        "report": EX / "r52-classique" / "run-report.json",
    },
}

# Grille blues 12 mesures (I7/IV7/V7 par mesure) — classes dominantes septièmes.
GRILLE_BLUES_SEQ = [0, 0, 0, 0, 1, 1, 0, 0, 2, 2, 0, 2]  # 0=I7 1=IV7 2=V7
GRILLE_BLUES_PCS = [{0, 4, 7, 10}, {5, 9, 0, 3}, {7, 11, 2, 5}]
GRILLE_BLUES_LABELS = ["I7", "IV7", "V7"]
JAZZ_MESURES = 48  # 4 sections AABA × 12 mesures blues12

# Cycles cinq coups P-7 (source imposée OMPRD-386, touche GM76) par section
# samba (5 mesures/section, silence mesure 0) — mesures 1-2 et 3-4 sonnantes.
CLAVE_32 = [0, 720, 1440, 2400, 3120]
CLAVE_23 = [0, 960, 1920, 2640, 3360]
CLAVE_PAR_SECTION = {"S1": CLAVE_32, "S2": CLAVE_23, "S3": None, "S4": CLAVE_32}
SAMBA_MESURES_SECTION = 5

# Touches batterie exigées par pièce publiée (jamais une seule touche)
BATTERIE_EXIGEE = {
    "samba": {42, 70, 76},
    "jazz-blues": {42, 44},
    "rock": {36, 38, 42, 46},
    "moderne": {38, 42, 44},
    "film": set(),
    "voix": set(),
    "classique": set(),
}

# Portes précédentes rejouées séquentiellement en mode normal : la porte
# contenu r51 nu (son rejeu r50 intégré fait partie de la chaîne) et les
# quinze sous-gardes
# r46–r50 que r50_promotion_guard rejoue lui-même.
PRIOR_GUARDS = [
    ("r51_contenu_guard", ["analysis/validation/r51_contenu_guard.py"]),
    ("r46_midi_conversion_guard", ["analysis/validation/r46_midi_conversion_guard.py"]),
    ("r47_plan_guard", ["analysis/validation/r47_plan_guard.py"]),
    ("r47_vocabulary_guard", ["analysis/validation/r47_vocabulary_guard.py"]),
    ("r48_consumption_guard", ["analysis/validation/r48_consumption_guard.py"]),
    ("r48_promotion_guard", ["analysis/validation/r48_promotion_guard.py"]),
    ("r49_body_consumption_guard", ["analysis/validation/r49_body_consumption_guard.py"]),
    ("r49_concept_proofs_guard", ["analysis/validation/r49_concept_proofs_guard.py"]),
    ("r49_couverture_guard", ["analysis/validation/r49_couverture_guard.py"]),
    ("r49_vocabulary_guard", ["analysis/validation/r49_vocabulary_guard.py"]),
    ("r50_body_consumption_guard", ["analysis/validation/r50_body_consumption_guard.py"]),
    ("r50_couverture_guard", ["analysis/validation/r50_couverture_guard.py"]),
    ("r50_genres_proofs_guard", ["analysis/validation/r50_genres_proofs_guard.py"]),
    ("r50_percussion_guard", ["analysis/validation/r50_percussion_guard.py"]),
    ("r50_rythme_percussion_proofs_guard", ["analysis/validation/r50_rythme_percussion_proofs_guard.py"]),
    ("r50_vocabulary_guard", ["analysis/validation/r50_vocabulary_guard.py"]),
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _tracks_by_name(midi_bytes: bytes):
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        notes = []
        progs = []
        for m in track:
            tick += m.time
            if m.type == "program_change":
                progs.append((int(m.program), int(m.channel)))
            if m.type == "note_on" and int(getattr(m, "velocity", 0)) > 0:
                notes.append((tick, int(m.note), int(m.channel)))
        out[str(name)] = {"programmes": progs, "notes": notes}
    return mf, out


def _signatures_piste0(midi_bytes: bytes) -> list[tuple[int, int, int]]:
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    sigs = []
    tick = 0
    for m in mf.tracks[0]:
        tick += m.time
        if m.type == "time_signature":
            sigs.append((tick, int(m.numerator), int(m.denominator)))
    return sigs


def _notes_de(tracks: dict, nom_partiel: str) -> list[tuple[int, int, int]]:
    for name, tr in tracks.items():
        if nom_partiel in name.lower():
            return list(tr["notes"])
    return []


def _par_mesure(notes, mesure_ticks=MEAS):
    by = {}
    for t, n, _c in notes:
        by.setdefault(t // mesure_ticks, []).append((t, n))
    return by


def _slot_mesure(slot_id: str) -> int | None:
    """'S2-3' -> mesure globale 6 (sections de 4 mesures : samba/rock)."""
    try:
        sec, slot = str(slot_id).split("-")
        return (int(sec[1:]) - 1) * 4 + (int(slot) - 1)
    except (ValueError, IndexError):
        return None


# ------------------------------------------------------------------ sélecteurs
def _route_genre(report: dict, pid: str):
    """(valeur genre_r52 publiée, sélecteur) depuis le run-report committé."""
    if pid in ("moderne", "film", "voix", "classique"):
        v = (report["pieces"][pid].get("plan_parameters") or {}).get("genre_r52")
        return v, f"pieces.{pid}.plan_parameters.genre_r52"
    return (report.get("plan_parameters") or {}).get("genre_r52"), "plan_parameters.genre_r52"


def _route_bloc(report: dict, pid: str):
    """Bloc genre_r52_route publié quand la campagne le porte (samba/rock)."""
    if pid == "samba":
        return (report.get("mesures") or {}).get("genre_r52_route") or {}
    if pid == "rock":
        return (report.get("relecture") or {}).get("genre_r52_route") or {}
    if pid == "jazz-blues":
        return (report.get("analyse_midi") or {}).get("genre_route") or {}
    return {}


def _degre_suite(report: dict, pid: str) -> tuple[list[str], str]:
    if pid == "samba":
        return list(report["mesures"]["degres_suite"]), "run-report.mesures.degres_suite"
    if pid == "jazz-blues":
        return list(report["analyse_midi"]["suite_degrees"]), "run-report.analyse_midi.suite_degrees"
    if pid == "rock":
        return list(report["relecture"]["suite_degrees"]), "run-report.relecture.suite_degrees"
    return list(report["pieces"][pid]["metrics"]["suite_degres"]), \
        f"run-report.pieces.{pid}.metrics.suite_degres"


def _generic_body(report: dict, pid: str) -> tuple[float, str, dict]:
    """(part générique du corps, définition relue, détail publié)."""
    if pid == "samba":
        g = report["mesures"]["generic_unproven_corps"]
        return float(g["part"]), "corps sections thème-a/variation-b/retour-a (introduction exclue)", \
            {"generic": int(g["generic"]), "slots": int(g["slots"])}
    if pid == "jazz-blues":
        a = report["analyse_midi"]
        total = int(a["generic_unproven_total"])
        slots = int(a["generic_unproven_slots_total"])
        return total / slots, "generic_unproven_total/generic_unproven_slots_total", \
            {"generic": total, "slots": slots}
    if pid == "rock":
        g = report["relecture"]["generic_unproven"]
        return float(g["generic_share"]), "relecture.generic_unproven.generic_share", \
            {"generic": int(g["generic"]), "slots": int(g["slots"])}
    g = report["pieces"][pid]["generic_unproven"]
    return float(g["generic_share_hors_queue"]), \
        "corps hors queue de cadence citée (generic_body_hors_queue/body_slots_hors_queue)", \
        {"generic": int(g["generic_body_hors_queue"]), "slots": int(g["body_slots_hors_queue"]),
         "generic_total_brut": int(g["generic"]), "slots_total_brut": int(g["slots"])}


def _promu(report: dict, pid: str) -> bool:
    if pid == "samba":
        return report.get("statut_piece") == "promue"
    if pid in ("jazz-blues", "rock"):
        return bool(report.get("promotion", {}).get("promu"))
    return bool(report.get("pieces", {}).get(pid, {}).get("promue"))


def _rendu_mix(report: dict, pid: str) -> tuple[dict, str]:
    if pid == "samba":
        mix = report["rendu_timidity"]["mix"]
        return {"sha256_entree_midi": mix.get("sha256_entree_midi"),
                "moteur": report["rendu_timidity"].get("moteur"),
                "backend": report["rendu_timidity"].get("backend"),
                "mix_sha256_sortie": mix.get("sha256")}, \
            "rendu_timidity.mix.sha256_entree_midi"
    if pid == "jazz-blues":
        r = report["rendu"]
        return {"sha256_entree_midi": r.get("mix_sha256_entree_midi"),
                "moteur": r.get("moteur"), "backend": r.get("backend"),
                "mix_sha256_sortie": r.get("mix_sha256_sortie")}, \
            "rendu.mix_sha256_entree_midi"
    if pid == "rock":
        r = report["relecture"]["rendu"]
        return {"sha256_entree_midi": r.get("mix_sha256_entree_midi"),
                "moteur": r.get("moteur"), "backend": r.get("backend"),
                "mix_sha256_sortie": r.get("mix_sha256_sortie")}, \
            "relecture.rendu.mix_sha256_entree_midi"
    r = report["pieces"][pid]["rendu"]
    return {"sha256_entree_midi": r.get("mix_sha256_entree_midi"),
            "moteur": r.get("moteur"), "backend": r.get("backend"),
            "mix_sha256_sortie": r.get("mix_sha256_sortie")}, \
        f"pieces.{pid}.rendu.mix_sha256_entree_midi"


# ------------------------------------------------------------------ patterns
def mesure_samba(tracks: dict, report: dict) -> dict:
    drums = _notes_de(tracks, "drums")
    piano = _notes_de(tracks, "piano")
    touches = sorted({n for _t, n, _c in drums})
    on76 = [t for t, n, _c in drums if n == 76]
    present = total = 0
    detail_cycles = []
    for si, sec in enumerate(("S1", "S2", "S3", "S4")):
        cyc = CLAVE_PAR_SECTION[sec]
        if cyc is None:
            continue
        base_sec = si * SAMBA_MESURES_SECTION * MEAS
        for cm in (1, 3):
            total += 1
            start = base_sec + cm * MEAS
            ok = all(any(abs(o - (start + ct)) <= 1 for o in on76) for ct in cyc)
            present += int(ok)
            detail_cycles.append({"section": sec, "mesure_depart": cm, "present": ok})
    ratio_clave = present / total if total else 0.0
    par = _par_mesure(piano)
    sonnantes = 0
    ok_montuno = 0
    for meas in sorted(par):
        if meas % SAMBA_MESURES_SECTION == 0:
            continue  # silence mesure 0 par section
        sonnantes += 1
        hauteurs = [n for _t, n in par[meas]]
        cnt = Counter(hauteurs)
        if cnt and max(cnt.values()) >= 4 and len(cnt) >= 3:
            ok_montuno += 1
    ratio_montuno = ok_montuno / sonnantes if sonnantes else 0.0
    tous = sorted(t for tr in tracks.values() for t, _n, _c in tr["notes"])
    silences = {}
    for si, sec in enumerate(("S1", "S2", "S3", "S4")):
        b = si * SAMBA_MESURES_SECTION * MEAS
        silences[sec] = not any(b <= t < b + MEAS for t in tous)
    return {
        "clave": {"present": present, "total": total, "ratio": round(ratio_clave, 4),
                  "seuil": SEUIL_CLAVE, "au_dessus_seuil": ratio_clave >= SEUIL_CLAVE,
                  "cycles": detail_cycles, "touche_gm": 76},
        "montuno": {"mesures_sonnantes": sonnantes, "mesures_ok": ok_montuno,
                    "ratio": round(ratio_montuno, 4), "seuil": SEUIL_MONTUNO,
                    "au_dessus_seuil": ratio_montuno >= SEUIL_MONTUNO},
        "silences_mesure0_par_section": silences,
        "touches_batterie": touches,
        "pub": {"clave_ratio": report["mesures"]["clave"]["ratio"],
                "montuno_ratio": report["mesures"]["montuno"]["ratio"],
                "montuno_mesures_ok_publiees": report["mesures"]["montuno"].get("mesures_ok"),
                "touches_publiees": report["mesures"].get("touches_batterie")},
    }


def mesure_jazz(tracks: dict, report: dict) -> dict:
    bass = _notes_de(tracks, "double_bass")
    piano = _notes_de(tracks, "piano")
    violin = _notes_de(tracks, "violin")
    erreurs = []
    # grille : classes bass+piano+violin par mesure == dominante publiée
    # (les touches canal 9 ne portent aucune classe — définition campagne).
    grille_ok = 0
    for meas in range(JAZZ_MESURES):
        pcs = {(n % 12) for t, n, _c in bass + piano + violin
               if meas * MEAS <= t < (meas + 1) * MEAS}
        if pcs == GRILLE_BLUES_PCS[GRILLE_BLUES_SEQ[meas % 12]]:
            grille_ok += 1
    par_bass = _par_mesure(bass)
    walking_ok = 0
    bass_par_mesure = []
    for meas in range(JAZZ_MESURES):
        notes = sorted(par_bass.get(meas, []))
        bass_par_mesure.append([n for _t, n in notes])
        offs = [t - meas * MEAS for t, _n in notes]
        if len(notes) == 4 and offs == [0, 480, 960, 1440]:
            walking_ok += 1
    par_piano = _par_mesure(piano)
    comping_notes = 0
    comping_sur_temps = 0
    for meas in range(JAZZ_MESURES):
        for t, _n in par_piano.get(meas, []):
            off = t - meas * MEAS
            if off in (800, 1760):
                comping_notes += 1
            if off in (0, 480, 960, 1440):
                comping_sur_temps += 1
    ons = sorted({t for t, _n, _c in piano})
    swing_deplaces = sum(1 for t in ons if t % 480 == 320)
    # concordance walking publié : pitches par mesure relus == publiés
    walking_pub = report["analyse_midi"].get("walking_publiees") or []
    walking_concordant = walking_pub == bass_par_mesure
    approches_pub = (report["analyse_midi"].get("approches") or {}).get("publiees") or []
    approches_ok = len(approches_pub) == JAZZ_MESURES and all(
        a.get("approach_pitch") == bass_par_mesure[i][-1]
        and a.get("pitches") == bass_par_mesure[i]
        for i, a in enumerate(approches_pub))
    # AABA : première hauteur violon par mesure, S1 = S4 != S2, S3 pont distinct
    def firsts(lo, hi):
        par_v = _par_meas_sorted(violin)
        return [par_v[m][0][1] if par_v.get(m) else None for m in range(lo, hi)]
    motif = report["analyse_midi"].get("motif") or {}
    s1, s2, s3, s4 = firsts(0, 12), firsts(12, 24), firsts(24, 36), firsts(36, 48)
    if grille_ok != JAZZ_MESURES:
        erreurs.append(f"GRILLE_BLUES: {grille_ok}/{JAZZ_MESURES} mesures == grille publiée")
    if walking_ok != JAZZ_MESURES:
        erreurs.append(f"WALKING: {walking_ok}/{JAZZ_MESURES} mesures à 4 temps")
    if comping_sur_temps:
        erreurs.append(f"COMPING_SUR_TEMPS: {comping_sur_temps} attaques sur pulsation")
    if not walking_concordant:
        erreurs.append("WALKING_PUBLIE_DIVERGENT: pitches relus par mesure != walking_publiees")
    if not approches_ok:
        erreurs.append("APPROCHES_PUBLIEES_DIVERGENTES: approches relues != publiées")
    return {
        "grille": {"mesures_conformes": grille_ok, "total": JAZZ_MESURES,
                   "classes": GRILLE_BLUES_LABELS,
                   "sequence_une_grille": [GRILLE_BLUES_LABELS[i] for i in GRILLE_BLUES_SEQ]},
        "walking": {"notes": len(bass), "mesures_4_temps": walking_ok, "total": JAZZ_MESURES,
                    "couverture": round(walking_ok / JAZZ_MESURES, 4) if bass else 0.0,
                    "concordant_publie": walking_concordant,
                    "approches_concordantes": approches_ok,
                    "approches_publiees": len(approches_pub)},
        "comping": {"notes_hors_temps_deplaces_swing": comping_notes,
                    "onsets_distincts_deplaces": swing_deplaces,
                    "attaques_sur_temps": comping_sur_temps,
                    "publie_onsets_distincts": (report["analyse_midi"].get("comping") or {}).get("onsets_distincts")},
        "swing": {"onsets_deplaces_320_par_paq": swing_deplaces,
                  "medianes_publiees_par_section":
                      (report["analyse_midi"].get("swing") or {}).get("medianes_par_section"),
                  "declare": (report["analyse_midi"].get("swing") or {}).get("declared")},
        "motif": {"s1": s1, "s2": s2, "s3": s3, "s4": s4,
                  "s1_egal_s4": s1 == s4, "s2_distinct": s2 != s1, "s3_distinct": s3 != s1 and s3 != s2,
                  "concordant_publie": (motif.get("theme_soprano") == s1
                                        and motif.get("retour_soprano") == s4
                                        and motif.get("improvisation_soprano") == s2
                                        and motif.get("pont_soprano") == s3)},
        "erreurs_relues": erreurs,
    }


def _par_meas_sorted(notes):
    by = _par_mesure(notes)
    return {m: sorted(v) for m, v in by.items()}


def mesure_rock(tracks: dict, report: dict) -> dict:
    guitar = _notes_de(tracks, "guitar")
    bass = _notes_de(tracks, "double_bass")
    par_g = _par_meas_sorted(guitar)
    # concordance occurrence par occurrence : chaque occurrence publiée est
    # une ligne de voix (48 = 16 mesures × 3 lignes octave) ; la hauteur
    # publiée doit se trouver dans le groupe d'onset correspondant du MIDI.
    occ_pub = report["relecture"]["riff"].get("occurrences_publiees") or []
    riff_ok = 0
    riff_mesures = set()
    riff_patrons_relus = set()
    for occ in occ_pub:
        meas = _slot_mesure(str(occ.get("slot_id") or ""))
        if meas is None:
            continue
        par_tick: dict[int, list[int]] = {}
        for t, n in par_g.get(meas, []):
            par_tick.setdefault(t, []).append(n)
        groupes = [par_tick[t] for t in sorted(par_tick)]
        pitches = list(occ.get("pitches") or [])
        riff_patrons_relus.add(str(occ.get("pattern")))
        if len(groupes) >= len(pitches) and all(
                pitches[i] in groupes[i] for i in range(len(pitches))):
            riff_ok += 1
            riff_mesures.add(meas)
    ratio_riff = len(riff_mesures) / 20
    # basse pontée : 8 onsets/mesure (croches), 2 hauteurs {r, r+12}
    par_b = _par_meas_sorted(bass)
    bass_ok = 0
    for meas in range(1, 20):
        notes = par_b.get(meas, [])
        offs = sorted(t - meas * MEAS for t, _n in notes)
        hauteurs = {n for _t, n in notes}
        if offs == [0, 240, 480, 720, 960, 1200, 1440, 1680] and len(hauteurs) == 2 \
                and (max(hauteurs) - min(hauteurs)) == 12:
            bass_ok += 1
    bass_pub = report["relecture"]["basse"].get("occurrences_publiees") or []
    bass_concordant = 0
    for occ in bass_pub:
        meas = _slot_mesure(str(occ.get("slot_id") or ""))
        if meas is None:
            continue
        relues = [n for _t, n in par_b.get(meas, [])]
        if relues == list(occ.get("pitches") or []):
            bass_concordant += 1
    riff_pub = report["relecture"]["riff"]
    return {
        "riff": {"occurrences_concordantes": riff_ok, "occurrences_publiees": len(occ_pub),
                 "mesures_couvertes": len(riff_mesures), "total": 20,
                 "ratio": round(ratio_riff, 4), "seuil": SEUIL_RIFF,
                 "au_dessous_seuil": ratio_riff < SEUIL_RIFF,
                 "au_dessus_seuil": ratio_riff >= SEUIL_RIFF,
                 "patrons_publies_relus": sorted(riff_patrons_relus),
                 "ratio_publie": riff_pub.get("ratio_mesures_couvertes"),
                 "patrons_publies": riff_pub.get("patrons")},
        "basse_pontee": {"mesures_ok": bass_ok, "total_sonnantes": 19,
                         "occurrences_concordantes": bass_concordant,
                         "occurrences_publiees": len(bass_pub)},
        "gabarit_publie": report["relecture"].get("cles_sections"),
    }


def mesure_moderne(tracks: dict, report: dict, midi_bytes: bytes) -> dict:
    v = report["pieces"]["moderne"]
    lo, hi = (v.get("midi_detail") or {}).get("solo_span_ticks") or [45600, 60960]
    counts = {}
    for name, tr in tracks.items():
        counts[name] = sum(1 for t, _n, _c in tr["notes"] if lo <= t < hi)
    solo_ok = counts.get("flute_1", 0) > 0 and all(
        counts.get(n, 0) == 0 for n in ("drums_1", "guitar_1", "piano_1"))
    pub_counts = (v.get("midi_detail") or {}).get("solo_counts") or {}
    concordant = all(counts.get(k) == val for k, val in pub_counts.items())
    sigs = [(t, n, d) for t, n, d in _signatures_piste0(midi_bytes) if (n, d) != (4, 4)]
    gabarit = [s.get("nom_gabarit") for s in v.get("relecture_sections") or []]
    return {
        "solo_flute_seul": {"evenements_par_partie_span": counts, "verifie_relu": solo_ok,
                            "concordant_publie": concordant, "span_ticks": [lo, hi]},
        "forme_chanson_publiee": gabarit,
        "signatures_metriques_non_44_releues": sigs,
    }


def mesure_film(tracks: dict, report: dict) -> dict:
    v = report["pieces"]["film"]
    pts = (v.get("midi_detail") or {}).get("sync_points") or []
    resultats = []
    for pt in pts:
        nom = pt.get("pupitre") or ""
        notes = _notes_de(tracks, str(nom).replace("_1", "")) \
            if _notes_de(tracks, str(nom).replace("_1", "")) else \
            [n for trk in tracks.values() for n in trk["notes"]
             if any(nm == nom for nm in tracks if tracks[nm] is trk)]
        # _notes_de par sous-chaîne suffit pour violin/cello/piano ; raffiner
        # par nom exact quand la piste existe.
        if nom in tracks:
            notes = tracks[nom]["notes"]
        present = any(t == int(pt.get("tick", -1)) for t, _n, _c in notes)
        resultats.append({"nom": pt.get("nom"), "tick": pt.get("tick"), "pupitre": nom,
                          "onset_pupitre_relu": present})
    programmes = {}
    for name, tr in tracks.items():
        programmes[name] = [p for p, _c in tr["programmes"]]
    progs_distincts = sorted({g[0] for g in programmes.values() if g})
    return {
        "sync_points": resultats,
        "sync_ok": sum(1 for r in resultats if r["onset_pupitre_relu"]),
        "sync_total": len(resultats),
        "programmes_par_piste": programmes,
        "programmes_distincts": progs_distincts,
    }


def mesure_voix(tracks: dict, report: dict) -> dict:
    v = report["pieces"]["voix"]
    bornes_pub = (v.get("r52_spec") or {}).get("tessitures_publiees") or {}
    tess = {}
    for name, tr in tracks.items():
        if "voice_" not in name:
            continue
        pitches = [n for _t, n, _c in tr["notes"]]
        b = bornes_pub.get(name) or {}
        # bornes publiées au spec : listes [min,max] (r52) ou dict selon campagne
        if isinstance(b, (list, tuple)) and len(b) == 2:
            lo, hi = b[0], b[1]
        elif isinstance(b, dict):
            bornes = b.get("bornes") or [b.get("min"), b.get("max")]
            lo, hi = bornes[0], bornes[1]
        else:
            lo = hi = None
        dans = bool(pitches) and (lo is None or min(pitches) >= lo) \
            and (hi is None or max(pitches) <= hi)
        tess[name] = {"n_relu": len(pitches),
                      "min_relu": min(pitches) if pitches else None,
                      "max_relu": max(pitches) if pitches else None,
                      "bornes_publiees": [lo, hi], "dans_bornes": dans}
    resp_pub = (v.get("midi_detail") or {}).get("respirations") or []
    resp = []
    for r in resp_pub:
        span = r.get("span_ticks") or [0, 0]
        partie = str(r.get("partie") or "")
        notes = tracks.get(f"{partie}_1", {}).get("notes") or _notes_de(tracks, partie)
        dans_span = sum(1 for t, _n, _c in notes if span[0] <= t < span[1])
        resp.append({"partie": partie, "span_ticks": span,
                     "notes_dans_span_relu": dans_span, "silence_relu": dans_span == 0})
    relais_pub = (v.get("midi_detail") or {}).get("relais_par_section") or {}
    relais = {}
    for sec, bloc in relais_pub.items():
        lo, hi = bloc.get("span_ticks") or [0, 0]
        counts = {}
        for name in tracks:
            if "voice_" in name:
                counts[name] = sum(1 for t, _n, _c in tracks[name]["notes"] if lo <= t < hi)
        actives_ok = all(counts.get(a, 0) > 0 for a in bloc.get("actives_attendues") or [])
        tacites_ok = all(counts.get(a, 0) == 0 for a in bloc.get("tacites_attendues") or [])
        relais[sec] = {"counts_relus": counts, "actives_ok": actives_ok,
                       "tacites_ok": tacites_ok,
                       "concordant_publie": counts == (bloc.get("counts") or {})}
    return {"tessitures": tess, "respirations": resp, "relais_par_section": relais}


def mesure_classique(tracks: dict, report: dict, midi_bytes: bytes) -> dict:
    v = report["pieces"]["classique"]
    violin = _notes_de(tracks, "violin")
    seq1 = [n for t, n, _c in sorted(violin) if t < 8 * MEAS]
    seqR = [n for t, n, _c in sorted(violin) if 32 * MEAS <= t < 40 * MEAS]
    n_comp = min(len(seq1), len(seqR))
    frac = (sum(1 for a, b in zip(seq1[:n_comp], seqR[:n_comp]) if a == b) / n_comp
            if n_comp else 0.0)
    seuil = (report.get("budgets_publies") or {}).get("seuil_reprise_theme1_violin") \
        or SEUIL_REPRISE_CLASSIQUE
    md = v.get("midi_detail") or {}
    concordant = (md.get("theme1_violin") == seq1 and md.get("reprise_violin") == seqR
                  and abs(float(md.get("reprise_fraction_egale", -1)) - frac) < 1e-9)
    gabarit = [s.get("nom_gabarit") for s in v.get("relecture_sections") or []]
    suite = v.get("metrics", {}).get("suite_degres") or []

    def pcs_meas(meas):
        s = set()
        for tr in tracks.values():
            for t, n, _c in tr["notes"]:
                if meas * MEAS <= t < (meas + 1) * MEAS:
                    s.add(n % 12)
        return sorted(s)
    return {
        "forme_publiee": gabarit,
        "reprise_theme1": {"fraction_egale_relu": round(frac, 4), "seuil_publie": seuil,
                           "notes_comparees": n_comp, "au_dessus_seuil": frac >= float(seuil),
                           "concordant_publie": concordant},
        "suite_queue": suite[-3:] if suite else [],
        "fin_theme2_label": suite[15] if len(suite) > 15 else None,
        "classes_mesure_15": pcs_meas(15),
        "signatures_non_44": [(t, n, d) for t, n, d in _signatures_piste0(midi_bytes)
                              if (n, d) != (4, 4)],
    }


MESURE_PAR_PIECE = {
    "samba": lambda tr, rep, mb: mesure_samba(tr, rep),
    "jazz-blues": lambda tr, rep, mb: mesure_jazz(tr, rep),
    "rock": lambda tr, rep, mb: mesure_rock(tr, rep),
    "moderne": mesure_moderne,
    "film": lambda tr, rep, mb: mesure_film(tr, rep),
    "voix": lambda tr, rep, mb: mesure_voix(tr, rep),
    "classique": mesure_classique,
}

PROMUES_ATTENDUES = {"jazz-blues", "rock", "moderne", "film", "voix", "classique"}


# ------------------------------------------------------------------ contrôles
def check_reconnaissance(pid: str, st: dict, ctx: dict) -> list[str]:
    """Reconnaissance préalable : profil validé routé avant génération."""
    errs = []
    info = PIECES[pid]
    route = st.get("genre_route")
    sel = st.get("genre_route_selecteur")
    from anamu.composition_plan import (
        GENRE_R52_ALIASES, GENRE_R52_PROFILES, _genre_r52_problem)
    if route is None or (isinstance(route, str) and route.strip().lower() in ("", "none")):
        errs.append(f"RECONNAISSANCE_ABSENTE: {pid} genre_r52={route!r} ({sel}) — "
                    "aucun profil/classifieur validé, génération sans reconnaissance")
        return errs
    problem = _genre_r52_problem(route)
    if problem:
        errs.append(f"STYLE_NON_IDENTIFIABLE_REFUSE: {pid} genre_r52={route!r} ({sel}) : {problem}")
        return errs
    kind = GENRE_R52_ALIASES.get(str(route).strip().lower())
    if kind is None or kind not in GENRE_R52_PROFILES:
        errs.append(f"PROFIL_ABSENT: {pid} genre_r52={route!r} normalisé {kind!r} hors profils validés")
        return errs
    if kind != info["kind"]:
        errs.append(f"GENRE_ROUTE_DIVERGENT: {pid} genre_r52={route!r} -> {kind} "
                    f"!= attendu {info['kind']}")
    # profil publié dans l'étude de style + taux du classifieur publiés
    profils_genres = ctx.get("profils_genres") or []
    if info["genre"] not in profils_genres:
        errs.append(f"PROFIL_STYLE_ABSENT: {pid} genre classifieur {info['genre']!r} "
                    "absent de profils.json r52-style-study")
    taux = (ctx.get("scores") or {}).get("taux_par_genre") or {}
    if info["genre"] not in taux:
        errs.append(f"CLASSEUR_SANS_TAUX_PUBLIE: {pid} genre {info['genre']!r} "
                    "absent des taux publiés scores-temoins.json")
    # bloc route publié : profil_reconnu doit être vrai quand il est porté
    bloc = _route_bloc(st["report"], pid)
    if bloc:
        if not bloc.get("profil_reconnu", True):
            errs.append(f"PROFIL_RECONNU_FAUX: {pid} bloc genre_r52_route.profil_reconnu="
                        f"{bloc.get('profil_reconnu')!r}")
        if bloc.get("genre") and GENRE_R52_ALIASES.get(str(bloc["genre"]).lower()) != kind:
            errs.append(f"ROUTE_BLOC_DIVERGENTE: {pid} bloc.genre={bloc.get('genre')!r} != {kind}")
    return errs


def check_batterie(pid: str, tracks: dict) -> tuple[list[str], dict]:
    errs = []
    drums = _notes_de(tracks, "drums")
    if not drums and BATTERIE_EXIGEE.get(pid):
        return [f"BATTERIE_ABSENTE: {pid} piste drums canal 9 introuvable alors que la pièce publiée en a une"], \
            {"touches": [], "canaux": []}
    touches = sorted({n for _t, n, _c in drums})
    canaux = sorted({c for _t, _n, c in drums})
    exig = BATTERIE_EXIGEE.get(pid, set())
    if drums:
        if canaux != [9]:
            errs.append(f"BATTERIE_HORS_CANAL9: {pid} canaux={canaux}")
        if len(touches) < 2:
            errs.append(f"BATTERIE_UNE_SEULE_TOUCHE: {pid} touche unique {touches}")
        manq = sorted(exig - set(touches))
        if manq:
            errs.append(f"BATTERIE_TOUCHES_MANQUANTES: {pid} manquent {manq} (publié {sorted(exig)})")
        for name, tr in tracks.items():
            if "drums" not in name.lower():
                for prog, ch in tr["programmes"]:
                    if ch == 9:
                        errs.append(f"CANAL9_MELODIQUE_PROGRAMME: {pid}/{name} programme {prog} canal 9")
    return errs, {"touches": touches, "canaux": canaux, "exigees": sorted(exig)}


def check_patterns(pid: str, mes: dict, report: dict) -> list[str]:
    errs: list[str] = []
    if pid == "samba":
        if not mes["clave"]["au_dessus_seuil"]:
            errs.append(f"PATTERN_ABSENT_CLAVE: samba ratio clave {mes['clave']['ratio']} < seuil {SEUIL_CLAVE} ({mes['clave']['present']}/{mes['clave']['total']} cycles relus)")
        if not mes["montuno"]["au_dessus_seuil"]:
            errs.append(f"PATTERN_ABSENT_MONTUNO: samba ratio montuno relu {mes['montuno']['ratio']} < seuil {SEUIL_MONTUNO}")
        for sec, sans in mes["silences_mesure0_par_section"].items():
            if not sans:
                errs.append(f"SILENCE_ABSENT_SAMBA: {sec} mesure 0 non silencieuse")
        pub = mes["pub"]
        if pub["clave_ratio"] != mes["clave"]["ratio"]:
            errs.append(f"CLAVE_PUBLIE_DIVERGENT: relu {mes['clave']['ratio']} != publié {pub['clave_ratio']}")
        if pub["montuno_ratio"] != mes["montuno"]["ratio"]:
            errs.append(f"MONTUNO_PUBLIE_DIVERGENT: relu {mes['montuno']['ratio']} != publié {pub['montuno_ratio']}")
        if pub["touches_publiees"] is not None and pub["touches_publiees"] != mes["touches_batterie"]:
            errs.append(f"TOUCHES_PUBLIEES_DIVERGENTES: relues {mes['touches_batterie']} != publiées {pub['touches_publiees']}")
    elif pid == "jazz-blues":
        if mes["grille"]["mesures_conformes"] != JAZZ_MESURES:
            errs.append(f"PATTERN_ABSENT_GRILLE: jazz grille {mes['grille']['mesures_conformes']}/{JAZZ_MESURES} mesures conformes (I7/IV7/V7)")
        if mes["walking"]["mesures_4_temps"] != JAZZ_MESURES:
            errs.append(f"PATTERN_ABSENT_WALKING: jazz walking {mes['walking']['mesures_4_temps']}/{JAZZ_MESURES} mesures à 4 temps")
        if mes["comping"]["attaques_sur_temps"] or mes["comping"]["onsets_distincts_deplaces"] != 2 * JAZZ_MESURES:
            errs.append(f"PATTERN_ABSENT_COMPING: jazz comping onsets déplacés {mes['comping']['onsets_distincts_deplaces']} (!= {2 * JAZZ_MESURES}) ou attaques sur temps {mes['comping']['attaques_sur_temps']}")
        med = mes["swing"]["medianes_publiees_par_section"] or {}
        if not med or any(v != "2/1" for v in med.values()):
            errs.append(f"PATTERN_ABSENT_SWING: jazz swing médianes publiées {med} != 2/1 par section")
        if not mes["motif"]["s1_egal_s4"] or not mes["motif"]["s2_distinct"] or not mes["motif"]["s3_distinct"]:
            errs.append("MOTIF_AABA_NON_EXACT: jazz S1!=S4 ou S2/S3 non distincts (violin relu)")
        errs += [f"[jazz-blues] {e}" for e in mes["erreurs_relues"]]
        if not mes["motif"]["concordant_publie"]:
            errs.append("MOTIF_PUBLIE_DIVERGENT: séquences violon relues != motif publié")
    elif pid == "rock":
        r = mes["riff"]
        if not r["au_dessus_seuil"]:
            errs.append(f"PATTERN_ABSENT_RIFF: rock riff ratio {r['ratio']} < seuil {SEUIL_RIFF} ({r['mesures_couvertes']}/20 mesures concordantes)")
        if r["ratio_publie"] is not None and r["ratio_publie"] != r["ratio"]:
            errs.append(f"RIFF_PUBLIE_DIVERGENT: relu {r['ratio']} != publié {r['ratio_publie']}")
        if r["occurrences_concordantes"] != r["occurrences_publiees"]:
            errs.append(f"RIFF_OCCURRENCES_DIVERGENTES: {r['occurrences_concordantes']}/{r['occurrences_publiees']} occurrences concordantes au MIDI")
        patrons_attendus = {"riff", "riff_augmentation", "riff_fragmentation", "riff_transposition"}
        if set(r["patrons_publies"] or []) != patrons_attendus:
            errs.append(f"RIFF_VARIATIONS_ABSENTES: patrons publiés {r['patrons_publies']}")
        if mes["basse_pontee"]["mesures_ok"] != 19:
            errs.append(f"BASSE_PONTEE_INCOMPLETE: rock {mes['basse_pontee']['mesures_ok']}/19 mesures basse pontée relues")
        if mes["basse_pontee"]["occurrences_concordantes"] != mes["basse_pontee"]["occurrences_publiees"]:
            errs.append(f"BASSE_PUBLIE_DIVERGENTE: {mes['basse_pontee']['occurrences_concordantes']}/{mes['basse_pontee']['occurrences_publiees']} occurrences concordantes")
        if mes["gabarit_publie"] != ["intro", "couplet", "refrain", "bridge", "refrain"]:
            errs.append(f"STRUCTURE_ROCK_DIVERGENTE: {mes['gabarit_publie']}")
    elif pid == "moderne":
        solo = mes["solo_flute_seul"]
        if not solo["verifie_relu"]:
            errs.append(f"SOLO_ABSENT_MODERNE: span solo non flûte seule {solo['evenements_par_partie_span']}")
        if not solo["concordant_publie"]:
            errs.append("SOLO_COUNTS_PUBLIE_DIVERGENT: comptes relus != solo_counts publiés")
        if mes["forme_chanson_publiee"] != ["intro", "couplet", "refrain", "bridge", "refrain"]:
            errs.append(f"FORME_MODERNE_DIVERGENTE: {mes['forme_chanson_publiee']}")
        if not mes["signatures_metriques_non_44_releues"]:
            errs.append("SIGNATURE_3_4_ABSENTE_MODERNE: aucune signature 3/4 relue piste 0")
    elif pid == "film":
        if mes["sync_ok"] != mes["sync_total"] or mes["sync_total"] != 7:
            errs.append(f"SYNC_FILM_INCOMPLETE: {mes['sync_ok']}/{mes['sync_total']} points de synchro relus (7 publiés)")
        if mes["programmes_distincts"] != [0, 40, 42]:
            errs.append(f"PROGRAMMES_FILM_DIVERGENTS: relus {mes['programmes_distincts']} != [0, 40, 42] publiés")
    elif pid == "voix":
        for name, t in mes["tessitures"].items():
            if not t["dans_bornes"]:
                errs.append(f"TESSITURE_HORS_BORNES: voix {name} [{t['min_relu']},{t['max_relu']}] hors {t['bornes_publiees']}")
        if {t["bornes_publiees"][0] for t in mes["tessitures"].values()} == {None}:
            errs.append("TESSITURES_SANS_BORNES_PUBLIEES: voix bornes illisibles au spec")
        if len(mes["respirations"]) != 4 or not all(r["silence_relu"] for r in mes["respirations"]):
            errs.append(f"RESPIRATIONS_VOIX_INCOMPLETES: {mes['respirations']}")
        for sec, rel in mes["relais_par_section"].items():
            if not (rel["actives_ok"] and rel["tacites_ok"]):
                errs.append(f"RELAIS_VOIX_DIVERGENT: {sec} counts {rel['counts_relus']}")
    elif pid == "classique":
        if mes["forme_publiee"] != ["exposition", "developpement", "reexposition"]:
            errs.append(f"FORME_CLASSIQUE_DIVERGENTE: {mes['forme_publiee']}")
        rep = mes["reprise_theme1"]
        if not rep["au_dessus_seuil"]:
            errs.append(f"REPRISE_THEME1_SOUSS_SEUIL: fraction {rep['fraction_egale_relu']} < seuil publié {rep['seuil_publie']}")
        if not rep["concordant_publie"]:
            errs.append("REPRISE_PUBLIE_DIVERGENTE: séquences violon relues != midi_detail publié")
        if mes["suite_queue"] != ["ii", "V", "I"]:
            errs.append(f"QUEUE_DE_CADENCE_ABSENTE: classique suite se termine {mes['suite_queue']}")
        if mes["fin_theme2_label"] != "V":
            errs.append(f"FIN_THEME2_SANS_DOMINANTE: label[15]={mes['fin_theme2_label']}")
    return errs


def check_wav(pid: str, report: dict, info: dict) -> list[str]:
    errs = []
    midi_path = info["midi"]
    wav_path = info["wav"]
    if not midi_path.is_file():
        return [f"MIDI_ABSENT: {pid} {midi_path}"]
    if not wav_path.is_file():
        errs.append(f"WAV_ABSENT: {pid} {wav_path} (pièce sans mix committé)")
        return errs
    if wav_path.stat().st_size <= 1024:
        errs.append(f"WAV_VIDE: {pid} {wav_path.stat().st_size} octets")
    midi_sha = _sha256(midi_path.read_bytes())
    wav_sha = _sha256(wav_path.read_bytes())
    mix, sel = _rendu_mix(report, pid)
    if mix.get("sha256_entree_midi") != midi_sha:
        errs.append(f"WAV_SANS_SHA_MIDI: {pid} sha entrée publiée {str(mix.get('sha256_entree_midi'))[:12]}… != MIDI committé {midi_sha[:12]}… ({sel})")
    if mix.get("mix_sha256_sortie") and mix["mix_sha256_sortie"] != wav_sha:
        errs.append(f"WAV_SHA_SORTIE_DIVERGENT: {pid} publié {mix['mix_sha256_sortie'][:12]}… != WAV committé {wav_sha[:12]}…")
    if mix.get("backend") != "midi-reel" or not str(mix.get("moteur") or "").startswith("midi-reel"):
        errs.append(f"RENDU_NON_REEL: {pid} backend={mix.get('backend')!r} moteur={mix.get('moteur')!r}")
    return errs


def _skeleton_sim(a: list[str], b: list[str]) -> tuple[float, float, float]:
    n = min(len(a), len(b))
    trunc = sum(x == y for x, y in zip(a, b)) / n if n else 0.0

    def rel(x, y):
        if not x or not y:
            return 0.0
        m = len(y)
        eq = 0
        for i, v in enumerate(x):
            j = round(i * (m - 1) / (len(x) - 1)) if len(x) > 1 else 0
            eq += int(v == y[j])
        return eq / len(x)

    return round(trunc, 4), round(max(rel(a, b), rel(b, a)), 4), \
        round(difflib.SequenceMatcher(None, a, b).ratio(), 4)


def _classification_sortie(midi_rel: str) -> dict:
    """Classifieur r52 relu sur le MIDI committé (confrontation publiée)."""
    from r52_style_classifier import _measure, classify
    traits, meta = _measure(midi_rel, "gm1")
    v = classify(traits, meta)
    return {
        "verdict_genre": v.get("verdict_genre"),
        "refus": v.get("refus"),
        "motif_refus": v.get("motif_refus"),
        "confidence": v.get("confidence"),
        "notes": meta.get("notes"),
        "canal9_touches": meta.get("canal9_touches"),
        "scores_par_genre": {g: s["score_borne"] for g, s in v["scores_par_genre"].items()},
    }


def _load_state() -> dict:
    profils = json.loads((EX / "r52-style-study" / "profils.json").read_text(encoding="utf-8"))
    scores = json.loads((EX / "r52-style-study" / "scores-temoins.json").read_text(encoding="utf-8"))
    bench_avant = json.loads((EX / "r52-benchmark-avant-contenu.json").read_text(encoding="utf-8"))
    genres_profils = profils.get("genres") or {}
    profils_genres = sorted(g.get("genre") for g in genres_profils) \
        if isinstance(genres_profils, list) else sorted(genres_profils)
    ctx = {
        "profils_genres": profils_genres,
        "scores": scores,
        "bench_avant": bench_avant,
    }
    state = {"ctx": ctx, "pieces": {}, "suites": {}}
    for pid, info in PIECES.items():
        report = json.loads(info["report"].read_text(encoding="utf-8"))
        midi_bytes = info["midi"].read_bytes()
        mf, tracks = _tracks_by_name(midi_bytes)
        mes = MESURE_PAR_PIECE[pid](tracks, report, midi_bytes)
        suite, sel_suite = _degre_suite(report, pid)
        part_gen, def_gen, det_gen = _generic_body(report, pid)
        route, sel_route = _route_genre(report, pid)
        midi_rel = str(info["midi"].relative_to(REPO))
        state["pieces"][pid] = {
            "info": info, "report": report, "tracks": tracks, "mf": mf,
            "mesures": mes, "suite": suite, "suite_selecteur": sel_suite,
            "generic_share": part_gen, "generic_def": def_gen, "generic_detail": det_gen,
            "promu": _promu(report, pid),
            "genre_route": route, "genre_route_selecteur": sel_route,
            "classification_sortie": _classification_sortie(midi_rel),
            "midi_sha256": _sha256(midi_bytes),
            "wav_sha256": _sha256(info["wav"].read_bytes()) if info["wav"].is_file() else None,
        }
        state["suites"][pid] = suite
    state["promotion_usage_text"] = (EX / "r52-promotion-usage.md").read_text(encoding="utf-8")
    return state


def _promotion_usage_rows(text: str) -> list[list[str]]:
    """Lignes-tableau du §1 du document de clôture (fragment + mesure + unité)."""
    rows, in_s1 = [], False
    for line in text.splitlines():
        if line.startswith("## 1."):
            in_s1 = True
        elif line.startswith("## 2."):
            in_s1 = False
        if in_s1 and line.startswith("|") and ".md" in line:
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def promotion_usage_errors(text: str) -> list[str]:
    """Rouge PROMOTION_SANS_PREUVE si une ligne §1 cite sans preuve complète.

    Exige par ligne : ≥4 cellules, fragment = chemin `.md` existant au
    dépôt + au moins un heading « … » retrouvé (espaces normalisés) dans
    un fichier cité, mesure publiée non vide, unité d'accueil non vide
    et distincte d'un renvoi (« idem »/« — »).
    """
    import re as _re
    errs: list[str] = []
    if "## 1." not in text:
        return ["PROMOTION_SANS_PREUVE: section §1 absente de r52-promotion-usage.md relu par la porte"]
    rows = _promotion_usage_rows(text)
    if not rows:
        errs.append("PROMOTION_SANS_PREUVE: aucune ligne §1 avec fragment dans r52-promotion-usage.md relu")
    cache: dict[str, str] = {}
    for i, r in enumerate(rows, 1):
        label = r[0][:60] if r else f"ligne {i}"
        if len(r) < 4:
            errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) {len(r)} cellules < 4 (fragment/mesure/unité manquants)")
            continue
        frag, mesure, unite = r[1], r[2], r[3]
        paths = _re.findall(r"`([^`]+\.md)`", frag)
        heads = _re.findall(r"«([^»]+)»", frag)
        if not paths:
            errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) fragment sans chemin .md exact")
        if not heads:
            errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) fragment sans heading « … »")
        for p in paths:
            if not (REPO / p).is_file():
                errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) fragment absent au dépôt : {p}")
        for h in heads:
            hn = " ".join(h.split())
            found = False
            for p in paths:
                if p not in cache and (REPO / p).is_file():
                    cache[p] = " ".join((REPO / p).read_text(encoding="utf-8", errors="ignore").split())
                if hn in cache.get(p, ""):
                    found = True
                    break
            if not found:
                errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) heading introuvable dans le fragment cité : {h[:60]!r}")
        if not mesure or mesure in ("—", "-"):
            errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) mesure relue manquante")
        if not unite or unite in ("—", "-", "idem"):
            errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) unité d'accueil manquante")
    return errs


def evaluate(state: dict | None = None) -> tuple[list[str], dict]:
    errors: list[str] = []
    out: dict = {"pieces": {}, "squelette": {}, "comparaison_benchmark": {}}
    if state is None:
        state = _load_state()
    ctx = state["ctx"]
    promo_text = state.get("promotion_usage_text")
    if promo_text is None:
        promo_text = (EX / "r52-promotion-usage.md").read_text(encoding="utf-8")
    promo_errs = promotion_usage_errors(promo_text)
    errors += promo_errs
    out["promotion_usage"] = {
        "document": "analysis/examples/r52-promotion-usage.md",
        "lignes_section1": len(_promotion_usage_rows(promo_text)),
        "erreurs_relues": promo_errs,
    }
    for pid, st in state["pieces"].items():
        errors += [f"[{pid}] {e}" for e in check_reconnaissance(pid, st, ctx)]
        errors += [f"[{pid}] {e}" for e in check_patterns(pid, st["mesures"], st["report"])]
        berr, bdet = check_batterie(pid, st["tracks"])
        errors += [f"[{pid}] {e}" for e in berr]
        errors += [f"[{pid}] {e}" for e in check_wav(pid, st["report"], st["info"])]
        if st["generic_share"] > SEUIL_GENERIQUE:
            errors.append(f"[{pid}] GENERIQUE_SUPERIEUR_SEUIL: generic_unproven "
                          f"{st['generic_share']:.4f} > {SEUIL_GENERIQUE} ({st['generic_detail']})")
        if pid in PROMUES_ATTENDUES and not st["promu"]:
            errors.append(f"[{pid}] PIECE_ATTENDUE_PROMUE_ABSENTE: pièce publiée promue absente du run-report")
        mix, sel_mix = _rendu_mix(st["report"], pid)
        cs = st.get("classification_sortie") or {}
        expected_cls = PIECES[pid]["genre"]
        ecart_cls = None
        if cs.get("verdict_genre") != expected_cls:
            ecart_cls = (f"classifieur de sortie : verdict={cs.get('verdict_genre')!r} "
                         f"refus={cs.get('refus')!r} motif={cs.get('motif_refus')!r} "
                         f"(genre routé attendu {expected_cls!r}) — divergence nommée, "
                         "promotion sur profil préalable + patterns relus, pas sur ce verdict")
        out["pieces"][pid] = {
            "genre": PIECES[pid]["genre"], "genre_route_kind": PIECES[pid]["kind"],
            "genre_r52_publie": st.get("genre_route"),
            "genre_r52_selecteur": st.get("genre_route_selecteur"),
            "promu": st["promu"],
            "statut": ("promue" if st["promu"] else "tentative_non_promue"),
            "midi": str(st["info"]["midi"].relative_to(REPO)),
            "midi_sha256": st["midi_sha256"],
            "wav": str(st["info"]["wav"].relative_to(REPO)),
            "wav_sha256": st["wav_sha256"],
            "mix_sha_entree_publiee": mix.get("sha256_entree_midi"),
            "mix_sha_selecteur": sel_mix,
            "suite_degrees": st["suite"],
            "suite_selecteur": st["suite_selecteur"],
            "accords_distincts": sorted(set(st["suite"])),
            "generic_unproven_share": round(st["generic_share"], 4),
            "generic_definition": st["generic_def"],
            "generic_detail": st["generic_detail"],
            "seuil_generic": SEUIL_GENERIQUE,
            "batterie": bdet,
            "patterns": st["mesures"],
            "classification_sortie": cs,
            "ecart_classifieur_sortie": ecart_cls,
        }
    # samba : tentative non promue publiée, jamais promue par la porte
    samba = state["pieces"].get("samba")
    if samba is not None:
        rep = samba["report"]
        ecarts = rep.get("ecarts_nommes") or []
        out["pieces"]["samba"]["ecarts_nommes_tentative"] = ecarts
        out["pieces"]["samba"]["statut_publie"] = rep.get("statut_piece")
        if samba["promu"] or rep.get("statut_piece") == "promue":
            errors.append("[samba] SAMBA_PROMUE_PAR_ERREUR: la samba r52 est tentative_non_promue (écarts nommés), jamais promue")
        if rep.get("statut_piece") != "tentative_non_promue":
            errors.append(f"[samba] STATUT_SAMBA_DIVERGENT: statut_piece={rep.get('statut_piece')!r} != tentative_non_promue")
        if not ecarts:
            errors.append("[samba] ECARTS_TENTATIVE_ABSENTS: tentative sans écarts nommés = promotion par silence")
    # squelette entre genres différents (kind moteur différent)
    suites = state.get("suites") or {pid: st["suite"] for pid, st in state["pieces"].items()}
    kinds = {pid: PIECES[pid]["kind"] for pid in suites}
    paires, exclues = [], []
    ids = sorted(suites)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            trunc, rel, seqm = _skeleton_sim(suites[a], suites[b])
            mx = max(trunc, rel, seqm)
            entree = {"a": a, "b": b, "genres": [PIECES[a]["genre"], PIECES[b]["genre"]],
                      "troncature": trunc, "positions_relatives": rel,
                      "sequence_matcher": seqm, "max": mx, "seuil": SEUIL_SQUELETTE}
            if kinds[a] == kinds[b]:
                entree["exclu_meme_genre"] = kinds[a]
                exclues.append(entree)
                continue
            entree["rouge"] = mx > SEUIL_SQUELETTE
            paires.append(entree)
            if mx > SEUIL_SQUELETTE:
                errors.append(f"SQUELETTE_PARTAGE_SUPERIEUR_SEUIL: {a}~{b} max={mx} > {SEUIL_SQUELETTE} "
                              f"(tronc={trunc}, relatives={rel}, seqmatch={seqm}) — recyclage de squelette")
    out["squelette"] = {"paires_genres_differents": paires,
                        "paires_meme_genre_exclues": exclues,
                        "seuil": SEUIL_SQUELETTE,
                        "max_observe_inter_genres": max((p["max"] for p in paires), default=0.0)}
    # comparaison avant/après vs benchmark figé r52 (mêmes demandes série 20)
    bench = ctx.get("bench_avant") or {}
    serie = bench.get("serie_controle_reconstituee_20_styles") or {}
    demandes = serie.get("demandes") or []
    skel_avant = serie.get("squelettes_entre_demandes") or {}
    r51_pieces = bench.get("pieces_r51_relues_midi_committes") or {}
    apres = {}
    for pid, st in state["pieces"].items():
        apres[pid] = {"generic_share": round(st["generic_share"], 4),
                      "accords_distincts": sorted(set(st["suite"])),
                      "slots": len(st["suite"])}
    out["comparaison_benchmark"] = {
        "source_avant": "analysis/examples/r52-benchmark-avant-contenu.json (benchmark figé, relu sans réécriture)",
        "avant_serie_20_styles": {
            "comptes": serie.get("comptes"),
            "squelette_max": skel_avant.get("max_observe"),
            "paires_squelette_superieures_au_seuil": len(skel_avant.get("paires_superieures_au_seuil") or []),
            "generic_share_par_demande": {d.get("demand_id"): d.get("generic_unproven_share")
                                          for d in demandes},
            "accords_distincts_par_demande": {d.get("demand_id"): d.get("nombre_accords_distincts")
                                              for d in demandes},
        },
        "avant_pieces_r51": {pid: {"promu": p.get("promu"), "generic_share": p.get("generic_unproven_share")}
                             for pid, p in r51_pieces.items()},
        "avant_r48": {"slots": (bench.get("benchmark_r48_relu") or {}).get("slots"),
                      "generic_share": (bench.get("benchmark_r48_relu") or {}).get("generic_unproven_share")},
        "apres_r52_pieces_relues": apres,
        "apres_squelette_max_inter_genres": out["squelette"]["max_observe_inter_genres"],
        "note": ("avant = rejeu sans routage par style (squelette recyclé max=1.0, "
                 "générique 0.25 partout, 3 accords distincts) ; après = pièces r52 "
                 "relues ici depuis le MIDI committé (routage par profil validé)"),
    }
    return errors, out


def _countercases(state: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    import copy as _copy

    def clone_pieces():
        return {
            pid: {"info": st["info"], "report": _copy.deepcopy(st["report"]),
                  "tracks": st["tracks"], "mf": st["mf"],
                  "mesures": _copy.deepcopy(st["mesures"]),
                  "suite": list(st["suite"]), "suite_selecteur": st["suite_selecteur"],
                  "generic_share": st["generic_share"], "generic_def": st["generic_def"],
                  "generic_detail": dict(st["generic_detail"]), "promu": st["promu"],
                  "genre_route": st.get("genre_route"),
                  "genre_route_selecteur": st.get("genre_route_selecteur"),
                  "classification_sortie": st.get("classification_sortie"),
                  "midi_sha256": st["midi_sha256"], "wav_sha256": st["wav_sha256"]}
            for pid, st in state["pieces"].items()
        }

    def run(mutator):
        st2 = {"ctx": state["ctx"], "pieces": clone_pieces(),
               "promotion_usage_text": _copy.deepcopy(state.get("promotion_usage_text"))}
        mutator(st2)
        st2["suites"] = {pid: p["suite"] for pid, p in st2["pieces"].items()}
        errs, _o = evaluate(st2)
        return errs

    # 1. Génération sans reconnaissance : genre_r52 absent (rock)
    def m1(s):
        s["pieces"]["rock"]["genre_route"] = None
    out["generation_sans_reconnaissance"] = run(m1)
    # 2. Génération malgré refus : genre_r52 = pop (sans profil, sans témoin MIDI)
    def m2(s):
        s["pieces"]["jazz-blues"]["genre_route"] = "pop"
        s["pieces"]["jazz-blues"]["report"]["plan_parameters"]["genre_r52"] = "pop"
    out["generation_malgre_refus_style_non_identifiable"] = run(m2)
    # 3. Pattern absent : clave samba effacée
    def m3(s):
        s["pieces"]["samba"]["mesures"]["clave"] = {
            **s["pieces"]["samba"]["mesures"]["clave"],
            "present": 0, "ratio": 0.0, "au_dessus_seuil": False}
    out["pattern_absent_clave"] = run(m3)
    # 4. Batterie à une seule touche : rock réduit à {38}
    def m4(s):
        rock = s["pieces"]["rock"]
        tracks2 = {}
        for name, tr in rock["tracks"].items():
            if "drums" in name.lower():
                tracks2[name] = {"programmes": tr["programmes"],
                                  "notes": [(t, 38, c) for t, _n, c in tr["notes"]]}
            else:
                tracks2[name] = tr
        rock["tracks"] = tracks2
    out["batterie_une_touche"] = run(m4)
    # 5. Squelette recyclé >80 % : suite rock remplacée par la suite classique
    def m5(s):
        clas = list(s["pieces"]["classique"]["suite"])
        s["pieces"]["rock"]["suite"] = clas[:len(s["pieces"]["rock"]["suite"])] \
            if len(clas) >= len(s["pieces"]["rock"]["suite"]) else clas
    out["squelette_superieur_80"] = run(m5)
    # 6. Générique >25 % : pièce promue jazz forcée à 0.40
    def m6(s):
        s["pieces"]["jazz-blues"]["generic_share"] = 0.40
    out["generique_superieur_25"] = run(m6)
    # 7. WAV sans sha concordant : sha d'entrée jazz corrompu
    def m7(s):
        s["pieces"]["jazz-blues"]["report"]["rendu"]["mix_sha256_entree_midi"] = "0" * 64
    out["wav_sans_sha_concordant"] = run(m7)
    # 8. Lame passante : samba prétendument promue
    def m8(s):
        s["pieces"]["samba"]["promu"] = True
        s["pieces"]["samba"]["report"]["statut_piece"] = "promue"
    out["lame_passante_samba_promue"] = run(m8)
    # 9. Promotion sans preuve : ligne §1 synthétique sans unité d'accueil
    #    (fragment fantôme), injectée dans le texte de clôture relu.
    def m9(s):
        txt = s["promotion_usage_text"] or ""
        lignes = txt.splitlines()
        for i, l in enumerate(lignes):
            if l.startswith("## 1.") and i + 1 < len(lignes):
                lignes.insert(i + 2, "| `pattern_fantome_sans_unite` | `docs/courses/inexistant.md` — « Heading fantôme » | mesure publiée |  |")
                break
        s["promotion_usage_text"] = "\n".join(lignes) + "\n"
    out["promotion_sans_preuve"] = run(m9)
    return out


COUNTERCASE_REQUIREMENTS = {
    "generation_sans_reconnaissance": "RECONNAISSANCE_ABSENTE",
    "generation_malgre_refus_style_non_identifiable": "STYLE_NON_IDENTIFIABLE_REFUSE",
    "pattern_absent_clave": "PATTERN_ABSENT_CLAVE",
    "batterie_une_touche": "BATTERIE_UNE_SEULE_TOUCHE",
    "squelette_superieur_80": "SQUELETTE_PARTAGE_SUPERIEUR_SEUIL",
    "generique_superieur_25": "GENERIQUE_SUPERIEUR_SEUIL",
    "wav_sans_sha_concordant": "WAV_SANS_SHA_MIDI",
    "lame_passante_samba_promue": "SAMBA_PROMUE_PAR_ERREUR",
    "promotion_sans_preuve": "PROMOTION_SANS_PREUVE",
}


def _replay_prior() -> tuple[list[str], list[dict]]:
    """Rejeu séquentiel borné des portes précédentes (un worker à la fois)."""
    results = []
    erreurs = []
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    for nom, argv in PRIOR_GUARDS:
        t0 = time.monotonic()
        try:
            proc = subprocess.run([sys.executable, *argv], cwd=str(REPO),
                                  capture_output=True, text=True, timeout=300, env=env)
            wall = round(time.monotonic() - t0, 3)
            results.append({"porte": nom, "exit": proc.returncode, "wall_seconds": wall})
            print(f"rejeu {nom} : exit={proc.returncode} wall={wall}s")
            if proc.returncode != 0:
                erreurs.append(f"PORTE_PRECEDENTE_ROUGE: {nom} exit={proc.returncode}")
                print((proc.stdout or "")[-1500:])
                print((proc.stderr or "")[-1500:])
        except subprocess.TimeoutExpired:
            wall = round(time.monotonic() - t0, 3)
            results.append({"porte": nom, "exit": "timeout", "wall_seconds": wall})
            erreurs.append(f"PORTE_PRECEDENTE_TIMEOUT: {nom} wall={wall}s")
    return erreurs, results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Porte contenu r52")
    ap.add_argument("--countercase", action="store_true")
    ap.add_argument("--json", default=None, help="écrire le rapport JSON ici")
    ap.add_argument("--skip-prior", action="store_true",
                    help="ne pas rejouer les portes précédentes (r51 + sous-gardes r46-r50)")
    args = ap.parse_args(argv)
    started = time.monotonic()
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        state = _load_state()
        errors, out = evaluate(state)
        wall = round(time.monotonic() - started, 3)
        out["wall_seconds"] = wall
        out["task"] = "r52-gardefous-reconnaissance-anti-recyclage"
        out["seuils"] = {"clave": SEUIL_CLAVE, "montuno": SEUIL_MONTUNO, "riff": SEUIL_RIFF,
                         "generic_unproven_corps": SEUIL_GENERIQUE,
                         "squelette": SEUIL_SQUELETTE,
                         "reprise_theme1_classique": SEUIL_REPRISE_CLASSIQUE}
        if errors:
            print("ROUGE porte contenu r52 :")
            for e in errors:
                print(" -", e)
            print(json.dumps({"counts": {k: {"statut": v["statut"],
                                              "generic": v["generic_unproven_share"]}
                                         for k, v in out["pieces"].items()}},
                             ensure_ascii=False, sort_keys=True))
            return 1
        print("VERT porte contenu r52 : "
              + ", ".join(f"{k}:{v['statut']}/générique={v['generic_unproven_share']}"
                          f"[{v['genre_r52_publie']}]"
                          for k, v in sorted(out["pieces"].items()))
              + f" ; squelette max inter-genres={out['squelette']['max_observe_inter_genres']} "
                f"(seuil {SEUIL_SQUELETTE})"
              + f" ; wall={wall}s")
        for pid, v in sorted(out["pieces"].items()):
            if v.get("ecart_classifieur_sortie"):
                print(f"  écart classifieur de sortie {pid} : {v['ecart_classifieur_sortie']}")
        def _write_json():
            if args.json:
                Path(args.json).parent.mkdir(parents=True, exist_ok=True)
                Path(args.json).write_text(
                    json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                    encoding="utf-8")

        if args.countercase:
            _write_json()
            results = _countercases(state)
            failures = []
            for name, errs in results.items():
                req = COUNTERCASE_REQUIREMENTS.get(name)
                if errs and req and any(req in e for e in errs):
                    print(f"ROUGE (attendu) contre-cas {name} :")
                    for e in errs:
                        if req in e:
                            print(" -", e)
                else:
                    failures.append(name)
                    print(f"VERT INATTENDU contre-cas {name} : marque {req!r} absente ({errs!r})")
            if failures:
                print(f"ROUGE porte r52 --countercase : contre-cas non détectés {failures}")
                return 1
            print("VERT porte r52 --countercase : tous les contre-cas détectés nommément.")
            return 0
        if not args.skip_prior:
            prior_errs, prior_results = _replay_prior()
            out["portes_precedentes_rejouees"] = prior_results
            if prior_errs:
                print("ROUGE porte r52 : portes précédentes non vertes :")
                for e in prior_errs:
                    print(" -", e)
                return 1
            print(f"VERT rejeu portes précédentes : {len(prior_results)} portes vertes "
                  f"(r51 nu + sous-gardes r46-r50 ; wall total "
                  f"{round(time.monotonic() - started, 3)}s)")
        _write_json()
        return 0
    except Exception as exc:
        import traceback
        print(f"ROUGE porte contenu r52 (exception): {type(exc).__name__}: {exc}")
        print(traceback.format_exc(limit=3))
        return 1
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
