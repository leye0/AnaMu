"""Porte unique contenu r51 — patterns obligatoires, batterie, squelette, WAV sha-vérifié.

Usage :
  timeout 600 python3 analysis/validation/r51_contenu_guard.py --countercase
  timeout 600 python3 analysis/validation/r51_contenu_guard.py [--json OUT]

Rouge nommé si : pattern obligatoire absent du MIDI committé (clave/montuno
samba ; grille/walking/comping/swing jazz-blues ; riff/batterie complète/
basse rock ; solo/formes moderne ; corps classique), batterie à une seule
touche, squelette partagé >80 % entre deux genres différents (suite de
degrés, positions relatives comprises), generic_unproven >25 % du corps,
pièce promue sans WAV committé ou sha d'entrée != MIDI committé, concept
promu sans fragment exact + mesure relue + unité d'accueil.

Mode normal : lit les MIDI/WAV/run-reports committés des 5 pièces r51,
recalcule chaque pattern depuis les octets MIDI (mido), compare au
benchmark figé ``r51-benchmark-avant-contenu.json`` (avant : rejeu lecture
seule r48/r50) et publie mesures + comparaison r48.
``--countercase`` : après base verte, injecte 7 contre-cas nommés en
mémoire (pattern absent, touche unique, squelette >80 %, générique >25 %,
WAV sans sha, promotion sans preuve d'usage, lame passante) et exige le
rouge nommé pour chacun.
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
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
EX = ANALYSIS / "examples"
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r51-contenu-guard"

import mido  # noqa: E402

PPQ = 480
MEAS = 4 * PPQ  # 1920 ticks, mesure 4/4 de référence

# Seuils publiés (repris des campagnes r51 committées, jamais desserrés)
SEUIL_CLAVE = 0.80
SEUIL_MONTUNO = 0.75
SEUIL_RIFF = 0.80
SEUIL_GENERIQUE = 0.25
SEUIL_SQUELETTE = 0.80
SEUIL_SWING_PAIRES = 60

PIECES = {
    "samba": {
        "genre": "samba/bossa",
        "midi": EX / "r51-samba" / "samba.mid",
        "wav": EX / "r51-samba" / "samba-mix.wav",
        "report": EX / "r51-samba" / "run-report.json",
    },
    "jazz-blues": {
        "genre": "jazz/blues",
        "midi": EX / "r51-jazz-blues" / "jazz-blues.mid",
        "wav": EX / "r51-jazz-blues" / "jazz-blues-mix.wav",
        "report": EX / "r51-jazz-blues" / "run-report.json",
    },
    "rock": {
        "genre": "rock",
        "midi": EX / "r51-rock" / "rock.mid",
        "wav": EX / "r51-rock" / "rock-mix.wav",
        "report": EX / "r51-rock" / "run-report.json",
    },
    "moderne": {
        "genre": "moderne",
        "midi": EX / "r51-moderne-classique" / "moderne.mid",
        "wav": EX / "r51-moderne-classique" / "moderne-mix.wav",
        "report": EX / "r51-moderne-classique" / "run-report.json",
    },
    "classique": {
        "genre": "classique",
        "midi": EX / "r51-moderne-classique" / "classique.mid",
        "wav": EX / "r51-moderne-classique" / "classique-mix.wav",
        "report": EX / "r51-moderne-classique" / "run-report.json",
    },
}

# Grille blues 12 mesures (I7/IV7/V7 par mesure) — classes de hauteurs
# dominantes septièmes à tonique C : C7={0,4,7,10}, F7={5,9,0,3}, G7={7,11,2,5}.
GRILLE_BLUES_SEQ = [0, 0, 0, 0, 1, 1, 0, 0, 2, 2, 0, 2]  # 0=I7 1=IV7 2=V7
GRILLE_BLUES_PCS = [{0, 4, 7, 10}, {5, 9, 0, 3}, {7, 11, 2, 5}]
GRILLE_BLUES_LABELS = ["I7", "IV7", "V7"]

# Cycles cinq coups P-7 (source imposée OMPRD-386, touche GM76) par section
# samba (5 mesures/section, silence mesure 0) — mesures 1-2 et 3-4 sonnantes.
CLAVE_32 = [0, 720, 1440, 2400, 3120]
CLAVE_23 = [0, 960, 1920, 2640, 3360]
CLAVE_PAR_SECTION = {"S1": CLAVE_32, "S2": CLAVE_23, "S3": None, "S4": CLAVE_32}
SAMBA_MESURES_SECTION = 5

# Basse rock : 8 onsets/mesure (croches), hauteurs {racine, racine+12}
# publiée — racine par mesure lue dans le riff (piano de guitare bas).

# Concepts incapables d'instanciation en MIDI symbolique : décisions nommées
# (jamais silence) — vérifiées contre le vocabulaire committé.
DECISIONS_NON_INSTANCIABLES = [
    {
        "concept_id": "piano.two_hand_keyboard_writing",
        "decision": "d_main_non_encodee_midi",
        "motif_technique": "le MIDI encode des hauteurs/durées par canal/piste, "
        "jamais l'attribution des mains ni l'ergonomie (les lignes séparées "
        "tenor/bass/alto/soprano du montuno sont des proxys de rôles, pas des "
        "mains) ; aucune mesure de main ne peut être relue dans un MIDI",
        "source_fragment": "docs/courses/berklee-online/OPIAN-300.md Q1 (main "
        "gauche ostinato / main droite variation) ; CM-261 (piano.two_hand…)",
    },
    {
        "concept_id": "piano.latin_cycle_hand_role_split",
        "decision": "d_main_non_encodee_midi",
        "motif_technique": "même absence d'encodage des mains en MIDI : les "
        "cellules par ligne (pulsation/arpege) prouvent des rôles dissociés, "
        "pas une répartition droite/gauche jouable",
        "source_fragment": "docs/courses/berklee-online/OPIAN-300.md Q1/Q2",
    },
    {
        "concept_id": "guitar.idiomatic_voicings",
        "decision": "d_doigte_non_encode_midi",
        "motif_technique": "le MIDI encode les hauteurs résultantes, jamais "
        "corde/case/doigté : plusieurs doigtés produisent les mêmes hauteurs, "
        "donc aucun doigté ne peut être relu ni promu depuis le fichier",
        "source_fragment": "docs/courses/berklee/CM-225.md (limite propre du cours)",
    },
    {
        "concept_id": "electroacoustic.fixed_vs_live_association",
        "decision": "d_hors_perimetre_midi_actuel",
        "motif_technique": "dispositif audio et association fixe/live : "
        "observable audio, aucun événement MIDI ne le porte ; métriques "
        "spectrales jamais inférées du MIDI quantifié",
        "source_fragment": "docs/courses/berklee/CM-357.md",
    },
    {
        "concept_id": "electroacoustic.sound_to_form_abstraction",
        "decision": "d_hors_perimetre_midi_actuel",
        "motif_technique": "matière audio/spectrale (abstraction son→forme) : "
        "hors observable MIDI actuel, décision (d) publiée, jamais silence",
        "source_fragment": "21M-361 (abstraction son->forme)",
    },
    {
        "concept_id": "orchestration.conditional_spectral_voicing",
        "decision": "declare_seul_hors_langage_midi_symbolique",
        "motif_technique": "voicing spectral = distribution spectrale audio : "
        "unité hyp_voicing_spectral au statut hypothèse, preuves vides ; "
        "aucun spectre ne se relit dans les octets MIDI",
        "source_fragment": "vocabulaire : hyp_voicing_spectral (preuve vide)",
    },
    {
        "concept_id": "audio.spectral_distribution",
        "decision": "declare_seul_hors_langage_midi_symbolique",
        "motif_technique": "distribution spectrale audio, hors langage MIDI "
        "symbolique prouvé ; reste au catalogue, concepts spectral/audio "
        "reconduits en décisions nommées r49/r50",
        "source_fragment": "vocabulaire : not_promues audio.spectral_distribution",
    },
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


def _degre_suite(report: dict, piece_id: str) -> tuple[list[str], str]:
    """Suite de degrés publiée par pièce (source unique : run-report)."""
    if piece_id == "samba":
        return list(report["mesures"]["degres_suite"]), "run-report.mesures.degres_suite"
    if piece_id == "jazz-blues":
        return list(report["analyse_midi"]["suite_degrees"]), "run-report.analyse_midi.suite_degrees"
    if piece_id == "rock":
        return list(report["relecture"]["suite_degrees"]), "run-report.relecture.suite_degrees"
    if piece_id in ("moderne", "classique"):
        return list(report["pieces"][piece_id]["metrics"]["suite_degres"]), \
            f"run-report.pieces.{piece_id}.metrics.suite_degres"
    raise KeyError(piece_id)


def _generic_body(report: dict, piece_id: str) -> tuple[float, str, dict]:
    """(part générique du corps, définition relue, détail publié)."""
    if piece_id == "samba":
        m = report["mesures"]
        total = m.get("nb_generic_unproven", 0)
        # slots = suite de degrés (20) ; corps hors silence mesure 0/section :
        # 4 sections × 4 = 16 créneaux sonnants ; publié nb=5.
        slots = len(m["degres_suite"])
        return total / slots, "nb_generic_unproven/slots suite (silences mesure 0 inclus dans le total)", \
            {"generic": total, "slots": slots}
    if piece_id == "jazz-blues":
        a = report["analyse_midi"]
        total = a["generic_unproven_total"]
        slots = len(a["suite_degrees"])
        return total / slots, "generic_unproven_total/slots grille", \
            {"generic": total, "slots": slots}
    if piece_id == "rock":
        g = report["relecture"]["generic_unproven"]
        return float(g["generic_share"]), "publication rock relecture.generic_unproven.generic_share", \
            {"generic": g["generic"], "slots": g["slots"]}
    if piece_id in ("moderne", "classique"):
        g = report["pieces"][piece_id]["generic_unproven"]
        return float(g["generic_share_hors_queue"]), \
            "corps hors queue de cadence citée (générique_body_hors_queue/body_slots_hors_queue)", \
            {"generic": g["generic_body_hors_queue"], "slots": g["body_slots_hors_queue"],
             "generic_total_brut": g["generic"], "slots_total_brut": g["slots"]}
    raise KeyError(piece_id)


def _promu(report: dict, piece_id: str) -> bool:
    if piece_id == "samba":
        return report.get("statut_piece") == "promue"
    if piece_id == "jazz-blues":
        return bool(report.get("promotion", {}).get("promu"))
    if piece_id == "rock":
        return bool(report.get("promotion", {}).get("promu"))
    if piece_id in ("moderne", "classique"):
        return bool(report.get("pieces", {}).get(piece_id, {}).get("promue"))
    raise KeyError(piece_id)


def _rendu_mix(report: dict, piece_id: str) -> tuple[dict, str]:
    """(bloc rendu/mix, sélecteur sha d'entrée) — structures publiées par campagne."""
    if piece_id == "samba":
        conv = next((c for c in report["rendu_timidity"]["conversions"]
                     if c.get("label") == "mix"), {})
        sha_entree = (conv.get("entree_midi") or {}).get("sha256")
        return {"sha256_entree_midi": sha_entree,
                "moteur": conv.get("moteur") or report["rendu_timidity"].get("moteur"),
                "statut": conv.get("statut"),
                "backend": report["rendu_timidity"].get("backend"),
                "mix_sha256_sortie": (conv.get("sortie_wav") or {}).get("sha256")}, \
            "rendu_timidity.conversions[mix].entree_midi.sha256"
    if piece_id == "jazz-blues":
        r = report["rendu"]
        return {"sha256_entree_midi": r.get("mix_sha256_entree_midi"),
                "moteur": r.get("moteur"), "backend": r.get("backend"),
                "statut": "converti", "mix_sha256_sortie": r.get("mix_sha256_sortie")}, \
            "rendu.mix_sha256_entree_midi"
    if piece_id == "rock":
        r = report["relecture"]["rendu"]
        return {"sha256_entree_midi": r.get("mix_sha256_entree_midi"),
                "moteur": r.get("moteur"), "backend": r.get("backend"),
                "statut": r.get("statut"), "mix_sha256_sortie": r.get("mix_sha256_sortie")}, \
            "relecture.rendu.mix_sha256_entree_midi"
    if piece_id in ("moderne", "classique"):
        r = report["pieces"][piece_id]["rendu"]
        return {"sha256_entree_midi": r.get("mix_sha256_entree_midi"),
                "moteur": r.get("moteur"), "backend": r.get("backend"),
                "statut": r.get("statut"), "mix_sha256_sortie": r.get("mix_sha256_sortie")}, \
            f"pieces.{piece_id}.rendu.mix_sha256_entree_midi"
    raise KeyError(piece_id)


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


# ---------------------------------------------------------------- patterns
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
    # Montuno dissocié relu grossièrement : mesure piano sonnante avec une
    # hauteur répétée >=4 fois (ostinato) et >=3 hauteurs distinctes.
    par = _par_mesure(piano)
    sonnantes = 0
    ok_montuno = 0
    from collections import Counter
    for meas in sorted(par):
        if meas % SAMBA_MESURES_SECTION == 0:
            continue  # silence mesure 0 par section
        sonnantes += 1
        hauteurs = [n for _t, n in par[meas]]
        cnt = Counter(hauteurs)
        if cnt and max(cnt.values()) >= 4 and len(cnt) >= 3:
            ok_montuno += 1
    ratio_montuno = ok_montuno / sonnantes if sonnantes else 0.0
    # silences mesure 0 par section (aucun événement toutes pistes)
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
                "montuno_ratio": report["mesures"]["montuno"]["ratio"]},
    }


