"""Mixage et effets simples — utilitaires purs et bornés sur stems rendus.

Opérations sonores élémentaires pour assembler des pistes déjà rendues
(``analysis/anamu/rendering.py``, une par partie déclarée) en un mix
écoutable et mesuré : gain par piste (en dB, borné), panoramique à loi
d'égale puissance, fondu d'entrée/sortie, normalisation *de pic* à
headroom déclaré (jamais un objectif de loudness), et un effet simple
justifié — une réverbération algorithmique à peignes/all-passes à
paramètres fixes et bornés, dont la mixité est réglée par piste.

Le mix est décrit par un **graphe explicite et sérialisé** (:class:`MixGraph`) :
pistes (identifiant, fichier, gain dB, pan, fondu, effet), étage master,
format de sortie et versions. Le graphe est la seule définition du mix :
mêmes entrées (stems, octets) et même graphe → mêmes octets de WAV produit.
Chaque réglage est donc tracé et modifiable **sans régénérer le symbolique**
ni re-rendre les stems : on recharge le graphe, on change un gain ou un pan,
on re-mixe.

Règles permanentes :

- **Clipping signalé, jamais masqué.** La mesure de chaque étage (entrée,
  après effets, après gain, somme master) donne pic linéaire, pic en dBFS,
  RMS, nombre d'échantillons au-delà de ±1 (compteur d'échantillons « au
  plafond » pour le WAV PCM16 ±32767) et première occurrence. Aucun
  soft-clip, limiteur ni normalisation automatique n'est appliqué en cachette :
  la seule réduction cachée admise serait un projet futur, explicite dans le
  graphe. Si la somme dépasse le plafond, le rapport le dit et le WAV écrit
  est écrêté par quantification (borné à ±1) — le dépassement mesuré reste
  dans le graphe/rapport, jamais présenté comme un mix propre.
- **Aucun objectif de loudness.** Il n'y a ni LUFS, ni normalisation
  perceptive, ni cible imposée : seulement un headroom de pic déclaré
  (``rescue_headroom_db`` par défaut, appliqué seulement si l'appelant le
  demande via ``reduce_to_fit`` ; sinon le pic tel quel est rapporté).
- **Déterminisme.** Aucun aléa : le seul effet (réverbération) est construit
  à délais fixes dérivés de la fréquence d'échantillonnage, sans graine ni
  état partagé. Opérandes ordonnées (ordre des pistes du graphe), sommes en
  float64 intermédiaires, quantification PCM16 déterministe.
- **Bornes explicites.** Gain piste/mix borné [``GAIN_DB_MIN``,
  ``GAIN_DB_MAX``] ; pan [-1, 1] ; fondus de durée ≤ moitié du stem (appliqués
  seulement au segment fondu, sans extension) ; réverbération à niveaux bornés
  (``wet`` 0..1, ``decay`` 0..0.95, ``pre_delay_ms`` ≤ 200). Toute valeur hors
  borne lève ``ValueError`` nommée — jamais de clamp silencieux.
- **Stems réels uniquement.** Une piste du graphe référence un WAV PCM16
  (1 ou 2 canaux) lu par la stdlib ``wave`` ; fréquence commune à toutes les
  pistes exigée (erreur nommée sinon), durées inégales gérées par silence
  (longueur = max des stems, tracée). Aucun instrument déduit d'un fichier :
  l'identifiant de piste vient du graphe ou du nom de fichier fourni.

Ce module ne rend pas de symbolique et n'importe ni ``rendering`` ni le moteur
de synthèse : il consomme des stems existants (produits par
``render_document_stems`` ou tout autre rendu WAV PCM16). Symétriquement,
``rendering.render_document_stems`` peut émettre un graphe de mix par défaut
traçable (voir ``rendering_capabilities``).
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MIXDOWN_VERSION = "1.0.0"
MIX_GRAPH_SCHEMA = "anamu.mixdown-graph/1"
DEFAULT_HEADROOM_DB = 1.0

GAIN_DB_MIN = -60.0
GAIN_DB_MAX = 24.0
PAN_MIN = -1.0
PAN_MAX = 1.0
FADE_MAX_FRACTION = 0.5  # durée de fondu ≤ 50 % du stem, borné explicitement
REVERB_WET_MIN = 0.0
REVERB_WET_MAX = 1.0
REVERB_DECAY_MIN = 0.0
REVERB_DECAY_MAX = 0.95
REVERB_PRE_DELAY_MAX_MS = 200.0
REVERB_DAMPING_MIN = 0.0
REVERB_DAMPING_MAX = 0.9

MIX_LIMITATIONS: tuple[str, ...] = (
    "mixage = somme lineaire de stems WAV PCM16 + gain/pan/fondu par piste + effet simple "
    "optionnel ; aucun instrument reel, aucune fidelite instrumentale, aucune jouabilite ni "
    "interpretation vocale ne sont prouvees par le mixage",
    "aucun objectif de loudness : aucun LUFS, aucune normalisation perceptive ; la seule "
    "normalisation possible est une reduction de pic declaree (headroom en dB) a la demande",
    "aucun soft-clip ni limiteur automatique : tout depassement du plafond apres somme est "
    "mesure et rapporte (pic, dBFS, nombre d'echantillons au-dela de +-1) ; le WAV ecrit est "
    "borne a +-1 par quantification PCM16 et le depassement reste dans le rapport",
    "reverbération algorithmique a peignes/all-passes a delais fixes bornes (decay, wet, "
    "pre_delay, damping declares par piste) : effet volontaire simple, pas une simulation "
    "de salle reelle ni une acoustique de lieu",
    "les stems doivent partager la meme frequence d'echantillonnage ; les durees inegales "
    "sont completees par du silence (longueur du mix = stem le plus long, tracee au rapport)",
    "le graphe de mix est la seule definition du rendu de mixage : modifier un reglage et "
    "re-mixer ne regenere ni le symbolique ni les stems",
)


def _slug(text: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", str(text)).strip("_").lower()
    return slug or "piste"


def _check_finite(name: str, value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} : valeur non numerique {value!r}") from exc
    if not math.isfinite(v):
        raise ValueError(f"{name} : valeur non finie {value!r}")
    return v


def _check_range(name: str, value: float, lo: float, hi: float) -> float:
    if not (lo <= value <= hi):
        raise ValueError(f"{name} : {value} hors bornes [{lo}, {hi}] (aucun clamp silencieux)")
    return value


# --------------------------------------------------------------------------- #
# Graphe de mix explicite (sérialisé)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class ReverbSettings:
    """Réverbération algorithmique bornée d'une piste (ou ``None`` = aucun effet)."""

    wet: float = 0.15
    decay: float = 0.55
    pre_delay_ms: float = 0.0
    damping: float = 0.25

    def __post_init__(self) -> None:
        object.__setattr__(self, "wet", _check_range(
            "reverb.wet", _check_finite("reverb.wet", self.wet), REVERB_WET_MIN, REVERB_WET_MAX))
        object.__setattr__(self, "decay", _check_range(
            "reverb.decay", _check_finite("reverb.decay", self.decay),
            REVERB_DECAY_MIN, REVERB_DECAY_MAX))
        object.__setattr__(self, "pre_delay_ms", _check_range(
            "reverb.pre_delay_ms", _check_finite("reverb.pre_delay_ms", self.pre_delay_ms),
            0.0, REVERB_PRE_DELAY_MAX_MS))
        object.__setattr__(self, "damping", _check_range(
            "reverb.damping", _check_finite("reverb.damping", self.damping),
            REVERB_DAMPING_MIN, REVERB_DAMPING_MAX))

    def to_dict(self) -> dict[str, Any]:
        return {"wet": self.wet, "decay": self.decay,
                "pre_delay_ms": self.pre_delay_ms, "damping": self.damping}

    @classmethod
    def from_dict(cls, data: Any) -> "ReverbSettings":
        if not isinstance(data, dict):
            raise ValueError(f"reverb : mapping attendu, recu {type(data).__name__}")
        unknown = set(data) - {"wet", "decay", "pre_delay_ms", "damping"}
        if unknown:
            raise ValueError(f"reverb : parametre(s) inconnu(s) {sorted(unknown)}")
        return cls(
            wet=data.get("wet", 0.15), decay=data.get("decay", 0.55),
            pre_delay_ms=data.get("pre_delay_ms", 0.0), damping=data.get("damping", 0.25))


