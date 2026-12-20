"""Réalisation SATB des résolutions — chantier 10 (L7).

Relie les guides au niveau des classes de hauteur (`resolution`) à la conduite
à quatre voix réelle du module `anamu.harmony.voices` : les paires retournées
sont sans violation dure (parallèles, sensible non résolue, croisement),
exactement les mêmes évaluateurs que le reste du projet — une seule
connaissance, deux usages.

Perte déclarée : la réalisation directe déclare une perte quand la lecture
est exprimée en secondaire ; les résolutions **différées vers V** chaînent
au contraire deux paires sur la secondaire `vii°7/V` (désormais réalisable
par `harmony.realize`) avec un voicing intermédiaire partagé — et, en cas
d'impossibilité, aucune paire n'est fabriquée et `losses` le dit.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.diminished.bridge import roman_for_reading
from anamu.diminished.core import DiminishedReading
from anamu.diminished.resolution import (
    ResolutionPath,
    VoiceLeadingGuide,
    resolve_leading_tone,
)
from anamu.harmony.chords import Quality, RomanChord, realize
from anamu.harmony.pitch import Key, pc
from anamu.harmony.voices import VoiceLeading, Voicing, realize_pair


def _roman_for_tonic(tonic_pc: int, key: Key, *, quality: str) -> RomanChord | None:
    """Chiffre romain de la triade portée par `tonic_pc` dans `key` (altération nulle d'abord)."""
    wanted = Quality.MAJ if quality == "major" else Quality.MIN
    matches: list[tuple[int, int, int]] = []
    for alter in range(-2, 3):
        for degree in range(1, 8):
            if key.degree_pc(degree, alter) == tonic_pc:
                matches.append((abs(alter), degree, alter))
    if not matches:
        return None
    _, degree, alter = min(matches)
    return RomanChord(degree=degree, alter=alter, quality=wanted)


@dataclass(frozen=True, slots=True)
class ResolutionSatb:
    """Paires SATB d'une résolution + guides et pertes associés."""

    source_roman: RomanChord
    target_roman: RomanChord | None
    pairs: tuple[VoiceLeading, ...]
    guides: tuple[object, ...]
    losses: tuple[str, ...] = ()

    @property
    def realized(self) -> bool:
        return bool(self.pairs)

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source_roman.label(),
            "target": self.target_roman.label() if self.target_roman else None,
            "pair_count": len(self.pairs),
            "first_soprano_motion": (
                self.pairs[0].second.soprano - self.pairs[0].first.soprano
                if self.pairs
                else None
            ),
            "guides": [g.to_dict() for g in self.guides],  # type: ignore[union-attr]
            "losses": list(self.losses),
        }


def realize_resolution(
    reading: DiminishedReading,
    key: Key,
    *,
    target_quality: str = "major",
    limit: int = 8,
) -> ResolutionSatb:
    """Réalise SATB `vii°7 → I/i` pour une lecture exprimable dans `key`.

    Les guides (classes de hauteur) sont conservés à côté des paires pour
    confronte le niveau théorique et le niveau musical.
    """
    if target_quality not in ("major", "minor"):
        raise ValueError(f"qualité inconnue : {target_quality!r}")
    source = roman_for_reading(reading, key)
    target_pc = (pc(reading.root_pc) + 1) % 12
    target = _roman_for_tonic(target_pc, key, quality=target_quality)
    guides = resolve_leading_tone(reading.root_pc, target_pc, quality=target_quality)
    losses: list[str] = []
    if source.secondary:
        losses.append(
            f"lecture {source.label()} exprimée en secondaire : non réalisable "
            "par harmony.realize (secondaires réservées aux dominantes)"
        )
    if target is None:
        losses.append(f"triade cible @ {target_pc} hors fenêtre de degrés de key")
    if source.secondary or target is None:
        return ResolutionSatb(
            source_roman=source,
            target_roman=target,
            pairs=(),
            guides=guides,
            losses=tuple(losses),
        )
    pairs = realize_pair(key, source, target, limit=limit)
    if not pairs:
        losses.append("aucune paire SATB sans violation dure trouvée")
    return ResolutionSatb(
        source_roman=source,
        target_roman=target,
        pairs=pairs,
        guides=guides,
        losses=tuple(losses),
    )