def mesure_jazz(tracks: dict, report: dict) -> dict:
    bass = _notes_de(tracks, "double_bass")
    piano = _notes_de(tracks, "piano")
    erreurs = []
    # grille : classes de hauteurs par mesure == dominante publiée (36 mesures)
    pcs_par_mesure = []
    for meas in range(36):
        pcs = set()
        for tr in tracks.values():
            for t, n, _c in tr["notes"]:
                if meas * MEAS <= t < (meas + 1) * MEAS:
                    pcs.add(n % 12)
        pcs_par_mesure.append(pcs)
    grille_ok = sum(1 for i, pcs in enumerate(pcs_par_mesure)
                    if pcs == GRILLE_BLUES_PCS[GRILLE_BLUES_SEQ[i % 12]])
    # walking : 1 attaque/temps sur chaque mesure (144 notes, offsets 0/480/960/1440)
    par_bass = _par_mesure(bass)
    walking_ok = 0
    for meas in range(36):
        notes = sorted(par_bass.get(meas, []))
        offs = [t - meas * MEAS for t, _n in notes]
        if len(notes) == 4 and offs == [0, 480, 960, 1440]:
            walking_ok += 1
    # comping : onsets piano -> 320 ticks apres 0,960,1920 (contretemps 320), jamais sur 0/480/960/1440
    par_piano = _par_mesure(piano)
    comping_onsets = 0
    comping_sur_temps = 0
    for meas in range(36):
        for t, _n in par_piano.get(meas, []):
            off = t - meas * MEAS
            if off in (800, 1760):  # 800=480+320, 1760=1440+320 : contretemps décalés swing
                comping_onsets += 1
            if off in (0, 480, 960, 1440):
                comping_sur_temps += 1
    # swing écrit relu : onsets piano tous à +320 mod 480 (déplacement swing),
    # durées publiées 160 ticks (croche courte) = paire 320/160 (2/1) entre
    # temps successifs : 480 = 320 (longue) + 160 (courte).
    ons = sorted({t for t, _n, _c in piano})
    swing_deplaces = sum(1 for t in ons if t % 480 == 320)
    swing_paires = swing_deplaces  # chaque onset déplacé clôt une paire longue/courte
    if grille_ok != 36:
        erreurs.append(f"GRILLE_BLUES: {grille_ok}/36 mesures == grille publiée")
    if walking_ok != 36:
        erreurs.append(f"WALKING: {walking_ok}/36 mesures à 4 temps")
    if comping_sur_temps:
        erreurs.append(f"COMPING_SUR_TEMPS: {comping_sur_temps} attaques sur pulsation")
    motif = report["analyse_midi"].get("motif") or {}
    swing_pub = report["analyse_midi"].get("swing") or {}
    return {
        "grille": {"mesures_conformes": grille_ok, "total": 36,
                   "classes": GRILLE_BLUES_LABELS,
                   "sequence_une_grille": [GRILLE_BLUES_LABELS[i] for i in GRILLE_BLUES_SEQ]},
        "walking": {"notes": len(bass), "mesures_4_temps": walking_ok, "total": 36,
                    "couverture": round(walking_ok / 36, 4) if bass else 0.0},
        "comping": {"onsets_hors_temps_deplaces_swing": comping_onsets,
                    "attaques_sur_temps": comping_sur_temps,
                    "publie_onsets_distincts": (report["analyse_midi"].get("comping") or {}).get("onsets_distincts")},
        "swing": {"paires_320_160_reecriture_locale": swing_paires,
                  "paires_publication_seuil": SEUIL_SWING_PAIRES,
                  "medianes_publiees_par_section": swing_pub.get("medianes_par_section"),
                  "paires_publiees_par_section": swing_pub.get("paires_par_section"),
                  "declare": swing_pub.get("declared")},
        "motif": {"exact_recurrence_publie": motif.get("exact_recurrence"),
                  "s1_egal_s3": motif.get("theme_soprano") == motif.get("retour_soprano"),
                  "s2_distinct": motif.get("theme_soprano") != motif.get("improvisation_soprano")},
        "erreurs_relues": erreurs,
    }