_FADE_CURVES = ("lineaire", "cosinus")


@dataclass(frozen=True)
class FadeSettings:
    """Fondu d'entrée/sortie appliqué en place (sans extension du stem)."""

    in_seconds: float = 0.0
    out_seconds: float = 0.0
    curve: str = "cosinus"

    def __post_init__(self) -> None:
        object.__setattr__(self, "in_seconds", _check_finite("fade.in_seconds", self.in_seconds))
        object.__setattr__(self, "out_seconds", _check_finite("fade.out_seconds", self.out_seconds))
        if self.in_seconds < 0.0 or self.out_seconds < 0.0:
            raise ValueError("fade : durees negatives refusees")
        if self.curve not in _FADE_CURVES:
            raise ValueError(f"fade.curve : {self.curve!r} inconnu (attendus {_FADE_CURVES})")
        # La borne relative a la duree du stem est verifiee au mixage (duree connue).

    def to_dict(self) -> dict[str, Any]:
        return {"in_seconds": self.in_seconds, "out_seconds": self.out_seconds,
                "curve": self.curve}

    @classmethod
    def from_dict(cls, data: Any) -> "FadeSettings":
        if data is None:
            return cls()
        if not isinstance(data, dict):
            raise ValueError(f"fade : mapping attendu, recu {type(data).__name__}")
        unknown = set(data) - {"in_seconds", "out_seconds", "curve"}
        if unknown:
            raise ValueError(f"fade : parametre(s) inconnu(s) {sorted(unknown)}")
        return cls(in_seconds=data.get("in_seconds", 0.0),
                   out_seconds=data.get("out_seconds", 0.0),
                   curve=data.get("curve", "cosinus"))


