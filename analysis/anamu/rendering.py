"""Rendu sonore du chantier 41 — façade mince sur la réalisation existante.

Décision consignée dans ``analysis/examples/r32-choix-rendu-sonore.md``
(21 décembre 2026) : synthèse algorithmique locale (numpy) par défaut,
FluidSynth+SoundFont cartographié en option future (licences vérifiées
LGPL-2.1+/MIT, non retenu par défaut faute de portabilité). Cette façade
ne duplique ni la synthèse ni ses limites : elle importe paresseusement
``anamu_analysis.realization`` et échoue explicitement, avec le nom de
l'extra à installer, quand numpy est absent. Le noyau symbolique
(composition/analyse/exports) ne dépend pas de ce module.

Rendu par piste (chantier 41, cette tâche) : convertir la réalisation
symbolique en pistes audio écoutables, une par partie/instrument
**déclaré** du plan. Les affectations viennent uniquement de

- la répartition déjà enregistrée dans le document
  (``payload["instrumental_distribution"]``, produite par
  ``anamu.application.instrumentation.instrumental_distribution`` :
  parties, ``instrument_key`` déclarées et ``event_ids`` sélectionnés),
  ou, à défaut,
- une liste explicite d'affectations fournie par l'appelant
  (mappings ``part_id`` / ``instrument_key`` / ``voices`` / ``event_ids``).

Aucun instrument n'est déduit d'un canal, d'un programme MIDI ou d'un nom
de piste : hors plan déclaré, un événement n'appartient à aucune piste et
est listé dans ``evenements_hors_plan``.

Chaque piste déclarée produit un WAV (stem) ou un motif d'échec explicite
dans le rapport. Les paramètres de synthèse par piste (forme d'onde,
enveloppe ADSR, gain, panoramique, graine, échelle d'articulation
déclarée) sont sérialisés dans le rapport et dans un fichier
``<piste>.meta.json`` accolé à chaque stem : mêmes entrées et mêmes
paramètres -> mêmes octets de WAV.

Limites permanentes, écrites dans chaque rapport : synthèse par
oscillateur unique, aucun instrument réel ni fidélité instrumentale
revendiquée, aucune jouabilité humaine (doigté, confort, faisabilité)
prouvée ou suggérée, aucune interprétation vocale — les parties
``voice_*`` sont rendues par le même oscillateur synthétique que les
autres, sans voix, sans texte chanté et sans vibrato.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
import wave
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

EXTRA_AUDIO = "audio"
INSTALL_HINT = "pip install 'anamu-analysis[audio]'  (extra optionnel : numpy>=1.26)"

RENDERING_VERSION = "1.2.0"
STEMS_SCHEMA_VERSION = "anamu.rendering-stems/1"
DEFAULT_SAMPLE_RATE = 44100
DEFAULT_CHANNELS = 2
DEFAULT_TAIL_SECONDS = 0.5
DEFAULT_SEED = 0
MIX_PEAK = 0.9

STEMS_LIMITATIONS: tuple[str, ...] = (
    "rendu = synthese algorithmique locale (oscillateur unique + enveloppe ADSR par piste) : "
    "aucun instrument reel, aucune fidelite instrumentale revendiquee malgre le nom declare de la partie",
    "aucune jouabilite humaine prouvee ni suggeree : le rendu ne dit rien du doigte, du confort, "
    "des tenues possibles ni de la faisabilite physique de la partie declaree",
    "aucune interpretation vocale : les parties voice_* sont rendues par oscillateur synthetique "
    "comme les autres pistes, sans voix, sans texte chante, sans vibrato ni souffle",
    "affectations issues uniquement du plan declare (instrumental_distribution du document ou "
    "liste explicite de l'appelant) ; aucun instrument deduit du canal ou du programme MIDI",
    "performance limitee a la velocite declaree de l'evenement (defaut 64 signale) et a l'articulation "
    "declaree (echelle de duree sonore) ; aucun bend, vibrato, pedale ni phrasing ajoute",
    "chaque stem est aligne temporellement sur le document entier (meme horloge, meme carte de tempo) "
    "pour permettre un mixage par simple somme ; py stems sont donc synchronises entre eux",
)

# Profils de timbre par cle instrumentale declaree : parametres de synthese
# par famille, jamais une identite instrumentale revendiquee. Les cles sont
# celles de la table documentaire (anamu_analysis.instrument_transposition)
# et, en repli, du vocabulaire d'Intent (composition_intent.INSTRUMENTS).
_PROFILE_DEFAUT = {
    "profil": "oscillateur-generique",
    "waveform": "triangle",
    "adsr": {"attack": 0.01, "decay": 0.08, "sustain": 0.7, "release": 0.12},
}
TIMBRE_PROFILES: dict[str, dict[str, Any]] = {
    "flute": {"profil": "persistant-doux", "waveform": "sine",
              "adsr": {"attack": 0.06, "decay": 0.1, "sustain": 0.8, "release": 0.18}},
    "piccolo": {"profil": "persistant-aigu", "waveform": "sine",
                "adsr": {"attack": 0.04, "decay": 0.08, "sustain": 0.7, "release": 0.12}},
    "alto_flute": {"profil": "persistant-doux", "waveform": "sine",
                   "adsr": {"attack": 0.07, "decay": 0.1, "sustain": 0.75, "release": 0.2}},
    "oboe": {"profil": "persistant-chanvreux", "waveform": "triangle",
             "adsr": {"attack": 0.03, "decay": 0.08, "sustain": 0.85, "release": 0.12}},
    "english_horn": {"profil": "persistant-chanvreux", "waveform": "triangle",
                     "adsr": {"attack": 0.04, "decay": 0.1, "sustain": 0.8, "release": 0.16}},
    "clarinet_except_bass": {"profil": "persistant-rond", "waveform": "triangle",
                             "adsr": {"attack": 0.03, "decay": 0.06, "sustain": 0.9, "release": 0.1}},
    "bass_clarinet": {"profil": "persistant-rond-grave", "waveform": "triangle",
                      "adsr": {"attack": 0.05, "decay": 0.08, "sustain": 0.85, "release": 0.14}},
    "bassoon": {"profil": "persistant-bois-grave", "waveform": "square",
                "adsr": {"attack": 0.04, "decay": 0.08, "sustain": 0.7, "release": 0.14}},
    "contrabassoon": {"profil": "persistant-bois-très-grave", "waveform": "square",
                      "adsr": {"attack": 0.06, "decay": 0.1, "sustain": 0.65, "release": 0.18}},
    "violin": {"profil": "persistant-corde", "waveform": "saw",
               "adsr": {"attack": 0.08, "decay": 0.1, "sustain": 0.75, "release": 0.2}},
    "viola": {"profil": "persistant-corde", "waveform": "saw",
              "adsr": {"attack": 0.09, "decay": 0.1, "sustain": 0.72, "release": 0.22}},
    "violoncello": {"profil": "persistant-corde-grave", "waveform": "saw",
                    "adsr": {"attack": 0.1, "decay": 0.12, "sustain": 0.7, "release": 0.24}},
    "cello": {"profil": "persistant-corde-grave", "waveform": "saw",
              "adsr": {"attack": 0.1, "decay": 0.12, "sustain": 0.7, "release": 0.24}},
    "double_bass": {"profil": "persistant-grave-doux", "waveform": "triangle",
                    "adsr": {"attack": 0.12, "decay": 0.12, "sustain": 0.65, "release": 0.3}},
    "horn": {"profil": "persistant-cuivre-doux", "waveform": "saw",
             "adsr": {"attack": 0.05, "decay": 0.1, "sustain": 0.7, "release": 0.18}},
    "trumpet_except_bass": {"profil": "persistant-cuivre-clair", "waveform": "saw",
                            "adsr": {"attack": 0.03, "decay": 0.08, "sustain": 0.65, "release": 0.12}},
    "tenor_trombone": {"profil": "persistant-cuivre", "waveform": "saw",
                       "adsr": {"attack": 0.06, "decay": 0.1, "sustain": 0.68, "release": 0.16}},
    "bass_trombone": {"profil": "persistant-cuivre-grave", "waveform": "saw",
                      "adsr": {"attack": 0.07, "decay": 0.1, "sustain": 0.65, "release": 0.18}},
    "tuba": {"profil": "persistant-grave-rond", "waveform": "triangle",
             "adsr": {"attack": 0.08, "decay": 0.1, "sustain": 0.7, "release": 0.2}},
    "saxophone": {"profil": "persistant-anche", "waveform": "saw",
                  "adsr": {"attack": 0.04, "decay": 0.08, "sustain": 0.8, "release": 0.12}},
    "harp": {"profil": "pince-decroissant", "waveform": "triangle",
             "adsr": {"attack": 0.005, "decay": 0.35, "sustain": 0.25, "release": 0.4}},
    "piano": {"profil": "pince-decroissant", "waveform": "triangle",
              "adsr": {"attack": 0.005, "decay": 0.3, "sustain": 0.3, "release": 0.35}},
    "guitar": {"profil": "pince-decroissant", "waveform": "triangle",
               "adsr": {"attack": 0.008, "decay": 0.25, "sustain": 0.35, "release": 0.3}},
    "organ": {"profil": "persistant-stable", "waveform": "sine",
              "adsr": {"attack": 0.02, "decay": 0.02, "sustain": 0.9, "release": 0.08}},
    "timpani": {"profil": "grave-decroissant", "waveform": "sine",
                "adsr": {"attack": 0.01, "decay": 0.4, "sustain": 0.2, "release": 0.4}},
    "percussion": {"profil": "oscillateur-court-decroissant", "waveform": "square",
                   "adsr": {"attack": 0.002, "decay": 0.15, "sustain": 0.1, "release": 0.08}},
    "choir": {"profil": "oscillateur-doux-non-vocal", "waveform": "sine",
              "adsr": {"attack": 0.15, "decay": 0.15, "sustain": 0.8, "release": 0.3}},
    "voice_soprano": {"profil": "oscillateur-doux-non-vocal", "waveform": "sine",
                      "adsr": {"attack": 0.08, "decay": 0.1, "sustain": 0.8, "release": 0.2}},
    "voice_alto": {"profil": "oscillateur-doux-non-vocal", "waveform": "sine",
                   "adsr": {"attack": 0.09, "decay": 0.1, "sustain": 0.78, "release": 0.22}},
    "voice_tenor": {"profil": "oscillateur-doux-non-vocal", "waveform": "sine",
                    "adsr": {"attack": 0.1, "decay": 0.1, "sustain": 0.75, "release": 0.24}},
    "voice_bass": {"profil": "oscillateur-doux-non-vocal", "waveform": "sine",
                   "adsr": {"attack": 0.11, "decay": 0.12, "sustain": 0.72, "release": 0.26}},
}

# Echelles de duree sonore pour articulations declarees sur les evenements.
# Une articulation absente ou inconnue ne modifie rien et est signalee.
ARTICULATION_SCALES: dict[str, float] = {
    "staccato": 0.5,
    "legato": 1.0,
    "tenuto": 1.0,
    "detache": 0.7,
    "marcato": 0.8,
}

_OVERRIDE_KEYS = {"waveform", "gain", "pan", "desaccord_cents", "adsr", "articulations", "graine"}
_ADSR_KEYS = {"attack", "decay", "sustain", "release"}


def _require_numpy():
    try:
        import numpy  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            f"rendu sonore indisponible : extra optionnel absent. Installer : {INSTALL_HINT}"
        ) from exc
    return numpy


# --------------------------------------------------------------------------- #
# Rendu mono-document existant (inchange)
# --------------------------------------------------------------------------- #


def render_document_audio(document: Any, **kwargs: Any) -> dict[str, Any]:
    """Rend un ``MusicalDocument`` en buffer + rapport, via la réalisation existante.

    Lève ``ImportError`` explicite si numpy (extra ``audio``) est absent ;
    sinon délègue à ``render_document`` de ``realization.render`` sans
    modifier ses paramètres ni ses limites déclarées.
    """
    _require_numpy()
    from anamu_analysis.realization.render import render_document

    resultat = render_document(document, **kwargs)
    rapport = resultat.to_dict()
    rapport["moteur"] = "synthese-numpy-locale (realization.render)"
    rapport["extra_requis"] = EXTRA_AUDIO
    return rapport


def document_to_wav(document: Any, path: Any, **kwargs: Any) -> tuple[Any, dict[str, Any]]:
    """Écrit le WAV (PCM16, stdlib ``wave``) et retourne ``(chemin, rapport)``."""
    _require_numpy()
    from anamu_analysis.realization.render import render_document_wav

    chemin, rapport = render_document_wav(document, path, **kwargs)
    rapport = dict(rapport)
    rapport["moteur"] = "synthese-numpy-locale (realization.render)"
    rapport["extra_requis"] = EXTRA_AUDIO
    return chemin, rapport


# --------------------------------------------------------------------------- #
# Rendu par piste declaree
# --------------------------------------------------------------------------- #


def _slug(text: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", str(text)).strip("_").lower()
    return slug or "partie"


def _part_seed(master_seed: int, part_id: str, instrument_key: str) -> int:
    digest = hashlib.sha256(f"{int(master_seed)}:{part_id}:{instrument_key}".encode()).hexdigest()
    return int(digest[:8], 16)


def _resolve_assignments(
    document: Any, assignments: Sequence[Any] | None
) -> tuple[list[dict[str, Any]], str, dict[str, list[str]]]:
    """Affectations declarees : explicites d'abord, sinon plan du document.

    Retourne (liste de dicts normalises, source, conflits du plan par partie).
    Aucune affectation n'est inventee depuis un canal MIDI : sans plan ni
    liste explicite, la liste est vide et le rapport le dira.
    """
    plan_conflicts: dict[str, list[str]] = {}
    if assignments is not None:
        rows: list[dict[str, Any]] = []
        for raw in assignments:
            if isinstance(raw, Mapping):
                rows.append({
                    "part_id": str(raw.get("part_id", "")),
                    "instrument_key": str(raw.get("instrument_key", "")),
                    "voices": [str(v) for v in (raw.get("voices") or ())],
                    "event_ids": [str(e) for e in (raw.get("event_ids") or ())],
                    "erreur_structurelle": None,
                })
            else:
                rows.append({
                    "part_id": str(getattr(raw, "part_id", "") or ""),
                    "instrument_key": str(getattr(raw, "instrument_key", "") or ""),
                    "voices": [str(v) for v in (getattr(raw, "voices", ()) or ())],
                    "event_ids": [str(e) for e in (getattr(raw, "event_ids", ()) or ())],
                    "erreur_structurelle": None,
                })
        return rows, "assignments_explicites_appelant", plan_conflicts

    payload = getattr(document, "payload", None) or {}
    distribution = payload.get("instrumental_distribution")
    if not isinstance(distribution, Mapping):
        return [], "aucun_plan_declare", plan_conflicts
    rows = []
    for part in distribution.get("parts") or ():
        if not isinstance(part, Mapping):
            continue
        assignment = part.get("assignment") or {}
        rows.append({
            "part_id": str(assignment.get("part_id", "")),
            "instrument_key": str(assignment.get("instrument_key", "")),
            "voices": [str(v) for v in (assignment.get("voices") or ())],
            "event_ids": [str(e) for e in (part.get("event_ids") or ())],
            "erreur_structurelle": None,
        })
    for conflict in distribution.get("conflicts") or ():
        if isinstance(conflict, Mapping) and conflict.get("part_id"):
            plan_conflicts.setdefault(str(conflict["part_id"]), []).append(
                str(conflict.get("kind", "conflit_plan")))
    return rows, "document:instrumental_distribution", plan_conflicts


def _validate_overrides(synth_params: Mapping[str, Any] | None) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Valide les surcharges de synthese ; leve ValueError nomme si structurellement invalide."""
    if synth_params is None:
        return {}, {}
    if not isinstance(synth_params, Mapping):
        raise ValueError("synth_params : mapping attendu ({'defaut': {...}, '<part_id>': {...}})")
    defaut: dict[str, Any] = {}
    par_partie: dict[str, dict[str, Any]] = {}

    def check(block: Any, where: str) -> dict[str, Any]:
        if not isinstance(block, Mapping):
            raise ValueError(f"synth_params[{where}] : mapping attendu")
        unknown = set(block) - _OVERRIDE_KEYS
        if unknown:
            raise ValueError(
                f"synth_params[{where}] : parametre(s) inconnu(s) {sorted(unknown)} "
                f"(attendus : {sorted(_OVERRIDE_KEYS)})")
        out = dict(block)
        if "adsr" in out:
            if not isinstance(out["adsr"], Mapping) or set(out["adsr"]) - _ADSR_KEYS:
                raise ValueError(f"synth_params[{where}].adsr : cles attendues {sorted(_ADSR_KEYS)}")
            out["adsr"] = dict(out["adsr"])
        if "waveform" in out and out["waveform"] not in ("sine", "saw", "square", "triangle"):
            raise ValueError(f"synth_params[{where}].waveform : {out['waveform']!r} inconnu")
        for key in ("gain", "pan", "desaccord_cents"):
            if key in out:
                value = float(out[key])
                if not math.isfinite(value):
                    raise ValueError(f"synth_params[{where}].{key} : valeur non finie")
                out[key] = value
        return out

    for key, block in synth_params.items():
        if key == "defaut":
            defaut = check(block, "defaut")
        else:
            par_partie[str(key)] = check(block, str(key))
    return defaut, par_partie