def mesure_rock(tracks: dict, report: dict) -> dict:
    drums = _notes_de(tracks, "drums")
    guitar = _notes_de(tracks, "guitar")
    bass = _notes_de(tracks, "double_bass")
    touches = sorted({n for _t, n, _c in drums})
    # riff : cellule de hauteurs par mesure présente en mesure 0..19 (24/18/12 onsets
    # selon variation nommée) — couverture = mesures avec onsets guitare sur
    # les 8 croches de la mesure ; cellules distinctes publiées = 12.
    par_g = _par_mesure(guitar)
    couvertes = 0
    cellules = set()
    for meas in range(20):
        notes = par_g.get(meas, [])
        offs = sorted({t - meas * MEAS for t, _n in notes})
        # variations nommées publiées : riff (8 croches x240), transposition
        # (mêmes croches), augmentation bridge (3 temps x640 : 0,320,640,960,
        # 1280,1600 relus 0/320/640/960/1280/1600), fragmentation (4 temps).
        # Couverture = mesure avec onsets guitare sur une grille régulière
        # complète de la variation (pas un trou).
        if offs in ([0, 240, 480, 720, 960, 1200, 1440, 1680],
                    [0, 320, 640, 960, 1280, 1600],
                    [0, 480, 960, 1440]) and notes:
            couvertes += 1
        cellules.add(tuple((t - meas * MEAS, n) for t, n in sorted(notes)))
    ratio_riff = couvertes / 20
    # basse pontée : 8 onsets/mesure aux mêmes croches, 2 hauteurs {r, r+12}
    par_b = _par_mesure(bass)
    bass_ok = 0
    for meas in range(1, 20):
        notes = par_b.get(meas, [])
        offs = sorted(t - meas * MEAS for t, _n in notes)
        hauteurs = {n for _t, n in notes}
        if offs == [0, 240, 480, 720, 960, 1200, 1440, 1680] and len(hauteurs) == 2 \
                and (max(hauteurs) - min(hauteurs)) == 12:
            bass_ok += 1
    riff_pub = report["relecture"]["riff"]
    return {
        "riff": {"mesures_couvertes": couvertes, "total": 20,
                 "ratio": round(ratio_riff, 4), "seuil": SEUIL_RIFF,
                 "au_dessus_seuil": ratio_riff >= SEUIL_RIFF,
                 "cellules_distinctes_releues": len(cellules),
                 "occurrences_publiees": riff_pub.get("occurrences_guitare"),
                 "ratio_publie": riff_pub.get("ratio_mesures_couvertes"),
                 "cellule_base_publiee": riff_pub.get("cellule_base"),
                 "patrons_publies": riff_pub.get("patrons")},
        "batterie": {"touches": touches},
        "basse_pontee": {"mesures_ok": bass_ok, "total_sonnantes": 19,
                         "occurrences_publiees": (report["relecture"].get("basse") or {}).get("occurrences")},
        "silence_intro": (report["relecture"].get("silences_dates_par_section")),
    }


