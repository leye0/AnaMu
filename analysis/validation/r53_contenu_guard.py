"""Porte unique contenu r53 — pièce alternative complète relue aux artefacts.

Commande unique bornée :

    timeout 900 python3 analysis/validation/r53_contenu_guard.py
    timeout 900 python3 analysis/validation/r53_contenu_guard.py --countercase
    timeout 300 python3 analysis/validation/r51_contenu_guard.py
    timeout 300 python3 analysis/validation/r52_contenu_guard.py

Relit les artefacts committés de ``analysis/examples/r53-piece-alternative/``
(plan, MIDI type 1, MusicXML, ``mix.wav``, ``stems/`` séparés, run-report)
sans relancer la génération, et exige, relus au MIDI committé (§2-§6, §8) :

- les cinq parties voix + 2 guitares (canaux distincts) + basse + batterie
  canal 9 (programmes/canaux/touches/silences/vélocités/signatures), type 1 ;
- la basse gouvernante concordante par mesure : ligne présente, publiée
  par mesure et relue identique (``BASSE_ABSENTE`` /
  ``BASSE_NON_GOUVERNANTE`` sinon) ;
- la batterie complète : ≥5 touches GM distinctes (touche 42 seule =
  ``BATTERIE_UNE_TOUCHE``), 36/38/42/46 présentes, kick 36 dans ≥80 % des
  mesures concernées, ≥1 fill de toms aux transitions de section ;
- les subtilités écrites aux positions exactes : pitch étranger retrouvé
  au tick publié dans la piste publiée (``SUBTILITE_ANNONCEE_ABSENTE_MIDI``
  sinon), ≥3 types, ≥2 suspensions préparées, silences vérifiés par absence ;
- les vélocités différenciées par partie (écart-type nul ou
  min=médiane=max = ``VELOCITES_UNIFORMES``) ;
- l'anti-recyclage dur §8 revérifié pièce par pièce contre toutes les
  suites publiées des pièces committées r46-r52 du dépôt : r46 (3 plans
  ``flat_chord_labels``), r48 (2 plans), r49 (pièce moderne) et r50
  (2 genres, ``chord_labels`` par section concaténés), r51/r52 (suites
  des run-reports) — 20 suites ; toute suite attendue introuvable =
  ``SUITE_ANTERIEURE_MANQUANTE`` (partage >80 % = ``RECYCLAGE_SUITE`` ;
  ``generic_unproven`` >25 % du corps = ``GENERIC_EXCESSIF``) ;
- la promotion seulement avec un WAV committé sha-vérifié contre le MIDI
  committé (``PROMOTION_SANS_WAV_COMMITE`` /
  ``PROMOTION_SANS_WAV_SHA_VERIFIE`` sinon), critique ok et gates vertes ;
- la promotion par l'usage seulement avec preuve complète par ligne du §1 de
  ``analysis/examples/r53-promotion-usage.md`` : fragment exact (chemin ``.md``
  existant + heading « … » retrouvé), mesure relue publiée, unité d'accueil
  non vide (``PROMOTION_SANS_PREUVE`` sinon, par ligne fautive).

Mode normal : rejoue ensuite, sans desserrement, les portes r51 et r52
complètes (``--skip-prior`` pour s'en dispenser). ``--countercase`` :
applique les MÊMES sous-contrôles nommés à des données synthétiques
mutées en mémoire (basse absente/non gouvernante, batterie à une touche,
kick et fill manquants, vélocités uniformes, subtilité annoncée absente,
promotion sans WAV committé/sha, suite recyclée, générique excessif) et
exige le rouge nommé pour chaque cas, sur une base réelle verte.
"""
from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import io
import json
import os
import re
import statistics
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
EX = ANALYSIS / "examples" / "r53-piece-alternative"
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

PPQ = 480
SEUIL_PARTAGE = 0.80
SEUIL_GENERIQUE = 0.25
SEUIL_KICK = 0.80
STEMS = ("voice_soprano_1.wav", "guitar_1.wav", "guitar_2.wav",
         "double_bass_1.wav", "drums_1.wav")
TOUCHES_EXIGEES = {36, 38, 42, 46}
TOUCHES_TOMS = {41, 43, 45, 47, 48, 50}
PARTIE_VERS_PISTE = {"voix": "voice_soprano_1", "guitare_lead": "guitar_2",
                     "guitare_rythmique": "guitar_1", "basse": "double_bass_1",
                     "batterie": "drums_1"}
PRIOR_GUARDS = [
    ("r51_contenu_guard", ["analysis/validation/r51_contenu_guard.py"]),
    ("r52_contenu_guard", ["analysis/validation/r52_contenu_guard.py"]),
]

import mido  # noqa: E402


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _frac(v: Any) -> Fraction | None:
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return Fraction(int(v[0]), int(v[1]))
    if isinstance(v, int):
        return Fraction(v)
    return None


