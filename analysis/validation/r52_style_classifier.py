"""R52 — Classifieur de style borné sur les profils validés (r52-style-study).

Règles explicites et seuils publiés AVANT mesure (constantes ci-dessous,
figures dans ``scores-temoins.json`` sous ``seuils_et_regles``) : aucun
modèle opaque, aucun LLM. Traits = projections des mêmes détecteurs que
les profils (``rhythmic_context``/swing+backbeat, ``pulse_context``,
``clock_context``, ``tonal_context``) + lecture MIDI brute (notes,
touches canal 9). Sont exclus du classifieur, nommément : 
``orchestral_texture_context`` (registre recouvrant tous les genres ;
coût mesuré en amont : 52,07 s sur un témoin opéra de 1400 notes contre
1,55 s pour ``rhythmic_context``) et ``formal_context`` (blocs 10–640
sur tous les genres, non discriminant). 

Témoins : les mêmes témoins nommés que les profils (importés de
``r52_style_study``) — limite nommée : les taux publiés sont une
reconnaissance sur les témoins des profils, PAS une généralisation
disjointe, SAUF les 11 témoins opéra (``corpus/opera``) qui n'ont servi
à aucun profil de genre et sont évalués comme ``classique`` disjoint.
``pop`` n'est pas un verdict possible : aucun MIDI pop au dépôt
(paquet privé, genre non vérifié — voir profils, périmètre sans
preuve) ; le garde-fou « classique non classé pop » est donc vérifié
comme « aucun classique → rock/funk (genre canal 9 le plus proche) ».

Score par genre : (poids validants − poids contraires) / poids validants
maximal du genre, borné à [0, 1]. Éligibilité : chaque genre exige son
trait discriminant principal mesuré (sinon score publié mais verdict
impossible pour ce genre). Verdict = meilleur genre éligible si
score >= 0.50 et marge sur le second >= 0.15 ; sinon refus nommé
« style non identifiable » avec motif (silence / entrée trop courte /
aucun trait discriminant / ambiguïté). Confidence (non probabiliste) :
min(plafond_genre, 0.5*meilleur_score + 0.5*marge), plafond 0.49 si le
profil du genre repose sur n<=1 témoin, sinon 0.85.

Sorties : ``analysis/examples/r52-style-study/scores-temoins.json`` et
``classification.md``. ``--countercase`` ajoute le garde-fou rouge :
exit 1 si un classique est classé rock/funk, ou si silence / entrée
courte synthétiques ne sont pas refusés nommément.

Usage :
  timeout 600 python3 analysis/validation/r52_style_classifier.py
  timeout 600 python3 analysis/validation/r52_style_classifier.py --countercase
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu_analysis.detectors import (  # noqa: E402
    clock_context,
    pulse_context,
    rhythmic_context,
    tonal_context,
)
from anamu_analysis.midi_io import read_midi  # noqa: E402
from r52_style_study import OPERA_IDS, WITNESSES  # noqa: E402

OUTDIR = ANALYSIS / "examples" / "r52-style-study"
OUT_JSON = OUTDIR / "scores-temoins.json"
OUT_MD = OUTDIR / "classification.md"
TMP = Path(os.environ.get(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))

MAX_NOTES = 3000
# --- seuils publiés avant mesure -------------------------------------------
MIN_NOTES = 20            # en dessous : refus « entrée trop courte »
MIN_SCORE = 0.50          # score minimal du meilleur genre éligible
MIN_MARGIN = 0.15         # marge minimale sur le second genre éligible
REFUS = "style non identifiable"
# n de témoins du profil r52-style-study par genre (plafond de confidence)
PROFILE_N = {"samba/bossa": 1, "jazz/blues": 7, "rock/funk": 6,
             "moderne/film/voix": 4, "classique": 1}
GENRES = ["samba/bossa", "jazz/blues", "rock/funk",
          "moderne/film/voix", "classique"]
POP_PROXY = "rock/funk"  # « pop » n'existe pas comme verdict (sans MIDI)

# Règles par genre : (id, poids, description) — satisfaites explicitement
# dans _score_genre ci-dessous, une à une, avec la valeur mesurée citée.
REGLES = {
    "samba/bossa": [
        ("S_clave76_present", 3, "touche canal 9 GM76 présente (discriminant)"),
        ("S_touches_2_a_4", 1, "2 <= touches canal 9 distinctes <= 4"),
        ("S_swing_droit", 1, "swing_ratio_nominal_mediane mesuré dans [0.9, 1.1]"),
        ("S_sans_backbeat", 1, "backbeat non mesuré ou < 0.5"),
    ],
    "jazz/blues": [
        ("J_swing_inegal", 3, "swing_ratio_nominal_mediane >= 1.5 (discriminant)"),
        ("J_touches_riches", 1, "touches canal 9 distinctes >= 5"),
        ("J_backbeat", 1, "backbeat_presence >= 0.5"),
        ("J_pivot_tonal", 1, "pivot_tonal_presence >= 1"),
        ("J_touches_presentes", 1, "touches canal 9 distinctes >= 3"),
    ],
    "rock/funk": [
        ("R_backbeat", 3, "backbeat_presence >= 0.5 (discriminant)"),
        ("R_swing_droit", 1, "swing mesuré dans [0.9, 1.1]"),
        ("R_kick_snare_36_38", 2, "touches 36 et 38 présentes au canal 9"),
        ("R_frappe_gm38", 1, "backbeat_frappe_gm38_mediane >= 2"),
        ("R_touches_3_a_4", 1, "3 <= touches canal 9 distinctes <= 4"),
    ],
    "moderne/film/voix": [
        ("M_horloge", 3, "horloge_changements >= 2 (discriminant)"),
        ("M_pulse", 1, "pulse_relations >= 16"),
        ("M_pivot2", 1, "pivot_tonal_presence >= 2"),
        ("M_sans_canal9", 1, "aucune touche canal 9"),
        ("M_swing_droit", 1, "swing mesuré dans [0.9, 1.1]"),
        ("M_pulse_et_pivot", 2, "pulse >= 16 et pivot >= 2 (discriminant conjoint)"),
    ],
    "classique": [
        ("C_absence_canal9_backbeat", 2, "aucune touche canal 9 et backbeat non mesuré ou < 0.5"),
        ("C_pulse", 2, "pulse_relations >= 16 (discriminant positif)"),
        ("C_pivot", 1, "pivot_tonal_presence >= 1"),
    ],
}
# (id, poids de pénalité, description) — traits contraires mesurés
CONTRAIRES = {
    "samba/bossa": [
        ("S_swing_inegal_contraire", 2, "swing >= 1.5"),
        ("S_backbeat_rock_contraire", 2, "touche 38 et backbeat >= 0.5"),
        ("S_sans_canal9_contraire", 2, "aucune touche canal 9"),
    ],
    "jazz/blues": [
        ("J_clave_contraire", 2, "clave GM76 présente"),
        ("J_aucun_rythme_contraire", 1, "aucune touche canal 9 et swing non mesuré"),
        ("J_kit_rock_droit_contraire", 1, "kit exactement {36,38,42} avec swing dans [0.9, 1.1]"),
    ],
    "rock/funk": [
        ("R_swing_inegal_contraire", 3, "swing >= 1.5"),
        ("R_clave_contraire", 2, "clave GM76 présente"),
        ("R_sans_canal9_contraire", 2, "aucune touche canal 9"),
        ("R_horloge_contraire", 1, "horloge_changements >= 2"),
    ],
    "moderne/film/voix": [
        ("M_backbeat_contraire", 2, "backbeat_presence >= 0.5"),
        ("M_clave_contraire", 2, "clave GM76 présente"),
        ("M_swing_inegal_contraire", 1, "swing >= 1.5"),
    ],
    "classique": [
        ("C_canal9_contraire", 2, "au moins une touche canal 9"),
        ("C_backbeat_contraire", 2, "backbeat_presence >= 0.5"),
        ("C_swing_inegal_contraire", 1, "swing >= 1.5"),
        ("C_horloge_contraire", 2, "horloge_changements >= 2"),
        ("C_pivot2_contraire", 2, "pivot_tonal_presence >= 2"),
    ],
}
MAX_EARNED = {g: sum(w for _, w, _ in r) for g, r in REGLES.items()}


def _frac(v):
    if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and v[1]:
        return v[0] / v[1]
    return float(v) if isinstance(v, (int, float)) else None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _measure(path_rel: str, profile: str) -> tuple[dict, dict]:
    """Traits mesurés (mêmes définitions que r52_style_study) + métadonnées.

    Différence nommée : touches canal 9 et clave sont TOUJOURS mesurées
    (0 si aucune note canal 9, dès qu'il y a des notes) — valeur 0 citée
    plutôt qu'absence de champ. Détecteurs exclus : orchestral/formal
    (voir docstring), percussion (la lecture brute suffit pour canal 9).
    """
    path = REPO / path_rel
    t0 = time.time()
    feats = read_midi(path, profile)
    notes = feats["notes"]
    errors: dict[str, str] = {}
    canal9 = sorted({n["midi_key"] for n in notes if n["channel"] == 9})
    traits: dict[str, dict] = {}
    versions: dict[str, int] = {}

    def run(name, fn):
        try:
            obs = fn(feats)
            for o in obs:
                versions[name] = o.get("detector_version", 1)
            return obs
        except Exception as e:
            errors[name] = f"{type(e).__name__}: {e}"
            return []

    if notes:
        traits["touches_canal9_distinctes"] = {
            "valeur": float(len(canal9)), "touches": canal9,
            "detecteur": "lecture_brute_notes_canal9"}
        traits["clave_presence_gm76"] = {
            "valeur": 1.0 if 76 in canal9 else 0.0, "present": 76 in canal9,
            "detecteur": "lecture_brute_notes_canal9"}
    rh = run("rhythmic_context", rhythmic_context) if notes else []
    pu = run("pulse_context", pulse_context) if notes else []
    ck = run("clock_context", clock_context) if notes else []
    to = run("tonal_context", tonal_context) if notes else []

    ratios: list[float] = []
    backbeat_bars = backbeat_total = 0
    gm38_par_barre: list[int] = []
    for o in rh:
        obs = o["observed"]
        if o["kind"] == "unequal_pair_context":
            for p in obs.get("nominal_pairs") or []:
                r = _frac(p.get("ratio"))
                if r is not None:
                    ratios.append(r)
        if o["kind"] == "subdivision_backbeat_context":
            backbeat_total += 1
            ev = obs.get("snare_evidence") or {}
            if any(pat.get("support") for pat in ev.get("patterns") or []):
                backbeat_bars += 1
            gm38_par_barre.append(sum(
                1 for ph in ev.get("phases") or [] for _ in (ph.get("note_ids") or [])))
    if ratios:
        traits["swing_ratio_nominal_mediane"] = {
            "valeur": statistics.median(ratios), "n_paires_nominales": len(ratios),
            "min": min(ratios), "max": max(ratios), "detecteur": "rhythmic_context"}
    if backbeat_total:
        traits["backbeat_presence"] = {
            "valeur": backbeat_bars / backbeat_total,
            "barres_avec_support": backbeat_bars, "barres_total": backbeat_total,
            "detecteur": "rhythmic_context"}
    if gm38_par_barre:
        traits["backbeat_frappe_gm38_mediane"] = {
            "valeur": float(statistics.median(gm38_par_barre)),
            "min": min(gm38_par_barre), "max": max(gm38_par_barre),
            "detecteur": "rhythmic_context"}
    if pu:
        traits["pulse_relations"] = {
            "valeur": float(len(pu)), "detecteur": "pulse_context"}
    if ck:
        ratios_q = []
        for o in ck:
            r = _frac((o["observed"].get("clock_relation") or {}).get(
                "quarter_duration_ratio_after_to_before"))
            if r is not None:
                ratios_q.append(r)
        traits["horloge_changements"] = {
            "valeur": float(len(ck)),
            "quarter_ratio_mediane": statistics.median(ratios_q) if ratios_q else None,
            "detecteur": "clock_context"}
    if to:
        traits["pivot_tonal_presence"] = {
            "valeur": float(len(to)), "detecteur": "tonal_context"}
    meta = {"notes": len(notes), "canal9_touches": canal9,
            "duree_s": round(time.time() - t0, 3), "versions": versions,
            "erreurs_detecteurs": errors}
    return traits, meta


def _val(traits: dict, tid: str):
    t = traits.get(tid)
    return t.get("valeur") if t else None


def _swing_droit(swing) -> bool:
    return swing is not None and 0.9 <= swing <= 1.1


def _score_genre(genre: str, traits: dict, meta: dict) -> dict:
    """Score borné [0,1] d'un genre : validants cités, contraires cités."""
    touches = meta["canal9_touches"]
    swing = _val(traits, "swing_ratio_nominal_mediane")
    backbeat = _val(traits, "backbeat_presence")
    pulse = _val(traits, "pulse_relations")
    pivot = _val(traits, "pivot_tonal_presence")
    horloge = _val(traits, "horloge_changements")
    gm38 = _val(traits, "backbeat_frappe_gm38_mediane")
    clave = _val(traits, "clave_presence_gm76")
    validants, contraires = [], []
    non_mesures = []

    def hit(rid, trait, valeur, detail=""):
        w = dict((i, wt) for i, wt, _ in REGLES[genre])[rid]
        validants.append({"regle": rid, "trait": trait, "valeur": valeur,
                          "poids": w, "detail": detail})

    def miss(rid, trait, valeur):
        non_mesures.append({"regle": rid, "trait": trait, "valeur": valeur})

    def pen(pid, trait, valeur, detail=""):
        w = dict((i, wt) for i, wt, _ in CONTRAIRES[genre])[pid]
        contraires.append({"regle": pid, "trait": trait, "valeur": valeur,
                           "penalite": w, "detail": detail})

    tc = len(touches)
    if genre == "samba/bossa":
        (hit("S_clave76_present", "clave_presence_gm76", clave) if clave == 1.0
         else miss("S_clave76_present", "clave_presence_gm76", clave))
        (hit("S_touches_2_a_4", "touches_canal9_distinctes", float(tc)) if 2 <= tc <= 4
         else miss("S_touches_2_a_4", "touches_canal9_distinctes", float(tc)))
        (hit("S_swing_droit", "swing_ratio_nominal_mediane", swing) if _swing_droit(swing)
         else miss("S_swing_droit", "swing_ratio_nominal_mediane", swing))
        (hit("S_sans_backbeat", "backbeat_presence", backbeat) if backbeat is None or backbeat < 0.5
         else miss("S_sans_backbeat", "backbeat_presence", backbeat))
        if swing is not None and swing >= 1.5:
            pen("S_swing_inegal_contraire", "swing_ratio_nominal_mediane", swing)
        if 38 in touches and backbeat is not None and backbeat >= 0.5:
            pen("S_backbeat_rock_contraire", "backbeat_presence", backbeat,
                f"touches={touches}")
        if tc == 0 and meta["notes"] >= MIN_NOTES:
            pen("S_sans_canal9_contraire", "touches_canal9_distinctes", 0.0)
        eligible = clave == 1.0
        elig_motif = "clave GM76 mesurée présente" if eligible else \
            "discriminant principal absent : clave_presence_gm76 != 1"
    elif genre == "jazz/blues":
        (hit("J_swing_inegal", "swing_ratio_nominal_mediane", swing) if swing is not None and swing >= 1.5
         else miss("J_swing_inegal", "swing_ratio_nominal_mediane", swing))
        (hit("J_touches_riches", "touches_canal9_distinctes", float(tc)) if tc >= 5
         else miss("J_touches_riches", "touches_canal9_distinctes", float(tc)))
        (hit("J_backbeat", "backbeat_presence", backbeat) if backbeat is not None and backbeat >= 0.5
         else miss("J_backbeat", "backbeat_presence", backbeat))
        (hit("J_pivot_tonal", "pivot_tonal_presence", pivot) if pivot is not None and pivot >= 1
         else miss("J_pivot_tonal", "pivot_tonal_presence", pivot))
        (hit("J_touches_presentes", "touches_canal9_distinctes", float(tc)) if tc >= 3
         else miss("J_touches_presentes", "touches_canal9_distinctes", float(tc)))
        if clave == 1.0:
            pen("J_clave_contraire", "clave_presence_gm76", clave)
        if tc == 0 and swing is None and meta["notes"] >= MIN_NOTES:
            pen("J_aucun_rythme_contraire", "touches_canal9_distinctes", 0.0,
                "swing non mesuré")
        if _swing_droit(swing) and set(touches) == {36, 38, 42}:
            pen("J_kit_rock_droit_contraire", "swing_ratio_nominal_mediane", swing,
                f"touches={touches}")
        eligible = swing is not None and swing >= 1.5
        elig_motif = "swing mesuré >= 1.5" if eligible else \
            "discriminant principal absent : swing_ratio_nominal_mediane < 1.5 ou non mesuré"
    elif genre == "rock/funk":
        (hit("R_backbeat", "backbeat_presence", backbeat) if backbeat is not None and backbeat >= 0.5
         else miss("R_backbeat", "backbeat_presence", backbeat))
        (hit("R_swing_droit", "swing_ratio_nominal_mediane", swing) if _swing_droit(swing)
         else miss("R_swing_droit", "swing_ratio_nominal_mediane", swing))
        (hit("R_kick_snare_36_38", "touches_canal9_distinctes", float(tc),
             f"touches={touches}") if 36 in touches and 38 in touches
         else miss("R_kick_snare_36_38", "touches_canal9_distinctes", float(tc)))
        (hit("R_frappe_gm38", "backbeat_frappe_gm38_mediane", gm38) if gm38 is not None and gm38 >= 2
         else miss("R_frappe_gm38", "backbeat_frappe_gm38_mediane", gm38))
        (hit("R_touches_3_a_4", "touches_canal9_distinctes", float(tc)) if 3 <= tc <= 4
         else miss("R_touches_3_a_4", "touches_canal9_distinctes", float(tc)))
        if swing is not None and swing >= 1.5:
            pen("R_swing_inegal_contraire", "swing_ratio_nominal_mediane", swing)
        if clave == 1.0:
            pen("R_clave_contraire", "clave_presence_gm76", clave)
        if tc == 0 and meta["notes"] >= MIN_NOTES:
            pen("R_sans_canal9_contraire", "touches_canal9_distinctes", 0.0)
        if horloge is not None and horloge >= 2:
            pen("R_horloge_contraire", "horloge_changements", horloge)
        eligible = (backbeat is not None and backbeat >= 0.5) or (
            36 in touches and 38 in touches and _swing_droit(swing))
        elig_motif = "backbeat >= 0.5 ou kit 36+38 avec swing droit" if eligible else \
            "discriminant principal absent : ni backbeat >= 0.5, ni kit 36+38/swing droit"
    elif genre == "moderne/film/voix":
        (hit("M_horloge", "horloge_changements", horloge) if horloge is not None and horloge >= 2
         else miss("M_horloge", "horloge_changements", horloge))
        (hit("M_pulse", "pulse_relations", pulse) if pulse is not None and pulse >= 16
         else miss("M_pulse", "pulse_relations", pulse))
        (hit("M_pivot2", "pivot_tonal_presence", pivot) if pivot is not None and pivot >= 2
         else miss("M_pivot2", "pivot_tonal_presence", pivot))
        (hit("M_sans_canal9", "touches_canal9_distinctes", float(tc)) if tc == 0 and meta["notes"] >= MIN_NOTES
         else miss("M_sans_canal9", "touches_canal9_distinctes", float(tc)))
        (hit("M_swing_droit", "swing_ratio_nominal_mediane", swing) if _swing_droit(swing)
         else miss("M_swing_droit", "swing_ratio_nominal_mediane", swing))
        (hit("M_pulse_et_pivot", "pulse_relations+pivot_tonal_presence",
             {"pulse_relations": pulse, "pivot_tonal_presence": pivot})
         if pulse is not None and pulse >= 16 and pivot is not None and pivot >= 2
         else miss("M_pulse_et_pivot", "pulse_relations+pivot_tonal_presence",
                   {"pulse_relations": pulse, "pivot_tonal_presence": pivot}))
        if backbeat is not None and backbeat >= 0.5:
            pen("M_backbeat_contraire", "backbeat_presence", backbeat)
        if clave == 1.0:
            pen("M_clave_contraire", "clave_presence_gm76", clave)
        if swing is not None and swing >= 1.5:
            pen("M_swing_inegal_contraire", "swing_ratio_nominal_mediane", swing)
        eligible = (horloge is not None and horloge >= 2) or (
            pulse is not None and pulse >= 16 and pivot is not None and pivot >= 2)
        elig_motif = "horloge >= 2 ou pulse>=16 et pivot>=2" if eligible else \
            "discriminant principal absent : ni horloge >= 2, ni pulse>=16+pivot>=2"
    else:  # classique
        (hit("C_absence_canal9_backbeat", "touches_canal9_distinctes", float(tc),
             f"backbeat_presence={backbeat}")
         if tc == 0 and (backbeat is None or backbeat < 0.5) and meta["notes"] >= MIN_NOTES
         else miss("C_absence_canal9_backbeat", "touches_canal9_distinctes", float(tc)))
        (hit("C_pulse", "pulse_relations", pulse) if pulse is not None and pulse >= 16
         else miss("C_pulse", "pulse_relations", pulse))
        (hit("C_pivot", "pivot_tonal_presence", pivot) if pivot is not None and pivot >= 1
         else miss("C_pivot", "pivot_tonal_presence", pivot))
        if tc >= 1:
            pen("C_canal9_contraire", "touches_canal9_distinctes", float(tc),
                f"touches={touches}")
        if backbeat is not None and backbeat >= 0.5:
            pen("C_backbeat_contraire", "backbeat_presence", backbeat)
        if swing is not None and swing >= 1.5:
            pen("C_swing_inegal_contraire", "swing_ratio_nominal_mediane", swing)
        if horloge is not None and horloge >= 2:
            pen("C_horloge_contraire", "horloge_changements", horloge)
        if pivot is not None and pivot >= 2:
            pen("C_pivot2_contraire", "pivot_tonal_presence", pivot)
        eligible = pulse is not None and pulse >= 16
        elig_motif = "pulse_relations mesuré >= 16" if eligible else \
            "discriminant positif absent : pulse_relations < 16 ou non mesuré (absences seules insuffisantes)"

    earned = sum(v["poids"] for v in validants)
    penalty = sum(c["penalite"] for c in contraires)
    score = max(0.0, min(1.0, (earned - penalty) / MAX_EARNED[genre]))
    return {"genre": genre, "score_borne": round(score, 4),
            "poids_validants_obtenus": earned, "poids_contraires": penalty,
            "poids_validants_max": MAX_EARNED[genre],
            "eligible": eligible, "eligibilite": elig_motif,
            "traits_validants": validants, "traits_contraires": contraires,
            "regles_non_satisfaites": non_mesures}


def classify(traits: dict, meta: dict) -> dict:
    scores = {g: _score_genre(g, traits, meta) for g in GENRES}
    elig = sorted((s for s in scores.values() if s["eligible"]),
                  key=lambda s: -s["score_borne"])
    base = {"verdict_genre": None, "refus": REFUS, "motif_refus": None,
            "confidence": 0.0, "scores_par_genre": scores}
    if meta["notes"] == 0:
        base["motif_refus"] = "silence : 0 note mesurée (aucun trait mesurable)"
        return base
    if meta["notes"] < MIN_NOTES:
        base["motif_refus"] = (
            f"entrée trop courte : {meta['notes']} notes < seuil {MIN_NOTES} "
            "publié avant mesure")
        return base
    if not elig:
        base["motif_refus"] = (
            "aucun trait discriminant : aucun genre éligible "
            "(discriminant principal non mesuré pour les 5 genres)")
        return base
    best = elig[0]
    second_score = elig[1]["score_borne"] if len(elig) > 1 else 0.0
    second_genre = elig[1]["genre"] if len(elig) > 1 else None
    margin = round(best["score_borne"] - second_score, 4)
    base["meilleur_score_eligible"] = best["score_borne"]
    base["second_genre_eligible"] = second_genre
    base["second_score_eligible"] = second_score
    base["marge"] = margin
    if best["score_borne"] < MIN_SCORE:
        base["motif_refus"] = (
            f"aucun trait discriminant suffisant : meilleur score éligible "
            f"{best['genre']}={best['score_borne']} < seuil {MIN_SCORE}")
        return base
    if margin < MIN_MARGIN:
        base["motif_refus"] = (
            f"ambiguïté : {best['genre']}={best['score_borne']} contre "
            f"{second_genre}={second_score}, marge {margin} < seuil {MIN_MARGIN}")
        return base
    plafond = 0.49 if PROFILE_N[best["genre"]] <= 1 else 0.85
    conf = min(plafond, 0.5 * best["score_borne"] + 0.5 * margin)
    base.update({"verdict_genre": best["genre"], "refus": None,
                 "motif_refus": None, "confidence": round(conf, 4),
                 "confidence_formule": "min(plafond, 0.5*score + 0.5*marge), non probabiliste",
                 "confidence_plafond": plafond,
                 "plafond_raison": (f"profil {best['genre']} n={PROFILE_N[best['genre']]} témoin"
                                     if plafond < 0.85 else
                                     f"profil {best['genre']} n={PROFILE_N[best['genre']]} témoins")})
    return base


def _witness_entry(genre_attendu, wid, rel, profile, nature):
    path = REPO / rel
    traits, meta = _measure(rel, profile)
    verdict = classify(traits, meta)
    outcome = ("refuse" if verdict["verdict_genre"] is None
               else "reconnu" if verdict["verdict_genre"] == genre_attendu
               else "confondu")
    return {"id_source": wid, "genre_attendu": genre_attendu,
            "nature": nature, "chemin": rel, "profil_midi": profile,
            "sha256": _sha256(path), "notes": meta["notes"],
            "canal9_touches": meta["canal9_touches"],
            "traits_meses": traits, "versions_detecteurs": meta["versions"],
            "erreurs_detecteurs": meta["erreurs_detecteurs"],
            "duree_s": meta["duree_s"], "issue": outcome, **verdict}


def _make_countercase_files() -> dict:
    """Silence (0 note) et entrée courte (3 notes) synthétiques bornés."""
    import mido
    TMP.mkdir(parents=True, exist_ok=True)
    silence = TMP / "r52-countercase-silence.mid"
    mid = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    tr.append(mido.MetaMessage("end_of_track", time=480))
    mid.save(str(silence))

    court = TMP / "r52-countercase-court-3notes.mid"
    mid = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    for pitch in (60, 64, 67):
        tr.append(mido.Message("note_on", note=pitch, velocity=90, time=0))
        tr.append(mido.Message("note_off", note=pitch, velocity=0, time=240))
    tr.append(mido.MetaMessage("end_of_track", time=0))
    mid.save(str(court))
    return {"silence": silence, "court": court}


def _countercase_witness(label: str, path: Path) -> dict:
    rel = str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)
    # _measure attend un chemin relatif au dépôt : passe par copie tmp lue
    # via un shim — on mesure directement ici avec le même code.
    t0 = time.time()
    feats = read_midi(path, "gm1")
    meta = {"notes": len(feats["notes"]),
            "canal9_touches": sorted({n["midi_key"] for n in feats["notes"]
                                      if n["channel"] == 9}),
            "duree_s": round(time.time() - t0, 3), "versions": {},
            "erreurs_detecteurs": {}}
    traits: dict = {}
    if meta["notes"]:
        traits["touches_canal9_distinctes"] = {
            "valeur": float(len(meta["canal9_touches"])),
            "touches": meta["canal9_touches"],
            "detecteur": "lecture_brute_notes_canal9"}
        traits["clave_presence_gm76"] = {
            "valeur": 1.0 if 76 in meta["canal9_touches"] else 0.0,
            "present": 76 in meta["canal9_touches"],
            "detecteur": "lecture_brute_notes_canal9"}
    verdict = classify(traits, meta)
    return {"id_source": f"contre-cas/{label}", "genre_attendu": None,
            "nature": "contre_cas_synthetique", "chemin": rel,
            "sha256": _sha256(path), "notes": meta["notes"],
            "canal9_touches": meta["canal9_touches"], "traits_meses": traits,
            "issue": "refuse" if verdict["verdict_genre"] is None else "confondu",
            **verdict}