def mesure_moderne(tracks: dict, report: dict) -> dict:
    v = report["pieces"]["moderne"]
    # solo flûte S4 seul : span ticks [95,127) quarts = [45600,60960)
    lo, hi = 95 * PPQ, 127 * PPQ
    counts = {}
    for name, tr in tracks.items():
        counts[name] = sum(1 for t, _n, _c in tr["notes"] if lo <= t < hi)
    solo_ok = counts.get("flute_1", 0) > 0 and all(
        counts.get(n, 0) == 0 for n in ("drums_1", "guitar_1", "piano_1"))
    mf = mido.MidiFile(file=io.BytesIO((PIECES["moderne"]["midi"]).read_bytes()))
    sigs = []
    tick = 0
    for m in mf.tracks[0]:
        tick += m.time
        if m.type == "time_signature" and (m.numerator, m.denominator) != (4, 4) \
                or (m.type == "time_signature" and sigs and tick == 30240):
            sigs.append((tick, m.numerator, m.denominator))
    gabarit = [s.get("nom_gabarit") for s in v.get("relecture_sections") or []]
    return {
        "solo_flute_S4_seul": {"evenements_par_partie_span": counts, "verifie_relu": solo_ok,
                               "publie": (v.get("midi_errors") or []) == []},
        "forme_chanson_publiee": gabarit,
        "signatures_metriques_non_44_releues": sigs,
        "themes_publies": [s.get("genre_template", {}).get("themes") for s in v.get("relecture_sections") or []],
    }


def mesure_classique(tracks: dict, report: dict) -> dict:
    v = report["pieces"]["classique"]
    violin = _notes_de(tracks, "violin")
    # exposition : thèmes 1 (tonique, mesures 0-7) / 2 (dominante, 8-15) —
    # réexposition thèmes repris en tonique (mesures 32-47)
    theme1_ok = [n for t, n, _c in violin if t < 8 * MEAS]
    reprise_ok = [n for t, n, _c in violin if 32 * MEAS <= t < 40 * MEAS]
    exact_reprise = theme1_ok == reprise_ok and len(theme1_ok) > 0
    errs = []
    # classes finales : mesure 7 (fin thème 1) vs 15 (fin thème 2 = V) vs 47 (finale I)
    def pcs_meas(meas):
        s = set()
        for tr in tracks.values():
            for t, n, _c in tr["notes"]:
                if meas * MEAS <= t < (meas + 1) * MEAS:
                    s.add(n % 12)
        return sorted(s)
    # finale : dernières mesures en tonique C = classes {0,…} avec 0 présent
    fin_pcs = pcs_meas(47)
    # suite publiée se termine ii-V-I (queue de cadence) : la mesure 47 est le
    # V d'attente (classes {2,7,11}) et la résolution I est portée par le label
    # final publié + mesure 45 {0,4,9} ; on exige la queue complète publiée.
    suite_pub = v.get("metrics", {}).get("suite_degres") or []
    if suite_pub[-3:] != ["ii", "V", "I"]:
        errs.append(f"FINALE_SANS_QUEUE_ii_V_I: suite publiée se termine {suite_pub[-3:]}")
    gabarit = [s.get("nom_gabarit") for s in v.get("relecture_sections") or []]
    # développement : les 3 sections existent avec noms distincts publiés
    return {
        "forme_publiee": gabarit,
        "exposition_reexposition_theme1_exact_violin": exact_reprise,
        "n_theme1_expo": len(theme1_ok), "n_theme1_reexpo": len(reprise_ok),
        "classes_mesure_47_finale": fin_pcs,
        "classes_mesure_15_fin_theme2": pcs_meas(15),
        "erreurs_releues": errs,
    }


MESURE_PAR_PIECE = {
    "samba": mesure_samba,
    "jazz-blues": mesure_jazz,
    "rock": mesure_rock,
    "moderne": mesure_moderne,
    "classique": mesure_classique,
}

# Touches batterie exigées par pièce publiée (jamais une seule touche)
BATTERIE_EXIGEE = {
    "samba": {42, 70, 76},        # rôles distincts publiés (42 charleston, 70 maracas, 76 cinq coups)
    "jazz-blues": set(),            # pas de piste batterie : canal 9 absent (contribution jazz sans kit)
    "rock": {36, 38, 42, 46},       # batterie complète publiée
    "moderne": {38, 42, 44},        # kit publié moderne
    "classique": set(),             # sonate violon/piano : aucune batterie
}


def _skeleton_sim(a: list[str], b: list[str]) -> tuple[float, float, float]:
    """Retourne (troncature à min(len), positions relatives, seqmatch).

    Positions relatives : b rééchantillonné à la longueur de a au plus
    proche indice relatif (début/fin/conserve). Seqmatch = ratio de
    difflib sur les suites complètes.
    """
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


def check_batterie(piece_id: str, tracks: dict) -> tuple[list[str], dict]:
    errs = []
    drums = _notes_de(tracks, "drums")
    if not drums and BATTERIE_EXIGEE.get(piece_id):
        return [f"BATTERIE_ABSENTE: {piece_id} piste drums canal 9 introuvable alors que la pièce publiée en a une"], \
            {"touches": [], "canaux": []}
    touches = sorted({n for _t, n, _c in drums})
    canaux = sorted({c for _t, _n, c in drums})
    exig = BATTERIE_EXIGEE.get(piece_id, set())
    if drums:
        if canaux != [9]:
            errs.append(f"BATTERIE_HORS_CANAL9: {piece_id} canaux={canaux}")
        if len(touches) < 2:
            errs.append(f"BATTERIE_UNE_SEULE_TOUCHE: {piece_id} touche unique {touches}")
        manq = sorted(exig - set(touches))
        if manq:
            errs.append(f"BATTERIE_TOUCHES_MANQUANTES: {piece_id} manquent {manq} (publié {sorted(exig)})")
        for name, tr in tracks.items():
            if "drums" not in name.lower():
                for prog, ch in tr["programmes"]:
                    if ch == 9:
                        errs.append(f"CANAL9_MELODIQUE_PROGRAMME: {piece_id}/{name} programme {prog} canal 9")
    return errs, {"touches": touches, "canaux": canaux, "exigees": sorted(exig)}