def _guide_dicts(guides: tuple[VoiceLeadingGuide, ...]) -> list[dict[str, object]]:
    return [g.to_dict() for g in guides]


@dataclass(frozen=True, slots=True)
class DeferredResolutionSatb:
    """Séquence SATB différée `vii°7/V → intermédiaire → V` (trois voicings).

    `pairs` chaînent les deux mouvements adjacents : la seconde réalisation
    de la première paire est identiquement la première de la suivante — un
    seul voicing intermédiaire, jamais deux accords concurrents. Les guides
    sont ceux de la résolution directe vers V (`ResolutionPath.guides`).
    """

    romans: tuple[RomanChord, RomanChord, RomanChord]
    voicings: tuple[Voicing, ...]
    pairs: tuple[VoiceLeading, ...]
    guides: tuple[VoiceLeadingGuide, ...] = ()
    losses: tuple[str, ...] = ()

    @property
    def realized(self) -> bool:
        return bool(self.pairs)

    def to_dict(self) -> dict[str, object]:
        return {
            "romans": [r.label() for r in self.romans],
            "voicings": [v.to_dict() for v in self.voicings],
            "pairs": [p.to_dict() for p in self.pairs],
            "guides": _guide_dicts(self.guides),
            "losses": list(self.losses),
        }


def _roman_for_deferred_step(step: str, key: Key, *, quality: str) -> RomanChord | None:
    """Étape `V6/4@pc` / `ii6@pc` / `IV6@pc` / `iv6@pc` écrite par
    `resolution.deferred_toward_v` → `RomanChord` dans `key`, ou `None` si le
    `pc` écrit ne désigne aucun degré de `key` (chemin non traduit, jamais
    deviné)."""
    name, sep, raw_pc = step.rpartition("@")
    if not sep:
        return None
    try:
        tonic_pc = int(raw_pc) % 12
    except ValueError:
        return None
    if name == "V6/4":
        roman = RomanChord(degree=5, alter=0, quality=Quality.MAJ, inversion=2)
        return roman if realize(roman, key).root == tonic_pc else None
    if name == "ii6":
        roman = RomanChord(degree=2, alter=0, quality=Quality.MIN, inversion=1)
        return roman if realize(roman, key).root == tonic_pc else None
    if name in ("IV6", "iv6"):
        wanted = Quality.MAJ if quality == "major" else Quality.MIN
        roman = RomanChord(degree=4, alter=0, quality=wanted, inversion=1)
        return roman if realize(roman, key).root == tonic_pc else None
    return None


def _source_roman_from_path(path: ResolutionPath, key: Key) -> RomanChord:
    """Source `vii°7/V` du chemin.

    Le bridge `roman_for_reading` préfère le degré altéré diatonique
    (`#iv°7` pour F# en do majeur) : or le chemin différé désigne par
    construction la secondaire vers V — forme que `harmony.realize`
    réalise (racine un demi-ton sous la cible). On construit donc la
    secondaire directement, en vérifiant que sa racine coïncide avec
    celle de la graphie du chemin ; aucun `pc` n'est deviné.
    """
    if path.spelling is None:
        raise ValueError("chemin différé sans graphie : source indéterminée")
    target = _target_roman_from_path(path, key)
    source = RomanChord(
        degree=7, alter=0, quality=Quality.DIM7, secondary=target.label()
    )
    if realize(source, key).root != path.spelling.root_pc:
        raise ValueError(
            f"source {source.label()} hors racine de graphie {path.spelling.name()}"
        )
    return source


