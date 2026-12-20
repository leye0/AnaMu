"""Harmonisation d'une voix et propositions de cadence — C03 (D01/D02).

Répond au premier lot annoncé par architecture.md : « réalisations paramétrées
(cadence, harmonisation d'une voix) soumises aux mêmes évaluateurs ». La voix
supérieure (mélodie, numéros MIDI) est **verrouillée** ; les voix intérieures
et la basse sont choisies par `voices.voicings_for`, et chaque mouvement est
contrôlé par `voices.check_voice_leading`. La suite est en plus analysée par
`progression.analyze` (préparation de V, cadence, littéral/substitué).

Aucune adoption automatique : chaque proposition est un candidat examinable,
avec ses avertissements et la trace de ses contrôles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from anamu.harmony.chords import RomanChord, parse_roman
from anamu.harmony.pitch import Key
from anamu.harmony.progression import ProgressionAnalysis, analyze
from anamu.harmony.voices import VoiceCheck, Voicing, check_voice_leading, voicings_for


@dataclass(frozen=True, slots=True)
class Harmonization:
    """Candidat d'harmonisation : chiffrages + réalisations SATB + contrôles.

    `origin` déclare le producteur de la proposition (par défaut vide pour
    les constructions anciennes) ; il ne change ni les voicings ni les
    contrôles, il rend la provenance lisible par les couches documentaires.
    """

    key: Key
    romans: tuple[RomanChord, ...]
    voicings: tuple[Voicing, ...]
    checks: tuple[VoiceCheck, ...]
    analysis: ProgressionAnalysis
    origin: str = ""

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key.to_dict(),
            "chords": [roman.label() for roman in self.romans],
            "voicings": [voicing.to_dict() for voicing in self.voicings],
            "checks": [check.to_dict() for check in self.checks],
            "analysis": self.analysis.to_dict(),
            "origin": self.origin,
        }


def harmonize_soprano(
    key: Key,
    melody: Sequence[int],
    items: Sequence[RomanChord | str],
    *,
    limit: int = 16,
    origin: str = "",
) -> tuple[Harmonization, ...]:
    """Harmonise `melody` (voix supérieure verrouillée) sur la suite `items`.

    `melody` et `items` ont la même longueur ; chaque hauteur MIDI doit pouvoir
    figurer à la voix supérieure de l'accord correspondant. Retourne les
    candidats sans violation dure, ordre stable ; **tuple vide** si aucune
    réalisation n'existe — jamais un résultat partiel présenté comme complet.
    `origin` est reporté tel quel sur chaque candidat (provenance déclarée).
    """
    romans = tuple(item if isinstance(item, RomanChord) else parse_roman(item, key) for item in items)
    pitches = tuple(int(p) for p in melody)
    if len(pitches) != len(romans):
        raise ValueError(f"mélodie ({len(pitches)}) et suite ({len(romans)}) de longueurs différentes")
    if not romans:
        raise ValueError("suite vide")

    per_step: list[tuple[Voicing, ...]] = []
    for pitch, roman in zip(pitches, romans):
        options = voicings_for(roman, key, soprano=pitch, limit=256)
        if not options:
            return ()
        per_step.append(options)

    results: list[Harmonization] = []

    def extend(index: int, chain: tuple[Voicing, ...], checks: tuple[VoiceCheck, ...]) -> None:
        if len(results) >= limit:
            return
        if index == len(romans):
            results.append(
                Harmonization(
                    key=key,
                    romans=romans,
                    voicings=chain,
                    checks=checks,
                    analysis=analyze(key, romans),
                    origin=origin,
                )
            )
            return
        for voicing in per_step[index]:
            if index == 0:
                extend(index + 1, chain + (voicing,), checks)
                continue
            check = check_voice_leading(chain[-1], voicing, key, romans[index - 1], romans[index])
            if not check.ok:
                continue
            extend(index + 1, chain + (voicing,), checks + (check,))

    extend(0, (), ())
    return tuple(results)


#: patrons de cadence en trois accords : préparation (ou accord d'attente), V, tonique
_MAJOR_CADENCES: tuple[tuple[str, str, str], ...] = (
    ("ii", "V", "I"),
    ("IV", "V", "I"),
    ("N6", "V", "I"),
    ("I6/4", "V", "I"),
    ("It+6", "V", "I"),
    ("Fr+6", "V", "I"),
    ("Ger+6", "V", "I"),
)
_MINOR_CADENCES: tuple[tuple[str, str, str], ...] = (
    ("ii°", "V", "i"),
    ("ii°6", "V", "i"),
    ("iv", "V", "i"),
    ("iv6", "V", "i"),
    ("N6", "V", "i"),
    ("I6/4", "V", "i"),
    ("It+6", "V", "i"),
    ("Fr+6", "V", "i"),
    ("Ger+6", "V", "i"),
)


def cadence_proposals(
    key: Key,
    melody: Sequence[int],
    *,
    limit: int = 16,
) -> tuple[Harmonization, ...]:
    """Propose les cadences (ii/IV/napolitaine/6aug/64 -> V -> tonique) sous `melody`.

    `melody` porte trois hauteurs (préparation, dominante, tonique). Chaque
    patron dont la mélodie est compatible produit ses réalisations (au plus
    `limit` par patron) ; les patrons incompatibles sont écartés sans erreur.
    """
    pitches = tuple(int(p) for p in melody)
    if len(pitches) != 3:
        raise ValueError(f"mélodie de cadence attendue sur 3 hauteurs: {len(pitches)}")

    patterns = _MINOR_CADENCES if key.mode == "minor" else _MAJOR_CADENCES
    results: list[Harmonization] = []
    for pattern in patterns:
        try:
            romans: list[RomanChord] = [parse_roman(text, key) for text in pattern]
        except ValueError:  # pragma: no cover - patrons toujours valides
            continue
        results.extend(
            harmonize_soprano(
                key,
                pitches,
                romans,
                limit=limit,
                origin=f"cadence_proposals:{'-'.join(pattern)}",
            )
        )
    return tuple(results)


__all__ = [
    "Harmonization",
    "cadence_proposals",
    "harmonize_soprano",
]