@dataclass(frozen=True)
class TrackSettings:
    """Réglages de mixage d'une piste (le fichier/stem est référencé à part)."""

    track_id: str
    gain_db: float = 0.0
    pan: float = 0.0
    fade: FadeSettings = field(default_factory=FadeSettings)
    reverb: ReverbSettings | None = None

    def __post_init__(self) -> None:
        if not str(self.track_id).strip():
            raise ValueError("track_id vide : chaque piste du graphe est nommee")
        object.__setattr__(self, "track_id", str(self.track_id))
        object.__setattr__(self, "gain_db", _check_range(
            "gain_db", _check_finite("gain_db", self.gain_db), GAIN_DB_MIN, GAIN_DB_MAX))
        object.__setattr__(self, "pan", _check_range(
            "pan", _check_finite("pan", self.pan), PAN_MIN, PAN_MAX))
        if not isinstance(self.fade, FadeSettings):
            raise ValueError("fade : FadeSettings attendu")
        if self.reverb is not None and not isinstance(self.reverb, ReverbSettings):
            raise ValueError("reverb : ReverbSettings ou None attendu")

    def with_changes(self, **changes: Any) -> "TrackSettings":
        """Copie modifiée (les réglages sont immuables : on remplace, on ne mute pas)."""
        data = {"track_id": self.track_id, "gain_db": self.gain_db, "pan": self.pan,
                "fade": self.fade, "reverb": self.reverb}
        data.update(changes)
        return TrackSettings(**data)

    def to_dict(self) -> dict[str, Any]:
        return {"track_id": self.track_id, "gain_db": self.gain_db, "pan": self.pan,
                "fade": self.fade.to_dict(),
                "reverb": self.reverb.to_dict() if self.reverb is not None else None}

    @classmethod
    def from_dict(cls, data: Any) -> "TrackSettings":
        if not isinstance(data, dict):
            raise ValueError(f"piste : mapping attendu, recu {type(data).__name__}")
        unknown = set(data) - {"track_id", "gain_db", "pan", "fade", "reverb"}
        if unknown:
            raise ValueError(f"piste : parametre(s) inconnu(s) {sorted(unknown)}")
        return cls(track_id=str(data.get("track_id", "")),
                   gain_db=data.get("gain_db", 0.0), pan=data.get("pan", 0.0),
                   fade=FadeSettings.from_dict(data.get("fade")),
                   reverb=ReverbSettings.from_dict(data["reverb"])
                   if data.get("reverb") is not None else None)


@dataclass(frozen=True)
class MasterSettings:
    """Étage master : gain, panoramique de mixage, et secours de pic déclaré."""

    gain_db: float = 0.0
    reduce_to_fit: bool = False
    headroom_db: float = DEFAULT_HEADROOM_DB

    def __post_init__(self) -> None:
        object.__setattr__(self, "gain_db", _check_range(
            "master.gain_db", _check_finite("master.gain_db", self.gain_db),
            GAIN_DB_MIN, GAIN_DB_MAX))
        object.__setattr__(self, "headroom_db", _check_finite("master.headroom_db", self.headroom_db))
        if self.headroom_db < 0.0:
            raise ValueError("master.headroom_db : negatif refuse")
        object.__setattr__(self, "reduce_to_fit", bool(self.reduce_to_fit))

    def to_dict(self) -> dict[str, Any]:
        return {"gain_db": self.gain_db, "reduce_to_fit": self.reduce_to_fit,
                "headroom_db": self.headroom_db}

    @classmethod
    def from_dict(cls, data: Any) -> "MasterSettings":
        if data is None:
            return cls()
        if not isinstance(data, dict):
            raise ValueError(f"master : mapping attendu, recu {type(data).__name__}")
        unknown = set(data) - {"gain_db", "reduce_to_fit", "headroom_db"}
        if unknown:
            raise ValueError(f"master : parametre(s) inconnu(s) {sorted(unknown)}")
        return cls(gain_db=data.get("gain_db", 0.0),
                   reduce_to_fit=data.get("reduce_to_fit", False),
                   headroom_db=data.get("headroom_db", DEFAULT_HEADROOM_DB))