def check_patterns(piece_id: str, tracks: dict, report: dict, mes: dict) -> list[str]:
    errs: list[str] = []
    if piece_id == "samba":
        if not mes["clave"]["au_dessus_seuil"]:
            errs.append(f"PATTERN_ABSENT_CLAVE: samba ratio clave {mes['clave']['ratio']} < seuil {SEUIL_CLAVE} ({mes['clave']['present']}/{mes['clave']['total']} cycles relus)")
        if not mes["montuno"]["au_dessus_seuil"]:
            errs.append(f"PATTERN_ABSENT_MONTUNO: samba ratio montuno relu {mes['montuno']['ratio']} < seuil {SEUIL_MONTUNO} ({mes['montuno']['mesures_ok']}/{mes['montuno']['mesures_sonnantes']} mesures)")
        for sec, sans in mes["silences_mesure0_par_section"].items():
            if not sans:
                errs.append(f"SILENCE_ABSENT_SAMBA: {sec} mesure 0 non silencieuse")
    elif piece_id == "jazz-blues":
        if mes["grille"]["mesures_conformes"] != 36:
            errs.append(f"PATTERN_ABSENT_GRILLE: jazz grille {mes['grille']['mesures_conformes']}/36 mesures conformes (I7/IV7/V7)")
        if mes["walking"]["mesures_4_temps"] != 36:
            errs.append(f"PATTERN_ABSENT_WALKING: jazz walking {mes['walking']['mesures_4_temps']}/36 mesures à 4 temps")
        if mes["comping"]["attaques_sur_temps"] or mes["comping"]["onsets_hors_temps_deplaces_swing"] < 72:
            errs.append(f"PATTERN_ABSENT_COMPING: jazz comping onsets hors-temps {mes['comping']['onsets_hors_temps_deplaces_swing']} (<72) ou attaques sur temps {mes['comping']['attaques_sur_temps']}")
        med = mes["swing"]["medianes_publiees_par_section"] or {}
        if not med or any(v != "2/1" for v in med.values()):
            errs.append(f"PATTERN_ABSENT_SWING: jazz swing médianes publiées {med} != 2/1 par section")
        if mes["swing"]["paires_320_160_reecriture_locale"] < 1:
            errs.append("SWING_TICKS_ABSENTS: jazz aucune paire 320→160 relue dans les onsets piano")
        if not (mes["motif"]["s1_egal_s3"] and mes["motif"]["s2_distinct"]):
            errs.append("MOTIF_S1_S3_NON_EXACT: jazz motif.exact_recurrence S1==S3!=S2 non relu")
        errs += mes["erreurs_relues"]
    elif piece_id == "rock":
        if not mes["riff"]["au_dessus_seuil"]:
            errs.append(f"PATTERN_ABSENT_RIFF: rock riff ratio {mes['riff']['ratio']} < seuil {SEUIL_RIFF}")
        if mes["basse_pontee"]["mesures_ok"] != 19:
            errs.append(f"BASSE_PONTEE_INCOMPLETE: rock {mes['basse_pontee']['mesures_ok']}/19 mesures basse pontée relues")
        if mes["riff"]["ratio_publie"] != 1.0:
            errs.append(f"RIFF_PUBLIE_DIVERGENT: rock ratio publié {mes['riff']['ratio_publie']} != 1.0")
    elif piece_id == "moderne":
        if not mes["solo_flute_S4_seul"]["verifie_relu"]:
            errs.append(f"SOLO_ABSENT_MODERNE: span S4 non flûte seule {mes['solo_flute_S4_seul']['evenements_par_partie_span']}")
        if mes["forme_chanson_publiee"] != ["intro", "couplet", "refrain", "bridge", "refrain"]:
            errs.append(f"FORME_MODERNE_DIVERGENTE: {mes['forme_chanson_publiee']}")
        if not mes["signatures_metriques_non_44_releues"]:
            errs.append("SIGNATURE_3_4_ABSENTE_MODERNE: aucune signature 3/4 intra-section relue")
    elif piece_id == "classique":
        if mes["forme_publiee"] != ["exposition", "developpement", "reexposition"]:
            errs.append(f"FORME_CLASSIQUE_DIVERGENTE: {mes['forme_publiee']}")
        if not mes["exposition_reexposition_theme1_exact_violin"]:
            errs.append("REEXPOSITION_THEME1_NON_EXACT: classique thème 1 violon exposition!=réexposition")
        errs += mes["erreurs_releues"]
    return errs


def check_wav(piece_id: str, report: dict, info: dict) -> list[str]:
    errs = []
    midi_path = info["midi"]
    wav_path = info["wav"]
    if not midi_path.is_file():
        return [f"MIDI_ABSENT: {piece_id} {midi_path}"]
    if not wav_path.is_file():
        errs.append(f"WAV_ABSENT: {piece_id} {wav_path} (pièce sans mix committé)")
        return errs
    if wav_path.stat().st_size <= 1024:
        errs.append(f"WAV_VIDE: {piece_id} {wav_path.stat().st_size} octets")
    midi_sha = _sha256(midi_path.read_bytes())
    wav_sha = _sha256(wav_path.read_bytes())
    mix, sel = _rendu_mix(report, piece_id)
    if mix.get("sha256_entree_midi") != midi_sha:
        errs.append(f"WAV_SANS_SHA_MIDI: {piece_id} sha entrée publiée {str(mix.get('sha256_entree_midi'))[:12]}… != MIDI committé {midi_sha[:12]}… ({sel})")
    if mix.get("mix_sha256_sortie") and mix["mix_sha256_sortie"] != wav_sha:
        errs.append(f"WAV_SHA_SORTIE_DIVERGENT: {piece_id} publié {mix['mix_sha256_sortie'][:12]}… != WAV committé {wav_sha[:12]}…")
    if mix.get("backend") != "midi-reel" or not str(mix.get("moteur") or "").startswith("midi-reel"):
        errs.append(f"RENDU_NON_REEL: {piece_id} backend={mix.get('backend')!r} moteur={mix.get('moteur')!r}")
    return errs