def _track_synth_params(instrument_key: str, defaut: Mapping[str, Any],
                        override: Mapping[str, Any] | None, seed: int) -> dict[str, Any]:
    profile = TIMBRE_PROFILES.get(str(instrument_key), _PROFILE_DEFAUT)
    params: dict[str, Any] = {
        "profil": profile["profil"],
        "waveform": profile["waveform"],
        "adsr": dict(profile["adsr"]),
        "gain": 1.0,
        "pan": 0.0,
        "desaccord_cents": 0.0,
        "articulations": dict(ARTICULATION_SCALES),
        "graine": seed,
    }
    for block in (defaut, override or {}):
        for key, value in block.items():
            if key == "adsr":
                params["adsr"].update({k: float(v) for k, v in value.items()})
            elif key == "articulations":
                params["articulations"].update({str(k): float(v) for k, v in value.items()})
            elif key == "graine":
                params["graine"] = int(value)
            else:
                params[key] = value
    params["adsr"] = {k: float(v) for k, v in params["adsr"].items()}
    params["gain"] = float(params["gain"])
    params["pan"] = float(params["pan"])
    params["desaccord_cents"] = float(params.get("desaccord_cents", 0.0))
    return params


def render_document_stems(
    document: Any,
    output_dir: Any = None,
    *,
    assignments: Sequence[Any] | None = None,
    synth_params: Mapping[str, Any] | None = None,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = DEFAULT_CHANNELS,
    tail_seconds: float = DEFAULT_TAIL_SECONDS,
    seed: int = DEFAULT_SEED,
    mix: bool = True,
    mix_normalize: bool = True,
    tempo_bpm_override: float | None = None,
) -> dict[str, Any]:
    """Rend un WAV par piste declaree du plan (+ mix optionnel) et un rapport.

    ``document`` est un ``MusicalDocument`` (payload ``events`` avec
    ``pitch``/``start``/``duration`` en noires rationnelles, ``voice`` et
    eventuellement ``velocity``/``articulation`` declares). Les
    affectations viennent de ``assignments`` explicites ou, a defaut, de
    ``payload["instrumental_distribution"]`` du document — jamais d'un
    canal MIDI. Chaque partie declaree apparait dans ``pistes`` avec un
    fichier WAV ecrit (dans ``output_dir``) ou un ``motif_echec`` explicite.

    ``output_dir=None`` rend en memoire seulement (aucun fichier, champs
    ``fichier`` nuls, buffers non serialises dans le rapport). Quand un
    dossier est fourni, chaque stem est accompagne de ``<stem>.meta.json``
    et le rapport complet est ecrit dans ``rapport-rendu.json``.

    Parametres de synthese par piste : profil de timbre selon la cle
    instrumentale declaree, surcharges ``synth_params``
    (``{"defaut": {...}, "<part_id>": {...}}`` : ``waveform``, ``adsr``,
    ``gain``, ``pan``, ``desaccord_cents``, ``articulations``, ``graine``),
    graine derivee deterministiquement de ``seed`` + ``part_id`` +
    ``instrument_key``. La graine est effective : elle fixe, par evenement
    (derivee de graine de piste + id + pitch), un desaccord deterministe
    borne par ``desaccord_cents`` et la phase initiale de l'oscillateur —
    meme graine, memes octets ; graine differente, autre rendu.
    """
    _require_numpy()
    import numpy as np

    from anamu_analysis.realization.audio import AudioBuffer, AudioFormat, place_signal, soft_clip, write_wav
    from anamu_analysis.realization.render import (
        DEFAULT_CLOCK,
        DEFAULT_VELOCITY,
        MIN_NOTE_SECONDS,
        _document_tempo_source,
        _frac,
        _quarter_to_seconds,
        _tempo_points,
    )
    from anamu_analysis.realization.synth import adsr, midi_to_hz, oscillator, render_note

    if not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError(f"sample_rate invalide : {sample_rate!r}")
    if not isinstance(channels, int) or channels <= 0:
        raise ValueError(f"channels invalide : {channels!r}")
    defaut_override, par_partie = _validate_overrides(synth_params)

    assignations, source_affectations, conflits_plan = _resolve_assignments(document, assignments)
    payload = getattr(document, "payload", None) or {}
    horloge_doc = str(payload.get("clock_id") or DEFAULT_CLOCK)
    raw_events = list(payload.get("events") or ())

    if tempo_bpm_override is not None:
        if not (math.isfinite(float(tempo_bpm_override)) and float(tempo_bpm_override) > 0):
            raise ValueError(f"tempo override invalide : {tempo_bpm_override!r}")
        points = ((Fraction(0), float(tempo_bpm_override)),)
        tempo_source = f"override explicite ({tempo_bpm_override} BPM), carte declaree ignoree"
    else:
        points = _tempo_points(document)
        tempo_source = _document_tempo_source(document)

    def _prepare(raw: Any) -> tuple[tuple[str, int, Fraction, Fraction, int, bool, str | None], dict[str, Any] | None]:
        """(id, pitch, start_q, dur_q, velocity, vel_signalee, articulation), refus sinon."""
        if not isinstance(raw, Mapping):
            return (None,) * 7, {"raison": "evenement non structure", "valeur": str(raw)[:80]}  # type: ignore[return-value]
        event_id = str(raw.get("id", ""))
        clock = str(raw.get("clock_id") or horloge_doc)
        if clock != horloge_doc:
            return (None,) * 7, {  # type: ignore[return-value]
                "id": event_id, "champ": "clock_id",
                "raison": f"horloge {clock!r} differente de l'horloge declaree {horloge_doc!r} : evenement refuse"}
        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            return (None,) * 7, {"id": event_id, "champ": "pitch", "raison": "hauteur invalide : evenement refuse"}  # type: ignore[return-value]
        if raw.get("duration") is None:
            return (None,) * 7, {"id": event_id, "champ": "duration",  # type: ignore[return-value]
                                 "raison": "duree inconnue (duration null) : note non rendue, aucun zero ni fin inventes"}
        start_q = _frac(raw.get("start", [0, 1]))
        dur_q = _frac(raw.get("duration"))
        if start_q < 0 or dur_q < 0:
            return (None,) * 7, {"id": event_id, "champ": "start/duration", "raison": "temps negatif : evenement refuse"}  # type: ignore[return-value]
        vel_raw = raw.get("velocity")
        velocity = vel_raw if isinstance(vel_raw, int) and not isinstance(vel_raw, bool) and 1 <= vel_raw <= 127 else DEFAULT_VELOCITY
        articulation = raw.get("articulation")
        return (event_id, pitch, start_q, dur_q, velocity, velocity != vel_raw,
                str(articulation) if isinstance(articulation, str) and articulation else None), None

    prepared_by_id: dict[str, Any] = {}
    refus_par_id: dict[str, dict[str, Any]] = {}
    last_end_q = Fraction(0)
    for raw in raw_events:
        prepared, refus = _prepare(raw)
        if refus is not None:
            refus_par_id[str(refus.get("id", ""))] = refus
            continue
        prepared_by_id[prepared[0]] = prepared
        if prepared[2] + prepared[3] > last_end_q:
            last_end_q = prepared[2] + prepared[3]

    # Selection par piste : event_ids du plan d'abord, sinon voices declarees.
    events_by_id: dict[str, Mapping[str, Any]] = {
        str(e.get("id", "")): e for e in raw_events if isinstance(e, Mapping) and e.get("id")}

    fmt = AudioFormat(sample_rate=sample_rate, channels=channels)
    total_seconds = _quarter_to_seconds(points, last_end_q)
    n_frames = int(round((total_seconds + (tail_seconds if prepared_by_id else 0.0)) * sample_rate))

    out_dir = Path(output_dir) if output_dir is not None else None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)

    pistes: list[dict[str, Any]] = []
    buffers: dict[str, Any] = {}
    claimed: set[str] = set()
    used_slugs: set[str] = set()

    for assignment in assignations:
        part_id = assignment["part_id"]
        instrument_key = assignment["instrument_key"]
        slug = _slug(part_id or "partie")
        if slug in used_slugs:
            slug = f"{slug}_{len(used_slugs)}"
        used_slugs.add(slug)
        row: dict[str, Any] = {
            "part_id": part_id,
            "instrument_key": instrument_key,
            "fichier": None,
            "fichier_meta": None,
            "statut": "echec",
            "motif_echec": None,
            "evenements_entres": 0,
            "rendus": 0,
            "refuses": [],
            "conflits_plan": sorted(set(conflits_plan.get(part_id, []))),
            "synthese": None,
            "sha256": None,
            "octets": None,
            "pic": None,
            "duree_secondes": None,
            "frames": None,
        }
        pistes.append(row)

        if not part_id:
            row["motif_echec"] = "partie sans part_id declare : affectation structurellement invalide"
            continue
        if not instrument_key:
            row["motif_echec"] = "partie sans instrument_key declare : aucun instrument n'est devine"
            continue
        if not assignment["voices"] and not assignment["event_ids"]:
            row["motif_echec"] = "partie declaree sans selection (voices et event_ids vides)"
            continue

        selected_ids: list[str] = list(assignment["event_ids"])
        if assignment["voices"]:
            wanted = {v.lower() for v in assignment["voices"]}
            for event in raw_events:
                if not isinstance(event, Mapping):
                    continue
                voice = event.get("voice")
                if isinstance(voice, str) and voice.lower() in wanted:
                    eid = str(event.get("id", ""))
                    if eid not in selected_ids:
                        selected_ids.append(eid)
        row["evenements_entres"] = len(selected_ids)
        claimed.update(selected_ids)

        if not selected_ids:
            row["motif_echec"] = (
                f"partie declaree sans aucun evenement correspondant "
                f"(voices={assignment['voices']}, event_ids={assignment['event_ids']})")
            continue
        missing = [eid for eid in selected_ids if eid not in events_by_id]
        if missing:
            row["motif_echec"] = f"evenement(s) declare(s) absent(s) du document : {missing}"
            continue

        refus_selected = [refus_par_id[eid] for eid in selected_ids if eid in refus_par_id]
        notes = [prepared_by_id[eid] for eid in selected_ids if eid in prepared_by_id]
        row["refuses"] = refus_selected
        if not notes:
            row["motif_echec"] = (
                "aucun evenement rendable dans la selection : "
                + "; ".join(str(r.get("raison")) for r in refus_selected))
            continue

        seed_part = _part_seed(int(seed), part_id, instrument_key)
        synth = _track_synth_params(instrument_key, defaut_override, par_partie.get(part_id), seed_part)
        if str(instrument_key) not in TIMBRE_PROFILES and defaut_override.get("waveform") is None \
                and (par_partie.get(part_id) or {}).get("waveform") is None:
            synth["profil"] = _PROFILE_DEFAUT["profil"] + " (instrument_key non documentee : aucun timbre instrumental revendique)"
        articulations_comptees: dict[str, int] = {}
        articulations_inconnues: list[str] = []
        for note in notes:
            articulation = note[6]
            if articulation is not None:
                articulations_comptees[articulation] = articulations_comptees.get(articulation, 0) + 1
                if articulation not in synth["articulations"] and articulation not in articulations_inconnues:
                    articulations_inconnues.append(articulation)
        synth["articulations_comptees"] = dict(sorted(articulations_comptees.items()))
        synth["articulations_inconnues"] = articulations_inconnues
        row["synthese"] = synth

        target = np.zeros((max(0, n_frames), channels), dtype=np.float32)
        graine_piste = int(synth["graine"])
        plafond_cents = float(synth["desaccord_cents"])
        for event_id, pitch, start_q, dur_q, velocity, _signalee, articulation in notes:
            start_s = _quarter_to_seconds(points, start_q)
            end_s = _quarter_to_seconds(points, start_q + dur_q)
            scale = synth["articulations"].get(articulation or "", 1.0)
            dur_s = max(0.02, (end_s - start_s) * float(scale))
            # Graine effective et deterministe par evenement : desaccord borne
            # par desaccord_cents et phase initiale, derives de la graine de
            # piste + id + pitch. Meme entree -> memes octets ; autre graine ->
            # autre rendu. Aucun alea global, aucun etat partage entre pistes.
            digest = hashlib.sha256(
                f"{graine_piste}:{event_id}:{pitch}".encode()).digest()
            u_detune = (int.from_bytes(digest[:4], "little") / 0xFFFFFFFF) * 2.0 - 1.0
            cents = u_detune * plafond_cents
            phase = (int.from_bytes(digest[4:8], "little") / 0xFFFFFFFF) * 2.0 * math.pi
            if plafond_cents == 0.0 and phase == 0.0:
                sig = render_note(pitch, velocity, dur_s, sample_rate,
                                  waveform=synth["waveform"], gain=1.0,
                                  adsr_params=synth["adsr"])
            else:
                freq = midi_to_hz(pitch) * (2.0 ** (cents / 1200.0))
                n_sig = max(1, int(round(dur_s * sample_rate)))
                sig = oscillator(freq, n_sig, sample_rate,
                                 waveform=synth["waveform"], phase=phase)
                env = adsr(n_sig, sample_rate, **synth["adsr"])
                amp = (velocity / 127.0) * 0.35
                sig = (sig * env * amp).astype(np.float32)
            place_signal(target, sig, int(round(start_s * sample_rate)), gain=1.0, pan=float(synth["pan"]))
        gain = float(synth["gain"])
        ecretement = "aucun"
        pic_avant_ecretement = float(np.max(np.abs(target))) if target.size else 0.0
        if gain != 1.0:
            target = (target * gain).astype(np.float32)
            pic_avant_ecretement = float(np.max(np.abs(target))) if target.size else 0.0
        if target.size and float(np.max(np.abs(target))) > 1.0:
            target = soft_clip(target, drive=1.0)
            ecretement = "tanh (pic superieur a 1 apres gain de piste)"
        synth["ecretement"] = ecretement
        # Crête mesurée AVANT tout écrêtement (traçabilité mixage, chantier 41.mixage-effets) :
        # un stem peut porter un depassement que le soft-clip historique masquerait.
        synth["pic_avant_ecretement"] = round(pic_avant_ecretement, 6)
        synth["depasse_plafond_avant_ecretement"] = bool(pic_avant_ecretement > 1.0)
        buffer = AudioBuffer(target, fmt)
        buffers[part_id] = buffer
        row["rendus"] = len(notes)
        row["pic"] = round(buffer.peak(), 6)
        row["duree_secondes"] = round(buffer.duration_seconds, 6)
        row["frames"] = buffer.n_frames
        row["statut"] = "rendu"
        row["motif_echec"] = None

        if out_dir is not None:
            wav_path = out_dir / f"{slug}.wav"
            try:
                write_wav(wav_path, buffer)
            except OSError as exc:
                row["statut"] = "echec"
                row["motif_echec"] = f"ecriture du stem impossible : {exc}"
                continue
            digest = hashlib.sha256(wav_path.read_bytes()).hexdigest()
            row["fichier"] = str(wav_path)
            row["sha256"] = digest
            row["octets"] = wav_path.stat().st_size
            meta = {
                "schema_version": STEMS_SCHEMA_VERSION,
                "type": "stem",
                "part_id": part_id,
                "instrument_key": instrument_key,
                "fichier": wav_path.name,
                "sha256": digest,
                "moteur": "synthese-numpy-locale (realization.synth.render_note)",
                "versions": _versions(),
                "synthese": synth,
                "evenements_entres": row["evenements_entres"],
                "rendus": row["rendus"],
                "refuses": refus_selected,
                "limites": list(STEMS_LIMITATIONS),
            }
            meta_path = out_dir / f"{slug}.meta.json"
            meta_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                                 encoding="utf-8")
            row["fichier_meta"] = str(meta_path)

    hors_plan = [str(e.get("id", "")) for e in raw_events
                 if isinstance(e, Mapping) and str(e.get("id", "")) not in claimed]

    mix_row: dict[str, Any] = {"statut": "non_demande", "fichier": None, "motif_echec": None}
    if mix:
        if buffers:
            mix_target = np.zeros((max(0, n_frames), channels), dtype=np.float32)
            for buffer in buffers.values():
                mix_target[: buffer.n_frames] += buffer.samples[: max(0, n_frames)]
            pic_somme_avant_ecretement = float(np.max(np.abs(mix_target))) if mix_target.size else 0.0
            mix_target = soft_clip(mix_target, drive=1.0)
            mix_buffer = AudioBuffer(mix_target, fmt)
            if mix_normalize and mix_buffer.peak() > 0:
                mix_buffer = mix_buffer.normalize(MIX_PEAK)
            mix_row.update({
                "statut": "rendu" if out_dir is not None else "rendu_memoire",
                "pic": round(mix_buffer.peak(), 6),
                "duree_secondes": round(mix_buffer.duration_seconds, 6),
                "frames": mix_buffer.n_frames,
                "pistes_mixees": sorted(buffers),
                "normalisation_pic": MIX_PEAK if mix_normalize else None,
                "ecretement": "tanh avant normalisation declaree",
                # Mesure avant écrêtement, jamais écrasée par le tanh/normalisation ci-dessus.
                "pic_somme_avant_ecretement": round(pic_somme_avant_ecretement, 6),
                "depasse_plafond_avant_ecretement": bool(pic_somme_avant_ecretement > 1.0),
                "ajustable_sans_rerendu": ("le mix ci-dessus est le defaut historique ; pour un "
                                          "mixage ajuste (gains/pan/fondus/effet/master mesure, "
                                          "clipping signale), utiliser anamu.mixdown.MixGraph "
                                          "+ mix_graph sur les stems produits, sans regenerer "
                                          "le symbolique"),
            })
            if out_dir is not None:
                mix_path = out_dir / "mix.wav"
                try:
                    write_wav(mix_path, mix_buffer)
                    digest = hashlib.sha256(mix_path.read_bytes()).hexdigest()
                    mix_row["fichier"] = str(mix_path)
                    mix_row["sha256"] = digest
                    mix_row["octets"] = mix_path.stat().st_size
                    meta = {
                        "schema_version": STEMS_SCHEMA_VERSION,
                        "type": "mix",
                        "fichier": mix_path.name,
                        "sha256": digest,
                        "moteur": "somme des stems + soft-clip tanh + normalisation declaree",
                        "versions": _versions(),
                        "pistes_mixees": sorted(buffers),
                        "parametres": {k: mix_row[k] for k in
                                       ("pic", "duree_secondes", "frames", "normalisation_pic")},
                        "limites": list(STEMS_LIMITATIONS),
                    }
                    (out_dir / "mix.meta.json").write_text(
                        json.dumps(meta, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                        encoding="utf-8")
                except OSError as exc:
                    mix_row["statut"] = "echec"
                    mix_row["motif_echec"] = f"ecriture du mix impossible : {exc}"
        else:
            mix_row = {"statut": "echec", "fichier": None,
                       "motif_echec": "aucune piste rendue : mix non produit (jamais un silence presente comme un rendu)"}

    limites = list(STEMS_LIMITATIONS)
    if payload.get("tempo_bpm") is not None and not payload.get("tempo_map"):
        limites.append(
            "tempo_bpm declare dans le payload du document mais non lu par le moteur de rendu "
            "sous-jacent : la source de tempo rapportee ci-dessous fait foi")

    rapport: dict[str, Any] = {
        "schema_version": STEMS_SCHEMA_VERSION,
        "moteur": "synthese-numpy-locale (realization.synth.render_note + realization.audio.write_wav)",
        "extra_requis": EXTRA_AUDIO,
        "versions": _versions(),
        "document_id": str(payload.get("document_id", "")),
        "horloge_document": horloge_doc,
        "source_affectations": source_affectations,
        "tempo_source": tempo_source,
        "tempo_applique": [{"quarter": str(q), "bpm": b} for q, b in points],
        "parametres_globaux": {
            "sample_rate": sample_rate,
            "channels": channels,
            "tail_seconds": tail_seconds,
            "graine_maitresse": int(seed),
            "mix": bool(mix),
            "mix_normalize": bool(mix_normalize),
            "tempo_bpm_override": tempo_bpm_override,
            "surcharges_defaut": defaut_override,
            "surcharges_par_partie": par_partie,
        },
        "pistes": pistes,
        "mix": mix_row,
        "evenements_hors_plan": hors_plan,
        "evenements_refuses_hors_selection": [
            refus_par_id[eid] for eid in refus_par_id if eid not in claimed],
        "compteurs": {
            "parties_declares": len(pistes),
            "parties_rendues": sum(1 for p in pistes if p["statut"] == "rendu"),
            "parties_en_echec": sum(1 for p in pistes if p["statut"] == "echec"),
            "evenements_document": len(raw_events),
        },
        "limites": limites,
        "reproductibilite": (
            "memes evenements, meme carte de tempo et memes parametres de synthese "
            "(profil, forme d'onde, ADSR, gain, panoramique, articulations, graine) "
            "produisent les memes octets de WAV ; verifier par sha256 dans ce rapport"),
        "aucune_jouabilite_ni_voix": (
            "ce rendu ne prouve ni ne suggere aucune jouabilite humaine et n'est aucune "
            "interpretation vocale, y compris pour les parties declarees voice_*"),
    }

    if out_dir is not None:
        rapport_path = out_dir / "rapport-rendu.json"
        rapport_path.write_text(
            json.dumps(rapport, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        rapport["rapport_fichier"] = str(rapport_path)
    return rapport


# --------------------------------------------------------------------------- #
# Backend MIDI reel (chantier 46) : Timidity++/FluidSynth + SoundFont GM local
#
# Backend SEPARE du backend numpy ci-dessus : jamais melanges dans un meme
# rapport (schema_version distinct, libelle ``midi-reel-*``). Le mix est la
# conversion du fichier MIDI complet d'entree (meme sha256 que le fichier
# publie par l'appelant) ; chaque stem est la conversion d'un MIDI solo
# construit depuis la meme piste (autres pistes retirees a la construction),
# meme horloge/tempo. Decouverte bornee : ``shutil.which``, sonde de version
# sous timeout explicite, SoundFont GM local resolu depuis la configuration
# systeme Timidity ou un chemin declare par option (jamais telecharge),
# sha256+taille+licence citee depuis le fichier/paquet de licence local.
# Echec nomme (moteur absent, SoundFont absente/illisible, timeout, code de
# sortie non nul) : AUCUN WAV presente comme rendu de reference, aucun
# artefact partiel promu (les conversions sont jouées en zone de montage
# puis promues seulement si TOUTES reussissent), aucun repli numpy silencieux.
# --------------------------------------------------------------------------- #

MIDI_SCHEMA_VERSION = "anamu.rendering-midi-stems/1"
MIDI_BACKEND_LABEL = "midi-reel"
VERSION_PROBE_TIMEOUT_SECONDS = 10.0
CONVERSION_TIMEOUT_SECONDS = 20.0
TIMIDITY_CONFIG_PATH = Path("/etc/timidity/timidity.cfg")
MIDI_ENGINE_CANDIDATES = ("timidity", "fluidsynth")

MIDI_LIMITATIONS: tuple[str, ...] = (
    "rendu MIDI reel par conversion SoundFont GM : le timbre est celui de la banque "
    "SoundFont locale resolue (GM generique), jamais un instrument reel ni une "
    "fidelite instrumentale revendiquee au-dela du programme GM relu dans le MIDI",
    "aucune jouabilite humaine prouvee ni suggeree : la conversion ne dit rien du "
    "doigte, du confort, des tenues possibles ni de la faisabilite physique",
    "aucune interpretation prouvee : phrasing, vibrato, respiration et articulation "
    "jouée ne sont pas produits au-dela de ce que le MIDI d'entree et le moteur "
    "de conversion en font ; aucune voix n'est synthetisee comme voix chantée",
    "le mix de reference est la conversion directe du MIDI complet d'entree (meme "
    "sha256) ; chaque stem est la conversion d'un MIDI solo construit depuis la "
    "meme piste, meme horloge et meme carte de tempo, jamais un filtrage audio "
    "apres coup de la piste",
    "la duree WAV est confrontee a la duree MIDI attendue (tempo relu dans le "
    "MIDI d'entree) ; l'ecart publie au rapport inclut notamment la queue de "
    "resonance ajoutee par le moteur de conversion",
    "moteur et SoundFont sont decouverts localement et bornes (which, sonde de "
    "version timeoutee, config systeme ou chemin declare) ; aucun telechargement, "
    "aucun repli sur la synthese numpy-locale dans ce backend",
)


class MidiRenderError(RuntimeError):
    """Echec nomme du backend MIDI reel (motif stable, ex. moteur_midi_absent:timidity)."""

    def __init__(self, motif: str):
        super().__init__(motif)
        self.motif = motif


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _wav_info(path: Path) -> dict[str, Any] | None:
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            return {
                "frames": frames,
                "sample_rate": rate,
                "channels": handle.getnchannels(),
                "sample_width_octets": handle.getsampwidth(),
                "duree_secondes": round(frames / rate, 6) if rate else None,
            }
    except Exception:
        return None


def _licence_soundfont(sf2_path: Path) -> dict[str, Any]:
    """Licence citee depuis un fichier de licence local (jamais inventee)."""
    candidates: list[Path] = []
    for name in ("COPYING", "LICENSE", "LICENCE", "LICENSE.txt", "COPYING.txt"):
        candidates.append(sf2_path.parent / name)
    stem = sf2_path.name.lower()
    if "fluid" in stem:
        candidates.append(Path("/usr/share/doc/fluid-soundfont-gm/copyright"))
        candidates.append(Path("/usr/share/doc/fluid-soundfont/copyright"))
    sanstitre = re.sub(r"[^a-z0-9]+", "-", sf2_path.stem.lower()).strip("-")
    if sanstitre:
        candidates.append(Path(f"/usr/share/doc/{sanstitre}/copyright"))
    for candidate in candidates:
        try:
            if candidate.is_file():
                text = candidate.read_text(encoding="utf-8", errors="replace")[:200_000]
                break
        except OSError:
            continue
    else:
        return {
            "licence": None,
            "licence_source": None,
            "licence_extrait": None,
            "note": "aucun fichier de licence local trouve pour ce SoundFont : "
                    "licence non citee, jamais inventee",
        }
    cleaned = re.sub(r"\s+", " ", text).strip()
    licence = None
    after = cleaned
    match = re.search(r"License:?\s*(.{0,80})", cleaned, re.I)
    if match:
        after = match.group(0)
    for ident, pattern in (
        ("MIT", r"\bMIT\b"),
        ("LGPL-2.1+", r"LGPL"),
        ("GPL", r"\bGPL\b"),
        ("Apache-2.0", r"Apache"),
        ("BSD", r"\bBSD\b"),
    ):
        if re.search(pattern, after) or re.search(pattern, cleaned):
            if re.search(pattern, after):
                licence = ident
                break
            if licence is None:
                licence = ident
    return {
        "licence": licence or "UNKNOWN (fichier de licence lu, identifiant non reconnu)",
        "licence_source": str(candidate),
        "licence_extrait": cleaned[:600],
        "note": "licence citee depuis le fichier de licence local du paquet SoundFont",
    }


def _timidity_config_soundfonts(config_path: Path) -> tuple[list[Path], list[str], list[Path]]:
    """Parse borne la config systeme Timidity : (dirs, noms de fontes, fichiers visites)."""
    dirs: list[str] = []
    fonts: list[str] = []
    visited: list[Path] = []
    queue: list[Path] = [config_path]
    seen: set[Path] = set()
    while queue and len(visited) < 16:
        current = queue.pop(0)
        try:
            resolved = current.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        try:
            text = current.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        visited.append(current)
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            keyword = parts[0].lower() if parts else ""
            rest = parts[1] if len(parts) > 1 else ""
            if keyword == "dir" and rest.strip():
                dirs.append(rest.strip().strip('"'))
            elif keyword == "source" and rest.strip():
                queue.append(Path(rest.strip().strip('"')))
            else:
                match = re.search(r'%font\s+"([^"]+)"', line) or re.search(r"%font\s+(\S+)", line)
                if match:
                    fonts.append(match.group(1))
    return dirs, fonts, visited


def _resolve_soundfont(soundfont_path: Any, timidity_config: Path) -> dict[str, Any]:
    if soundfont_path is not None:
        path = Path(soundfont_path)
        if not path.is_file():
            raise MidiRenderError(f"soundfont_absente:{path}")
        try:
            with path.open("rb") as handle:
                handle.read(1)
        except OSError as exc:
            raise MidiRenderError(f"soundfont_illisible:{path} ({exc})") from exc
        source = "option explicite (chemin declare par l'appelant)"
        configs_vus: list[str] = []
    else:
        dirs, fonts, visited = _timidity_config_soundfonts(Path(timidity_config))
        configs_vus = [str(p) for p in visited]
        path = None
        for font in fonts:
            font_path = Path(font)
            if font_path.is_absolute() and font_path.is_file():
                path = font_path
                break
            for directory in dirs:
                candidate = Path(directory) / font
                if candidate.is_file():
                    path = candidate
                    break
            if path is not None:
                break
        if path is None:
            raise MidiRenderError(
                "soundfont_absente:aucun SoundFont GM resolu depuis la configuration "
                f"systeme Timidity ({timidity_config}) ni chemin declare par option")
        source = f"config systeme Timidity ({'; '.join(configs_vus) or timidity_config})"
    info = {
        "chemin": str(path),
        "taille_octets": path.stat().st_size,
        "sha256": _sha256_file(path),
        "source_resolution": source,
        "config_timidity_vues": configs_vus,
        **_licence_soundfont(path),
    }
    return info


def discover_midi_engine(engine: str = "auto", soundfont_path: Any = None, *,
                         version_timeout: float = VERSION_PROBE_TIMEOUT_SECONDS,
                         timidity_config: Path = TIMIDITY_CONFIG_PATH) -> dict[str, Any]:
    """Decouverte bornee du moteur MIDI reel et du SoundFont GM local.

    Lève :class:`MidiRenderError` nomme si le binaire est absent
    (``moteur_midi_absent:<nom>``), si la sonde de version timeoute/echeue,
    ou si le SoundFont est absent/illisible. Aucun telechargement.
    """
    name_requested = str(engine or "auto").lower()
    if name_requested not in ("auto",) + MIDI_ENGINE_CANDIDATES:
        raise MidiRenderError(f"moteur_midi_inconnu:{engine}")
    candidates = MIDI_ENGINE_CANDIDATES if name_requested == "auto" else (name_requested,)
    chosen_name = chosen_path = None
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            chosen_name, chosen_path = candidate, found
            break
    if chosen_name is None:
        raise MidiRenderError("moteur_midi_absent:" + "+".join(candidates))
    try:
        probe = subprocess.run([chosen_path, "--version"], capture_output=True,
                               text=True, timeout=float(version_timeout))
    except subprocess.TimeoutExpired as exc:
        raise MidiRenderError(
            f"moteur_midi_version_timeout:{chosen_name} (>{float(version_timeout):g} s)") from exc
    except OSError as exc:
        raise MidiRenderError(f"moteur_midi_absent:{chosen_name} ({exc})") from exc
    output = (probe.stdout or "") + (probe.stderr or "")
    version_line = next((ln.strip() for ln in output.splitlines() if ln.strip()), "")
    if probe.returncode != 0 and not version_line:
        raise MidiRenderError(
            f"moteur_midi_version_echec:{chosen_name} (code de sortie {probe.returncode})")
    soundfont = _resolve_soundfont(soundfont_path, Path(timidity_config))
    return {
        "nom": chosen_name,
        "moteur": f"{MIDI_BACKEND_LABEL}-{chosen_name}",
        "chemin_binaire": chosen_path,
        "version": version_line or f"{chosen_name} (version non rapportee par --version)",
        "code_sortie_sonde_version": probe.returncode,
        "sonde_version_timeout_secondes": float(version_timeout),
        "soundfont": soundfont,
    }


def _read_midi_tracks(midi_bytes: bytes) -> tuple[Any, dict[str, Any]]:
    import io

    import mido

    midi_file = mido.MidiFile(file=io.BytesIO(midi_bytes))
    pistes: list[dict[str, Any]] = []
    for index, track in enumerate(midi_file.tracks):
        nom = None
        programmes: list[dict[str, int]] = []
        note_on = 0
        for msg in track:
            if msg.is_meta:
                if msg.type == "track_name" and nom is None:
                    nom = str(msg.name)
            elif msg.type == "program_change":
                programmes.append({"programme": int(msg.program), "canal": int(msg.channel)})
            elif msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                note_on += 1
        pistes.append({
            "index_piste": index,
            "nom_piste": nom,
            "part_id": nom,
            "programme_gm": programmes[0]["programme"] if programmes else None,
            "canal": programmes[0]["canal"] if programmes else None,
            "programmes_relues": programmes,
            "evenements_note_on": note_on,
        })
    try:
        duree_attendue = float(midi_file.length)
    except Exception:
        duree_attendue = None
    infos = {
        "type": int(midi_file.type),
        "ticks_per_beat": int(midi_file.ticks_per_beat),
        "nb_pistes": len(midi_file.tracks),
        "duree_attendue_secondes": (round(duree_attendue, 6)
                                    if duree_attendue is not None else None),
        "pistes": pistes,
    }
    return midi_file, infos


def _solo_midi_bytes(midi_file: Any, track_index: int) -> bytes:
    import io

    import mido

    solo = mido.MidiFile(type=1, ticks_per_beat=midi_file.ticks_per_beat)
    track = mido.MidiTrack()
    for msg in midi_file.tracks[track_index]:
        track.append(copy.deepcopy(msg))
    if not track or track[-1].type != "end_of_track":
        track.append(mido.MetaMessage("end_of_track", time=0))
    solo.tracks.append(track)
    buffer = io.BytesIO()
    solo.save(file=buffer)
    return buffer.getvalue()


def _build_timidity_config(sf2_path: Path, destination: Path) -> Path:
    name = sf2_path.name
    if '"' in name:
        raise MidiRenderError(f"soundfont_illisible:{sf2_path} (nom de fichier avec guillemet)")
    lines = [f"dir {sf2_path.parent}", "bank 0"]
    lines.extend(f'{program} %font "{name}" 0 {program}' for program in range(128))
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return destination


def _conversion_argv(engine_info: dict[str, Any], timidity_config_file: Path | None,
                     wav_path: Path, midi_path: Path, sample_rate: int | None) -> list[str]:
    exe = str(engine_info["chemin_binaire"])
    if engine_info["nom"] == "timidity":
        argv = [exe]
        if timidity_config_file is not None:
            argv += ["-c", str(timidity_config_file)]
        argv += ["-Ow", "-o", str(wav_path), str(midi_path)]
        return argv
    # fluidsynth : rendu rapide vers fichier, SoundFont local declare en argv.
    argv = [exe, "-ni", "-F", str(wav_path)]
    if sample_rate:
        argv += ["-r", str(int(sample_rate))]
    argv += [str(engine_info["soundfont"]["chemin"]), str(midi_path)]
    return argv


def _run_conversion(*, label: str, engine_info: dict[str, Any],
                    timidity_config_file: Path | None, midi_in: Path, wav_out: Path,
                    timeout_seconds: float, sample_rate: int | None,
                    pistes_relues: list[dict[str, Any]],
                    duree_midi_attendue: float | None) -> dict[str, Any]:
    argv = _conversion_argv(engine_info, timidity_config_file, wav_out, midi_in, sample_rate)
    entree_sha = _sha256_file(midi_in)
    row: dict[str, Any] = {
        "label": label,
        "statut": "echec",
        "motif_echec": None,
        "moteur": engine_info["moteur"],
        "version_moteur": engine_info["version"],
        "argv": argv,
        "entree_midi": {"fichier": midi_in.name, "sha256": entree_sha,
                        "octets": midi_in.stat().st_size},
        "sortie_wav": None,
        "temps_mural_secondes": None,
        "budget_secondes": float(timeout_seconds),
        "dans_budget": False,
        "duree_midi_attendue_secondes": duree_midi_attendue,
        "duree_wav_secondes": None,
        "ecart_duree_secondes": None,
        "pistes_relues_dans_l_entree": pistes_relues,
        "artefact_promu": False,
    }
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, capture_output=True, text=True,
                              timeout=float(timeout_seconds))
    except subprocess.TimeoutExpired:
        row["temps_mural_secondes"] = round(time.monotonic() - started, 3)
        row["motif_echec"] = (f"conversion_timeout:{label} "
                              f"(>{float(timeout_seconds):g} s, budget publie par conversion)")
        return row
    except OSError as exc:
        row["temps_mural_secondes"] = round(time.monotonic() - started, 3)
        row["motif_echec"] = f"moteur_midi_absent:{engine_info['nom']} ({exc})"
        return row
    wall = round(time.monotonic() - started, 3)
    row["temps_mural_secondes"] = wall
    row["dans_budget"] = wall <= float(timeout_seconds)
    if proc.returncode != 0:
        tail = re.sub(r"\s+", " ", (proc.stderr or proc.stdout or "")).strip()[-300:]
        row["motif_echec"] = (f"conversion_echec:{label} (code de sortie "
                              f"{proc.returncode}; sortie moteur : {tail or 'aucune'})")
        return row
    if not wav_out.is_file() or wav_out.stat().st_size == 0:
        row["motif_echec"] = f"conversion_sans_wav:{label} (aucun WAV produit par le moteur)"
        return row
    info = _wav_info(wav_out)
    if info is None:
        row["motif_echec"] = f"conversion_wav_illisible:{label} (WAV produit non relu)"
        return row
    row["sortie_wav"] = {"fichier": wav_out.name, "chemin": str(wav_out),
                         "sha256": _sha256_file(wav_out), "octets": wav_out.stat().st_size,
                         **info}
    row["duree_wav_secondes"] = info["duree_secondes"]
    if duree_midi_attendue is not None and info["duree_secondes"] is not None:
        row["ecart_duree_secondes"] = round(info["duree_secondes"] - duree_midi_attendue, 6)
        row["confrontation_duree"] = (
            "duree WAV confrontee a la duree MIDI attendue lue dans l'entree "
            "(tempo de la carte du MIDI) ; l'ecart inclut la queue ajoutee par le moteur")
    row["statut"] = "converti"
    return row


def render_midi_stems(midi_path: Any, output_dir: Any = None, *,
                      engine: str = "auto", soundfont_path: Any = None,
                      conversion_timeout_seconds: float = CONVERSION_TIMEOUT_SECONDS,
                      version_timeout: float = VERSION_PROBE_TIMEOUT_SECONDS,
                      timidity_config: Path = TIMIDITY_CONFIG_PATH,
                      sample_rate: int | None = None,
                      mix: bool = True) -> dict[str, Any]:
    """Convertit un MIDI complet en stems solo + mix par le moteur MIDI reel.

    Le mix est la conversion du MIDI complet ``midi_path`` (sha256 d'entree
    publie au rapport, identique au fichier de l'appelant) ; chaque piste
    relue avec des notes produit un MIDI solo (autres pistes retirees a la
    construction, meme horloge/tempo) puis un stem WAV converti de ce solo.
    ``output_dir=None`` convertit en fichiers temporaires puis nettoie (les
    champs ``fichier`` sont alors nuls, les sha256 publiés).

    Toute conversion en echec est nommee au rapport et l'ensemble est un
    echec global : aucun WAV n'est promu dans ``output_dir`` (zone de
    montage purgée), jamais un repli numpy silencieux.
    """
    source = Path(midi_path)
    if not source.is_file():
        raise ValueError(f"midi_path introuvable : {source}")
    midi_bytes = source.read_bytes()
    entree_sha = hashlib.sha256(midi_bytes).hexdigest()

    pistes_inputs: list[dict[str, Any]] = []
    midi_infos: dict[str, Any] = {"fichier": source.name, "sha256": entree_sha,
                                  "octets": len(midi_bytes)}
    midi_file = None
    rapport: dict[str, Any] = {
        "schema_version": MIDI_SCHEMA_VERSION,
        "backend": MIDI_BACKEND_LABEL,
        "moteur": None,
        "versions": _versions(),
        "moteur_detail": None,
        "soundfont": None,
        "midi_entree": midi_infos,
        "budget_conversion_secondes_par_conversion": float(conversion_timeout_seconds),
        "sonde_version_timeout_secondes": float(version_timeout),
        "statut": "echec",
        "motif_echec": None,
        "pistes": [],
        "mix": {"statut": "non_demande", "fichier": None, "motif_echec": None},
        "conversions": [],
        "compteurs": {"pistes": 0, "pistes_converties": 0, "conversions": 0,
                      "conversions_en_echec": 0},
        "limites": list(MIDI_LIMITATIONS),
    }

    def empty_piste_rows(motif: str) -> list[dict[str, Any]]:
        rows = []
        for piste in pistes_inputs:
            rows.append({
                **piste,
                "statut": "echec",
                "motif_echec": motif,
                "fichier": None,
                "fichier_midi_solo": None,
                "sha256": None,
                "octets": None,
                "duree_wav_secondes": None,
                "conversion": None,
            })
        return rows

    def finish() -> dict[str, Any]:
        rapport["compteurs"] = {
            "pistes": len(rapport["pistes"]),
            "pistes_converties": sum(1 for p in rapport["pistes"] if p["statut"] == "converti"),
            "conversions": len(rapport["conversions"]),
            "conversions_en_echec": sum(1 for c in rapport["conversions"]
                                         if c["statut"] != "converti"),
        }
        if output_dir is not None:
            out_dir = Path(output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            rapport_path = out_dir / "rapport-rendu.json"
            rapport_path.write_text(
                json.dumps(rapport, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                encoding="utf-8")
            rapport["rapport_fichier"] = str(rapport_path)
        return rapport

    try:
        midi_file, track_infos = _read_midi_tracks(midi_bytes)
    except Exception as exc:
        motif = f"midi_entree_illisible:{type(exc).__name__}: {exc}"
        rapport["motif_echec"] = motif
        rapport["mix"] = {"statut": "echec", "fichier": None, "motif_echec": motif}
        return finish()
    pistes_inputs = track_infos.pop("pistes")
    midi_infos.update(track_infos)
    rapport["midi_entree"] = midi_infos

    try:
        engine_info = discover_midi_engine(engine, soundfont_path,
                                           version_timeout=version_timeout,
                                           timidity_config=Path(timidity_config))
    except MidiRenderError as exc:
        rapport["motif_echec"] = exc.motif
        rapport["pistes"] = empty_piste_rows(exc.motif)
        rapport["mix"] = {"statut": "echec", "fichier": None, "motif_echec": exc.motif,
                          "sha256_entree_midi": entree_sha}
        return finish()
    rapport["moteur"] = engine_info["moteur"]
    rapport["moteur_detail"] = {k: v for k, v in engine_info.items() if k != "soundfont"}
    rapport["soundfont"] = engine_info["soundfont"]
    sf2_path = Path(engine_info["soundfont"]["chemin"])

    out_dir = Path(output_dir) if output_dir is not None else None
    tmp_root = None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        staging = out_dir / ".midi-montage"
        shutil.rmtree(staging, ignore_errors=True)
    else:
        base_tmp = Path(tempfile.gettempdir())
        staging = Path(tempfile.mkdtemp(prefix="anamu-midi-montage-", dir=base_tmp))
        tmp_root = staging
    solo_dir = staging / "midi-solo"
    solo_dir.mkdir(parents=True, exist_ok=True)
    conversions: list[dict[str, Any]] = []
    piste_rows: list[dict[str, Any]] = []
    used_slugs: set[str] = set()
    timidity_cfg: Path | None = None
    try:
        if engine_info["nom"] == "timidity":
            # Config publiee a cote du rapport quand un dossier de sortie est
            # fourni (l'argv consigne pointe alors vers un fichier conserve).
            cfg_destination = (out_dir / "timidity-gm.cfg" if out_dir is not None
                               else staging / "timidity-gm.cfg")
            timidity_cfg = _build_timidity_config(sf2_path, cfg_destination)
        for piste in pistes_inputs:
            index = piste["index_piste"]
            slug_base = _slug(piste["nom_piste"] or f"piste-{index}")
            slug = slug_base
            if slug in used_slugs:
                slug = f"{slug_base}_{index}"
            used_slugs.add(slug)
            row: dict[str, Any] = {
                **piste,
                "statut": "echec",
                "motif_echec": None,
                "fichier": None,
                "fichier_midi_solo": None,
                "sha256": None,
                "octets": None,
                "duree_wav_secondes": None,
                "conversion": None,
            }
            piste_rows.append(row)
            if piste["evenements_note_on"] <= 0:
                row["motif_echec"] = ("piste_sans_evenement: aucun evenement note dans "
                                      "cette piste relue dans le MIDI d'entree")
                continue
            solo_bytes = _solo_midi_bytes(midi_file, index)
            solo_path = solo_dir / f"{slug}.mid"
            solo_path.write_bytes(solo_bytes)
            wav_staging = staging / f"{slug}.wav"
            conversion = _run_conversion(
                label=f"stem:{slug}", engine_info=engine_info,
                timidity_config_file=timidity_cfg, midi_in=solo_path,
                wav_out=wav_staging, timeout_seconds=conversion_timeout_seconds,
                sample_rate=sample_rate, pistes_relues=[piste],
                duree_midi_attendue=track_infos["duree_attendue_secondes"])
            conversions.append(conversion)
            row["conversion"] = {
                "argv": conversion["argv"],
                "temps_mural_secondes": conversion["temps_mural_secondes"],
                "budget_secondes": conversion["budget_secondes"],
                "dans_budget": conversion["dans_budget"],
                "sha256_entree_midi": conversion["entree_midi"]["sha256"],
                "sha256_sortie_wav": (conversion["sortie_wav"]["sha256"]
                                      if conversion["sortie_wav"] else None),
                "duree_wav_secondes": conversion["duree_wav_secondes"],
                "duree_midi_attendue_secondes": conversion["duree_midi_attendue_secondes"],
                "ecart_duree_secondes": conversion["ecart_duree_secondes"],
            }
            if conversion["statut"] != "converti":
                row["motif_echec"] = conversion["motif_echec"]
                continue
            row["statut"] = "converti"
            row["_staging_wav"] = str(wav_staging)
            row["_staging_solo"] = str(solo_path)
            row["sha256"] = conversion["sortie_wav"]["sha256"]
            row["octets"] = conversion["sortie_wav"]["octets"]
            row["duree_wav_secondes"] = conversion["duree_wav_secondes"]

        mix_row: dict[str, Any] = {"statut": "non_demande", "fichier": None,
                                   "motif_echec": None}
        if mix:
            mix_wav_staging = staging / "mix.wav"
            mix_conversion = _run_conversion(
                label="mix", engine_info=engine_info,
                timidity_config_file=timidity_cfg, midi_in=source,
                wav_out=mix_wav_staging, timeout_seconds=conversion_timeout_seconds,
                sample_rate=sample_rate, pistes_relues=pistes_inputs,
                duree_midi_attendue=track_infos["duree_attendue_secondes"])
            conversions.append(mix_conversion)
            mix_row = {
                "statut": ("converti" if mix_conversion["statut"] == "converti" else "echec"),
                "motif_echec": mix_conversion["motif_echec"],
                "fichier": None,
                "sha256_entree_midi": entree_sha,
                "sha256": (mix_conversion["sortie_wav"]["sha256"]
                           if mix_conversion["sortie_wav"] else None),
                "octets": (mix_conversion["sortie_wav"]["octets"]
                           if mix_conversion["sortie_wav"] else None),
                "duree_wav_secondes": mix_conversion["duree_wav_secondes"],
                "duree_midi_attendue_secondes":
                    mix_conversion["duree_midi_attendue_secondes"],
                "ecart_duree_secondes": mix_conversion["ecart_duree_secondes"],
                "conversion": {
                    "argv": mix_conversion["argv"],
                    "temps_mural_secondes": mix_conversion["temps_mural_secondes"],
                    "budget_secondes": mix_conversion["budget_secondes"],
                    "dans_budget": mix_conversion["dans_budget"],
                    "sha256_entree_midi": mix_conversion["entree_midi"]["sha256"],
                    "sha256_sortie_wav": (mix_conversion["sortie_wav"]["sha256"]
                                          if mix_conversion["sortie_wav"] else None),
                },
                "_staging_wav": str(mix_wav_staging)
                if mix_conversion["statut"] == "converti" else None,
            }

        echecs = [c["motif_echec"] for c in conversions if c["statut"] != "converti"]
        piste_echecs = [p["motif_echec"] for p in piste_rows if p["statut"] != "converti"]
        if echecs or piste_echecs:
            motifs = list(dict.fromkeys([str(m) for m in echecs + piste_echecs if m]))
            rapport["motif_echec"] = "; ".join(motifs)
            for row in piste_rows:
                row.pop("_staging_wav", None)
                row.pop("_staging_solo", None)
            mix_row.pop("_staging_wav", None)
            rapport["pistes"] = piste_rows
            rapport["mix"] = mix_row
            rapport["conversions"] = conversions
            # Aucun artefact partiel promu : la zone de montage est purgee
            # par le finally ci-dessous, les WAV ne sont jamais deplaces.
            return finish()

        # Promotion atomique de l'ensemble converti seulement.
        for row in piste_rows:
            wav_staging = Path(row.pop("_staging_wav"))
            solo_staging = Path(row.pop("_staging_solo"))
            row["conversion"]["fichier_midi_solo_sha256"] = _sha256_file(solo_staging)
            if out_dir is not None:
                final_wav = out_dir / wav_staging.name
                shutil.move(str(wav_staging), str(final_wav))
                final_solo_dir = out_dir / "midi-solo"
                final_solo_dir.mkdir(parents=True, exist_ok=True)
                final_solo = final_solo_dir / solo_staging.name
                shutil.move(str(solo_staging), str(final_solo))
                row["fichier"] = str(final_wav)
                row["fichier_midi_solo"] = str(final_solo)
                for conversion in conversions:
                    if conversion["sortie_wav"] and \
                            conversion["sortie_wav"]["fichier"] == wav_staging.name:
                        conversion["sortie_wav"]["chemin"] = str(final_wav)
        for conversion in conversions:
            conversion["artefact_promu"] = out_dir is not None
        if mix:
            mix_staging = Path(mix_row.pop("_staging_wav"))
            if out_dir is not None:
                final_mix = out_dir / "mix.wav"
                shutil.move(str(mix_staging), str(final_mix))
                mix_row["fichier"] = str(final_mix)
                for conversion in conversions:
                    if conversion["sortie_wav"] and \
                            conversion["sortie_wav"]["fichier"] == "mix.wav":
                        conversion["sortie_wav"]["chemin"] = str(final_mix)
        else:
            mix_row.pop("_staging_wav", None)
        rapport["statut"] = "ok"
        rapport["pistes"] = piste_rows
        rapport["mix"] = mix_row
        rapport["conversions"] = conversions
        return finish()
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        if tmp_root is not None:
            shutil.rmtree(tmp_root, ignore_errors=True)


def _versions() -> dict[str, Any]:
    versions: dict[str, Any] = {"rendering": RENDERING_VERSION}
    try:
        import numpy

        versions["numpy"] = str(numpy.__version__)
    except Exception:
        versions["numpy"] = None
    try:
        from anamu_analysis.realization.render import RENDERER_NAME, RENDERER_VERSION

        versions["realization_render"] = f"{RENDERER_NAME} {RENDERER_VERSION}"
    except Exception:
        versions["realization_render"] = None
    return versions


def rendering_capabilities() -> dict[str, Any]:
    """Capacités déclarées sans importer numpy : sûr pour le noyau symbolique."""
    return {
        "moteur_defaut": "midi-reel (chemin produit de reference, --audio-engine midi) ; "
                         "synthese-numpy-locale uniquement en explicite (--audio-engine numpy)",
        "extra_optionnel": EXTRA_AUDIO,
        "install_hint": INSTALL_HINT,
        "backend_midi_reel": {
            "fonction": "render_midi_stems",
            "schema_version": MIDI_SCHEMA_VERSION,
            "backend": MIDI_BACKEND_LABEL,
            "moteurs": "timidity|fluidsynth decouverts par shutil.which (sonde de version "
                       "timeoutee 10 s par defaut)",
            "soundfont": "SoundFont GM local resolu depuis la config systeme Timidity "
                         "(/etc/timidity/timidity.cfg) ou un chemin declare par option ; "
                         "jamais telecharge ; sha256+taille+licence locale au rapport",
            "mix": "conversion du MIDI complet d'entree (meme sha256 que le fichier publie)",
            "stems": "conversion d'un MIDI solo par piste relue (autres pistes retirees a "
                     "la construction, meme horloge/tempo)",
            "budget_conversion_secondes_par_conversion": CONVERSION_TIMEOUT_SECONDS,
            "echec_nommes": ["moteur_midi_absent:<nom>", "soundfont_absente:<chemin>",
                             "soundfont_illisible:<chemin>", "conversion_timeout:<label>",
                             "conversion_echec:<label>"],
            "repli_numpy": "aucun : le mode numpy requiert un choix explicite "
                           "(--audio-engine numpy), libelle synthese-numpy-locale",
            "limites": list(MIDI_LIMITATIONS),
        },
        "rendu_par_piste": {
            "fonction": "render_document_stems",
            "schema_version": STEMS_SCHEMA_VERSION,
            "affectations": "plan declare uniquement (instrumental_distribution du document ou liste explicite)",
            "sorties": "un WAV par piste declaree (+ meta.json) ou motif d'echec explicite, mix optionnel",
            "limites": list(STEMS_LIMITATIONS),
        },
        "option_future": {
            "moteur": "FluidSynth",
            "licence_moteur": "LGPL-2.1+",
            "banque_verifiee": "FluidR3_GM.sf2",
            "licence_banque": "MIT",
            "statut": "non retenu par defaut (portabilite) ; licence verifiee, qualite d'ecoute superieure par famille",
        },
        "mixage_ajustable": {
            "fonction": "anamu.mixdown.mix_graph / MixGraph (graphe serialise : gain_db, pan, fade, reverb bornes par piste ; master)",
            "schema_version": "anamu.mixdown-graph/1",
            "clipping": "mesure par etage (pic/dBFS/RMS/nombre d'echantillons > +-1, premiere occurrence), "
                        "aucun soft-clip ni limiteur cache ; aucun objectif de loudness",
            "effet_simple": "reverbération algorithmique peignes/all-passes fixes bornes (decay/wet/pre_delay/damping par piste)",
            "sans_rerendu": "modifier le graphe et re-mixer ne regenere ni le symbolique ni les stems",
        },
        "ressources_non_verifiees": "ecartees (aucune banque ni sample externe reference)",
    }


__all__ = [
    "render_document_audio",
    "document_to_wav",
    "render_document_stems",
    "render_midi_stems",
    "discover_midi_engine",
    "MidiRenderError",
    "rendering_capabilities",
    "EXTRA_AUDIO",
    "INSTALL_HINT",
    "STEMS_SCHEMA_VERSION",
    "MIDI_SCHEMA_VERSION",
    "MIDI_BACKEND_LABEL",
    "MIDI_LIMITATIONS",
    "VERSION_PROBE_TIMEOUT_SECONDS",
    "CONVERSION_TIMEOUT_SECONDS",
    "TIMBRE_PROFILES",
    "ARTICULATION_SCALES",
    "STEMS_LIMITATIONS",
]