def _target_roman_from_path(path: ResolutionPath, key: Key) -> RomanChord:
    """Cible `V` majeure du chemin : degré porteur de `target_tonic_pc` dans
    `key` en triade majeure, ou Secondary `V/V` si le degré est hors fenêtre."""
    dominant_pc = path.target_tonic_pc
    target = _roman_for_tonic(dominant_pc, key, quality="major")
    if target is not None:
        return target
    for degree in range(1, 8):
        if pc(key.degree_pc(degree) + 7) == dominant_pc:
            label = RomanChord(degree=degree).label()
            return RomanChord(degree=degree, quality=Quality.MAJ, secondary=label)
    raise ValueError(f"cible V @ {dominant_pc} hors degrés de key")


def _chain_pair(
    key: Key,
    first: RomanChord,
    second: RomanChord,
    third: RomanChord,
    *,
    limit: int,
) -> tuple[VoiceLeading, VoiceLeading] | None:
    """Chaîne deux `realize_pair` sur un voicing intermédiaire partagé.

    La limite borne chaque paire ; si aucune intersection n'apparaît, la
    recherche s'élargit (plafond borné) avant de déclarer l'impossibilité —
    aucune paire n'est fabriquée au-delà.
    """
    cap = max(limit, 8)
    for attempt in range(4):
        first_pairs = realize_pair(key, first, second, limit=cap)
        second_pairs = realize_pair(key, second, third, limit=cap)
        index = {pair.first: pair for pair in second_pairs}
        for pair in first_pairs:
            nxt = index.get(pair.second)
            if nxt is not None:
                return pair, nxt
        cap = min(cap * 8, 8192)
    return None


def realize_deferred_resolution(
    path: ResolutionPath,
    key: Key,
    *,
    quality: str = "major",
    limit: int = 8,
) -> DeferredResolutionSatb:
    """Réalise SATB un chemin différé `vii°7/V → intermédiaire → V`.

    Les étapes de `path` (deferred_toward_v) sont traduites en
    `RomanChord` dans `key` ; le chaînage réutilise `harmony.voices`
    tel quel, sans modifier ses évaluateurs. La clé doit être celle du
    chemin (tonique/mode) : le `pc` écrit dans chaque étape est vérifié
    contre `realize`, toute étape non traduite est une perte déclarée.
    """
    if quality not in ("major", "minor"):
        raise ValueError(f"qualité inconnue : {quality!r}")
    if len(path.steps) != 3:
        raise ValueError(
            f"chemin différé attendu à 3 étapes, reçu {len(path.steps)} : {path.steps!r}"
        )
    source = _source_roman_from_path(path, key)
    intermediate = _roman_for_deferred_step(path.steps[1], key, quality=quality)
    target = _target_roman_from_path(path, key)
    losses: list[str] = []
    if intermediate is None:
        losses.append(
            f"étape intermédiaire {path.steps[1]!r} non traduisible en "
            "RomanChord dans key (racine écrite hors degrés vérifiés)"
        )
        return DeferredResolutionSatb(
            romans=(source, source, target),
            voicings=(),
            pairs=(),
            guides=path.guides,
            losses=tuple(losses),
        )
    chained = _chain_pair(key, source, intermediate, target, limit=limit)
    if chained is None:
        losses.append(
            "aucun voicing intermédiaire partagé sans violation dure "
            f"entre {source.label()} → {intermediate.label()} → {target.label()}"
        )
        return DeferredResolutionSatb(
            romans=(source, intermediate, target),
            voicings=(),
            pairs=(),
            guides=path.guides,
            losses=tuple(losses),
        )
    first_pair, second_pair = chained
    return DeferredResolutionSatb(
        romans=(source, intermediate, target),
        voicings=(first_pair.first, first_pair.second, second_pair.second),
        pairs=(first_pair, second_pair),
        guides=path.guides,
        losses=tuple(losses),
    )


__all__ = [
    "DeferredResolutionSatb",
    "ResolutionSatb",
    "realize_deferred_resolution",
    "realize_resolution",
]