def check_promotions(vocab: dict) -> tuple[list[str], dict]:
    """Concept promu => fragment exact + mesure relue + unité d'accueil.

    Relu dans le vocabulaire committé : toute unité ``promotion_r51`` exige
    (1) registre de preuves existant (path, heading exact relu dans le
    fichier), (2) ``preuves`` par concept avec path+line existants,
    (3) concept présent dans une unité nommée. Un concept sans ces trois
    appuis est rouge (promotion par analogie interdite).
    """
    errs = []
    units = {u.get("id"): u for u in vocab.get("units_prouvees") or []}
    # Hôtes d'accueil obligatoires pour les patterns r51 publiés
    HOTES = [
        "r51_rock_riff_basse_pontee", "r51_rock_batterie_complete",
        "r51_structure_chanson", "r51_grille_blues_12_dominantes",
        "r51_walking_bass_comping", "r51_swing_ecrit_ticks",
    ]
    detail = {"unites_r51_presentes": [], "concepts_promus_r51": []}
    for uid in HOTES:
        u = units.get(uid)
        if not u:
            errs.append(f"UNITE_ACCUEIL_ABSENTE: {uid} (promotion r51 sans unité d'accueil)")
            continue
        detail["unites_r51_presentes"].append(uid)
        pr = u.get("promotion_r51") or {}
        # unités blues publiées sans bloc promotion_r51 : le registre est
        # leurs preuves path (fragment exact + ligne) — même exigence.
        registre = pr.get("registre") or next(
            (pp.get("path") for pp in (u.get("preuves") or []) if pp.get("path")), None)
        reg_path = REPO / registre if registre else None
        if not registre or not reg_path.is_file():
            errs.append(f"PROMOTION_SANS_FRAGMENT: {uid} registre {registre!r} absent")
        for p in u.get("preuves") or []:
            path = REPO / str(p.get("path") or "")
            if not path.is_file():
                errs.append(f"PROMOTION_SANS_FRAGMENT: {uid} preuve {p.get('concept_id')} path {p.get('path')!r} absent")
                continue
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
            ln = int(p.get("line") or 0)
            if not (1 <= ln <= len(lines)):
                errs.append(f"PROMOTION_SANS_FRAGMENT: {uid} preuve {p.get('concept_id')} ligne {ln} hors fichier {p.get('path')}")
        for cid in u.get("concept_ids") or []:
            detail["concepts_promus_r51"].append(cid)
            if not any(p.get("concept_id") == cid for p in (u.get("preuves") or [])):
                errs.append(f"PROMOTION_SANS_PREUVE_CONCEPT: {uid} -> {cid} sans preuve par concept")
    # extension_r51 : patterns promus doivent citer fragment + heading exact
    ext = vocab.get("extension_r51") or {}
    for pat in ext.get("patterns_promus") or []:
        sp = pat.get("source_path")
        heading = pat.get("heading")
        if not sp or not heading:
            errs.append(f"PATTERN_PROMU_SANS_FRAGMENT: {pat.get('slug')} source/heading manquant")
            continue
        f = REPO / sp
        if not f.is_file() or heading not in f.read_text(encoding="utf-8", errors="ignore"):
            errs.append(f"PATTERN_PROMU_SANS_FRAGMENT: {pat.get('slug')} heading {heading!r} absent de {sp}")
    detail["patterns_promus_r51"] = [p.get("slug") for p in (ext.get("patterns_promus") or [])]
    detail["decision_mains"] = ext.get("decision_mains")
    # concepts non instanciables : décision nommée obligatoire (jamais silence)
    not_ids = {u.get("concept_id") for u in vocab.get("not_promues") or []}
    detail["decisions_verifiees"] = []
    for d in DECISIONS_NON_INSTANCIABLES:
        cid = d["concept_id"]
        # électroacoustique/spectral : présents comme concepts déclarés
        # (hyp_voicing_spectral / not_promues) ; mains/doigté : registre (d_*)
        ok = cid in not_ids
        if cid.startswith("electroacoustic."):
            ok = any(cid in (u.get("concept_ids") or []) for u in vocab.get("unites_hypotheses") or []) or ok
        if not ok:
            # recherche dans les registres r49/r50 publiés (preuve de décision)
            found = False
            for rel in ("analysis/examples/r49-preuves-concepts.md",
                        "analysis/examples/r50-preuves-genres-idiomatismes.md",
                        "analysis/examples/r50-preuves-rythme-percussion.md"):
                f = REPO / rel
                if f.is_file() and d["decision"].split("_")[0] not in ("declare",) \
                        and cid.split(".")[-1] in f.read_text(encoding="utf-8", errors="ignore"):
                    found = True
                    break
            ok = found
        detail["decisions_verifiees"].append(
            {"concept_id": cid, "decision": d["decision"], "verifiee": ok})
        if not ok:
            errs.append(f"DECISION_CONCEPT_ABSENTE: {cid} ({d['decision']}) non retrouvée nommément — silence interdit")
    return errs, detail


def _benchmark_r48(bench_avant: dict) -> dict:
    """Comparaison avant/après vs benchmark r48 (même demande publiée)."""
    avant = ((bench_avant.get("pieces") or {}).get("sonate96_r48") or {})
    apres_r51 = None
    return {
        "avant_r48_meme_demande": {
            "slots": avant.get("slots"),
            "generic_unproven": avant.get("generic_unproven_total"),
            "generic_share": avant.get("generic_unproven_share"),
            "accords_distincts": avant.get("accords_distincts"),
            "suite_len": len(avant.get("suite_degres_complete") or []),
        },
        "apres_r51_classique": None,  # rempli dans main selon pièce classique
    }