def _tracks(data: bytes) -> tuple[int, dict[str, dict]]:
    mf = mido.MidiFile(file=io.BytesIO(data))
    out: dict[str, dict] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        notes: list[tuple[int, int, int]] = []
        progs: list[tuple[int, int, int]] = []
        chans: set[int] = set()
        for msg in track:
            tick += int(msg.time)
            if msg.type == "program_change":
                progs.append((tick, int(msg.channel), int(msg.program)))
                chans.add(int(msg.channel))
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note), int(msg.velocity)))
                chans.add(int(msg.channel))
        out[str(name)] = {"programmes": progs, "canaux": sorted(chans), "notes": notes}
    return int(mf.type), out


def _sequence_ratio(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    trunc = sum(1 for x, y in zip(a[:n], b[:n]) if x == y) / n if n else 0.0
    sm = difflib.SequenceMatcher(None, a, b).ratio()

    def _rel(x: list[str], y: list[str]) -> float:
        m = len(y)
        if not x or not y:
            return 0.0
        eq = 0
        for i, v in enumerate(x):
            j = round(i * (m - 1) / (len(x) - 1)) if len(x) > 1 else 0
            eq += int(v == y[j])
        return eq / len(x)

    return round(max(trunc, _rel(a, b), _rel(b, a), sm), 4)


def _prior_suites() -> dict[str, list[str]]:
    """Toutes les suites publiées des pièces committées r46-r52 du dépôt.

    - r51/r52 : rapports des campagnes, suites ``suite_degrees`` /
      ``suite_degres`` / ``degres_suite`` (même découverte que la campagne
      r53, 12 suites) ;
    - r46 (pièce-vocale, sonate, trio) et r48 (sonate, trio via
      vocabulaire) : ``harmonic_trajectory.flat_chord_labels`` des plans ;
    - r49 (pièce moderne) et r50 (genres jazz-blues, pièce-moderne) :
      ``chord_labels`` par section des campagnes, concaténés en suite de pièce.

    Les clés r46/r48/r49/r50 sont nommées par pièce ; la complétude est
    vérifiée par ``SUITES_ATTENDUES`` dans ``evaluate``.
    """
    found: dict[str, list[str]] = {}

    def _walk(obj: Any, path: str) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("suite_degrees", "suite_degres", "degres_suite",
                         "flat_chord_labels") \
                        and isinstance(v, list) and v \
                        and all(isinstance(x, str) for x in v):
                    key = f"{path}/{k}"
                    if key not in found:
                        found[key] = [str(x) for x in v]
                _walk(v, f"{path}/{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                _walk(v, f"{path}[{i}]")

    for rel in (
        "analysis/examples/r52-samba/run-report.json",
        "analysis/examples/r52-jazz-blues/run-report.json",
        "analysis/examples/r52-rock/run-report.json",
        "analysis/examples/r52-moderne-film-voix/run-report.json",
        "analysis/examples/r52-classique/run-report.json",
        "analysis/examples/r51-rock/run-report.json",
        "analysis/examples/r51-jazz-blues/run-report.json",
        "analysis/examples/r51-samba/run-report.json",
        "analysis/examples/r51-moderne-classique/run-report.json",
    ):
        p = REPO / rel
        if p.is_file():
            try:
                _walk(json.loads(p.read_text(encoding="utf-8")), rel)
            except (OSError, ValueError):
                continue

    def _flat(label: str, rel: str) -> None:
        p = REPO / rel
        if not p.is_file():
            return
        try:
            suite = (json.loads(p.read_text(encoding="utf-8"))
                     .get("harmonic_trajectory") or {}).get("flat_chord_labels")
        except (OSError, ValueError):
            return
        if isinstance(suite, list) and suite and all(isinstance(x, str) for x in suite):
            found[label] = [str(x) for x in suite]

    _flat("r46-piece-vocale:plan/harmonic_trajectory/flat_chord_labels",
          "analysis/examples/r46-piece-vocale/piece-vocale-plan.json")
    _flat("r46-sonate:plan/harmonic_trajectory/flat_chord_labels",
          "analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-plan.json")
    _flat("r46-trio:plan/harmonic_trajectory/flat_chord_labels",
          "analysis/examples/r46-trio/trio-plan.json")
    _flat("r48-sonate:plan/harmonic_trajectory/flat_chord_labels",
          "analysis/examples/r48-via-vocabulaire/sonate-violon-piano-plan.json")
    _flat("r48-trio:plan/harmonic_trajectory/flat_chord_labels",
          "analysis/examples/r48-via-vocabulaire/variation-trio-plan.json")

    def _concat_sections(label: str, rel: str, selecteur: list) -> None:
        p = REPO / rel
        if not p.is_file():
            return
        try:
            obj: Any = json.loads(p.read_text(encoding="utf-8"))
            for k in selecteur:
                obj = obj.get(k) if isinstance(obj, dict) else None
        except (OSError, ValueError):
            return
        sections = obj.get("relecture_sections") if isinstance(obj, dict) else None
        if not isinstance(sections, list) or not sections:
            return
        suite = [str(c) for s in sections for c in (s.get("chord_labels") or [])]
        if suite:
            found[label] = suite

    _concat_sections("r49-piece-moderne:campagne/relecture_sections/chord_labels_concat",
                     "analysis/examples/r49-piece-moderne/campagne.json", [])
    _concat_sections("r50-jazz-blues:campagne/pieces/relecture_sections/chord_labels_concat",
                     "analysis/examples/r50-genres/campagne.json", ["pieces", "jazz-blues"])
    _concat_sections("r50-piece-moderne:campagne/pieces/relecture_sections/chord_labels_concat",
                     "analysis/examples/r50-genres/campagne.json", ["pieces", "piece-moderne"])
    return found


SUITES_ATTENDUES = (
    "r46-piece-vocale:plan/harmonic_trajectory/flat_chord_labels",
    "r46-sonate:plan/harmonic_trajectory/flat_chord_labels",
    "r46-trio:plan/harmonic_trajectory/flat_chord_labels",
    "r48-sonate:plan/harmonic_trajectory/flat_chord_labels",
    "r48-trio:plan/harmonic_trajectory/flat_chord_labels",
    "r49-piece-moderne:campagne/relecture_sections/chord_labels_concat",
    "r50-jazz-blues:campagne/pieces/relecture_sections/chord_labels_concat",
    "r50-piece-moderne:campagne/pieces/relecture_sections/chord_labels_concat",
)


def _fenetres(slots: list[dict]) -> list[dict]:
    """Fenêtres (slot_id, section_id, lo, hi en ticks) triées par départ."""
    out = []
    for s in slots:
        st = _frac(s.get("start")) or Fraction(0)
        du = _frac(s.get("duration")) or Fraction(4)
        lo = int(st * PPQ)
        out.append({"slot_id": str(s.get("slot_id") or ""),
                    "section_id": str(s.get("section_id") or ""),
                    "lo": lo, "hi": lo + int(du * PPQ)})
    return sorted(out, key=lambda w: w["lo"])


# ------------------------------------------------------------- sous-contrôles
# Chaque fonction est la seule définition du seuil nommé : le mode normal
# l'applique aux artefacts committés, le contre-cas l'applique aux données
# synthétiques mutées. Aucun seuil n'est desserré entre les deux modes.

def check_basse(bass_notes: list | None, basse_par_mesure: list,
                fenetres: list[dict]) -> tuple[list[str], dict]:
    errs: list[str] = []
    if not bass_notes:
        errs.append("BASSE_ABSENTE: aucune note de basse relue au MIDI committé")
    if not basse_par_mesure:
        errs.append("BASSE_NON_PUBLIEE_PAR_MESURE: basse jamais publiée par mesure au run-report")
    par_slot = {w["slot_id"]: w for w in fenetres}
    bad: list[str] = []
    relues = 0
    for bm in basse_par_mesure or []:
        sid = str(bm.get("slot_id") or "")
        publie = sorted(int(p) for p in (bm.get("pitches_publiees") or []))
        win = par_slot.get(sid)
        if win is None:
            bad.append(f"{sid}:slot_introuvable")
            continue
        if not publie:
            bad.append(f"{sid}:mesure_sans_basse_publiee")
            continue
        relu = sorted(n for t, n, _v in (bass_notes or []) if win["lo"] <= t < win["hi"])
        if relu != publie:
            bad.append(f"{sid}:relu={relu}!=publie={publie}")
        else:
            relues += 1
    if bad:
        errs.append(f"BASSE_NON_GOUVERNANTE: concordance basse publiee/relue "
                    f"rompue sur {len(bad)} mesure(s) : {bad[:3]}")
    return errs, {"mesures_relues_concordantes": relues,
                  "mesures_publiees": len(basse_par_mesure or [])}


def check_batterie(drums_notes: list | None,
                   fenetres: list[dict]) -> tuple[list[str], dict]:
    errs: list[str] = []
    notes = drums_notes or []
    touches = sorted({n for _t, n, _v in notes})
    detail: dict[str, Any] = {"touches": touches, "notes": len(notes)}
    if not notes:
        errs.append("BATTERIE_ABSENTE: drums_1 sans note au MIDI relu")
        return errs, detail
    if len(touches) == 1 and touches[0] == 42:
        errs.append("BATTERIE_UNE_TOUCHE: touche 42 répétée seule, aucun pattern batterie")
    elif len(touches) < 5:
        errs.append(f"BATTERIE_TOUCHES_INSUFFISANTES: touches={touches} (<5 distinctes)")
    manque = sorted(TOUCHES_EXIGEES - set(touches))
    if manque:
        errs.append(f"BATTERIE_TOUCHES_MANQUANTES: {manque}")
    kick_ok = 0
    for w in fenetres:
        if any(w["lo"] <= t < w["hi"] and n == 36 for t, n, _v in notes):
            kick_ok += 1
    total = len(fenetres)
    ratio_kick = kick_ok / total if total else 0.0
    detail["kick"] = {"mesures_avec_kick36": kick_ok, "mesures_concernees": total,
                      "ratio": round(ratio_kick, 4), "seuil": SEUIL_KICK}
    if total and ratio_kick < SEUIL_KICK:
        errs.append(f"BATTERIE_KICK_INSUFFISANT: kick 36 dans {kick_ok}/{total} "
                    f"mesures ({ratio_kick:.4f} < {SEUIL_KICK}) hors silence écrit")
    sections = sorted({w["section_id"] for w in fenetres})
    fills: dict[str, bool] = {}
    for sec in sections[:-1]:  # transitions = dernière mesure sauf section finale
        last = max((w for w in fenetres if w["section_id"] == sec), key=lambda w: w["lo"])
        fills[sec] = any(last["lo"] <= t < last["hi"] and n in TOUCHES_TOMS
                         for t, n, _v in notes)
    detail["fills_toms_par_transition"] = fills
    absents = [s for s, ok in fills.items() if not ok]
    if absents:
        errs.append(f"BATTERIE_FILL_MANQUANT_TRANSITION: aucun fill toms aux transitions {absents}")
    return errs, detail


def check_velocites(tracks_notes: dict[str, list]) -> tuple[list[str], dict]:
    errs: list[str] = []
    detail: dict[str, Any] = {}
    for name, notes in tracks_notes.items():
        vels = [v for _t, _n, v in notes or []]
        if not vels:
            continue
        sd = round(statistics.pstdev(vels), 4) if len(vels) > 1 else 0.0
        med = float(statistics.median(vels))
        detail[name] = {"min": min(vels), "mediane": med, "max": max(vels),
                        "ecart_type": sd, "n": len(vels)}
        if sd == 0 or (min(vels) == med == max(vels)):
            errs.append(f"VELOCITES_UNIFORMES: {name} min={min(vels)} "
                        f"mediane={med} max={max(vels)} ecart_type={sd}")
    return errs, detail


def check_subtilites(subt: dict, tracks_notes: dict[str, list],
                     fenetres: list[dict],
                     silences_plan: list[dict] | None = None) -> list[str]:
    errs: list[str] = []

    def _notes_partie(partie: str) -> list:
        return tracks_notes.get(PARTIE_VERS_PISTE.get(partie, partie)) or []

    for fo in subt.get("notes_etrangeres") or []:
        tick = fo.get("tick")
        pitch = fo.get("hauteur_etranger")
        retrouve = any(t == tick and n == pitch
                       for t, n, _v in _notes_partie(str(fo.get("partie") or "")))
        if not fo.get("relu_midi") or not retrouve:
            errs.append(f"SUBTILITE_ANNONCEE_ABSENTE_MIDI: {fo.get('id')} "
                        f"pitch {pitch} @ tick {tick} introuvable au MIDI relu")
    if len({f.get("type") for f in subt.get("notes_etrangeres") or []}) < 3:
        errs.append("SUBTILITES_TYPES_INSUFFISANTS: <3 types de notes étrangères relus")
    suspensions = subt.get("suspensions") or []
    if len(suspensions) < 2:
        errs.append("SUSPENSIONS_INSUFFISANTES: <2 suspensions publiées")
    for s in suspensions:
        if not (s.get("dissonance") or {}).get("tenue_depuis_preparation"):
            errs.append(f"SUSPENSION_SANS_PREPARATION: {s.get('id')}")
    for sil in subt.get("silences_ecrits") or []:
        if not sil.get("silence_verifie") or sil.get("notes_dans_fenetre") != 0:
            errs.append(f"SILENCE_ECRIT_NON_VERIFIE: {sil.get('nom')} "
                        f"publie={sil.get('silence_verifie')}/{sil.get('notes_dans_fenetre')}")
    # Relecture indépendante des fenêtres exactes du plan (start/end en beats) :
    # la fenêtre d'une respiration n'est pas la mesure entière.
    for sil in silences_plan or []:
        lo_f, hi_f = _frac(sil.get("start")), _frac(sil.get("end"))
        if lo_f is None or hi_f is None:
            errs.append(f"SILENCE_ECRIT_SANS_FENETRE_PLAN: {sil.get('nom')}")
            continue
        loi, hii = int(lo_f * PPQ), int(hi_f * PPQ)
        dans = sum(1 for t, _n, _v in _notes_partie(str(sil.get("partie") or ""))
                   if loi <= t < hii)
        if dans != 0:
            errs.append(f"SILENCE_ECRIT_NON_VERIFIE: {sil.get('nom')} notes_relu={dans}")
    return errs


def check_promotion(promo: dict, wav_present: bool,
                    wav_sha_concordant: bool) -> list[str]:
    errs: list[str] = []
    if promo.get("promu") is not True:
        errs.append(f"PIECE_NON_PROMUE: {promo}")
        return errs
    if promo.get("statut_piece") != "proposed":
        errs.append(f"STATUT_PIECE_DIVERGENT: {promo.get('statut_piece')}")
    if not wav_present:
        errs.append("PROMOTION_SANS_WAV_COMMITE: pièce promue sans mix.wav committé")
    elif not wav_sha_concordant:
        errs.append("PROMOTION_SANS_WAV_SHA_VERIFIE: mix.wav committé sans sha "
                    "concordant avec le MIDI committé publié au run-report")
    return errs


def check_recyclage(suite: list[str],
                    priors: dict[str, list[str]]) -> tuple[list[str], dict]:
    partages = {k: _sequence_ratio(suite, prior) for k, prior in priors.items()}
    share_max = max(partages.values(), default=0.0)
    errs: list[str] = []
    if share_max > SEUIL_PARTAGE:
        pire = max(partages, key=lambda k: partages[k])
        errs.append(f"RECYCLAGE_SUITE: partage {share_max} > {SEUIL_PARTAGE} avec {pire}")
    return errs, {"partage_max_relu": share_max,
                 "partages_par_piece_anterieure": partages,
                 "suite_degrees_n": len(suite)}


def check_generic(generic_part: Any) -> list[str]:
    if generic_part is None or float(generic_part) > SEUIL_GENERIQUE:
        return [f"GENERIC_EXCESSIF: part={generic_part} > {SEUIL_GENERIQUE} "
                f"du corps hors queue citée"]
    return []


PROMOTION_USAGE_PATH = ANALYSIS / "examples" / "r53-promotion-usage.md"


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
    errs: list[str] = []
    if "## 1." not in text:
        return ["PROMOTION_SANS_PREUVE: section §1 absente de "
                "r53-promotion-usage.md relu par la porte"]
    rows = _promotion_usage_rows(text)
    if not rows:
        errs.append("PROMOTION_SANS_PREUVE: aucune ligne §1 avec fragment "
                    "dans r53-promotion-usage.md relu")
    cache: dict[str, str] = {}
    for i, r in enumerate(rows, 1):
        label = r[0][:60] if r else f"ligne {i}"
        if len(r) < 4:
            errs.append(f"PROMOTION_SANS_PREUVE: ligne {i} ({label}) {len(r)} cellules < 4 (fragment/mesure/unité manquants)")
            continue
        frag, mesure, unite = r[1], r[2], r[3]
        paths = re.findall(r"`([^`]+\.md)`", frag)
        heads = re.findall(r"«([^»]+)»", frag)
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


# --------------------------------------------------------------- lecture réelle
def _charge_reel() -> dict:
    midi_bytes = (EX / "piece-alternative.mid").read_bytes()
    report = json.loads((EX / "run-report.json").read_text(encoding="utf-8"))
    mf_type, tracks = _tracks(midi_bytes)
    slots = report.get("_slots_committed") or []
    return {"midi_bytes": midi_bytes, "report": report, "mf_type": mf_type,
            "tracks": tracks, "slots": slots, "fenetres": _fenetres(slots)}


def evaluate() -> tuple[list[str], dict]:
    errs: list[str] = []
    detail: dict[str, Any] = {}
    midi_path = EX / "piece-alternative.mid"
    wav_path = EX / "mix.wav"
    report_path = EX / "run-report.json"
    plan_path = EX / "plan.json"
    xml_path = EX / "piece-alternative.musicxml"
    for p in (midi_path, wav_path, report_path, plan_path, xml_path):
        if not p.is_file():
            return [f"ARTEFACT_ABSENT: {p}"], {"artefact": str(p)}
    for stem in STEMS:
        if not (EX / "stems" / stem).is_file():
            errs.append(f"STEM_ABSENT: stems/{stem}")
    if (EX / "piece-alternative-mix.wav").is_file():
        errs.append("ANCIEN_MIX_PRESENT: piece-alternative-mix.wav subsiste à côté de mix.wav")
    reel = _charge_reel()
    report, tracks, fenetres = reel["report"], reel["tracks"], reel["fenetres"]
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if reel["mf_type"] != 1:
        errs.append(f"MIDI_NON_TYPE1: type={reel['mf_type']}")
    attendu = {"voice_soprano_1": [52], "guitar_1": [24], "guitar_2": [24],
               "double_bass_1": [43]}
    for name, progs_att in attendu.items():
        tr = tracks.get(name)
        if tr is None:
            errs.append(f"PARTIE_ABSENTE: {name} au MIDI relu")
            continue
        progs = [p for _t, _c, p in tr["programmes"]]
        if progs != progs_att:
            errs.append(f"PROGRAMME_DIVERGENT: {name} programmes={progs} != {progs_att}")
        if not tr["notes"]:
            errs.append(f"PARTIE_SANS_NOTE: {name}")
    drums = tracks.get("drums_1")
    if drums is None:
        errs.append("BATTERIE_ABSENTE: drums_1 au MIDI relu")
    else:
        if drums["canaux"] != [9]:
            errs.append(f"BATTERIE_HORS_CANAL9: canaux={drums['canaux']}")
    g1 = tracks.get("guitar_1") or {}
    g2 = tracks.get("guitar_2") or {}
    if g1 and g2 and g1.get("canaux") == g2.get("canaux"):
        errs.append(f"GUITARES_MEME_CANAL: {g1.get('canaux')} == {g2.get('canaux')}")
    b_errs, b_det = check_batterie((drums or {}).get("notes"), fenetres)
    errs += b_errs
    detail["batterie"] = {**b_det, "canaux": (drums or {}).get("canaux")}
    v_errs, vel_detail = check_velocites({n: tr["notes"] for n, tr in tracks.items()})
    errs += v_errs
    detail["velocites"] = vel_detail
    # run-report publié : concordances
    agg = report.get("relecture") or {}
    pub = report.get("published") or {}
    gates = agg.get("gates") or {}
    for gate_name in ("sections_nommees_completes", "signatures_midi_par_section",
                      "midi_type1", "batterie_canal9_touches",
                      "basse_gouvernante_relu_midi", "deux_guitares_presentes",
                      "batterie_positions_relu_midi",
                      "subtilites_notes_etrangeres_relu_midi",
                      "subtilites_silences_verifies", "solo_ecrit_publie",
                      "anti_recyclage_dur_ok", "velocites_non_uniformes"):
        if gates.get(gate_name) is not True:
            errs.append(f"GATE_NON_VERTE: {gate_name}={gates.get(gate_name)}")
    if report.get("checks") and not all(c.get("ok") for c in report.get("checks") or []):
        bad = [c.get("check") for c in report.get("checks") or [] if not c.get("ok")]
        errs.append(f"RUN_REPORT_CHECKS_ROUGES: {bad}")
    # basse gouvernante par mesure (même sous-contrôle que les contre-cas)
    bass_tr = tracks.get("double_bass_1") or {"notes": []}
    bass_errs, bass_det = check_basse(bass_tr.get("notes"),
                                      agg.get("basse_par_mesure") or [], fenetres)
    errs += bass_errs
    detail["basse"] = bass_det
    # subtilités aux positions exactes
    silences_plan = (((report.get("metrics_committed") or {}).get("subtilites_ecrites_r53") or {})
                     .get("plan") or {}).get("silences_ecrits") or []
    errs += check_subtilites(agg.get("subtilites") or {},
                             {n: tr["notes"] for n, tr in tracks.items()}, fenetres,
                             silences_plan)
    # §8 revérifié indépendamment, pièce antérieure par pièce antérieure
    anti = agg.get("anti_recyclage") or {}
    suite = [str(x) for x in (anti.get("suite_degrees") or [])]
    traj = plan.get("harmonic_trajectory") or {}
    if suite != [str(x) for x in (traj.get("flat_chord_labels") or [])]:
        errs.append("SUITE_DEGREES_DIVERGENTE_PLAN")
    priors = _prior_suites()
    rec_errs, rec_det = check_recyclage(suite, priors)
    errs += rec_errs
    manquantes = [k for k in SUITES_ATTENDUES if k not in priors]
    if manquantes:
        errs.append(f"SUITE_ANTERIEURE_MANQUANTE: découverte r46-r52 incomplète {manquantes}")
    par_chantier: dict[str, int] = {}
    for k in priors:
        m_ch = re.search(r"(r\d+)-", k)
        chantier = m_ch.group(1) if m_ch else k.split(":")[0]
        par_chantier[chantier] = par_chantier.get(chantier, 0) + 1
    rec_det["suites_comparees_par_chantier"] = par_chantier
    generic_part = anti.get("generic_unproven_part_corps")
    errs += check_generic(generic_part)
    publies = anti.get("partages_par_piece_anterieure") or {}
    if publies:
        ecarts = [k for k, v in publies.items()
                  if abs(float(v) - rec_det["partages_par_piece_anterieure"].get(k, -1)) > 1e-4]
        if ecarts:
            errs.append(f"PARTAGES_ANTI_RECYCLAGE_DIVERGENTS_PUBLIES: {ecarts[:3]}")
    detail["anti_recyclage"] = {**rec_det, "generic_part_publiee": generic_part,
                                "pieces_anterieures_comparees":
                                    len(rec_det["partages_par_piece_anterieure"])}
    # Mix / stems sha, puis promotion (WAV committé sha-vérifié exigé)
    rendu = report.get("rendu_timidity") or {}
    midi_sha = _sha256(reel["midi_bytes"])
    wav_sha = _sha256(wav_path.read_bytes())
    sha_ok = (rendu.get("sha256_entree_midi") == midi_sha
              and (pub.get("mix.wav") or {}).get("sha256") == wav_sha
              and (not rendu.get("mix_sha256_sortie")
                   or rendu["mix_sha256_sortie"] == wav_sha))
    if rendu.get("sha256_entree_midi") != midi_sha:
        errs.append(f"MIX_SHA_ENTREE_DIVERGENT: publie={str(rendu.get('sha256_entree_midi'))[:12]} "
                    f"!= midi_commite={midi_sha[:12]}")
    if (pub.get("mix.wav") or {}).get("sha256") != wav_sha:
        errs.append("MIX_SHA_SORTIE_DIVERGENT: published.mix.wav != mix.wav committé")
    if rendu.get("mix_sha256_sortie") and rendu["mix_sha256_sortie"] != wav_sha:
        errs.append("MIX_SHA_RENDU_DIVERGENT: rendu.mix_sha256_sortie != mix.wav committé")
    errs += check_promotion(report.get("promotion") or {}, wav_path.is_file(), sha_ok)
    # Promotion par l'usage : preuve §1 relue dans le document de clôture
    if PROMOTION_USAGE_PATH.is_file():
        promo_text = PROMOTION_USAGE_PATH.read_text(encoding="utf-8")
        promo_errs = promotion_usage_errors(promo_text)
        errs += promo_errs
        detail["promotion_usage"] = {
            "document": "analysis/examples/r53-promotion-usage.md",
            "lignes_section1": len(_promotion_usage_rows(promo_text)),
            "erreurs_relues": promo_errs,
        }
    else:
        errs.append("PROMOTION_SANS_PREUVE: r53-promotion-usage.md absent au dépôt")
        detail["promotion_usage"] = {"document": "analysis/examples/r53-promotion-usage.md",
                                     "lignes_section1": 0, "erreurs_relues": errs[-1:]}
    for stem in STEMS:
        p = EX / "stems" / stem
        if p.is_file():
            if p.stat().st_size <= 1000:
                errs.append(f"STEM_VIDE: stems/{stem}")
            pub_stem = (pub.get(f"stems/{stem}") or {}).get("sha256")
            if pub_stem is not None and pub_stem != _sha256(p.read_bytes()):
                errs.append(f"STEM_SHA_DIVERGENT: stems/{stem}")
    convs = rendu.get("conversions") or report.get("conversions") or []
    for c in convs:
        t, b = c.get("temps_mural_secondes"), c.get("budget_secondes")
        if isinstance(t, (int, float)) and isinstance(b, (int, float)) and float(t) > float(b):
            errs.append(f"CONVERSION_HORS_BUDGET: {c.get('label')} {t}s > {b}s")
    detail["midi_sha256"] = midi_sha
    detail["mix_sha256"] = wav_sha
    detail["gates"] = gates
    return errs, detail


def _countercase() -> tuple[bool, dict]:
    """Rouges nommés synthétiques : mêmes sous-contrôles, données mutées."""
    base_errs, _ = evaluate()
    base_ok = not base_errs
    reel = _charge_reel()
    report, tracks, fenetres = reel["report"], reel["tracks"], reel["fenetres"]
    agg = report.get("relecture") or {}
    tracks_notes = {n: tr["notes"] for n, tr in tracks.items()}
    drums_notes = tracks_notes.get("drums_1") or []
    bass_notes = tracks_notes.get("double_bass_1") or []
    bass_mesures = agg.get("basse_par_mesure") or []
    subt = agg.get("subtilites") or {}
    silences_plan = (((report.get("metrics_committed") or {}).get("subtilites_ecrites_r53") or {})
                     .get("plan") or {}).get("silences_ecrits") or []
    priors = _prior_suites()
    suite = [str(x) for x in ((agg.get("anti_recyclage") or {}).get("suite_degrees") or [])]

    cas_mut: list[tuple[str, str, list[str]]] = []
    # basse absente
    cas_mut.append(("basse_absente", "BASSE_ABSENTE",
                    check_basse([], bass_mesures, fenetres)[0]))
    # basse non gouvernante : hauteurs publiées mutées d'un demi-ton
    mut_mesures = copy.deepcopy(bass_mesures)
    if mut_mesures:
        mut_mesures[0]["pitches_publiees"] = [p + 1 for p in mut_mesures[0]["pitches_publiees"]]
    cas_mut.append(("basse_non_gouvernante", "BASSE_NON_GOUVERNANTE",
                    check_basse(bass_notes, mut_mesures, fenetres)[0]))
    # batterie à une touche (42 seule, répétée)
    cas_mut.append(("batterie_une_touche", "BATTERIE_UNE_TOUCHE",
                    check_batterie([n for n in drums_notes if n[1] == 42], fenetres)[0]))
    # batterie sans kick (ratio <80 %)
    cas_mut.append(("batterie_kick_insuffisant", "BATTERIE_KICK_INSUFFISANT",
                    check_batterie([n for n in drums_notes if n[1] != 36], fenetres)[0]))
    # batterie sans fills de toms aux transitions
    cas_mut.append(("batterie_fill_manquant", "BATTERIE_FILL_MANQUANT_TRANSITION",
                    check_batterie([n for n in drums_notes if n[1] not in TOUCHES_TOMS],
                                   fenetres)[0]))
    # vélocités uniformes sur la voix
    mut_vel = dict(tracks_notes)
    mut_vel["voice_soprano_1"] = [(t, n, 64) for t, n, _v in tracks_notes["voice_soprano_1"]]
    cas_mut.append(("velocites_uniformes", "VELOCITES_UNIFORMES",
                    check_velocites(mut_vel)[0]))
    # subtilité annoncée absente : hauteur publiée mutée, introuvable au tick exact
    mut_subt = copy.deepcopy(subt)
    if mut_subt.get("notes_etrangeres"):
        mut_subt["notes_etrangeres"][0]["hauteur_etranger"] += 7
    cas_mut.append(("subtilite_annoncee_absente", "SUBTILITE_ANNONCEE_ABSENTE_MIDI",
                    check_subtilites(mut_subt, tracks_notes, fenetres, silences_plan)))
    # promotion sans WAV committé, puis sans sha vérifié
    promo = dict(report.get("promotion") or {})
    cas_mut.append(("promotion_sans_wav", "PROMOTION_SANS_WAV_COMMITE",
                    check_promotion(promo, wav_present=False, wav_sha_concordant=False)))
    cas_mut.append(("promotion_sans_sha", "PROMOTION_SANS_WAV_SHA_VERIFIE",
                    check_promotion(promo, wav_present=True, wav_sha_concordant=False)))
    # suite recyclée : copie exacte d'une pièce antérieure du dépôt
    if priors and suite:
        copie = next(iter(priors.values()))
        cas_mut.append(("suite_recyclee", "RECYCLAGE_SUITE",
                        check_recyclage(copie, priors)[0]))
    else:
        cas_mut.append(("suite_recyclee", "RECYCLAGE_SUITE",
                        ["CONTRE_CAS_VIDE: aucune pièce antérieure reluë"]))
    # générique excessif
    cas_mut.append(("generique_excessif", "GENERIC_EXCESSIF", check_generic(0.5)))
    # promotion sans preuve : ligne §1 synthétique sans unité (fragment fantôme),
    # injectée en mémoire dans le texte de clôture relu — mêmes contrôles
    if PROMOTION_USAGE_PATH.is_file():
        txt = PROMOTION_USAGE_PATH.read_text(encoding="utf-8")
        lignes = txt.splitlines()
        for i, l in enumerate(lignes):
            if l.startswith("## 1.") and i + 1 < len(lignes):
                lignes.insert(i + 2, "| `pattern_fantome_sans_unite` | `docs/courses/inexistant.md` — « Heading fantôme » | mesure publiée |  |")
                break
        cas_mut.append(("promotion_sans_preuve", "PROMOTION_SANS_PREUVE",
                        promotion_usage_errors("\n".join(lignes) + "\n")))
    else:
        cas_mut.append(("promotion_sans_preuve", "PROMOTION_SANS_PREUVE",
                        ["PROMOTION_SANS_PREUVE: r53-promotion-usage.md absent"]))

    contre_cas = [{"cas": nom, "rouge_attendu": marque,
                   "detecte": any(marque in e for e in liste),
                   "erreurs": liste} for nom, marque, liste in cas_mut]
    ok = base_ok and all(c["detecte"] for c in contre_cas)
    return ok, {"base_reelle_verde": base_ok, "erreurs_base": base_errs,
                "contre_cas": contre_cas}


def _replay_prior() -> tuple[list[str], list[dict]]:
    """Rejeu séquentiel borné des portes r51/r52 complètes (un worker à la fois)."""
    results: list[dict] = []
    erreurs: list[str] = []
    env = dict(os.environ)
    env.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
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


def main() -> int:
    ap = argparse.ArgumentParser(description="Porte contenu r53")
    ap.add_argument("--countercase", action="store_true")
    ap.add_argument("--skip-prior", action="store_true",
                    help="ne pas rejouer les portes r51/r52 complètes (mode normal)")
    args = ap.parse_args()
    if args.countercase:
        ok, detail = _countercase()
        print(json.dumps({"garde": "r53_contenu_guard", "mode": "countercase",
                          "ok": ok, **detail}, ensure_ascii=False, sort_keys=True))
        return 0 if ok else 1
    errs, detail = evaluate()
    if not errs and not args.skip_prior:
        prior_errs, prior_results = _replay_prior()
        detail["portes_precedentes_rejouees"] = prior_results
        errs += prior_errs
    ok = not errs
    print(json.dumps({"garde": "r53_contenu_guard", "ok": ok,
                      "erreurs": errs, "detail": detail},
                     ensure_ascii=False, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
