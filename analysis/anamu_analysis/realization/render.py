"""Rendu du document courant vers audio : durees declarees, horloge explicite, rapport complet.

Adapte le rendu du prototype archive (synthese, enveloppe, mixage) au
``MusicalDocument`` courant. Aucun ancien modele Score/Markov/MIR n'est
reintroduit : l'entree sont les evenements JSON du document
(``pitch``, ``start``, ``duration`` en noires rationnelles, ``clock_id``).

Conversion temps -> secondes : uniquement la carte de tempo declaree dans
le document (``payload.tempo_map`` : liste de ``{quarter, bpm}`` ou
``{quarter, microseconds_per_quarter}``, ou carte heritee
``payload.meta_unmapped.tempos`` issue de l'import MIDI, en ticks avec
``ticks_per_quarter`` du document). Sans carte declaree, un tempo constant
de 120 BPM est applique et signale dans le rapport ; il n'est jamais passe
pour une donnee du document. Une horloge d'evenement differente de l'horloge
declaree du document est refusee et signalee, jamais convertie.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from anamu.application.model import MusicalDocument
from anamu.integration.adaptateurs import DEFAULT_CLOCK, to_exact

from .audio import AudioBuffer, AudioFormat, place_signal, soft_clip, write_wav
from .synth import WAVEFORMS, Waveform, render_note

RENDERER_NAME = "document-renderer"
RENDERER_VERSION = "1.0.0"
PROTOTYPE_SOURCE = "archive/consolidation-20261220:analysis/anamu_pipeline/render"

DEFAULT_SAMPLE_RATE = 44100
DEFAULT_CHANNELS = 2
DEFAULT_WAVEFORM: Waveform = "triangle"
DEFAULT_TEMPO_BPM = 120.0
DEFAULT_TAIL_SECONDS = 0.5
MIN_NOTE_SECONDS = 0.02
DEFAULT_VELOCITY = 64
NORMALIZE_PEAK = 0.9

EVENT_LIMITATIONS: tuple[str, ...] = (
    "oscillateur unique par note : aucun instrument reel, aucune fidelite instrumentale revendiquee",
    "hauteur temperee egale a partir du pitch MIDI entier ; graphie et microtonalite non rendues",
    "velocite absente = 64 par defaut, signalee par evenement ; velocity hors [1,127] = 64 signalee",
    "duree inconnue (duration null) : evenement non rendu, aucun zero ni fin inventes",
    "voix inconnue ou inattribuee : rendu mono/stereo sur panoramique declare, jamais infere du canal",
    "aucun bend, vibrato, pedale, articulation ni dynamique autre que la velocite du document",
)
RENDER_LIMITATIONS: tuple[str, ...] = EVENT_LIMITATIONS + (
    "mixage float32 puis soft-clip tanh et normalisation au pic declare : le fichier n'est pas une prise de son",
    "WAV PCM 16 bits via la stdlib wave ; aucune mesure perceptive deduite du seul rendu",
)
LIMITATIONS = RENDER_LIMITATIONS


@dataclass(frozen=True)
class RapportRendu:
    """Rapport du rendu : parametres, provenance, evenements refuses signales."""

    entrees: int = 0
    rendus: int = 0
    refuses: tuple[dict[str, Any], ...] = ()
    horloge_document: str = DEFAULT_CLOCK
    tempo_source: str = "defaut-120bpm"
    tempo_applique_bpm: tuple[tuple[str, float], ...] = ()
    parametres: tuple[tuple[str, Any], ...] = ()
    limites: tuple[str, ...] = RENDER_LIMITATIONS

    def to_dict(self) -> dict[str, Any]:
        return {
            "entrees": self.entrees,
            "rendus": self.rendus,
            "refuses": [dict(r) for r in self.refuses],
            "horloge_document": self.horloge_document,
            "tempo_source": self.tempo_source,
            "tempo_applique": [{"quarter": q, "bpm": b} for q, b in self.tempo_applique_bpm],
            "parametres": {k: v for k, v in self.provenance_parametres()},
            "limites": list(self.limites),
        }

    def provenance_parametres(self) -> tuple[tuple[str, Any], ...]:
        return self.parametres


@dataclass(frozen=True)
class RenduResultat:
    buffer: AudioBuffer
    rapport: RapportRendu
    provenance: tuple[tuple[str, Any], ...]

    def to_dict(self) -> dict[str, Any]:
        data = self.rapport.to_dict()
        data["provenance"] = {k: v for k, v in self.provenance}
        data["pic"] = round(self.buffer.peak(), 6)
        data["duree_secondes"] = round(self.buffer.duration_seconds, 6)
        data["frames"] = self.buffer.n_frames
        data["sample_rate"] = self.buffer.sample_rate
        data["canaux"] = self.buffer.format.channels
        return data


def _frac(value: Any, default: Fraction = Fraction(0)) -> Fraction:
    if value is None:
        return default
    try:
        result, _ = to_exact(value)
    except Exception:
        return default
    return result


def _tempo_points(document: MusicalDocument) -> tuple[tuple[Fraction, float], ...]:
    """Carte de tempo declaree du document, en (noire rationnelle, bpm) triee."""
    points: list[tuple[Fraction, float]] = []
    raw = document.payload.get("tempo_map")
    if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
        for item in raw:
            if isinstance(item, Mapping):
                quarter = _frac(item.get("quarter", item.get("start", 0)))
                bpm = item.get("bpm")
                if bpm is None and item.get("microseconds_per_quarter") is not None:
                    mpq = float(item["microseconds_per_quarter"])
                    bpm = 60_000_000.0 / mpq if mpq > 0 else None
                if bpm is not None and math.isfinite(float(bpm)) and float(bpm) > 0:
                    points.append((quarter, float(bpm)))
    if not points:
        meta = document.payload.get("meta_unmapped")
        tempos = meta.get("tempos") if isinstance(meta, Mapping) else None
        ppq_raw = document.payload.get("ticks_per_quarter")
        ppq = int(ppq_raw) if isinstance(ppq_raw, int) and ppq_raw > 0 else 480
        if isinstance(tempos, Sequence):
            for item in tempos:
                if isinstance(item, Mapping) and item.get("microseconds_per_quarter") is not None:
                    mpq = float(item["microseconds_per_quarter"])
                    if mpq > 0 and math.isfinite(mpq):
                        tick = item.get("tick", 0)
                        points.append((Fraction(int(tick), ppq), 60_000_000.0 / mpq))
    if not points:
        return ((Fraction(0), DEFAULT_TEMPO_BPM),)
    points.sort(key=lambda p: p[0])
    dedup: dict[Fraction, float] = {}
    for quarter, bpm in points:
        dedup[quarter] = bpm
    return tuple(sorted(dedup.items()))


def _quarter_to_seconds(points: tuple[tuple[Fraction, float], ...], quarter: Fraction) -> float:
    """Secondes cumulees d'une noire rationnelle sous la carte de tempo declaree."""
    seconds = 0.0
    for i, (start_q, bpm) in enumerate(points):
        end_q = points[i + 1][0] if i + 1 < len(points) else None
        if end_q is None or quarter <= end_q:
            seconds += float(quarter - start_q) * (60.0 / bpm)
            return seconds
        seconds += float(end_q - start_q) * (60.0 / bpm)
    return seconds