@dataclass(frozen=True)
class MixGraph:
    """Graphe de mix sérialisé : pistes réglées + master + format de sortie.

    ``tracks`` est ordonné (l'ordre est appliqué et tracé) ; les identifiants
    sont uniques. ``sources`` associe chaque ``track_id`` à la référence du
    stem (chemin de fichier, tel que fourni — le graphe ne réécrit pas les
    chemins). Modifier un réglage = nouveau graphe (``with_track_changes``),
    sans toucher aux stems.
    """

    tracks: tuple[TrackSettings, ...]
    sources: dict[str, str]
    master: MasterSettings = field(default_factory=MasterSettings)
    sample_rate: int | None = None
    channels: int = 2
    schema_version: str = MIX_GRAPH_SCHEMA
    version: str = MIXDOWN_VERSION

    def __post_init__(self) -> None:
        ids = [t.track_id for t in self.tracks]
        if len(ids) != len(set(ids)):
            raise ValueError(f"track_id dupliques dans le graphe : {ids}")
        if set(self.sources) != set(ids):
            raise ValueError(
                f"sources du graphe incoherentes avec les pistes "
                f"(pistes={sorted(ids)}, sources={sorted(self.sources)})")
        object.__setattr__(self, "tracks", tuple(self.tracks))
        object.__setattr__(self, "sources", dict(self.sources))
        if self.channels not in (1, 2):
            raise ValueError(f"channels du graphe : {self.channels!r} (1 ou 2 attendus)")
        if self.sample_rate is not None and (not isinstance(self.sample_rate, int)
                                             or isinstance(self.sample_rate, bool)
                                             or self.sample_rate <= 0):
            raise ValueError(f"sample_rate du graphe invalide : {self.sample_rate!r}")

    # -- construction ------------------------------------------------------ #

    @classmethod
    def from_stems(cls, stems: Any, *, settings: Any = None, master: Any = None,
                   channels: int = 2) -> "MixGraph":
        """Construit un graphe depuis une liste de chemins de stems.

        ``stems`` : séquence de chemins (ou de mappings ``track_id``/``fichier``).
        ``settings`` : mapping ``track_id -> dict`` de réglages (ou ``None`` =
        réglages neutres tracés explicitement). Identifiants dérivés du nom de
        fichier (slug sans extension), dédupliqués par suffixe ordonné.
        """
        rows: list[tuple[str, str]] = []
        used: set[str] = set()
        for item in stems:
            if isinstance(item, dict):
                raw_id = str(item.get("track_id") or Path(str(item.get("fichier", ""))).stem)
                ref = str(item.get("fichier", ""))
            else:
                ref = str(item)
                raw_id = Path(ref).stem
            if not ref:
                raise ValueError("from_stems : reference de stem vide")
            tid = _slug(raw_id)
            base, n = tid, 2
            while tid in used:
                tid = f"{base}_{n}"
                n += 1
            used.add(tid)
            rows.append((tid, ref))
        if not rows:
            raise ValueError("from_stems : aucun stem fourni (graphe vide refuse)")
        track_list: list[TrackSettings] = []
        sources: dict[str, str] = {}
        settings = settings or {}
        if not isinstance(settings, dict):
            raise ValueError("from_stems : settings mapping attendu (track_id -> reglages)")
        for tid, ref in rows:
            block = settings.get(tid, {})
            if not isinstance(block, dict):
                raise ValueError(f"from_stems : reglages[{tid!r}] non mapping")
            merged = {"track_id": tid}
            merged.update(block)
            track_list.append(TrackSettings.from_dict(merged))
            sources[tid] = ref
        master_obj = master if isinstance(master, MasterSettings) else (
            MasterSettings.from_dict(master) if master is not None else MasterSettings())
        return cls(tracks=tuple(track_list), sources=sources, master=master_obj,
                   channels=channels)

    def with_track_changes(self, track_id: str, **changes: Any) -> "MixGraph":
        """Nouveau graphe avec une piste modifiée (sans toucher aux stems)."""
        if track_id not in self.sources:
            raise ValueError(f"with_track_changes : piste inconnue {track_id!r}")
        tracks = tuple(t.with_changes(**changes) if t.track_id == track_id else t
                       for t in self.tracks)
        return MixGraph(tracks=tracks, sources=dict(self.sources), master=self.master,
                        sample_rate=self.sample_rate, channels=self.channels,
                        schema_version=self.schema_version, version=self.version)

    def with_master(self, master: MasterSettings) -> "MixGraph":
        return MixGraph(tracks=self.tracks, sources=dict(self.sources), master=master,
                        sample_rate=self.sample_rate, channels=self.channels,
                        schema_version=self.schema_version, version=self.version)

    # -- sérialisation ----------------------------------------------------- #

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "version": self.version,
            "channels": self.channels,
            "sample_rate": self.sample_rate,
            "master": self.master.to_dict(),
            "pistes": [t.to_dict() for t in self.tracks],
            "sources": dict(self.sources),
            "limites": list(MIX_LIMITATIONS),
        }

    @classmethod
    def from_dict(cls, data: Any) -> "MixGraph":
        if not isinstance(data, dict):
            raise ValueError("graphe de mix : mapping attendu")
        if data.get("schema_version") not in (None, MIX_GRAPH_SCHEMA):
            raise ValueError(f"graphe de mix : schema_version inconnue {data.get('schema_version')!r}")
        tracks = tuple(TrackSettings.from_dict(p) for p in data.get("pistes") or ())
        master = MasterSettings.from_dict(data.get("master"))
        return cls(tracks=tracks, sources=dict(data.get("sources") or {}),
                   master=master, sample_rate=data.get("sample_rate"),
                   channels=int(data.get("channels", 2)),
                   schema_version=MIX_GRAPH_SCHEMA, version=self_version(data))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=1, ensure_ascii=False, sort_keys=True) + "\n"

    @classmethod
    def from_json(cls, text: str) -> "MixGraph":
        return cls.from_dict(json.loads(text))


def self_version(data: dict[str, Any]) -> str:
    v = data.get("version")
    return str(v) if v else MIXDOWN_VERSION


# --------------------------------------------------------------------------- #
# Mesures (chaque étage, jamais cachées)
# --------------------------------------------------------------------------- #