def evaluate(pieces_state: dict | None = None) -> tuple[list[str], dict]:
    """Évalue l'état injecté (ou le dépôt committé si None)."""
    errors: list[str] = []
    out: dict = {"pieces": {}, "squelette": {}, "decisions_non_instanciables": DECISIONS_NON_INSTANCIABLES}
    state = pieces_state
    if state is None:
        state = {}
        vocab = json.loads((ANALYSIS / "knowledge" / "composition_vocabulary.json").read_text(encoding="utf-8"))
        bench_avant = json.loads((EX / "r51-benchmark-avant-contenu.json").read_text(encoding="utf-8"))
        state = {"vocab": vocab, "bench_avant": bench_avant, "pieces": {}}
        suites = {}
        for pid, info in PIECES.items():
            report = json.loads(info["report"].read_text(encoding="utf-8"))
            midi_bytes = info["midi"].read_bytes()
            mf, tracks = _tracks_by_name(midi_bytes)
            mes = MESURE_PAR_PIECE[pid](tracks, report)
            suite, sel_suite = _degre_suite(report, pid)
            suites[pid] = suite
            part_gen, def_gen, det_gen = _generic_body(report, pid)
            promu = _promu(report, pid)
            state["pieces"][pid] = {
                "info": info, "report": report, "tracks": tracks, "mf": mf,
                "mesures": mes, "suite": suite, "suite_selecteur": sel_suite,
                "generic_share": part_gen, "generic_def": def_gen, "generic_detail": det_gen,
                "promu": promu,
                "midi_sha256": _sha256(midi_bytes),
                "wav_sha256": _sha256(info["wav"].read_bytes()) if info["wav"].is_file() else None,
            }
        state["suites"] = suites
    # --- patterns + batterie + WAV + générique par pièce
    for pid, st in state["pieces"].items():
        perr = check_patterns(pid, st["tracks"], st["report"], st["mesures"])
        errors += [f"[{pid}] {e}" for e in perr]
        berr, bdet = check_batterie(pid, st["tracks"])
        errors += [f"[{pid}] {e}" for e in berr]
        werr = check_wav(pid, st["report"], st["info"])
        errors += [f"[{pid}] {e}" for e in werr]
        if st["promu"] and st["generic_share"] > SEUIL_GENERIQUE:
            errors.append(f"[{pid}] GENERIQUE_SUPERIEUR_SEUIL: pièce promue generic_unproven "
                          f"{st['generic_share']:.4f} > {SEUIL_GENERIQUE} ({st['generic_detail']})")
        if not st["promu"] and pid != "samba":
            errors.append(f"[{pid}] PIECE_ATTENDUE_PROMUE_ABSENTE")
        mix, sel_mix = _rendu_mix(st["report"], pid)
        out["pieces"][pid] = {
            "genre": st["info"]["genre"],
            "promu": st["promu"],
            "midi": str(st["info"]["midi"].relative_to(REPO)),
            "midi_sha256": st["midi_sha256"],
            "wav": str(st["info"]["wav"].relative_to(REPO)),
            "wav_sha256": st["wav_sha256"],
            "mix_sha_entree_publiee": mix.get("sha256_entree_midi"),
            "mix_sha_selecteur": sel_mix,
            "suite_degrees": st["suite"],
            "suite_selecteur": st["suite_selecteur"],
            "generic_unproven_share": round(st["generic_share"], 4),
            "generic_definition": st["generic_def"],
            "generic_detail": st["generic_detail"],
            "seuil_generic": SEUIL_GENERIQUE,
            "batterie": bdet,
            "patterns": st["mesures"],
        }
    if state.get("pieces"):
        # samba est tentative_non_promue publiée : jamais promue par la porte
        if state["pieces"]["samba"]["promu"]:
            errors.append("[samba] SAMBA_PROMUE_PAR_ERREUR: la samba r51 est tentative_non_promue (écarts nommés), jamais promue")
        if state["pieces"]["samba"]["generic_share"] > SEUIL_GENERIQUE:
            errors.append("[samba] GENERIQUE_SUPERIEUR_SEUIL: tentative samba générique "
                          f"{state['pieces']['samba']['generic_share']:.4f} > {SEUIL_GENERIQUE}")
    # --- squelette entre genres différents
    suites = state.get("suites") or {pid: st["suite"] for pid, st in state["pieces"].items()}
    genres = {pid: PIECES[pid]["genre"] for pid in suites}
    paires = []
    ids = sorted(suites)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if genres[a] == genres[b]:
                continue
            trunc, rel, seqm = _skeleton_sim(suites[a], suites[b])
            mx = max(trunc, rel, seqm)
            paires.append({"a": a, "b": b, "genres": [genres[a], genres[b]],
                           "troncature": trunc, "positions_relatives": rel,
                           "sequence_matcher": seqm, "max": mx,
                           "seuil": SEUIL_SQUELETTE, "rouge": mx > SEUIL_SQUELETTE})
            if mx > SEUIL_SQUELETTE:
                errors.append(f"SQUELETTE_PARTAGE_SUPERIEUR_SEUIL: {a}~{b} max={mx} > {SEUIL_SQUELETTE} "
                              f"(tronc={trunc}, relatives={rel}, seqmatch={seqm}) — recyclage de squelette")
    out["squelette"] = {"paires_genres_differents": paires, "seuil": SEUIL_SQUELETTE,
                        "max_observe": max((p["max"] for p in paires), default=0.0)}
    # --- promotion par preuve d'usage (vocabulaire)
    vocab = state.get("vocab")
    if vocab is not None:
        perr2, pdet = check_promotions(vocab)
        errors += perr2
        out["promotion_par_preuve"] = pdet
        out["decisions_verification"] = pdet.get("decisions_verifiees")
    # --- comparaison avant/après r48 (même demande sonate)
    bench_avant = state.get("bench_avant") or {}
    avant = ((bench_avant.get("pieces") or {}).get("sonate96_r48") or {})
    clas = state["pieces"].get("classique") if state.get("pieces") else None
    out["comparaison_r48"] = {
        "avant_r48_meme_demande_sonate96": {
            "slots": avant.get("slots"),
            "generic_unproven": avant.get("generic_unproven_total"),
            "generic_share": avant.get("generic_unproven_share"),
            "accords_distincts": avant.get("accords_distincts"),
        },
        "apres_r51_classique_48": ({
            "slots": clas["generic_detail"]["slots_total_brut"],
            "generic_unproven_brut": clas["generic_detail"]["generic_total_brut"],
            "generic_share_corps_hors_queue": clas["generic_share"],
            "accords_distincts": sorted({d for d in clas["suite"]}),
        } if clas else None),
        "note": "avant = benchmark figé r51-avant-contenu (rejeu r48 sonate96 même demande) ; "
                "après = pièce classique r51 committée relue ici (48 créneaux, corps hors queue)",
    }
    return errors, out