def build() -> dict:
    t_start = time.time()
    entries: list[dict] = []
    ecarte: list[dict] = []

    def add(genre_attendu, wid, rel, profile, nature):
        if not (REPO / rel).is_file():
            ecarte.append({"id_source": wid, "chemin": rel,
                           "raison": "fichier absent du dépôt"})
            return
        try:
            e = _witness_entry(genre_attendu, wid, rel, profile, nature)
        except Exception as exc:
            ecarte.append({"id_source": wid, "chemin": rel,
                           "raison": f"mesure refusée: {type(exc).__name__}: {exc}"})
            return
        if e["notes"] > MAX_NOTES:
            ecarte.append({"id_source": wid, "chemin": rel,
                           "raison": f"borne dépassée: {e['notes']} notes > {MAX_NOTES}"})
            return
        entries.append(e)

    for genre, wid, rel, profile, nature in WITNESSES:
        add(genre, wid, rel, profile, nature)
    manifest = REPO / "corpus/opera/manifest.json"
    if manifest.is_file():
        by_id = {e2["id"]: e2 for e2 in json.loads(manifest.read_text()).get("entries", [])}
        for wid in OPERA_IDS:
            ent = by_id.get(wid)
            if not ent or not ent.get("score_midi"):
                ecarte.append({"id_source": f"opera/{wid}",
                               "raison": "absent du manifeste opéra"})
                continue
            add("classique", f"opera/{wid}", f"corpus/opera/{ent['score_midi']}",
                "unknown", "contre_epreuve_opera_disjoint")
    else:
        ecarte.append({"id_source": "manifeste",
                       "raison": "corpus/opera/manifest.json absent"})

    # --- taux par genre attendu (détail, aucun taux global) -----------------
    par_genre: dict[str, dict] = {}
    for g in GENRES:
        es = [e for e in entries if e["genre_attendu"] == g]
        rec = [e for e in es if e["issue"] == "reconnu"]
        ref = [e for e in es if e["issue"] == "refuse"]
        conf = [e for e in es if e["issue"] == "confondu"]
        n = len(es)
        par_genre[g] = {
            "n_temoins": n,
            "profil_n_temoins_style_study": PROFILE_N[g],
            "reconnus": [e["id_source"] for e in rec],
            "refuses": [e["id_source"] for e in ref],
            "confondus": [{"id_source": e["id_source"],
                           "predi": e["verdict_genre"]} for e in conf],
            "taux_reconnaissance": round(len(rec) / n, 4) if n else None,
            "taux_refus": round(len(ref) / n, 4) if n else None,
            "taux_confusion": round(len(conf) / n, 4) if n else None,
        }
    paires: dict[tuple[str, str], list[str]] = defaultdict(list)
    for e in entries:
        if e["issue"] == "confondu":
            paires[(e["genre_attendu"], e["verdict_genre"])].append(e["id_source"])
    confusions = [{"attendu": a, "predi": p, "n": len(ids), "temoins": sorted(ids)}
                  for (a, p), ids in sorted(paires.items())]

    # --- contre-cas -----------------------------------------------------------
    paths = _make_countercase_files()
    cc_silence = _countercase_witness("silence", paths["silence"])
    cc_court = _countercase_witness("entree-courte", paths["court"])
    classiques = [e for e in entries if e["genre_attendu"] == "classique"]
    classique_pop = [e["id_source"] for e in classiques
                     if e["verdict_genre"] == POP_PROXY or e["verdict_genre"] == "samba/bossa"]
    garde_fous = {
        "classique_non_classe_pop_rock": {
            "verdict_labels_possibles": GENRES,
            "label_pop_existe": False,
            "proxy_pop_defini": POP_PROXY,
            "temoins_classique_classe_pop_proxy": classique_pop,
            "ok": not classique_pop,
            "lecture": ("« pop » n'est pas un verdict (aucun MIDI pop mesurable au "
                        "dépôt) ; garde-fou = aucun classique (r51 + 11 opéra "
                        "disjoints) en rock/funk ni samba/bossa (genres canal 9)"),
        },
        "silence_refuse": {
            "temoin": cc_silence["id_source"], "notes": cc_silence["notes"],
            "refus": cc_silence["refus"], "motif": cc_silence["motif_refus"],
            "ok": cc_silence["verdict_genre"] is None
                  and "silence" in (cc_silence["motif_refus"] or ""),
        },
        "entree_courte_refusee": {
            "temoin": cc_court["id_source"], "notes": cc_court["notes"],
            "refus": cc_court["refus"], "motif": cc_court["motif_refus"],
            "ok": cc_court["verdict_genre"] is None
                  and "trop courte" in (cc_court["motif_refus"] or ""),
        },
    }
    contre_cas = {"silence": cc_silence, "entree_courte": cc_court,
                  "garde_fous": garde_fous}

    doc = {
        "tache": "r52-classifieur-style-validation",
        "schema": "anamu.r52-style-classifier/1",
        "seuils_et_regles": {
            "publies_avant_mesure": True,
            "min_notes": MIN_NOTES, "min_score": MIN_SCORE,
            "min_marge": MIN_MARGIN, "refus_nom": REFUS,
            "formule_score": "(poids validants - poids contraires)/max validants, borné [0,1]",
            "confidence": "min(plafond, 0.5*score + 0.5*marge) ; plafond 0.49 si profil n<=1 sinon 0.85 ; non probabiliste",
            "regles": REGLES, "contraires": CONTRAIRES,
            "detecteurs_exclus_nommes": [
                "orchestral_texture_context (registre : recouvre tous les genres)",
                "formal_context (blocs : 10-640 sur tous les genres)",
                "percussion_context (lecture canal 9 brute équivalente)"],
            "limite_reutilisation_temoins": (
                "seuils dérivés des distributions publiées de r52-style-study "
                "sur les mêmes témoins nommés : taux = re-reconnaissance des "
                "témoins des profils, pas généralisation ; seuls les 11 opéra "
                "sont disjoints (évalués classique, hors profils r51)"),
        },
        "genres_verdict_possibles": GENRES,
        "taux_par_genre": par_genre,
        "confusions_paire_par_paire": confusions,
        "aucun_taux_global_publie": True,
        "temoins": entries,
        "contre_cas": contre_cas,
        "fichiers_ecartes": ecarte,
        "max_notes_par_temoin": MAX_NOTES,
        "duree_s": round(time.time() - t_start, 3),
    }
    return doc


