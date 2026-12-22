"""Commande produit unique de génération musicale (chantier 41, r32).

Une seule entrée produit::

    prompt (optionnel) --ou-- Intent structuré (obligatoire sans LLM)
        -> Intent validé (noyau, champ par champ)
        -> traits inspirants (index optionnel ; absence explicite,
           jamais de référence inventée)
        -> plan compositionnel
        -> réalisation symbolique (MIDI/MusicXML dérivés)
        -> façade AnaMuClient (évaluation harmonique déclarée, bornée)
        -> réanalyse bornée sérialisée (traits seuls, enveloppe
           RAM <= 50 % / CPU <= 50 %, temps <= 60 s, rapport <= 25 Mio)
        -> critique Intent<->réalisé + révision bornée proposée
        -> son (stems déclarés + mix graphe) quand numpy est présent
        -> paquet de révision humaine ``en_attente`` (jamais signé)

Le chemin complet fonctionne **sans LLM** avec un Intent structuré
(``--intent`` / ``--no-llm``) : le LLM ne produit jamais de notes et son
absence est signalée explicitement.

Échecs par étape explicites : chaque étape publie ``ok``/``failed``/
``skipped``/``refused_*`` avec motif nommé dans ``run-report.json`` ;
un échec d'étape n'est jamais promu en succès et aucun rapport partiel
n'est publié comme complet. Aucune revendication au-delà des artefacts
produits et du verdict humain : le statut final est ``proposed``
(révision humaine en attente) ou ``failed`` avec l'étape fautive.
Aucun secret dans les artefacts : seuls fournisseur/modèle/version et
empreintes (sha256) sont consignés, jamais de valeur de clé ni de
prompt en clair.

Enveloppe bornée (chantiers 42/43) : le seul run lourd est la
réanalyse ``analyse-piece`` ; elle passe par
:meth:`anamu.composition_generation.reanalyse_bounded` — sous-processus
unique, séquentiel (verrou heavy du CLI), jamais relancé en cas de
dépassement. Les métriques RAM/CPU/temps/taille et les timings par
module sont publiés par étape dans le dossier de run. Le rapport de
réanalyse est en représentation compacte (traits seuls par défaut) ;
tout dépassement du plafond de 25 Mio est un refus explicite, jamais
une promotion.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from anamu.composition_generation import (
    SATB_VOICES,
    GenerationRejected,
    critique_realisation,
    declared_part_allocation,
    generate_realisation,
    reanalyse_bounded,
)
from anamu.composition_intent import (
    IntentRejected,
    LLMUnavailable,
    resolve_intent,
)
from anamu.composition_plan import PlanRejected, build_composition_plan

PRODUCT_SCHEMA_VERSION = "anamu.composition-product/1"
PRODUCT_VERSION = "1.0"

MAX_REPORT_BYTES = 25 * 1024 * 1024  # 25 Mio, porte chantier 43
MAX_WALL_SECONDS = 60.0
TIME_BUDGETS_VERSION = "anamu.composition-time-budgets/2"
SYMBOLIC_MAX_SLOTS = 120
SYMBOLIC_BUDGET_SECONDS = {(0, 16): 2.0, (17, 32): 5.0, (33, 64): 5.0, (65, 120): 16.0}
# Provenance des paliers 33-64 / 65-120 : benchmark borné r46 figé
# (analysis/examples/r46-benchmark-echelle.md), murs symboliques mesurés
# 3,158 s à 64 créneaux et 10,589 s à 120 créneaux, budget = mur x 1,5
# arrondi au 0,5 s supérieur. Aucune extrapolation au-delà de 120.
SYMBOLIC_BENCHMARK_PROVENANCE = {
    "source": "analysis/examples/r46-benchmark-echelle.md",
    "machine": "Linux-6.17.0-35-generic-x86_64-with-glibc2.39, python 3.14.6, "
               "4 cpus, numpy 2.5.5",
    "envelope": "un worker sequentiel a la fois, threads bornes a 1, "
                "reanalyse bornee chantier 42/43 interne",
    "measured": {"64_slots_wall_seconds": 3.158, "120_slots_wall_seconds": 10.589},
    "formula": "ceil(mur_mesure x 1,5 x 2) / 2",
    "max_proven_slots": 120,
}
AUDIO_BUDGET_SECONDS = 20.0
PLAN_BUDGET_SECONDS = 10.0
CRITIQUE_BUDGET_SECONDS = 30.0
FACADE_BUDGET_SECONDS = 60.0
BUDGET_STATUS_OK = "within_budget"
BUDGET_STATUS_EXCEEDED = "budget_exceeded"
BUDGET_STATUS_REFUSED = "refused_over_symbolic_limit"

# Instruments déclarés -> parties SATB par défaut (orchestration produit).
# Aucun instrument n'est déduit d'un canal/programme MIDI : la clé vient
# de l'Intent/instrumentation déclarée par l'appelant.
# La table partie déclarée -> lignes vit dans
# anamu.composition_generation.declared_part_allocation (source unique,
# réutilisée ici : aucun remplissage voice_*).
# Clé de registre documentaire (Brooks) par instrument déclaré courant.
_REGISTER_KEY = {
    "flute": "flute", "oboe": "oboe", "clarinet": "clarinet_except_bass",
    "bassoon": "bassoon", "horn": "horn", "trumpet": "trumpet_except_bass",
    "trombone": "tenor_trombone", "tuba": "tuba", "violin": "violin",
    "viola": "viola", "cello": "violoncello", "double_bass": "double_bass",
    "piano": "piano", "harp": "harp", "guitar": "guitar", "organ": "organ",
    "voice_soprano": "voice_soprano", "voice_alto": "voice_alto",
    "voice_tenor": "voice_tenor", "voice_bass": "voice_bass",
    "choir": "choir",
}


class ProductRejected(ValueError):
    """Run produit refusé explicitement (rien n'est promu silencieusement)."""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n"


def _genre_r52_run_block(plan: Any) -> dict[str, Any]:
    """Bloc ``genre_r52`` publié au run-report (r52, chantier 52).

    Reprend verbatim le routage du plan (genre reconnu, concept/preuve,
    unité prouvée, patrons par section, swing écrit), les objectifs
    mélodiques par section (génériques nommés) et le compteur de repli
    générique ; aucun genre sans profil validé n'est jamais routé ici
    (rejet nommé en amont par ``build_composition_plan``).
    """
    trajectory = dict(getattr(plan, "harmonic_trajectory", None) or {})
    block = dict(trajectory.get("genre_r52") or {})
    sections = list(getattr(plan, "sections", ()) or ())
    block.setdefault("sections", [
        {"section_id": s.get("section_id"),
         "objectif_statut": (s.get("objectif_melodique") or {}).get("statut"),
         "harmony_rotation": dict(s.get("harmony_rotation") or {}),
         "generic_unproven_slots": list(s.get("generic_unproven_slots") or ()),
         "roles_ecrits": dict(s.get("roles_ecrits") or {})}
        for s in sections if isinstance(s, Mapping)])
    block.setdefault("generic_unproven_total", sum(
        len(s.get("generic_unproven_slots") or []) for s in sections
        if isinstance(s, Mapping)))
    block.setdefault("generic_fallback_slots", sum(
        1 for s in sections if isinstance(s, Mapping)
        for o in (s.get("label_origins") or ())
        if isinstance(o, Mapping) and o.get("origin") == "generic_unproven"))
    return block


def _instanciation_hv_run_block(plan: Any) -> dict[str, Any]:
    """Bloc ``instanciation_hv`` publié au run-report (r48 hv-niveaux).

    Reprend verbatim le bloc par section du plan (9 niveaux, unités
    pilotantes avec citations concept+preuve, points de contact) et le
    compteur de zones génériques : le résumé pièce
    (``instanciation_hv_piece`` de la trajectoire) prime quand il est
    présent, sinon agrégat calculé depuis les sections. Aucune unité de
    contexte n'est comptée instanciée.
    """
    sections = list(getattr(plan, "sections", ()) or ())
    trajectory = dict(getattr(plan, "harmonic_trajectory", None) or {})
    piece = dict(trajectory.get("instanciation_hv_piece") or {})
    zones_generiques = 0
    zones_non_prouvees = 0
    by_section: list[dict[str, Any]] = []
    for section in sections:
        hv = dict(section.get("instanciation_hv") or {})
        zones_generiques += int(hv.get("compteur_zones_generiques") or 0)
        zones_non_prouvees += int(hv.get("compteur_zones_non_prouvees") or 0)
        by_section.append({
            "section_id": section.get("section_id"),
            "key": section.get("key"),
            "instanciation_hv": hv,
        })
    if not piece:
        piece = {
            "zones_generiques_total": zones_generiques,
            "zones_non_prouvees_total": zones_non_prouvees,
            "compteur_zones_generiques": zones_generiques,
            "compteur_zones_non_prouvees": zones_non_prouvees,
        }
    else:
        zones_generiques = int(piece.get("compteur_zones_generiques")
                               or piece.get("zones_generiques_total") or zones_generiques)
        zones_non_prouvees = int(piece.get("compteur_zones_non_prouvees")
                                 or piece.get("zones_non_prouvees_total") or zones_non_prouvees)
    return {
        "par_section": by_section,
        "piece": piece,
        "compteur_zones_generiques": zones_generiques,
        "compteur_zones_non_prouvees": zones_non_prouvees,
        "detail": ("chaque section porte instanciation_hv sur les 9 niveaux ; "
                   "toute zone non gouvernee est nommee generic_unproven/declare_only/refuse_nom ; "
                   "aucune unite citee sans choix pilote n'est comptee instanciee"),
    }


def _symbolic_budget(slots: int, *, override: Optional[float] = None) -> Optional[float]:
    if override is not None:
        return float(override)
    if slots > SYMBOLIC_MAX_SLOTS:
        return None
    for (lo, hi), seconds in sorted(SYMBOLIC_BUDGET_SECONDS.items()):
        if lo <= slots <= hi:
            return seconds
    return None


def _time_budgets_public(slots: Optional[int] = None) -> dict[str, Any]:
    return {
        "version": TIME_BUDGETS_VERSION,
        "symbolic": {
            "<=16_slots_seconds": SYMBOLIC_BUDGET_SECONDS[(0, 16)],
            "17-32_slots_seconds": SYMBOLIC_BUDGET_SECONDS[(17, 32)],
            "33-64_slots_seconds": SYMBOLIC_BUDGET_SECONDS[(33, 64)],
            "65-120_slots_seconds": SYMBOLIC_BUDGET_SECONDS[(65, 120)],
            "max_slots": SYMBOLIC_MAX_SLOTS,
            "slots": slots,
            "published_budget_seconds": _symbolic_budget(slots) if slots is not None else None,
            "benchmark_provenance": dict(SYMBOLIC_BENCHMARK_PROVENANCE),
        },
        "plan_seconds": PLAN_BUDGET_SECONDS,
        "critique_seconds": CRITIQUE_BUDGET_SECONDS,
        "facade_seconds": FACADE_BUDGET_SECONDS,
        "reanalyse_seconds": MAX_WALL_SECONDS,
        "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique",
        "audio_seconds": AUDIO_BUDGET_SECONDS,
        "audio": "plafond déterministe publié, hors budget symbolique",
        "llm": {"timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0,
                "excluded_from_symbolic": True},
        "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"],
    }