def measure_samples(samples: Any, sample_rate: int) -> dict[str, Any]:
    """Mesures descriptives d'un bloc float : pic, dBFS, RMS, dépassements.

    ``echantillons_superieurs_a_1`` compte les valeurs strictement au-delà de
    ±1 (celles que la quantification PCM16 bornera) ; ``echantillons_au_plafond``
    compte les valeurs à exactement ±1 (ou au-delà, bornées) — pour un float
    issu d'une somme, l'égalité exacte est rare, le compteur informatif est
    donc ``superieurs_a_1``. Première occurrence frame/canal incluse.
    """
    import numpy as np

    arr = np.asarray(samples, dtype=np.float64)
    n = int(arr.size)
    if n == 0:
        return {"frames": 0, "canaux": int(arr.shape[1]) if arr.ndim == 2 else 0,
                "pic": 0.0, "pic_dbfs": None, "rms": 0.0, "rms_dbfs": None,
                "echantillons_superieurs_a_1": 0, "echantillons_au_plafond": 0,
                "premier_depassement": None, "duree_secondes": 0.0}
    flat = np.abs(arr)
    peak = float(np.max(flat))
    rms = float(np.sqrt(np.mean(arr * arr)))
    over = int(np.count_nonzero(flat > 1.0))
    at_ceiling = int(np.count_nonzero(flat >= 1.0))
    first: dict[str, Any] | None = None
    if over:
        idx = int(np.argmax(flat > 1.0))
        if arr.ndim == 2:
            frame, canal = divmod(idx, arr.shape[1])
        else:
            frame, canal = idx, 0
        first = {"frame": int(frame), "canal": int(canal),
                 "temps_secondes": round(int(frame) / float(sample_rate), 6),
                 "valeur": round(float(arr.reshape(-1)[idx]), 6)}
    channels = int(arr.shape[1]) if arr.ndim == 2 else 1
    return {
        "frames": int(arr.shape[0]),
        "canaux": channels,
        "pic": round(peak, 6),
        "pic_dbfs": round(20.0 * math.log10(peak), 3) if peak > 0 else None,
        "rms": round(rms, 6),
        "rms_dbfs": round(20.0 * math.log10(rms), 3) if rms > 0 else None,
        "echantillons_superieurs_a_1": over,
        "echantillons_au_plafond": at_ceiling,
        "premier_depassement": first,
        "duree_secondes": round(int(arr.shape[0]) / float(sample_rate), 6),
    }


def _is_clipped(mesure: dict[str, Any]) -> bool:
    return bool(mesure.get("echantillons_superieurs_a_1"))


# --------------------------------------------------------------------------- #
# Opérations élémentaires (pures, déterministes, bornées)
# --------------------------------------------------------------------------- #


def db_to_gain(gain_db: float) -> float:
    return 10.0 ** (_check_finite("gain_db", gain_db) / 20.0)


def pan_gains(pan: float) -> tuple[float, float]:
    """Loi d'égale puissance : pan -1..1 → (gauche, droite), centrée → (√2/2, √2/2).

    La somme des carrés vaut 1 pour tout pan (puissance constante), au centre
    comme aux extrêmes. En mono le mixage ignore le pan (tracé, sans effet).
    """
    p = _check_range("pan", _check_finite("pan", pan), PAN_MIN, PAN_MAX)
    angle = (p + 1.0) * (math.pi / 4.0)
    return (math.cos(angle), math.sin(angle))


def _fade_curve_values(n: int, curve: str, direction: str) -> list[float]:
    """Rampe de fondu : entrée 0→1, sortie 1→0, sur ``n`` échantillons."""
    if n <= 0:
        return []
    if curve == "lineaire":
        vals = [(i + 1) / (n + 1) for i in range(n)]
    elif curve == "cosinus":
        # demi-cosinus (Hann monte/descend), bornée [0,1], déterministe
        vals = [0.5 - 0.5 * math.cos(math.pi * (i + 1) / (n + 1)) for i in range(n)]
    else:  # pragma: no cover - validé en amont
        raise ValueError(f"courbe de fondu inconnue {curve!r}")
    if direction == "out":
        vals = [1.0 - v for v in vals]
    return vals


def apply_fade_at_rate(samples: Any, fade: FadeSettings, sample_rate: int) -> Any:
    """Applique fondu entrée/sortie en place (copie), borné par la durée.

    Un fondu plus long que 50 % du stem lève ``ValueError`` nommée (pas de
    clamp). Si entrée+sortie se recouvrent (somme > durée mais chacun ≤ 50 %),
    les deux rampes se multiplient sur la zone commune — comportement
    déterministe et tracé, pas un cas caché.
    """
    import numpy as np

    arr = np.asarray(samples, dtype=np.float64).copy()
    if arr.size == 0:
        return arr
    duration = arr.shape[0] / float(sample_rate)
    for label, secs in (("fade.in_seconds", fade.in_seconds),
                        ("fade.out_seconds", fade.out_seconds)):
        if secs > FADE_MAX_FRACTION * duration and duration > 0:
            raise ValueError(
                f"{label}={secs} superieur a {FADE_MAX_FRACTION} de la duree du stem "
                f"({duration:.6f} s) : fondu refuse, aucun clamp silencieux")
    n_in = int(round(fade.in_seconds * sample_rate))
    n_out = int(round(fade.out_seconds * sample_rate))
    if n_in > 0:
        ramp = np.asarray(_fade_curve_values(n_in, fade.curve, "in"), dtype=np.float64)
        arr[:n_in] *= ramp[:, None] if arr.ndim == 2 else ramp
    if n_out > 0:
        ramp = np.asarray(_fade_curve_values(n_out, fade.curve, "out"), dtype=np.float64)
        arr[-n_out:] *= ramp[:, None] if arr.ndim == 2 else ramp
    return arr


# Réverbération : peignes (comb) à délais fixes proportionnels à la fréquence
# (patron Freeverb classique, réimplémenté borné et déterministe ici), suivis
# de deux all-pass. Délais fixes en secondes (pas de graine, pas d'aléa).
_COMB_DELAYS_S = (0.01116, 0.01173, 0.01291, 0.01317, 0.01481, 0.01723, 0.01953, 0.02227)
_ALLPASS_DELAYS_S = (0.004556, 0.001676)
_ALLPASS_FEEDBACK = 0.5