def _fmt(v):
    if v is None:
        return "non mesuré"
    if isinstance(v, float):
        return f"{v:.4g}"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}={_fmt(x)}" for k, x in v.items()) + "}"
    return str(v)


def write_outputs(doc: dict) -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUT_JSON).write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    L: list[str] = []
    L.append("# R52 — Classifieur de style borné : traits mesurés/contraires, refus nommé")
    L.append("")
    L.append("Classifieur déterministe à règles explicites (aucun modèle opaque, "
             "aucun LLM), construit sur les profils mesurés de "
             "`r52-style-study/profils.json`. Seuils et règles ci-dessous sont "
             "publiés dans le script avant toute mesure de cette tâche.")
    L.append("")
    L.append("## Seuils et règles publiés avant mesure")
    L.append("")
    L.append(f"- refus nommé : **« {REFUS} »** si notes=0 (silence), notes < {MIN_NOTES} "
             f"(entrée trop courte), aucun genre éligible, meilleur score < {MIN_SCORE}, "
             f"ou marge < {MIN_MARGIN} (ambiguïté).")
    L.append("- score(genre) = (poids validants − pénalités contraires) / max validants du genre, borné [0, 1].")
    L.append("- confidence = min(plafond, 0.5×score + 0.5×marge), non probabiliste ; "
             "plafond 0.49 si le profil du genre repose sur n≤1 témoin, sinon 0.85.")
    L.append("- détecteurs exclus, nommément : `orchestral_texture_context` (registre, "
             "recouvre tous les genres ; coût mesuré en amont 52,07 s sur 1400 notes "
             "contre 1,55 s pour `rhythmic_context`), `formal_context` (blocs 10–640 "
             "partout), `percussion_context` (la lecture canal 9 brute suffit).")
    L.append("- limite de réutilisation : seuils dérivés des distributions des profils "
             "publiés sur les mêmes témoins nommés — les taux ci-dessous sont une "
             "re-reconnaissance de ces témoins, pas une généralisation disjointe. "
             "Seuls les 11 témoins opéra sont disjoints (hors profils, évalués `classique`).")
    L.append("- `pop` n'est pas un verdict possible (aucun MIDI pop mesurable au dépôt, "
             "genre non vérifié : voir profils) ; le contre-cas « classique → pop » est "
             "vérifié contre le proxy défini `rock/funk` (+ `samba/bossa`).")
    L.append("")
    for g in GENRES:
        L.append(f"### {g} (max validants {MAX_EARNED[g]}, profil n={PROFILE_N[g]})")
        for rid, w, desc in REGLES[g]:
            L.append(f"- +{w} `{rid}` : {desc}")
        for pid, w, desc in CONTRAIRES[g]:
            L.append(f"- −{w} `{pid}` (contraire) : {desc}")
        L.append("")
    L.append("## Taux par genre (aucun taux global)")
    L.append("")
    L.append("| genre attendu | n | reconnus | refusés | confondus | taux reconn. | taux refus | taux confusion |")
    L.append("|---|---|---|---|---|---|---|---|")
    for g in GENRES:
        t = doc["taux_par_genre"][g]
        L.append(f"| {g} | {t['n_temoins']} | {len(t['reconnus'])} | {len(t['refuses'])} | "
                 f"{len(t['confondus'])} | {_fmt(t['taux_reconnaissance'])} | "
                 f"{_fmt(t['taux_refus'])} | {_fmt(t['taux_confusion'])} |")
    L.append("")
    L.append("## Confusions nommées, paire par paire")
    L.append("")
    if doc["confusions_paire_par_paire"]:
        for c in doc["confusions_paire_par_paire"]:
            L.append(f"- **{c['attendu']} → {c['predi']}** : n={c['n']} — {', '.join(c['temoins'])}")
    else:
        L.append("- aucune confusion mesurée.")
    L.append("")
    L.append("## Par témoin : verdict, score borné, traits mesurés et contraires")
    L.append("")
    par_temoin = {}
    for e in doc["temoins"]:
        par_temoin.setdefault(e["genre_attendu"], []).append(e)
    for g in GENRES:
        L.append(f"### Attendu {g}")
        L.append("")
        for e in par_temoin.get(g, []):
            verdict = e["verdict_genre"] or f"REFUS « {REFUS} »"
            L.append(f"- `{e['id_source']}` ({e['nature']}, {e['notes']} notes, "
                     f"canal9={e['canal9_touches']}) → **{verdict}**"
                     + (f", confidence {_fmt(e['confidence'])} (plafond {_fmt(e.get('confidence_plafond'))})"
                        if e["verdict_genre"] else f" — motif : {e['motif_refus']}"))
            scores_txt = ", ".join(
                f"{gg}={_fmt(e['scores_par_genre'][gg]['score_borne'])}"
                f"{'' if e['scores_par_genre'][gg]['eligible'] else '(non éligible)'}"
                for gg in GENRES)
            L.append(f"  - scores bornés : {scores_txt}")
            if e["verdict_genre"]:
                s = e["scores_par_genre"][e["verdict_genre"]]
                for v in s["traits_validants"]:
                    L.append(f"  - validant `{v['regle']}` : {v['trait']} = {_fmt(v['valeur'])} (+{v['poids']})"
                             + (f" — {v['detail']}" if v["detail"] else ""))
                for c in s["traits_contraires"]:
                    L.append(f"  - contraire `{c['regle']}` : {c['trait']} = {_fmt(c['valeur'])} (−{c['penalite']})"
                             + (f" — {c['detail']}" if c["detail"] else ""))
            L.append("")
    L.append("## Contre-cas (garde-fou rouge)")
    L.append("")
    gf = doc["contre_cas"]["garde_fous"]
    L.append(f"- classique non classé pop (proxy `rock/funk`/`samba/bossa`) : "
             f"{'OK' if gf['classique_non_classe_pop_rock']['ok'] else 'ÉCHEC'} — "
             f"témoins classiques classés pop-proxy : "
             f"{gf['classique_non_classe_pop_rock']['temoins_classique_classe_pop_proxy'] or 'aucun'}")
    for key in ("silence_refuse", "entree_courte_refusee"):
        x = gf[key]
        L.append(f"- `{x['temoin']}` ({x['notes']} notes) refusé : "
                 f"{'OK' if x['ok'] else 'ÉCHEC'} — refus « {x['refus']} », motif : {x['motif']}")
    L.append("")
    L.append("## Limites nommées")
    L.append("")
    L.append("- samba/bossa et classique : profils n=1 (confidence plafonnée 0.49) ; "
             "la présence GM76 ne prouve pas une samba authentique (voir profils).")
    L.append("- jazz/blues : les témoins sans swing mesuré (forme AABA, groove sans "
             "paires inégales) sont refusés plutôt que devinés.")
    L.append("- moderne/film/voix : « voix chantée » et fonction film restent sans "
             "preuve mesurable (profils) ; le genre est reconnu à l'horloge/pulse/pivot.")
    L.append("- pop/OPIAN-300/MLAN-335 : aucun MIDI mesurable au dépôt, jamais instanciés.")
    L.append("")
    if doc["fichiers_ecartes"]:
        L.append("## Fichiers écartés")
        L.append("")
        for e in doc["fichiers_ecartes"]:
            L.append(f"- `{e.get('id_source')}` ({e.get('chemin', '')}) : {e['raison']}")
        L.append("")
    L.append(f"Durée totale mesurée : {doc['duree_s']} s. Scores détaillés par témoin "
             f": `scores-temoins.json`.")
    L.append("")
    OUT_MD.write_text("\n".join(L))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true",
                    help="garde-fou rouge : exit 1 si classique→pop-proxy, silence ou courte classés")
    args = ap.parse_args()
    doc = build()
    write_outputs(doc)
    gf = doc["contre_cas"]["garde_fous"]
    guards_ok = all(gf[k]["ok"] for k in gf)
    print(json.dumps({
        "ok": guards_ok and not doc["fichiers_ecartes"] or guards_ok,
        "garde_fous": {k: v["ok"] for k, v in gf.items()},
        "taux_par_genre": {g: {"n": t["n_temoins"], "reconnus": len(t["reconnus"]),
                               "refuses": len(t["refuses"]), "confondus": len(t["confondus"])}
                           for g, t in doc["taux_par_genre"].items()},
        "confusions": doc["confusions_paire_par_paire"],
        "fichiers_ecartes": doc["fichiers_ecartes"],
        "duree_s": doc["duree_s"],
        "sorties": [str(OUT_JSON.relative_to(REPO)), str(OUT_MD.relative_to(REPO))],
    }, ensure_ascii=False, indent=2))
    if args.countercase and not guards_ok:
        print("garde-fou rouge : contre-cas classé à tort", file=sys.stderr)
        return 1
    if not guards_ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