def _budget_row(name: str, wall: float, budget: Optional[float], *,
                slots: Optional[int] = None) -> dict[str, Any]:
    over = budget is not None and wall > budget
    row: dict[str, Any] = {
        "step": name, "wall_seconds": round(float(wall), 3),
        "budget_seconds": (None if budget is None else round(float(budget), 3)),
        "budget_status": (BUDGET_STATUS_EXCEEDED if over else BUDGET_STATUS_OK),
        "within_budget": not over,
    }
    if slots is not None:
        row["slots"] = int(slots)
    return row


def _check_step_budget(name: str, wall: float, budget: Optional[float]) -> Optional[dict[str, Any]]:
    if budget is None or wall <= budget:
        return None
    return _budget_row(name, wall, budget)


def _step(name: str, status: str, *, started: float, detail: str = "",
          extra: Optional[Mapping[str, Any]] = None,
          artifact: Optional[str] = None, error: Optional[str] = None) -> dict[str, Any]:
    row: dict[str, Any] = {
        "step": name, "status": status,
        "wall_seconds": round(time.monotonic() - started, 3),
        "detail": detail,
    }
    if artifact:
        row["artifact"] = artifact
    if error:
        row["error"] = error
    if extra:
        row.update(dict(extra))
    return row


def _reject_secret_like(value: Any, path: str = "") -> None:
    """Refuse tout artefact contenant une valeur de secret évidente."""
    text = json.dumps(value, ensure_ascii=False, default=str)
    if re.search(r"(sk-[A-Za-z0-9]|Bearer\s+\S|api[_-]?key\s*[=:])", text, re.I):
        raise ProductRejected(f"artefact refuse {path} : secret apparant detecte "
                              "(aucun secret ne doit etre ecrit dans le dossier de run)")


def _load_json_file(path: Path) -> Any:
    raw = path.read_bytes()
    if len(raw) > MAX_REPORT_BYTES:
        raise ProductRejected(f"entree trop volumineuse : {path} ({len(raw)} o > 25 Mio)")
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise ProductRejected(f"JSON illisible {path} : {exc}") from None