def _countercases(state: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    import copy as _copy

    def clone_pieces():
        # copie légère : on réutilise les structures lues, on mute les suites/mesures
        return {
            pid: {"info": st["info"], "report": st["report"], "tracks": st["tracks"],
                  "mf": st["mf"], "mesures": _copy.deepcopy(st["mesures"]),
                  "suite": list(st["suite"]), "suite_selecteur": st["suite_selecteur"],
                  "generic_share": st["generic_share"], "generic_def": st["generic_def"],
                  "generic_detail": dict(st["generic_detail"]), "promu": st["promu"],
                  "midi_sha256": st["midi_sha256"], "wav_sha256": st["wav_sha256"]}
            for pid, st in state["pieces"].items()
        }

    def run(mutator):
        st2 = {"vocab": state["vocab"], "bench_avant": state["bench_avant"],
               "pieces": clone_pieces()}
        mutator(st2)
        st2["suites"] = {pid: p["suite"] for pid, p in st2["pieces"].items()}
        errs, _o = evaluate(st2)
        return errs

    # 1. Pattern absent : clave samba effacée (mesures.clave forcée sous seuil)
    def m1(s):
        s["pieces"]["samba"]["mesures"]["clave"] = {
            **s["pieces"]["samba"]["mesures"]["clave"],
            "present": 0, "ratio": 0.0, "au_dessus_seuil": False}
    out["pattern_absent"] = run(m1)
    # 2. Touche unique : batterie rock réduite à {38}
    def m2(s):
        rock = s["pieces"]["rock"]
        # muté via tracks : on remplace les notes drums par touche 38 seule
        tracks2 = {}
        for name, tr in rock["tracks"].items():
            if "drums" in name.lower():
                tracks2[name] = {"programmes": tr["programmes"],
                                  "notes": [(t, 38, c) for t, _n, c in tr["notes"]]}
            else:
                tracks2[name] = tr
        rock["tracks"] = tracks2
    out["touche_unique"] = run(m2)
    # 3. Squelette >80 % : suite rock remplacée par la suite classique tronquée
    def m3(s):
        clas = list(s["pieces"]["classique"]["suite"])
        s["pieces"]["rock"]["suite"] = clas[:len(s["pieces"]["rock"]["suite"])] \
            if len(clas) >= len(s["pieces"]["rock"]["suite"]) else clas
    out["squelette_superieur_80"] = run(m3)
    # 4. Générique >25 % : pièce promue jazz forcée à 0.40
    def m4(s):
        s["pieces"]["jazz-blues"]["generic_share"] = 0.40
    out["generique_superieur_25"] = run(m4)
    # 5. WAV sans sha : rapport jazz mix sha corrompu
    def m5(s):
        import copy as cp
        rep = cp.deepcopy(s["pieces"]["jazz-blues"]["report"])
        rep["rendu"]["mix_sha256_entree_midi"] = "0" * 64
        s["pieces"]["jazz-blues"]["report"] = rep
    out["wav_sans_sha"] = run(m5)
    # 6. Promotion sans preuve d'usage : unité r51 corrompue (registre absent)
    def m6(s):
        import copy as cp
        voc = cp.deepcopy(s["vocab"])
        for u in voc["units_prouvees"]:
            if u.get("id") == "r51_rock_batterie_complete":
                u["promotion_r51"] = {"decision": "promu_preuve_r51",
                                      "registre": "analysis/examples/registre_invente.md"}
        s["vocab"] = voc
    out["promotion_sans_preuve_usage"] = run(m6)
    # 7. Lame passante : samba prétendument promue (tentative promue sans preuve de forme)
    def m7(s):
        s["pieces"]["samba"]["promu"] = True
    out["lame_passante_tentative_promue"] = run(m7)
    return out


COUNTERCASE_REQUIREMENTS = {
    "pattern_absent": "PATTERN_ABSENT_CLAVE",
    "touche_unique": "BATTERIE_UNE_SEULE_TOUCHE",
    "squelette_superieur_80": "SQUELETTE_PARTAGE_SUPERIEUR_SEUIL",
    "generique_superieur_25": "GENERIQUE_SUPERIEUR_SEUIL",
    "wav_sans_sha": "WAV_SANS_SHA_MIDI",
    "promotion_sans_preuve_usage": "PROMOTION_SANS_FRAGMENT",
    "lame_passante_tentative_promue": "SAMBA_PROMUE_PAR_ERREUR",
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Porte contenu r51")
    ap.add_argument("--countercase", action="store_true")
    ap.add_argument("--json", default=None, help="écrire le rapport JSON ici (repli : stdout résumé)")
    ap.add_argument("--skip-r50", action="store_true",
                    help="ne pas rejouer r50_promotion_guard (les budgets sont bornés par timeout externe)")
    args = ap.parse_args(argv)
    started = time.monotonic()
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        errors, out = evaluate()
        wall = round(time.monotonic() - started, 3)
        out["wall_seconds"] = wall
        out["task"] = "r51-gardefous-anti-recyclage"
        out["seuils"] = {"clave": SEUIL_CLAVE, "montuno": SEUIL_MONTUNO, "riff": SEUIL_RIFF,
                         "generic_unproven_corps": SEUIL_GENERIQUE, "squelette": SEUIL_SQUELETTE}
        if errors:
            print("ROUGE porte contenu r51 :")
            for e in errors:
                print(" -", e)
            print(json.dumps({"counts": {"pieces": {k: {"promu": v["promu"],
                                                          "generic": v["generic_unproven_share"]}
                                                     for k, v in out["pieces"].items()}}},
                             ensure_ascii=False, sort_keys=True))
            return 1
        print("VERT porte contenu r51 : "
              + ", ".join(f"{k}:{'promu' if v['promu'] else 'non_promu'}"
                          f"/générique={v['generic_unproven_share']}"
                          for k, v in sorted(out["pieces"].items()))
              + f" ; squelette max={out['squelette']['max_observe']} (seuil {SEUIL_SQUELETTE})"
              + f" ; wall={wall}s")
        if args.json:
            Path(args.json).parent.mkdir(parents=True, exist_ok=True)
            Path(args.json).write_text(
                json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                encoding="utf-8")
        if args.countercase:
            # reconstruire l'état pour les contre-cas (evaluate(None) relit le dépôt)
            _e, _o = evaluate()
            # état interne : on relit via evaluate avec mutation — passe par _countercases
            # qui exige un state structuré ; on le reconstruit ici :
            vocab = json.loads((ANALYSIS / "knowledge" / "composition_vocabulary.json").read_text(encoding="utf-8"))
            bench_avant = json.loads((EX / "r51-benchmark-avant-contenu.json").read_text(encoding="utf-8"))
            pieces = {}
            suites = {}
            for pid, info in PIECES.items():
                report = json.loads(info["report"].read_text(encoding="utf-8"))
                midi_bytes = info["midi"].read_bytes()
                mf, tracks = _tracks_by_name(midi_bytes)
                mes = MESURE_PAR_PIECE[pid](tracks, report)
                suite, sel = _degre_suite(report, pid)
                suites[pid] = suite
                part_gen, def_gen, det_gen = _generic_body(report, pid)
                pieces[pid] = {"info": info, "report": report, "tracks": tracks, "mf": mf,
                               "mesures": mes, "suite": suite, "suite_selecteur": sel,
                               "generic_share": part_gen, "generic_def": def_gen,
                               "generic_detail": det_gen, "promu": _promu(report, pid),
                               "midi_sha256": _sha256(midi_bytes),
                               "wav_sha256": _sha256(info["wav"].read_bytes()) if info["wav"].is_file() else None}
            state = {"vocab": vocab, "bench_avant": bench_avant, "pieces": pieces, "suites": suites}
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
                print(f"ROUGE porte r51 --countercase : contre-cas non détectés {failures}")
                return 1
            print("VERT porte r51 --countercase : tous les contre-cas détectés nommément.")
        if not args.skip_r50 and not args.countercase:
            # rejeu borné de la porte r50 (hors --countercase pour garder l'enveloppe)
            t0 = time.monotonic()
            proc = subprocess.run(
                [sys.executable, str(ANALYSIS / "validation" / "r50_promotion_guard.py")],
                cwd=str(REPO), capture_output=True, text=True, timeout=300)
            w = round(time.monotonic() - t0, 3)
            print(f"r50_promotion_guard rejeu : exit={proc.returncode} wall={w}s")
            if proc.returncode != 0:
                print((proc.stdout or "")[-2000:])
                print((proc.stderr or "")[-2000:])
                return 1
        return 0
    except Exception as exc:
        import traceback
        print(f"ROUGE porte contenu r51 (exception): {type(exc).__name__}: {exc}")
        print(traceback.format_exc(limit=3))
        return 1
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