def _document_tempo_source(document: MusicalDocument) -> str:
    if document.payload.get("tempo_map"):
        return "document:tempo_map"
    meta = document.payload.get("meta_unmapped")
    if isinstance(meta, Mapping) and meta.get("tempos"):
        return "document:meta_unmapped.tempos (import MIDI)"
    return "defaut-120bpm (aucune carte declaree dans le document)"


def render_document(
    document: MusicalDocument | None,
    *,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = DEFAULT_CHANNELS,
    waveform: Waveform = DEFAULT_WAVEFORM,
    tail_seconds: float = DEFAULT_TAIL_SECONDS,
    normalize: bool = True,
    gain: float = 1.0,
    pan: float = 0.0,
    tempo_bpm_override: float | None = None,
) -> RenduResultat:
    """Rend les evenements du document en buffer audio, rapport de provenance inclus.

    Les evenements refuses (horloge differente, hauteur invalide, duree
    inconnue, temps negatif) ne sont jamais quantises ni inventes : ils
    sont listes dans ``rapport.refuses`` avec leur raison.
    """
    if waveform not in WAVEFORMS:
        raise ValueError(f"waveform inconnu: {waveform!r} (attendu: {', '.join(WAVEFORMS)})")
    fmt = AudioFormat(sample_rate=sample_rate, channels=channels)
    parametres: list[tuple[str, Any]] = [
        ("renderer", RENDERER_NAME),
        ("renderer_version", RENDERER_VERSION),
        ("prototype_source", PROTOTYPE_SOURCE),
        ("sample_rate", sample_rate),
        ("channels", channels),
        ("waveform", waveform),
        ("tail_seconds", tail_seconds),
        ("normalize", normalize),
        ("gain", gain),
        ("pan", pan),
    ]
    if tempo_bpm_override is not None:
        parametres.append(("tempo_bpm_override", tempo_bpm_override))

    if document is None:
        rapport = RapportRendu(
            entrees=0, rendus=0,
            refuses=({"raison": "document absent : rendu vide"},),
            tempo_applique_bpm=(), parametres=tuple(parametres),
        )
        return RenduResultat(AudioBuffer(_zeros(0, channels), fmt), rapport, tuple(parametres))

    horloge_doc = str(document.payload.get("clock_id") or DEFAULT_CLOCK)
    declared_tempo = _document_tempo_source(document)
    if tempo_bpm_override is not None:
        if not (math.isfinite(tempo_bpm_override) and tempo_bpm_override > 0):
            raise ValueError(f"tempo override invalide: {tempo_bpm_override!r}")
        points: tuple[tuple[Fraction, float], ...] = ((Fraction(0), float(tempo_bpm_override)),)
        tempo_source = f"override explicite ({tempo_bpm_override} BPM), carte declaree ignoree"
    else:
        points = _tempo_points(document)
        tempo_source = declared_tempo
    tempo_applique = tuple((str(q), b) for q, b in points)

    raw_events = document.payload.get("events") or ()
    refuses: list[dict[str, Any]] = []
    prepared: list[tuple[str, int, float, float, int, bool]] = []
    last_end_q = Fraction(0)
    for raw in raw_events:
        if not isinstance(raw, Mapping):
            refuses.append({"raison": "evenement non structure", "valeur": str(raw)[:80]})
            continue
        event_id = str(raw.get("id", ""))
        clock = str(raw.get("clock_id") or horloge_doc)
        if clock != horloge_doc:
            refuses.append({
                "id": event_id, "champ": "clock_id",
                "raison": f"horloge {clock!r} differente de l'horloge declaree du document "
                f"{horloge_doc!r} : conversion non prise en charge, evenement refuse (aucune conversion_time inventee)",
            })
            continue
        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            refuses.append({"id": event_id, "champ": "pitch", "raison": "hauteur invalide : evenement refuse"})
            continue
        if raw.get("duration") is None:
            refuses.append({
                "id": event_id, "champ": "duration",
                "raison": "duree inconnue (duration null) : note non rendue, aucun zero ni fin inventes",
            })
            continue
        start_q = _frac(raw.get("start", [0, 1]))
        dur_q = _frac(raw.get("duration"))
        if start_q < 0 or dur_q < 0:
            refuses.append({"id": event_id, "champ": "start/duration", "raison": "temps negatif : evenement refuse"})
            continue
        vel_raw = raw.get("velocity")
        velocity = vel_raw if isinstance(vel_raw, int) and not isinstance(vel_raw, bool) and 1 <= vel_raw <= 127 else DEFAULT_VELOCITY
        vel_signalee = velocity != vel_raw
        start_s = _quarter_to_seconds(points, start_q)
        end_s = _quarter_to_seconds(points, start_q + dur_q)
        prepared.append((event_id, pitch, start_s, max(MIN_NOTE_SECONDS, end_s - start_s), velocity, vel_signalee))
        if start_q + dur_q > last_end_q:
            last_end_q = start_q + dur_q

    total_seconds = _quarter_to_seconds(points, last_end_q)
    n_frames = int(round((total_seconds + (tail_seconds if prepared else 0.0)) * sample_rate))
    import numpy as np

    target = np.zeros((max(0, n_frames), channels), dtype=np.float32)
    for _event_id, pitch, start_s, dur_s, velocity, _signalee in prepared:
        sig = render_note(pitch, velocity, dur_s, sample_rate, waveform=waveform, gain=gain)
        place_signal(target, sig, int(round(start_s * sample_rate)), gain=gain, pan=pan)
    if prepared:
        target = soft_clip(target, drive=1.0)
    buffer = AudioBuffer(target, fmt)
    if normalize and buffer.peak() > 0:
        buffer = buffer.normalize(NORMALIZE_PEAK)

    provenance: list[tuple[str, Any]] = [
        ("document_id", document.document_id),
        ("schema_version", document.schema_version),
        ("horloge_document", horloge_doc),
        ("tempo_source", tempo_source),
        ("entrees", len(raw_events)),
        ("rendus", len(prepared)),
    ]
    provenance.extend(parametres)
    rapport = RapportRendu(
        entrees=len(raw_events),
        rendus=len(prepared),
        refuses=tuple(refuses),
        horloge_document=horloge_doc,
        tempo_source=tempo_source,
        tempo_applique_bpm=tempo_applique,
        parametres=tuple(parametres),
    )
    return RenduResultat(buffer, rapport, tuple(provenance))


def _zeros(n_frames: int, channels: int):
    import numpy as np

    return np.zeros((n_frames, channels), dtype=np.float32)


def render_document_wav(
    document: MusicalDocument | None,
    path: str | Path,
    **kwargs: Any,
) -> tuple[Path, dict[str, Any]]:
    """Rend le document en fichier WAV et retourne (chemin, rapport complet)."""
    resultat = render_document(document, **kwargs)
    out = Path(path)
    write_wav(out, resultat.buffer)
    rapport = resultat.to_dict()
    rapport["fichier_audio"] = str(out)
    rapport["audio_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    rapport["octets"] = out.stat().st_size
    return out, rapport
