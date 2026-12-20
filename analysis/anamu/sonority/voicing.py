"""Geometrie de voicing — chantier 01 (H01).

Decrit la **disposition enregistree** d'une sonorite : etalement, repartition
par registre, doublures, voicing serre ou etale. C'est le complement naturel
des renversements et des accords incomplets : la meme fondamentale peut
sonner tres differemment selon le voicing.

Le module decrit geometriquement (intervalles, ecarts, bornes) sans qualifier
un voicing de « bon » ou « mauvais ».
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Sonority, pc


#: bornes de registre (octave MIDI) pour la repartition
REGISTER_NAMES: tuple[str, ...] = (
    "subcontraire",  # 0-2
    "contraire",     # 3-4
    "grande",        # 5
    "petite",        # 6
    "une fois lignee",  # 7
    "deux fois lignee",  # 8
    "tres aigu",     # 9-10
)


def register_name(midi_key: int) -> str:
    """Nom du registre d'une touche MIDI (d'apres la notation traditionnelle).

    Repartition par octave MIDI (do central = 60 = une fois lignee).
    """
    octave = midi_key // 12
    if octave <= 1:
        return REGISTER_NAMES[0]  # subcontraire
    if octave <= 2:
        return REGISTER_NAMES[1]  # contraire
    if octave <= 3:
        return REGISTER_NAMES[2]  # grande
    if octave <= 4:
        return REGISTER_NAMES[3]  # petite
    if octave <= 5:
        return REGISTER_NAMES[4]  # une fois lignee (do central = 60)
    if octave <= 6:
        return REGISTER_NAMES[5]  # deux fois lignee
    return REGISTER_NAMES[6]  # tres aigu


@dataclass(frozen=True, slots=True)
class VoicingGeometry:
    """Geometrie d'une sonorite enregistree."""

    keys: tuple[int, ...]
    span: int
    adjacent_gaps: tuple[int, ...]
    max_gap: int
    mean_gap: float
    registers: tuple[str, ...]
    doublings: tuple[int, ...]
    spread: bool
    close: bool
    has_voice_crossing: bool
    pc_multiplicity: tuple[tuple[int, int], ...]

    @property
    def is_empty(self) -> bool:
        return len(self.keys) < 2

    @property
    def size(self) -> int:
        return len(self.keys)

    @property
    def distinct_count(self) -> int:
        return len({pc(k) for k in self.keys})

    def to_dict(self) -> dict[str, object]:
        return {
            "keys": list(self.keys),
            "span": self.span,
            "adjacent_gaps": list(self.adjacent_gaps),
            "max_gap": self.max_gap,
            "mean_gap": round(self.mean_gap, 3),
            "registers": list(self.registers),
            "doublings": list(self.doublings),
            "spread": self.spread,
            "close": self.close,
            "has_voice_crossing": self.has_voice_crossing,
            "pc_multiplicity": [list(p) for p in self.pc_multiplicity],
        }


def voicing_geometry(sonority: Sonority) -> VoicingGeometry:
    """Calcule la geometrie d'une sonorite enregistree.

    Un voicing est **serre** (close) quand tous les intervalles adjacents sont
    <= 4 demi-tons (tierce majeure) ; **etale** (spread) quand l'etalement
    total depasse 12 demi-tons (une octave). Les deux peuvent etre faux pour
    un voicing de taille moyenne.
    """
    keys = sonority.registered_keys
    if len(keys) < 2:
        return VoicingGeometry(
            keys=sonority.keys,
            span=sonority.span_semitones,
            adjacent_gaps=(),
            max_gap=0,
            mean_gap=0.0,
            registers=tuple(register_name(k) for k in sonority.keys),
            doublings=sonority.doublings,
            spread=False,
            close=True,
            has_voice_crossing=False,
            pc_multiplicity=_multiplicity(sonority),
        )

    gaps = tuple(b - a for a, b in zip(keys, keys[1:]))
    span = keys[-1] - keys[0]
    mean_gap = sum(gaps) / len(gaps)
    close = all(g <= 4 for g in gaps)
    spread = span > 12

    return VoicingGeometry(
        keys=sonority.keys,
        span=span,
        adjacent_gaps=gaps,
        max_gap=max(gaps),
        mean_gap=mean_gap,
        registers=tuple(register_name(k) for k in sonority.keys),
        doublings=sonority.doublings,
        spread=spread,
        close=close,
        has_voice_crossing=_has_crossing(sonority),
        pc_multiplicity=_multiplicity(sonority),
    )


def _multiplicity(sonority: Sonority) -> tuple[tuple[int, int], ...]:
    """(classe de hauteur, nombre d'occurrences) pour chaque classe distincte."""
    counts: dict[int, int] = {}
    for key in sonority.keys:
        pitch = pc(key)
        counts[pitch] = counts.get(pitch, 0) + 1
    return tuple(sorted(counts.items()))


def _has_crossing(sonority: Sonority) -> bool:
    """Croisement de voix : une doublure de meme classe a des octaves melees.

    Un croisement strict (voix superieure plus grave que l'inferieure)
    necessite des identites de voix, hors de la portee de `Sonority` seule.
    Ici on signale le cas simple des doublures dispersees.
    """
    by_pc: dict[int, list[int]] = {}
    for key in sonority.keys:
        by_pc.setdefault(pc(key), []).append(key)
    for keys in by_pc.values():
        if len(keys) > 1 and (max(keys) - min(keys)) > 12:
            return True
    return False


def spread_ratio(sonority: Sonority) -> float:
    """Rapport ecart total / intervalle median (0 si sonorite trop petite)."""
    keys = sonority.registered_keys
    if len(keys) < 2:
        return 0.0
    gaps = sorted(b - a for a, b in zip(keys, keys[1:]))
    median = gaps[len(gaps) // 2]
    if median == 0:
        return 0.0
    return (keys[-1] - keys[0]) / median


def register_distribution(sonority: Sonority) -> dict[str, int]:
    """Nombre de touches par registre nomme."""
    distribution: dict[str, int] = {}
    for key in sonority.keys:
        name = register_name(key)
        distribution[name] = distribution.get(name, 0) + 1
    return dict(sorted(distribution.items()))