def _declared_parts(data: Optional[Mapping[str, Any]], intent_doc: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Parties instrumentales déclarées : --parts explicites, sinon Intent.

    Table partie déclarée -> lignes du squelette (allocation unique de
    :func:`anamu.composition_generation.declared_part_allocation` :
    violon=soprano, violoncelle=basse, piano=alto+ténor [+lignes libres],
    voix=leur ligne). Aucun remplissage ``voice_*`` : une partie déclarée
    sans ligne mappée, une ligne revendiquée deux fois ou une ligne du
    squelette sans partie sont refusées nommément par ``ProductRejected``.
    """
    if data is not None:
        parts = data.get("parts")
        if not isinstance(parts, list) or not parts:
            raise ProductRejected("--parts : liste 'parts' non vide requise")
        out: list[dict[str, Any]] = []
        claimed: dict[str, str] = {}
        for row in parts:
            if not isinstance(row, Mapping):
                raise ProductRejected("--parts : chaque partie doit etre un mapping")
            part_id = str(row.get("part_id") or "").strip()
            instrument_key = str(row.get("instrument_key") or "").strip()
            voices = [str(v).lower() for v in (row.get("voices") or [])]
            if not part_id or not instrument_key or not voices:
                raise ProductRejected("--parts : part_id, instrument_key et voices requis par partie")
            unknown = [v for v in voices if v not in SATB_VOICES]
            if unknown:
                raise ProductRejected(
                    f"--parts : partie {part_id!r} lignes inconnues {unknown} "
                    f"(lignes admises : {list(SATB_VOICES)}) : refus nommé")
            for voice in voices:
                if voice in claimed:
                    raise ProductRejected(
                        f"--parts : ligne {voice!r} revendiquée par {claimed[voice]!r} "
                        f"et {part_id!r} : chaque ligne doit être revendiquée par "
                        "exactement une partie déclarée, refus nommé")
                claimed[voice] = part_id
            out.append({"part_id": part_id, "instrument_key": instrument_key,
                        "voices": voices})
        unclaimed = [v for v in SATB_VOICES if v not in claimed]
        if unclaimed:
            raise ProductRejected(
                f"--parts : ligne(s) du squelette sans partie déclarée {unclaimed} : "
                "refus nommé, aucun remplissage voice_* silencieux")
        return out
    declared = [str(i) for i in (intent_doc.get("instrumentation") or [])]
    if not declared:
        raise ProductRejected("Intent sans instrumentation : aucune partie déclarée mappable")
    rows, _voice_to_part, conflicts = declared_part_allocation(declared)
    if conflicts:
        details = "; ".join(str(c.get("detail") or c.get("kind")) for c in conflicts)
        raise ProductRejected(f"parties déclarées non mappables : {details}")
    return rows


def _facade_step(realisation: Any, midi_path: Path, run_dir: Path,
                 *, budget_cents: Optional[int] = None) -> dict[str, Any]:
    """Étape façade : AnaMuClient sur les observations de la réanalyse.

    Consomme le ``traits.json`` déjà produit par la réanalyse bornée
    (étape précédente, séquencée) : aucune relance de détecteur, aucun
    run lourd supplémentaire. L'évaluation est une relecture déclarée
    de la formule finale sur les observations extraites.
    """
    from anamu.application.facade import AnaMuClient
    from anamu.application.model import Budget
    from anamu_analysis.traits import read_report

    traits_path = run_dir / "reanalyse" / "traits.json"
    if not traits_path.is_file():
        return {"status": "skipped", "detail": "reanalyse absente : facade non lancee"}
    try:
        report = read_report(traits_path)
    except Exception as exc:  # lecture défensive : motif consigné
        return {"status": "failed",
                "detail": f"traits illisible pour la facade : {type(exc).__name__}: {exc}"}
    # Observations : lignes déjà produites par la réanalyse, projetées
    # sur les seuls kinds lus par l'évaluateur harmonique (même filtre
    # que application_bridge.harmonic_evidence, sans relance moteur).
    try:
        from anamu_analysis.application_bridge import _HARMONIC_EVIDENCE_KINDS
        from anamu_analysis.compact_report import read_report_value

        raw = json.loads(traits_path.read_text(encoding="utf-8"))
        value = read_report_value(raw)
        payload = value.get("payload") if isinstance(value, Mapping) else None
        rows = payload.get("observations") or [] if isinstance(payload, Mapping) else []
        observations = [
            {str(k): v for k, v in row.items() if not str(k).startswith("_")}
            for row in rows
            if isinstance(row, Mapping) and row.get("kind") in _HARMONIC_EVIDENCE_KINDS
        ]
    except Exception:
        observations = []
    # end_tick explicite : fin lue dans le MIDI produit (jamais devinée).
    end_tick: Optional[int] = None
    try:
        import mido

        midi_file = mido.MidiFile(str(midi_path))
        end_tick = max((sum(int(getattr(msg, "time", 0) or 0) for msg in track)
                        for track in midi_file.tracks), default=0) or None
    except Exception:
        end_tick = None
    base = realisation.document
    # Spec déclarée : formule finale de la progression (queue de créneaux).
    slots = list(realisation.slots)
    genesis_intent = realisation.genesis.get("intent") or {}
    tonality = genesis_intent.get("tonality") or {}
    tonic_pc = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
                "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}.get(
                    str(tonality.get("tonic") or "C").upper(), 0)
    constraints: list[dict[str, Any]] = []
    labels = [str(s.get("chord_label") or "") for s in slots]
    if len(labels) >= 3 and end_tick and str(tonality.get("mode") or "major") in ("major", "minor"):
        # Formule partagée du registre harmonic_syntax lue sur les trois
        # derniers créneaux : mapping degrés -> nom de template, jamais
        # de nom inventé. Sans correspondance, aucune contrainte formule
        # n'est émise (l'évaluateur reste explicite sur son absence).
        degree = {"I": 1, "i": 1, "II": 2, "ii": 2, "III": 3, "iii": 3,
                  "IV": 4, "iv": 4, "V": 5, "v": 5, "VI": 6, "vi": 6,
                  "VII": 7, "vii": 7}
        tail = tuple(degree.get(lbl.strip().rstrip("°ø")) for lbl in labels[-3:])
        last = slots[-3]
        ppq = int((base.payload.get("ticks_per_quarter") or 480))
        try:
            start_q = last.get("start") or [0, 1]
            start_tick = int(round(float(start_q[0]) / float(start_q[1]) * ppq))
        except Exception:
            start_tick = 0
        template_name = None
        if all(t is not None for t in tail):
            try:
                from anamu_analysis.harmonic_syntax import FORMULAS

                for cand, degs in FORMULAS.items():
                    if tuple(degs[-3:]) == tail:
                        template_name = cand
                        break
            except Exception:
                template_name = None
        if template_name and 0 <= start_tick < int(end_tick):
            constraints.append({
                "id": "final-formula", "kind": "formula",
                "span_ticks": [start_tick, int(end_tick)], "expect": "require",
                "match": {"name": template_name, "tonic_pc": int(tonic_pc),
                          "mode": str(tonality.get("mode") or "major"),
                          "terminal": "tonic_arrival"},
            })
    spec: dict[str, Any] = {
        "coordinate_system": "midi_ticks",
        "constraints": constraints,
    }
    budget = None
    if budget_cents is not None:
        budget = Budget(max_cost_cents=int(budget_cents))
    client = AnaMuClient(principal="anamu-compose")
    try:
        record = client.evaluate_harmonic_intent(
            spec=spec, document=base, observations={"observations": observations,
                                                    "execution": []},
            end_tick=end_tick, budget=budget, name="compose-facade")
        result = record.result
        out: dict[str, Any] = {
            "status": "ok", "run_id": record.run_id,
            "result_status": getattr(result, "status", None),
            "missing_inputs": list(getattr(result, "missing_inputs", []) or []),
            "errors": list(getattr(result, "errors", []) or []),
        }
        if getattr(result, "status", None) == "blocked":
            out["status"] = "blocked"
            out["detail"] = ("facade bloque explicite (entrees manquantes nommees) ; "
                             "statut conserve tel quel, jamais promu")
        return out
    except Exception as exc:
        return {"status": "failed",
                "detail": f"facade en echec explicite : {type(exc).__name__}: {str(exc)[:300]}"}
    finally:
        try:
            client.close()
        except Exception:
            pass


def compose(*, intent_data: Optional[Mapping[str, Any]] = None,
            prompt: Optional[str] = None, no_llm: bool = False,
            seed: int = 0, out_dir: Path, trait_index_path: Optional[Path] = None,
            trait_reports: Sequence[Path] = (),
            declared_pieces: Optional[Mapping[str, Any]] = None,
            parts_data: Optional[Mapping[str, Any]] = None,
            plan_parameters: Optional[Mapping[str, Any]] = None,
            budget_cents: Optional[int] = None,
            sample_rate: int = 22050,
            tempo_bpm: Optional[float] = None,
            prepared_by: str = "agent-compose",
            keep_reanalyse: bool = True,
            skip_reanalyse: bool = False,
            symbolic_budget_seconds: Optional[float] = None,
            audio_budget_seconds: Optional[float] = None,
            audio_engine: str = "midi",
            midi_engine: str = "auto",
            soundfont_path: Optional[Path] = None,
            midi_conversion_timeout_seconds: Optional[float] = None) -> dict[str, Any]:
    """Orchestre le parcours produit complet ; retourne le rapport de run.

    Étapes (chacune bornée, séquentielle, motif explicite en cas
    d'échec) : intent -> traits -> plan -> symbolic (MIDI/MusicXML)
    -> facade (AnaMuClient) -> reanalyse (bornée, sérialisée)
    -> critique (+ révision bornée proposée) -> audio (stems+mix)
    -> review (paquet en_attente).

    ``plan_parameters`` : candidat structuré (jamais de notes) filtré
    par la liste blanche du planificateur ; ``tempo_bpm`` explicite
    passé au rendu. ``budget_cents`` borne la façade (Budget) ; budget
    explicite requis dès qu'un appel LLM serait possible : avec
    ``no_llm=True`` aucun appel réseau n'est fait.

    Le dossier ``out_dir`` est créé (sous l'espace imposé quand
    l'appelant l'y place) et contient : intent.json, traits.json
    (s'il en existe), plan.json, realisation.json, *.mid/*.musicxml,
    facade.json, reanalyse/ (traits seuls, métriques), critique.json,
    stems/ + mix (si numpy), fiche de révision en attente, et
    run-report.json (métriques par étape).
    """
    started_all = time.monotonic()
    if audio_engine not in ("midi", "numpy"):
        raise ProductRejected(f"--audio-engine inconnu : {audio_engine!r} (midi|numpy attendu)")
    if str(midi_engine).lower() not in ("auto", "timidity", "fluidsynth"):
        raise ProductRejected(f"--midi-engine inconnu : {midi_engine!r} "
                              "(auto|timidity|fluidsynth attendu)")
    audio_engine = str(audio_engine).lower()
    midi_engine = str(midi_engine).lower()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    steps: list[dict[str, Any]] = []
    artifacts: dict[str, Any] = {}
    limits: list[str] = []

    def fail_status(step_name: str) -> str:
        return step_name

    # ---------------------------------------------------------- 1. Intent
    t0 = time.monotonic()
    intent, intent_report = None, None
    error: Optional[str] = None
    try:
        if no_llm and prompt is not None:
            raise ProductRejected("--no-llm avec --prompt : fournir --intent structure "
                                  "(le prompt libre exige le LLM configure)")
        if intent_data is not None:
            intent, intent_report = resolve_intent(structured=dict(intent_data),
                                                   seed=seed)
        elif prompt is not None:
            intent, intent_report = resolve_intent(prompt=prompt, seed=seed)
        else:
            raise ProductRejected("aucun --intent ni --prompt : fournir un Intent "
                                  "structure (chemin sans LLM) ou un prompt (LLM configure)")
    except LLMUnavailable as exc:
        error = f"llm_unavailable: {exc}"
        steps.append(_step("intent", "failed", started=t0, detail=error))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all)
    except (IntentRejected, ProductRejected) as exc:
        error = str(exc)
        steps.append(_step("intent", "failed", started=t0, detail=error))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all)
    intent_doc = intent.to_dict()
    (out_dir / "intent.json").write_text(_json_text(intent_doc), encoding="utf-8")
    artifacts["intent"] = "intent.json"
    steps.append(_step("intent", "ok", started=t0,
                       detail=f"mode={intent_report.mode} llm_used={intent_report.llm_used}",
                       artifact="intent.json",
                       extra={"intent_sha256": intent.canonical_sha256(),
                              "llm_timeout_seconds": 30.0 if intent_report.mode == "llm" else None,
                              "llm_timeout_max_seconds": 120.0,
                              "report": _public_intent_report(intent_report)}))
    limits.append("Intent valide champ par champ par le noyau ; le LLM (si utilise) "
                  "n'a produit aucune note, seulement un candidat JSON au meme schema")

    # ---------------------------------------------------------- 2. Traits
    t0 = time.monotonic()
    search_result: Optional[dict[str, Any]] = None
    try:
        search_result, trait_detail = _search_traits(intent, trait_index_path,
                                                     trait_reports, declared_pieces,
                                                     out_dir)
        steps.append(_step("traits", "ok" if search_result else "skipped",
                           started=t0, detail=trait_detail,
                           artifact="traits.json" if search_result else None))
        if search_result:
            artifacts["traits"] = "traits.json"
    except Exception as exc:
        steps.append(_step("traits", "failed", started=t0,
                           detail=f"recherche de traits en echec explicite : "
                                  f"{type(exc).__name__}: {str(exc)[:300]}"))
        limits.append("traits sources indisponibles : plan construit sur le seul Intent "
                      "(provenance limitee signalee), aucune reference inventee")

    # ---------------------------------------------------------- 3. Plan
    t0 = time.monotonic()
    try:
        plan = build_composition_plan(intent, search_result, plan_parameters)
    except PlanRejected as exc:
        error = f"plan_rejected: {exc}"
        steps.append(_step("plan", "failed", started=t0, detail=error))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all)
    (out_dir / "plan.json").write_text(_json_text(plan.to_dict()), encoding="utf-8")
    artifacts["plan"] = "plan.json"
    if not plan.executable:
        error = (f"plan_conflicted: status={plan.status} conflits="
                 f"{[c.get('kind') for c in plan.conflicts]} ; aucune generation")
        steps.append(_step("plan", "failed", started=t0, detail=error,
                           artifact="plan.json"))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all)
    steps.append(_step("plan", "ok", started=t0,
                       detail=(f"sections={len(plan.sections)} executable=True "
                               f"vocabulaire={((plan.sources or {}).get('vocabulary') or {}).get('status')}"),
                       artifact="plan.json",
                        extra={"plan_sha256": plan.canonical_sha256(),
                               "vocabulary": dict((plan.sources or {}).get("vocabulary") or {}),
                               "generic_unproven_slots_total": sum(
                                   len(s.get("generic_unproven_slots") or [])
                                   for s in plan.sections),
                               "instanciation_hv": _instanciation_hv_run_block(plan),
                               "genre_r52": _genre_r52_run_block(plan),
                               "budget": _budget_row("plan", time.monotonic() - t0,
                                                    PLAN_BUDGET_SECONDS),
                              "slots": sum(len(s.get("chord_labels") or [])
                                           for s in plan.sections)}))
    plan_slots = sum(len(s.get("chord_labels") or []) for s in plan.sections)
    limits.append(
        f"budgets temps publiés : symbolique ≤2,0 s (≤16 créneaux) / "
        f"≤5,0 s (17-32 et 33-64 créneaux) / ≤16,0 s (65-120 créneaux, "
        f"palier maximal prouvé par le benchmark r46) ; plan de {plan_slots} créneau(x) ; "
        f"réanalyse ≤60 s/25 Mio hors symbolique ; audio ≤{AUDIO_BUDGET_SECONDS:g} s "
        f"hors symbolique ; LLM timeout 30 s/120 s hors symbolique")

    # ------------------------------------------------- 4. Symbolique + exports
    t0 = time.monotonic()
    if plan_slots > SYMBOLIC_MAX_SLOTS and symbolic_budget_seconds is None:
        error = (f"symbolic_refused_over_limit: plan de {plan_slots} créneaux > "
                 f"{SYMBOLIC_MAX_SLOTS} créneaux budgétés (≤16: ≤2,0 s ; "
                 f"17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, "
                 f"aucune attente non bornée ; hors budget nommés : réanalyse "
                 f"≤60 s, audio, réseau LLM")
        steps.append(_step("symbolic", BUDGET_STATUS_REFUSED, started=t0,
                           detail=error,
                           extra={"slots": plan_slots,
                                  "budget": {"step": "symbolic", "slots": plan_slots,
                                             "budget_seconds": None,
                                             "budget_status": BUDGET_STATUS_REFUSED,
                                             "within_budget": False}}))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all, extra={"time_budgets": _time_budgets_public(plan_slots)})
    if symbolic_budget_seconds is not None and plan_slots > SYMBOLIC_MAX_SLOTS:
        limits.append(f"budget symbolique forcé explicite : {symbolic_budget_seconds:g} s "
                      f"pour {plan_slots} créneaux (> {SYMBOLIC_MAX_SLOTS}) ; "
                      f"publie dans ce run, jamais silencieux")
    try:
        realisation = generate_realisation(plan, seed=seed)
    except GenerationRejected as exc:
        error = f"generation_rejected: {exc}"
        steps.append(_step("symbolic", "failed", started=t0, detail=error))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all)
    if realisation.status == "infeasible":
        error = (f"generation_infeasible: conflits="
                 f"{[c.get('kind') for c in realisation.conflicts]} ; rien n'est force")
        (out_dir / "realisation.json").write_text(
            _json_text(realisation.to_dict()), encoding="utf-8")
        artifacts["realisation"] = "realisation.json"
        steps.append(_step("symbolic", "failed", started=t0, detail=error,
                           artifact="realisation.json"))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all)
    symbolic_wall = time.monotonic() - t0
    symbolic_budget = _symbolic_budget(plan_slots, override=symbolic_budget_seconds)
    symbolic_over = _check_step_budget("symbolic", symbolic_wall, symbolic_budget)
    if symbolic_over is not None:
        error = (f"symbolic_budget_exceeded: étape symbolique {symbolic_wall:.3f} s > "
                 f"budget {symbolic_budget:.3f} s pour {plan_slots} créneaux ; "
                 f"aucun artefact promu, aucune relance parallèle")
        steps.append(_step("symbolic", BUDGET_STATUS_EXCEEDED, started=t0,
                           detail=error,
                           extra={"slots": plan_slots, "budget": symbolic_over,
                                  "generation_metrics": dict(realisation.metrics or {})}))
        return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                       started_all, extra={"time_budgets": _time_budgets_public(plan_slots)})
    if audio_engine == "midi":
        # Chemin produit de reference (chantier 46) : composition.mid est
        # exporte AVEC les parties declarees (type 1, un programme GM par
        # partie via la table unique anamu.midi_programs) ; c'est la conversion
        # de CE fichier complet qui produira le mix de reference. Le chemin
        # historique sans parties reste celui du mode numpy explicite.
        try:
            _realised_parts = list((realisation.metrics or {}).get("declared_parts") or [])
            if parts_data is None and _realised_parts:
                midi_parts = [
                    {"part_id": str(p.get("part_id")),
                     "instrument_key": str(p.get("instrument_key") or ""),
                     "voices": [str(v) for v in (p.get("voices") or [])]}
                    for p in _realised_parts if isinstance(p, Mapping) and p.get("part_id")
                ]
                if not midi_parts:
                    midi_parts = _declared_parts(parts_data, intent_doc)
            else:
                midi_parts = _declared_parts(parts_data, intent_doc)
        except ProductRejected as exc:
            error = str(exc)
            steps.append(_step("symbolic", "failed", started=t0, detail=error))
            return _finish(out_dir, steps, artifacts, limits, seed, "failed", error,
                           started_all)
        from anamu.integration.adaptateurs import midi_file_bytes as _midi_file_bytes

        midi_bytes, midi_report = _midi_file_bytes(realisation.document, parties=midi_parts)
        midi_info = {"sha256": "sha256:" + _sha256_bytes(midi_bytes),
                     "bytes": len(midi_bytes), "report": midi_report.to_dict(),
                     "audio_engine": "midi",
                     "parties_declared": midi_parts,
                     "export": "type 1 par parties declarees (programmes GM)"}
    else:
        midi_bytes, midi_info = realisation.export_midi()
        midi_info = dict(midi_info)
        midi_info["audio_engine"] = "numpy"
        midi_info["export"] = "historique sans parties (type 0)"
    xml_bytes, xml_info = realisation.export_musicxml()
    midi_rel, xml_rel = "composition.mid", "composition.musicxml"
    (out_dir / midi_rel).write_bytes(midi_bytes)
    (out_dir / xml_rel).write_bytes(xml_bytes)
    (out_dir / "realisation.json").write_text(
        _json_text(realisation.to_dict()), encoding="utf-8")
    artifacts.update({"realisation": "realisation.json", "midi": midi_rel,
                      "musicxml": xml_rel})
    steps.append(_step("symbolic", "ok", started=t0,
                       detail=f"status={realisation.status} events="
                              f"{len(realisation.document.payload.get('events') or ())}",
                       artifact=midi_rel,
                       extra={"midi": midi_info, "musicxml": xml_info,
                              "realisation_sha256": realisation.canonical_sha256(),
                              "document_id": realisation.document.document_id,
                              "slots": plan_slots,
                              "budget": _budget_row("symbolic", symbolic_wall,
                                                    symbolic_budget, slots=plan_slots),
                              "generation_metrics": dict(realisation.metrics or {})}))
    limits.extend(list(realisation.limits))

    # ------------------------------------------------- 5. Facade (AnaMuClient)
    # La facade consomme les observations de la reanalyse : elle est
    # executee apres l'etape reanalyse (seq. ci-dessous), mais consigne
    # ici l'ordre logique intent->...->facade->reanalyse n'est pas
    # impose : la reanalyse borne est l'unique run lourd, la facade ne
    # relance aucun detecteur. Voir etape facade apres reanalyse.
    # ------------------------------------------------- 6. Reanalyse bornee
    t0 = time.monotonic()
    reanalyse: dict[str, Any] = {"status": "not_run"}
    if skip_reanalyse:
        steps.append(_step("reanalyse", "skipped", started=t0,
                           detail="--skip-reanalyse explicite : aucun run lourd lance"))
    else:
        reanalyse_dir = out_dir / "reanalyse"
        result = reanalyse_bounded((out_dir / midi_rel).resolve(),
                                   reanalyse_dir.resolve())
        reanalyse = result
        status = result.get("status")
        if status != "ok":
            steps.append(_step("reanalyse", status if str(status).startswith("refused") else "failed",
                               started=t0,
                               detail=str(result.get("detail") or status),
                               extra={"result": _slim_reanalyse(result)}))
            error = f"reanalyse_{status}: {result.get('detail')}"
            limits.append("reanalyse bornee en echec explicite : jamais relancee en "
                          "parallele, jamais promue ; critique sur la seule "
                          "relecture noyau ci-dessous")
            # Poursuite vers critique : l'echec est explicite, pas fatal
            # au dossier (la fiche le porte), mais aucun rapport partiel
            # n'est promu (reanalyse/ ne contient rien de promu).
        else:
            steps.append(_step("reanalyse", "ok", started=t0,
                               detail=f"traits seuls, rapport "
                                      f"{result.get('report_bytes')} o <= 25 Mio",
                               artifact="reanalyse/traits.json",
                               extra={"budget": _budget_row("reanalyse", time.monotonic() - t0,
                                                            MAX_WALL_SECONDS),
                                      "result": _slim_reanalyse(result),
                                      "metrics": result.get("metrics")}))

    # ------------------------------------------------- 5bis. Facade
    t0 = time.monotonic()
    facade = _facade_step(realisation, out_dir / midi_rel, out_dir,
                          budget_cents=budget_cents)
    (out_dir / "facade.json").write_text(_json_text(facade), encoding="utf-8")
    artifacts["facade"] = "facade.json"
    steps.append(_step("facade", facade.get("status", "failed"), started=t0,
                       detail=str(facade.get("detail") or "AnaMuClient execute (relecture declaree)"),
                       artifact="facade.json",
                       extra={"budget": _budget_row("facade", time.monotonic() - t0,
                                                    FACADE_BUDGET_SECONDS),
                              "facade": facade}))

    # ------------------------------------------------- 7. Critique + revision
    t0 = time.monotonic()
    traits_for_critique: Optional[Mapping[str, Any]] = None
    critique = critique_realisation(realisation, traits_for_critique)
    (out_dir / "critique.json").write_text(_json_text(critique), encoding="utf-8")
    artifacts["critique"] = "critique.json"
    revision_proposed: dict[str, Any] = {"status": "none"}
    if critique.get("status") == "blocked":
        from anamu.composition_generation import propose_revision

        revision_proposed = propose_revision(realisation, critique, plan)
        (out_dir / "revision-proposee.json").write_text(
            _json_text(revision_proposed), encoding="utf-8")
        artifacts["revision_proposee"] = "revision-proposee.json"
    steps.append(_step("critique", "ok" if critique.get("status") == "ok" else "blocked",
                       started=t0,
                       detail=f"status={critique.get('status')} blocking="
                              f"{critique.get('blocking_kinds')} revision_bornee="
                              f"{revision_proposed.get('status')}",
                       artifact="critique.json",
                       extra={                              "budget": _budget_row("critique", time.monotonic() - t0,
                                                    CRITIQUE_BUDGET_SECONDS),
                              "critique_status": critique.get("status"),
                              "blocking_kinds": critique.get("blocking_kinds"),
                              "revision_proposee": revision_proposed}))

    # ------------------------------------------------- 8. Audio (stems + mix)
    t0 = time.monotonic()
    audio_status, audio_detail, stems, mix, measures = _render_audio(
        realisation, out_dir, parts_data, intent_doc, seed=seed,
        sample_rate=sample_rate, tempo_bpm=tempo_bpm,
        audio_engine=audio_engine, midi_engine=midi_engine,
        soundfont_path=soundfont_path,
        conversion_timeout_seconds=midi_conversion_timeout_seconds)
    audio_wall = time.monotonic() - t0
    audio_budget = (AUDIO_BUDGET_SECONDS if audio_budget_seconds is None
                    else float(audio_budget_seconds))
    audio_over = _check_step_budget("audio", audio_wall, audio_budget)
    audio_extra: dict[str, Any] = {"stems": stems, "mix": mix,
                                   "audio_engine": audio_engine,
                                   "backend": ("midi-reel" if audio_engine == "midi"
                                               else "synthese-numpy-locale"),
                                   "budget": _budget_row("audio", audio_wall, audio_budget)}
    if audio_over is not None:
        audio_status = BUDGET_STATUS_EXCEEDED
        audio_detail = (f"{audio_detail} ; budget audio dépassé "
                        f"({audio_wall:.3f} s > {audio_budget:.3f} s) : "
                        f"rendu partiel jamais promu comme succès")
        stems_promoted: list[Any] = []
        mix_promoted: Optional[Any] = None
    else:
        stems_promoted, mix_promoted = stems, mix
    steps.append(_step("audio", audio_status, started=t0, detail=audio_detail,
                       extra=audio_extra))
    if stems_promoted:
        artifacts["stems"] = "stems/"
    if mix_promoted:
        artifacts["mix"] = "mix.wav"

    # ------------------------------------------------- 9. Paquet de revision
    t0 = time.monotonic()
    if critique.get("status") == "blocked":
        steps.append(_step("review", "skipped", started=t0,
                           detail="critique bloquante : paquet refuse (prepare_review_packet "
                                  "exigerait un rendu acceptable) ; fiche non preparee"))
    elif not stems_promoted or not mix_promoted:
        steps.append(_step("review", "failed", started=t0,
                           detail="stems/mix absents ou budget audio dépassé : paquet "
                                  "de revision impossible (jamais un rendu accepte a l'aveugle)"))
    else:
        from anamu.composition_generation import prepare_review_packet

        try:
            fiche = prepare_review_packet(
                out_dir, realisation=realisation, plan=plan, critique=critique,
                stems=stems, mix=mix, prepared_by=prepared_by,
                audio_measures=measures)
            steps.append(_step("review", "ok", started=t0,
                               detail=f"fiche en_attente (verdicts={fiche.get('verdicts')})",
                               artifact="fiche-revision.json",
                               extra={"fiche_statut": fiche.get("statut"),
                                      "fiche_sha256": fiche.get("fiche_sha256")}))
            artifacts["fiche"] = "fiche-revision.json"
        except GenerationRejected as exc:
            steps.append(_step("review", "failed", started=t0, detail=str(exc)))

    limits.append("statut final = proposition en attente de revision humaine ; "
                  "aucune ecoute ni acceptation revendiquee par la commande")
    final = "proposed" if (critique.get("status") == "ok" and stems_promoted) else "failed"
    if critique.get("status") != "ok":
        final = "blocked"
    return _finish(out_dir, steps, artifacts, limits, seed, final, None,
                   started_all, extra={"critique": critique.get("status"),
                                       "facade": facade.get("status"),
                                       "reanalyse": reanalyse.get("status"),
                                       "time_budgets": _time_budgets_public(plan_slots)})


def _public_intent_report(report: Any) -> dict[str, Any]:
    d = report.to_dict() if hasattr(report, "to_dict") else {}
    # Jamais de valeur de secret : RunReport ne porte que provider/modele/hash
    # et, depuis le chantier 45, l'historique borne des essais (empreintes
    # sha256 et sortie brute tronquee au plafond declare, jamais le prompt).
    return {k: d.get(k) for k in ("mode", "llm_used", "provider", "model",
                                  "api_version", "adapter_version",
                                  "prompt_sha256", "intent_sha256",
                                  "llm_status", "errors",
                                  "attempts", "max_attempts", "temperature",
                                  "timeout_per_attempt_seconds",
                                  "global_budget_seconds", "selected_attempt")}


def _search_traits(intent: Any, trait_index_path: Optional[Path],
                   trait_reports: Sequence[Path],
                   declared_pieces: Optional[Mapping[str, Any]],
                   out_dir: Path) -> tuple[Optional[dict[str, Any]], str]:
    from anamu.trait_index import TraitIndex, TraitIndexEmpty, build_index, search

    index: Optional[TraitIndex] = None
    detail = ""
    if trait_index_path is not None:
        if not Path(trait_index_path).is_file():
            raise ProductRejected(f"index de traits introuvable : {trait_index_path}")
        index = TraitIndex.load(Path(trait_index_path))
        detail = f"index charge depuis {trait_index_path} ({len(index.pieces)} pieces)"
    elif trait_reports:
        index = build_index([Path(p) for p in trait_reports], declared_pieces)
        detail = (f"index construit sur {len(trait_reports)} rapport(s) "
                  f"({len(index.pieces)} pieces)")
        if not index.pieces:
            raise ProductRejected("index de traits vide : aucun rapport lisible "
                                  "(aucune reference inventee)")
    else:
        return None, ("aucun index ni rapport de traits fourni : traits skippes "
                      "explicitement (plan sur le seul Intent, provenance limitee)")
    try:
        result = search(index, intent)
    except TraitIndexEmpty as exc:
        return None, f"index vide explicite : {exc} (traits skippes)"
    (out_dir / "traits.json").write_text(_json_text(result), encoding="utf-8")
    n_traits = sum(len(s.get("cited_traits") or []) for s in result.get("suggestions") or [])
    return result, (f"{detail} ; pieces suggerees={len(result.get('suggestions') or [])} "
                    f"traits cites={n_traits}")


def _slim_reanalyse(result: Mapping[str, Any]) -> dict[str, Any]:
    keep = ("status", "exit_code", "wall_seconds_caller", "report_bytes",
            "detail", "metrics", "module_timings", "module_count")
    return {k: result.get(k) for k in keep if k in result}


def _render_audio(realisation: Any, out_dir: Path,
                  parts_data: Optional[Mapping[str, Any]],
                  intent_doc: Mapping[str, Any], *, seed: int,
                  sample_rate: int, tempo_bpm: Optional[float],
                  audio_engine: str = "midi", midi_engine: str = "auto",
                  soundfont_path: Optional[Path] = None,
                  conversion_timeout_seconds: Optional[float] = None):
    """Branche sur le backend audio choisi (jamais de repli silencieux)."""
    if audio_engine == "midi":
        return _render_audio_midi(
            realisation, out_dir, parts_data, intent_doc, seed=seed,
            sample_rate=sample_rate, tempo_bpm=tempo_bpm, midi_engine=midi_engine,
            soundfont_path=soundfont_path,
            conversion_timeout_seconds=conversion_timeout_seconds)
    if audio_engine == "numpy":
        return _render_audio_numpy(realisation, out_dir, parts_data, intent_doc,
                                   seed=seed, sample_rate=sample_rate,
                                   tempo_bpm=tempo_bpm)
    return ("failed", f"audio_engine inconnu : {audio_engine!r} (midi|numpy attendu)",
            [], None, {})


def _render_audio_midi(realisation: Any, out_dir: Path,
                       parts_data: Optional[Mapping[str, Any]],
                       intent_doc: Mapping[str, Any], *, seed: int,
                       sample_rate: int, tempo_bpm: Optional[float],
                       midi_engine: str = "auto",
                       soundfont_path: Optional[Path] = None,
                       conversion_timeout_seconds: Optional[float] = None):
    """Backend MIDI reel : mix = conversion du composition.mid publie, stems solo.

    Echec nomme (moteur/SoundFont absent, timeout, code de sortie) : aucun
    WAV de reference promu, aucun repli numpy. Le rapport de rendu complet
    est ecrit dans ``rapport-rendu.json`` du run dans tous les cas.
    """
    del seed  # le rendu MIDI reel n'utilise aucune graine de synthese
    from anamu.rendering import render_midi_stems

    midi_path = out_dir / "composition.mid"
    if not midi_path.is_file():
        motif = "midi_reel_echec: composition.mid publie introuvable dans le dossier de run"
        return ("failed", motif, [], None, {"backend": "midi-reel", "motif_echec": motif})
    stem_dir = out_dir / "stems"
    kwargs: dict[str, Any] = {"engine": midi_engine, "mix": True}
    if soundfont_path is not None:
        kwargs["soundfont_path"] = Path(soundfont_path)
    if conversion_timeout_seconds is not None:
        kwargs["conversion_timeout_seconds"] = float(conversion_timeout_seconds)
    # sample_rate n'est transmis qu'au rendu fluidsynth ; timidity garde son
    # defaut et la frequence reelle du WAV est relue au rapport.
    kwargs["sample_rate"] = int(sample_rate)
    try:
        rep = render_midi_stems(midi_path, stem_dir, **kwargs)
    except Exception as exc:
        motif = f"midi_reel_echec: {type(exc).__name__}: {str(exc)[:300]}"
        return ("failed", motif, [], None, {"backend": "midi-reel", "motif_echec": motif})
    (out_dir / "rapport-rendu.json").write_text(_json_text(rep), encoding="utf-8")
    measures: dict[str, Any] = {
        "backend": "midi-reel",
        "moteur": rep.get("moteur"),
        "moteur_detail": rep.get("moteur_detail"),
        "soundfont": rep.get("soundfont"),
        "midi_entree": rep.get("midi_entree"),
        "compteurs": rep.get("compteurs"),
        "statut": rep.get("statut"),
        "motif_echec": rep.get("motif_echec"),
    }
    if tempo_bpm is not None:
        measures["note_tempo"] = (
            "tempo_bpm explicite non applique au backend MIDI reel : le tempo "
            "relu est celui inscrit dans le MIDI d'entree publie")
    if rep.get("statut") != "ok":
        detail = str(rep.get("motif_echec") or "rendu MIDI reel en echec nomme")
        return ("failed", detail, [], None, measures)
    stems: list[dict[str, Any]] = []
    par_piste: dict[str, Any] = {}
    for row in rep.get("pistes") or []:
        if row.get("statut") != "converti" or not row.get("fichier"):
            continue
        track_id = str(row.get("part_id") or row.get("nom_piste") or "")
        stems.append({"track_id": track_id, "fichier": row["fichier"],
                      "instrument": str(row.get("nom_piste") or track_id),
                      "role": "stem", "programme_gm": row.get("programme_gm"),
                      "canal": row.get("canal")})
        par_piste[track_id] = {
            "programme_gm": row.get("programme_gm"), "canal": row.get("canal"),
            "evenements_note_on": row.get("evenements_note_on"),
            "sha256": row.get("sha256"), "duree_wav_secondes": row.get("duree_wav_secondes"),
            "temps_mural_secondes": (row.get("conversion") or {}).get("temps_mural_secondes"),
        }
    mix_row = rep.get("mix") or {}
    if not stems or mix_row.get("statut") != "converti" or not mix_row.get("fichier"):
        motif = str(rep.get("motif_echec") or
                    "aucun stem/mix converti : rendu MIDI reel incomplet, rien n'est promu")
        return ("failed", motif, [], None, measures)
    mix_measures = {
        "sha256": mix_row.get("sha256"),
        "sha256_entree_midi": mix_row.get("sha256_entree_midi"),
        "duree_wav_secondes": mix_row.get("duree_wav_secondes"),
        "duree_midi_attendue_secondes": mix_row.get("duree_midi_attendue_secondes"),
        "ecart_duree_secondes": mix_row.get("ecart_duree_secondes"),
    }
    mix = {"fichier": mix_row["fichier"], "mesures_finales": mix_measures}
    measures.update({"mix_final": mix_measures, "par_piste": par_piste})
    return ("ok", f"{len(stems)} stem(s) solo + mix convertis "
                  f"({rep.get('moteur')} ; mix = conversion du MIDI complet publie)",
            stems, mix, measures)


def _render_audio_numpy(realisation: Any, out_dir: Path,
                  parts_data: Optional[Mapping[str, Any]],
                  intent_doc: Mapping[str, Any], *, seed: int,
                  sample_rate: int, tempo_bpm: Optional[float]):
    try:
        import numpy  # noqa: F401
    except ImportError:
        return ("failed", "numpy absent (extra audio) : stems non rendus ; "
                          "pip install 'anamu-analysis[audio]'", [], None, {})
    from anamu.application.instrumentation import instrumental_distribution
    from anamu.mixdown import MixGraph, mix_graph
    from anamu.rendering import render_document_stems

    try:
        parts = _declared_parts(parts_data, intent_doc)
    except ProductRejected as exc:
        return ("failed", f"repartition instrumentale refusee : {exc}", [], None, {})
    try:
        distributed = instrumental_distribution(realisation.document, parts)
    except Exception as exc:
        return ("failed", f"repartition instrumentale refusee : "
                          f"{type(exc).__name__}: {str(exc)[:300]}", [], None, {})
    (out_dir / "distribution.json").write_text(
        _json_text(distributed.to_dict()), encoding="utf-8")
    stem_dir = out_dir / "stems"
    try:
        rep = render_document_stems(distributed.document, stem_dir, seed=seed,
                                    sample_rate=sample_rate, mix=False,
                                    tempo_bpm_override=tempo_bpm)
    except Exception as exc:
        return ("failed", f"rendu des stems refuse : {type(exc).__name__}: "
                          f"{str(exc)[:300]}", [], None, {})
    (out_dir / "rapport-rendu.json").write_text(_json_text(rep), encoding="utf-8")
    stems: list[dict[str, Any]] = []
    for row in rep.get("pistes") or []:
        if row.get("statut") == "rendu" and row.get("fichier"):
            stems.append({"track_id": row["part_id"], "fichier": row["fichier"],
                          "instrument": row["instrument_key"], "role": "stem"})
    if not stems:
        failures = "; ".join(str(r.get("motif_echec") or r.get("part_id"))
                             for r in rep.get("pistes") or [])
        return ("failed", f"aucun stem rendu : {failures}", [], None, {})
    graph = MixGraph.from_stems(
        [{"track_id": s["track_id"], "fichier": s["fichier"]} for s in stems],
        channels=2)
    (out_dir / "graphe-mix.json").write_text(
        graph.to_json(), encoding="utf-8")
    mix_path = out_dir / "mix.wav"
    rep_mix = mix_graph(graph, mix_path)
    mix = {"fichier": str(mix_path), "mesures_finales": rep_mix["mesures_finales"]}
    measures = {"mix_final": rep_mix["mesures_finales"],
                "par_piste": {p["track_id"]: p["mesures"] for p in rep_mix["pistes"]},
                "clipping": rep_mix["clipping"],
                "rendu": {"compteurs": rep.get("compteurs"),
                          "evenements_hors_plan": rep.get("evenements_hors_plan")}}
    return ("ok", f"{len(stems)} stem(s) + mix (graphe serialise)", stems, mix, measures)


def _finish(out_dir: Path, steps: list[dict[str, Any]], artifacts: Mapping[str, Any],
            limits: list[str], seed: int, status: str, error: Optional[str],
            started_all: float, extra: Optional[Mapping[str, Any]] = None) -> dict[str, Any]:
    quota: dict[str, Any] = {}
    try:
        from anamu_analysis.run_workspace import measure_runs

        state = measure_runs()
        quota = {"total_bytes": state.get("total_bytes"),
                 "evictable_bytes": state.get("evictable_bytes"),
                 "quota_bytes": state.get("quota_bytes"),
                 "within_quota": (state.get("evictable_bytes") or 0)
                 <= (state.get("quota_bytes") or 0)}
    except Exception as exc:
        quota = {"error": f"{type(exc).__name__}: {exc}"}
    versions = {
        "product": PRODUCT_VERSION,
        "product_schema": PRODUCT_SCHEMA_VERSION,
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
    try:
        import numpy

        versions["numpy"] = str(numpy.__version__)
    except Exception:
        versions["numpy"] = None
    report: dict[str, Any] = {
        "schema_version": PRODUCT_SCHEMA_VERSION,
        "version": PRODUCT_VERSION,
        "status": status,
        "error": error,
        "seed": int(seed),
        "generated_at": _now(),
        "wall_seconds_total": round(time.monotonic() - started_all, 3),
        "steps": steps,
        "artifacts": dict(artifacts),
        "versions": versions,
        "quota_temporaires": quota,
        "run_dir": str(out_dir),
        "revendication": ("artefacts produits et verdict humain en attente "
                          "seulement ; aucune ecoute ni acceptation revendiquee"),
        "limits": list(limits) + [
            "reanalyse = traits seuls (evidence par defaut), rapport compact <= 25 Mio ; "
            "enveloppe RAM <= 50 % / CPU <= 50 %, temps <= 60 s, serialisee",
            "en cas de refus/depassement : echec explicite nomme, aucun rapport "
            "partiel promu, aucune relance parallele du meme run",
        ],
    }
    if extra:
        report.update(extra)
    try:
        _reject_secret_like(report, "run-report.json")
    except ProductRejected as exc:
        report["status"] = "failed"
        report["error"] = str(exc)
    text = _json_text(report)
    if len(text.encode("utf-8")) > MAX_REPORT_BYTES:
        raise ProductRejected("run-report.json depasse le plafond de 25 Mio : "
                              "rien n'est promu comme succes")
    (out_dir / "run-report.json").write_text(text, encoding="utf-8")
    return report


# --------------------------------------------------------------------------- #
# CLI produit
# --------------------------------------------------------------------------- #


def _add_compose_arguments(parser: Any) -> None:
    parser.add_argument("prompt", nargs="?", default=None,
                        help="Prompt libre (exige un LLM configure ; interdit avec --no-llm)")
    parser.add_argument("--prompt", dest="prompt_opt", default=None,
                        help="Alias explicite du prompt libre")
    parser.add_argument("--intent", type=Path,
                        help="Fichier Intent structure JSON (chemin sans LLM, recommande)")
    parser.add_argument("--no-llm", action="store_true",
                        help="Interdit tout appel LLM ; --intent requis alors")
    parser.add_argument("--index", type=Path,
                        help="Index de traits JSON (trait_index.TraitIndex.save)")
    parser.add_argument("--trait-report", type=Path, action="append", default=[],
                        metavar="PATH", help="Rapport traits.json a indexer a la demande (repetable)")
    parser.add_argument("--declared-pieces", type=Path,
                        help="JSON de declarations de pieces (inspecte par --trait-report)")
    parser.add_argument("--parts", type=Path,
                        help="JSON de parties declarees {parts:[{part_id,instrument_key,voices}]}")
    parser.add_argument("--plan-parameters", type=Path,
                        help="JSON de parametres de plan candidats (jamais de notes)")
    parser.add_argument("--seed", type=int, default=0, help="Graine deterministe (defaut 0)")
    parser.add_argument("--budget-cents", type=int, default=None,
                        help="Budget explicite (cents) borne pour la facade ; requis avant tout appel LLM")
    parser.add_argument("--symbolic-budget-seconds", type=float, default=None,
                        help="Budget temps symbolique force explicite (garde-fou r44)")
    parser.add_argument("--audio-budget-seconds", type=float, default=None,
                        help="Budget temps audio force explicite (garde-fou r44)")
    parser.add_argument("--audio-engine", choices=("midi", "numpy"), default="midi",
                        help="Backend audio : midi = conversion MIDI reel "
                             "Timidity/SoundFont GM (defaut, chemin de reference) ; "
                             "numpy = synthese-numpy-locale explicite uniquement")
    parser.add_argument("--midi-engine", choices=("auto", "timidity", "fluidsynth"),
                        default="auto",
                        help="Moteur MIDI reel (defaut auto : timidity puis fluidsynth)")
    parser.add_argument("--soundfont", type=Path, default=None,
                        help="Chemin declare d'un SoundFont GM local (jamais telecharge ; "
                             "defaut : config systeme Timidity)")
    parser.add_argument("--midi-conversion-timeout-seconds", type=float, default=None,
                        help="Budget publie par conversion MIDI (defaut backend : 20 s)")
    parser.add_argument("--sample-rate", type=int, default=22050,
                        help="Frequence d'echantillonnage des stems (defaut 22050)")
    parser.add_argument("--tempo-bpm", type=float, default=None,
                        help="Tempo explicite du rendu (defaut : carte du document)")
    parser.add_argument("--prepared-by", default="agent-compose",
                        help="Identite du preparateur de la fiche (jamais le signataire humain)")
    parser.add_argument("--skip-reanalyse", action="store_true",
                        help="Ne lance pas la reanalyse bornee (etape failed explicite si requise)")
    parser.add_argument("--out", type=Path, required=True,
                        help="Dossier de run de sortie (sous l'espace temporaire impose)")


def compose_main(argv: Optional[Sequence[str]] = None) -> int:
    """Point d'entree de la commande produit ``anamu-compose``."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="anamu-compose",
        description="Generation musicale guidee par prompt : Intent -> traits -> "
                    "plan -> symbolique -> son -> paquet de revision humaine. "
                    "Chemin sans LLM via --intent/--no-llm.")
    _add_compose_arguments(parser)
    args = parser.parse_args(argv)
    if args.no_llm and (args.prompt or args.prompt_opt):
        parser.error("--no-llm interdit le prompt libre : fournir --intent")
    if args.intent is None and not (args.prompt or args.prompt_opt) and not args.no_llm:
        parser.error("fournir --intent (sans LLM) ou un prompt (LLM configure)")
    if args.intent is None and not args.no_llm and not args.budget_cents:
        parser.error("--budget-cents requis avant tout appel LLM (budget explicite)")

    intent_data: Optional[Mapping[str, Any]] = None
    if args.intent is not None:
        try:
            loaded = _load_json_file(Path(args.intent))
        except ProductRejected as exc:
            print(json.dumps({"status": "failed", "error": str(exc)},
                             ensure_ascii=False), file=sys.stderr)
            return 2
        if not isinstance(loaded, Mapping):
            print(json.dumps({"status": "failed",
                              "error": f"--intent : objet JSON attendu, recu {type(loaded).__name__}"},
                             ensure_ascii=False), file=sys.stderr)
            return 2
        intent_data = loaded

    declared: Optional[Mapping[str, Any]] = None
    if args.declared_pieces is not None:
        declared = _load_json_file(Path(args.declared_pieces))
    parts_data: Optional[Mapping[str, Any]] = None
    if args.parts is not None:
        parts_data = _load_json_file(Path(args.parts))
    plan_params: Optional[Mapping[str, Any]] = None
    if args.plan_parameters is not None:
        plan_params = _load_json_file(Path(args.plan_parameters))

    prompt = args.prompt_opt or args.prompt
    try:
        report = compose(
            intent_data=intent_data, prompt=prompt, no_llm=bool(args.no_llm),
            seed=int(args.seed), out_dir=Path(args.out),
            trait_index_path=args.index,
            trait_reports=list(args.trait_report or ()),
            declared_pieces=declared if isinstance(declared, Mapping) else None,
            parts_data=parts_data if isinstance(parts_data, Mapping) else None,
            plan_parameters=plan_params if isinstance(plan_params, Mapping) else None,
            budget_cents=args.budget_cents, sample_rate=int(args.sample_rate),
            tempo_bpm=args.tempo_bpm, prepared_by=str(args.prepared_by),
            skip_reanalyse=bool(args.skip_reanalyse),
            symbolic_budget_seconds=args.symbolic_budget_seconds,
            audio_budget_seconds=args.audio_budget_seconds,
            audio_engine=str(args.audio_engine), midi_engine=str(args.midi_engine),
            soundfont_path=args.soundfont,
            midi_conversion_timeout_seconds=args.midi_conversion_timeout_seconds)
    except ProductRejected as exc:
        print(json.dumps({"status": "failed", "error": str(exc)},
                         ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps({"status": report.get("status"),
                      "run_report": str(Path(args.out) / "run-report.json"),
                      "steps": {s["step"]: s["status"] for s in report.get("steps") or []}},
                     ensure_ascii=False))
    return 0 if report.get("status") == "proposed" else 1


if __name__ == "__main__":
    raise SystemExit(compose_main())