def reverb_impulse_free_apply(samples: Any, settings: ReverbSettings,
                              sample_rate: int) -> Any:
    """Applique la réverbération bornée (wet/dry) — déterministe, sans état global.

    ``decay`` règle le feedback des peignes (0 = sec, borné à 0.95) ;
    ``damping`` filtre l'atténuation haute fréquence dans la boucle ;
    ``pre_delay_ms`` retarde le signal réverbéré ; ``wet`` mélange
    ``(1-wet)*sec + wet*réverbéré`` (normalisé pour ne pas gonfler le niveau
    sec au-delà du mélange déclaré).
    """
    import numpy as np

    arr = np.asarray(samples, dtype=np.float64)
    if arr.size == 0 or (settings.wet == 0.0 and settings.decay == 0.0):
        return arr.copy()
    out = np.zeros_like(arr)
    for ch in range(arr.shape[1] if arr.ndim == 2 else 1):
        sig = arr[:, ch] if arr.ndim == 2 else arr
        wet_sig = _reverb_mono(sig, settings, sample_rate)
        mixed = (1.0 - settings.wet) * sig + settings.wet * wet_sig
        if arr.ndim == 2:
            out[:, ch] = mixed
        else:
            out = mixed
    return out


def _reverb_mono(sig: Any, settings: ReverbSettings, sample_rate: int) -> Any:
    import numpy as np

    n = int(sig.shape[0])
    delay_frames = int(round(settings.pre_delay_ms / 1000.0 * sample_rate))
    wet_in = np.zeros(n, dtype=np.float64)
    if delay_frames < n:
        wet_in[delay_frames:] = sig[: n - delay_frames]
    comb_out = np.zeros(n, dtype=np.float64)
    for delay_s in _COMB_DELAYS_S:
        d = max(1, int(round(delay_s * sample_rate)))
        buf = np.zeros(d, dtype=np.float64)
        idx = 0
        filt = 0.0
        for i in range(n):
            out_i = buf[idx]
            filt = out_i * (1.0 - settings.damping) + filt * settings.damping
            buf[idx] = wet_in[i] + filt * settings.decay
            comb_out[i] += out_i
            idx = (idx + 1) % d
    y = comb_out / float(len(_COMB_DELAYS_S))
    for delay_s in _ALLPASS_DELAYS_S:
        d = max(1, int(round(delay_s * sample_rate)))
        buf = np.zeros(d, dtype=np.float64)
        idx = 0
        nxt = np.empty(n, dtype=np.float64)
        for i in range(n):
            buffered = buf[idx]
            v = y[i] + _ALLPASS_FEEDBACK * buffered
            nxt[i] = buffered - _ALLPASS_FEEDBACK * v
            buf[idx] = v
            idx = (idx + 1) % d
        y = nxt
    return y


# --------------------------------------------------------------------------- #
# Lecture/écriture WAV PCM16 (stdlib wave, comme rendering)
# --------------------------------------------------------------------------- #


def read_wav_pcm16(path: Any) -> tuple[Any, int, int]:
    """Lit un WAV PCM16 → (échantillons float64 [-1,1), fréquence, canaux)."""
    import numpy as np

    with wave.open(str(path), "rb") as wf:
        width = wf.getsampwidth()
        if width != 2:
            raise ValueError(f"{path} : WAV non PCM16 (largeur {width} octets) refuse")
        frames = wf.getnframes()
        rate = wf.getframerate()
        channels = wf.getnchannels()
        if channels not in (1, 2):
            raise ValueError(f"{path} : {channels} canaux refuses (1 ou 2 attendus)")
        raw = wf.readframes(frames)
    ints = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    arr = ints.reshape(-1, channels)
    return arr, int(rate), int(channels)


