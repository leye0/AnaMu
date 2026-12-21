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
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

EXTRA_AUDIO = "audio"
INSTALL_HINT = "pip install 'anamu-analysis[audio]'  (extra optionnel : numpy>=1.26)"

RENDERING_VERSION = "1.1.0"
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
        "moteur_defaut": "synthese-numpy-locale",
        "extra_optionnel": EXTRA_AUDIO,
        "install_hint": INSTALL_HINT,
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
    "rendering_capabilities",
    "EXTRA_AUDIO",
    "INSTALL_HINT",
    "STEMS_SCHEMA_VERSION",
    "TIMBRE_PROFILES",
    "ARTICULATION_SCALES",
    "STEMS_LIMITATIONS",
]