def write_wav_pcm16(path: Any, samples: Any, sample_rate: int, channels: int) -> dict[str, Any]:
    """Écrit un WAV PCM16 borné à ±1 ; retourne mesures + sha256 + octets.

    La borne est celle de la quantification (valeurs au-delà de ±1 écrêtées
    par arrondi à 32767/−32768) : le rapport du mixage signale le dépassement
    *avant* quantification ; ici on compte seulement les échantillons qui
    seront effectivement au plafond après quantification.
    """
    import numpy as np

    arr = np.asarray(samples, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    if arr.shape[1] != channels:
        raise ValueError(f"write_wav_pcm16 : canaux {arr.shape[1]} != {channels} attendus")
    clipped = np.clip(arr, -1.0, 1.0)
    ints = np.round(np.clip(clipped, -32768.0 / 32768.0, 1.0) * 32767.0).astype("<i2")
    # -1.0 -> -32767 par la formule ci-dessus ; le min PCM est -32768, jamais produit
    # de facon a depasser : on borne symetriquement, deterministement.
    ints = np.clip(ints, -32767, 32767).astype("<i2")
    data = ints.tobytes()
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(int(sample_rate))
        wf.writeframes(data)
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    return {"fichier": str(p), "sha256": digest, "octets": p.stat().st_size,
            "echantillons_au_plafond_apres_quantification":
                int(np.count_nonzero(np.abs(ints.astype(np.int32)) >= 32767)),
            "frames": int(arr.shape[0])}


# --------------------------------------------------------------------------- #
# Mixage piloté par le graphe
# --------------------------------------------------------------------------- #


def _place_channel(target: Any, source: Any, track: TrackSettings) -> None:
    """Place ``source`` (frames, canaux source) dans ``target`` avec pan/gain."""
    import numpy as np

    gain = db_to_gain(track.gain_db)
    frames = min(source.shape[0], target.shape[0])
    if frames <= 0:
        return
    src = source[:frames]
    if target.shape[1] == 1:
        mono = src.mean(axis=1) if src.shape[1] > 1 else src[:, 0]
        target[:frames, 0] += gain * mono
        return
    gl, gr = pan_gains(track.pan)
    if src.shape[1] == 1:
        # mono -> stereo : loi d'egale puissance (centre : sqrt(2)/2 par canal)
        target[:frames, 0] += gain * gl * src[:, 0]
        target[:frames, 1] += gain * gr * src[:, 0]
    else:
        # stereo -> stereo : balance relative, neutre au centre (facteur 1)
        centre = math.cos(math.pi / 4.0)
        target[:frames, 0] += gain * (gl / centre) * src[:, 0]
        target[:frames, 1] += gain * (gr / centre) * src[:, 1]


def mix_graph(graph: MixGraph, output_path: Any = None, *,
              stems: dict[str, Any] | None = None) -> dict[str, Any]:
    """Exécute le graphe : lit les stems, applique réglages/effets, somme, mesure.

    ``stems`` optionnel : mapping ``track_id -> (samples, rate, channels)``
    ou ``track_id -> chemin`` en mémoire (pour brancher un rendu sans
    réécrire de fichiers) ; sinon chaque source du graphe est lue en WAV
    PCM16. ``output_path=None`` mesure sans écrire de fichier (champs
    ``fichier`` nuls) ; sinon écrit le WAV PCM16 du mix.

    Chaîne par piste, chaque étage mesuré : lecture → fondu → réverbération
    (si déclarée) → gain+pan → somme. Master : gain, puis réduction de pic
    déclarée seulement si ``master.reduce_to_fit`` (tracée : facteur et dB).
    Le rapport retourne le graphe sérialisé tel qu'exécuté, les mesures par
    étage, le verdict clipping master et les limites.
    """
    import numpy as np

    if not graph.tracks:
        raise ValueError("mix_graph : graphe sans piste refuse (jamais un silence presente comme mix)")
    stems = stems or {}

    loaded: dict[str, tuple[Any, int, int]] = {}
    rates: set[int] = set()
    for track in graph.tracks:
        entry = stems.get(track.track_id)
        if isinstance(entry, (str, Path)):
            arr, rate, channels = read_wav_pcm16(entry)
        elif isinstance(entry, tuple) and len(entry) == 3:
            arr, rate, channels = (np.asarray(entry[0], dtype=np.float64), int(entry[1]), int(entry[2]))
            if arr.ndim == 1:
                arr = arr.reshape(-1, 1)
        elif entry is not None:
            raise ValueError(f"mix_graph : stem en memoire invalide pour {track.track_id!r}")
        else:
            arr, rate, channels = read_wav_pcm16(graph.sources[track.track_id])
        loaded[track.track_id] = (arr, rate, channels)
        rates.add(rate)
    sample_rate = rates.pop() if len(rates) == 1 else None
    if sample_rate is None:
        raise ValueError(f"mix_graph : frequences d'echantillonnage incoherentes {sorted(rates)} (une seule attendue)")
    if graph.sample_rate is not None and graph.sample_rate != sample_rate:
        raise ValueError(f"mix_graph : sample_rate du graphe {graph.sample_rate} incompatible avec les stems {sample_rate}")
    channels = int(graph.channels)
    n_frames = max(int(arr.shape[0]) for arr, _, _ in loaded.values())
    if n_frames == 0:
        raise ValueError("mix_graph : stems tous vides (mix non produit)")

    master_sum = np.zeros((n_frames, channels), dtype=np.float64)
    pistes_rapport: list[dict[str, Any]] = []
    for track in graph.tracks:
        arr, _rate, src_channels = loaded[track.track_id]
        # Étage entrée : tel que lu, ramené à la longueur du mix par silence.
        padded = np.zeros((n_frames, arr.shape[1]), dtype=np.float64)
        padded[: arr.shape[0]] = arr
        mesure_entree = measure_samples(padded, sample_rate)

        after_fade = apply_fade_at_rate(padded, track.fade, sample_rate)
        mesure_fondu = measure_samples(after_fade, sample_rate)

        if track.reverb is not None:
            after_effect = reverb_impulse_free_apply(after_fade, track.reverb, sample_rate)
            mesure_effet = measure_samples(after_effect, sample_rate)
        else:
            after_effect = after_fade
            mesure_effet = None

        # gain+pan appliqués dans la somme ; mesure du bloc après gain (mono/stéréo cible)
        bloc = np.zeros((n_frames, channels), dtype=np.float64)
        _place_channel(bloc, after_effect, track)
        mesure_gain_pan = measure_samples(bloc, sample_rate)
        master_sum += bloc

        pistes_rapport.append({
            "track_id": track.track_id,
            "source": graph.sources[track.track_id],
            "canaux_source": int(src_channels),
            "frames_source": int(arr.shape[0]),
            "reglages": track.to_dict(),
            "mesures": {
                "entree": mesure_entree,
                "apres_fondu": mesure_fondu,
                "apres_effet": mesure_effet,
                "apres_gain_pan": mesure_gain_pan,
            },
        })

    mesure_somme = measure_samples(master_sum, sample_rate)

    # Master : gain déclaré, puis secours de pic seulement si demandé.
    after_master = master_sum * db_to_gain(graph.master.gain_db)
    mesure_master_gain = measure_samples(after_master, sample_rate)
    reduction: dict[str, Any] | None = None
    if graph.master.reduce_to_fit:
        peak = float(np.max(np.abs(after_master))) if after_master.size else 0.0
        plafond = 10.0 ** (-float(graph.master.headroom_db) / 20.0)
        if peak > plafond and peak > 0.0:
            factor = plafond / peak
            after_master = after_master * factor
            reduction = {"facteur": round(float(factor), 6),
                         "reduction_db": round(20.0 * math.log10(float(factor)), 3),
                         "plafond_pic": round(float(plafond), 6),
                         "headroom_db_demande": float(graph.master.headroom_db),
                         "pic_avant_reduction": round(peak, 6)}
    mesure_finale = measure_samples(after_master, sample_rate)

    ecriture: dict[str, Any] | None = None
    if output_path is not None:
        ecriture = write_wav_pcm16(output_path, after_master, sample_rate, channels)

    clipping = _is_clipped(mesure_finale)
    rapport: dict[str, Any] = {
        "schema_version": MIX_GRAPH_SCHEMA,
        "moteur": "mixage lineaire de stems (anamu.mixdown, stdlib wave PCM16)",
        "versions": {"mixdown": MIXDOWN_VERSION},
        "sortie": ecriture,
        "graphe": graph.to_dict(),
        "graphe_sha256": hashlib.sha256(graph.to_json().encode("utf-8")).hexdigest(),
        "frequence": sample_rate,
        "canaux": channels,
        "frames": n_frames,
        "duree_secondes": round(n_frames / float(sample_rate), 6),
        "pistes": pistes_rapport,
        "somme_avant_master": mesure_somme,
        "apres_gain_master": mesure_master_gain,
        "reduction_de_pic_declaree": reduction,
        "mesures_finales": mesure_finale,
        "clipping": {
            "detecte": clipping,
            "avant_quantification": mesure_finale["echantillons_superieurs_a_1"],
            "apres_quantification": (ecriture or {}).get(
                "echantillons_au_plafond_apres_quantification"),
            "pic": mesure_finale["pic"],
            "pic_dbfs": mesure_finale["pic_dbfs"],
            "premier_depassement": mesure_finale["premier_depassement"],
            "verdict": ("CLIPPING : la somme depasse +-1 ; le WAV ecrit est borne a +-1, "
                        "le depassement mesure ci-dessus fait foi (aucun masquage)"
                        if clipping else
                        "aucun depassement mesure apres reduction declaree/eventuelle"),
        },
        "loudness": "aucun objectif de loudness applique (ni LUFS, ni normalisation perceptive)",
        "reproductibilite": ("memes stems (meme sha256 si fichiers) et meme graphe -> memes "
                             "mesures et memes octets de WAV ; verifier par graphe_sha256 + hashes"),
        "limites": list(MIX_LIMITATIONS),
    }
    return rapport


def mix_stems(stem_paths: Any, output_path: Any = None, *, settings: Any = None,
              master: Any = None, channels: int = 2) -> dict[str, Any]:
    """Raccourci : graphe neutre (ou réglé) depuis des chemins de stems, mixé."""
    graph = MixGraph.from_stems(list(stem_paths), settings=settings, master=master,
                                channels=channels)
    reinforced = MixGraph(
        tracks=graph.tracks, sources=graph.sources, master=graph.master,
        sample_rate=None, channels=channels)
    return mix_graph(reinforced, output_path)


def mixdown_capabilities() -> dict[str, Any]:
    """Capacités déclarées sans importer numpy : sûr pour le noyau symbolique."""
    return {
        "schema_version": MIX_GRAPH_SCHEMA,
        "version": MIXDOWN_VERSION,
        "operations": [
            "gain par piste en dB borne [-60, +24], pan loi d'egale puissance [-1, 1]",
            "fondu entree/sortie (lineaire ou cosinus), duree <= 50 % du stem, en place",
            "normalisation de pic declaree optionnelle (headroom dB) ; aucun objectif de loudness",
            "reverbération algorithmique bornee (peignes/all-passes fixes, wet/decay/pre_delay/damping)",
            "mixdown WAV PCM16 + mesures par etage (pic/dBFS/RMS/clipping) et graphe serialise",
        ],
        "graphe": "pistes ordonnees (id, source, gain_db, pan, fade, reverb) + master + format ; "
                  "modifiable sans regenerer le symbolique ni les stems",
        "limites": list(MIX_LIMITATIONS),
    }


__all__ = [
    "MIXDOWN_VERSION",
    "MIX_GRAPH_SCHEMA",
    "DEFAULT_HEADROOM_DB",
    "MIX_LIMITATIONS",
    "FadeSettings",
    "MasterSettings",
    "MixGraph",
    "ReverbSettings",
    "TrackSettings",
    "apply_fade_at_rate",
    "db_to_gain",
    "measure_samples",
    "mix_graph",
    "mix_stems",
    "mixdown_capabilities",
    "pan_gains",
    "read_wav_pcm16",
    "reverb_impulse_free_apply",
    "write_wav_pcm16",
]
