"""Préparation de la dominante : ii/IV, napolitaine, cadences — C03 (D01).

Analyse **fonctionnelle** d'une suite de chiffrages : quel accord prépare la
dominante, par quel type de mouvement (ii–V, IV–V, N6–V…), quelle cadence
s'ensuit, et ce qui reste indéterminé. Aucune décision de voix ici : la
conduite effective (parallèles, sensible, doublure de la napolitaine) est
traitée par `anamu.harmony.voices`, qui affine aussi la distinction
parfaite/imparfaite selon la voix supérieure.

Règles assumées (common-practice, Piston / Aldwell–Schachter) :
- la préparation canonique de V est une pré-dominante (ii, IV, et leurs
  formes empruntées : iv, bII6) ;
- I–V est admis mais signalé comme non préparé par pré-dominante ;
- V–vi est une cadence trompée, IV–I une cadence plagale, iv6–V (mineur)
  une demi-cadence phrygienne ;
- ii–V–I littéral, substitutions prédominantes (IV, N6), dominante
  substituée tritonique ii–subV7–I (racine à un triton de V, guides
  partagés) et suites indéterminées restent distingués
  (architecture.md, amorçage J1).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Sequence

from anamu.harmony.chords import Quality, RomanChord, base_quality, parse_roman, realize
from anamu.harmony.functions import (
    HarmonyFunction,
    describes_dominant,
    function_of,
    is_applied_dominant,
    is_augmented_sixth,
    is_cadential_64,
    is_neapolitan,
    is_secondary_dominant_to,
)
from anamu.harmony.guides import guide_tones, tritone_substitute
from anamu.harmony.pitch import Key, pc


class MotionKind(str, Enum):
    """Nature d'un mouvement entre deux accords successifs."""

    PREDOMINANT_TO_DOMINANT = "predominant_to_dominant"
    CADENTIAL_PREPARATION = "cadential_preparation"
    TONIC_TO_DOMINANT = "tonic_to_dominant"
    DOMINANT_CHAIN = "dominant_chain"
    DOMINANT_TO_TONIC = "dominant_to_tonic"
    DECEPTIVE = "deceptive"
    PLAGAL = "plagal"
    PROLONGATION = "prolongation"
    UNDETERMINED = "undetermined"


class CadenceKind(str, Enum):
    AUTHENTIC = "authentic"
    DECEPTIVE = "deceptive"
    HALF = "half"
    PLAGAL = "plagal"
    PHRYGIAN = "phrygian"


class SequenceKind(str, Enum):
    """Lecture d'une suite prédominante–dominante–tonique terminale."""

    LITERAL_II_V_I = "literal_ii_v_i"
    SUBSTITUTED = "substituted"
    SUBSTITUTED_DOMINANT_TRITONE = "substituted_dominant_tritone"
    UNDETERMINED = "undetermined"
    NONE = "none"


#: notes explicatives portées par les analyses
NOTE_UNPREPARED_V = "V non préparée par une pré-dominante"
NOTE_SUBSTITUTION = "substitution de pré-dominante (pas un ii littéral)"
NOTE_TRITONE_SUBSTITUTED_DOMINANT = (
    "dominante substituée tritonique (subV7) : racine à un triton de V, "
    "guides partagés avec V7 — distincte de la substitution prédominante"
)
NOTE_TRITONE_SUBSTITUTED_DOMINANT_UNCONFIRMED = (
    "paire chromatique sans cible confirmée : substitution tritonique indéterminée"
)
NOTE_NEAPOLITAN_DOUBLING = "napolitaine : doublure habituelle de la tierce (3e basse)"
NOTE_AUG6_RESOLUTION = "sixte augmentée : résolution caractéristique b6→5 et #4→5 (octave sur 5)"
NOTE_CADENTIAL_64 = "accord d'attente : 6/4 cadentiel résolvant 6→5 et 4→3 sur V"
NOTE_HALF_OPEN = "demi-cadence : suite ouverte sur V"
NOTE_MELODY_TO_CHECK = "qualité de la cadence selon la voix supérieure : voir voices"
NOTE_NESTED_MINOR = (
    "préparation imbriquée mineure : V/ii déclaré vise le ii°/iiø du mineur ; "
    "lecture littérale ii°/iiø–V–i conservée, conduite et présence de la sensible non jugées ici"
)


@dataclass(frozen=True, slots=True)
class Motion:
    """Mouvement chords[i-1] -> chords[i]."""

    index: int
    source: RomanChord
    target: RomanChord
    kind: MotionKind
    label: str
    prepared: bool
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "source": self.source.label(),
            "target": self.target.label(),
            "kind": self.kind.value,
            "label": self.label,
            "prepared": self.prepared,
            "notes": list(self.notes),
        }


@dataclass(frozen=True, slots=True)
class Cadence:
    """Cadence détectée se terminant sur chords[at]."""

    at: int
    kind: CadenceKind
    label: str
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "at": self.at,
            "kind": self.kind.value,
            "label": self.label,
            "notes": list(self.notes),
        }


@dataclass(frozen=True, slots=True)
class NestedPreparation:
    """Préparation imbriquée : dominante secondaire déclarée `V/ii` → `ii` → …

    Exposée uniquement lorsque la suite terminale est déjà classée
    `ii–V–I` (littérale ou substituée) et que l'accord qui la précède
    immédiatement est écrit `V/<cible>` visant ce `ii`. Aucune inférence :
    sans marque secondaire dans le chiffrage, `nested_preparation` reste
    `None` dans l'analyse.
    """

    applied: RomanChord
    target_ii: RomanChord
    applied_index: int
    target_index: int
    label: str
    inner_sequence: SequenceKind
    inner_sequence_label: str
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "applied": self.applied.label(),
            "target": self.target_ii.label(),
            "applied_index": self.applied_index,
            "target_index": self.target_index,
            "label": self.label,
            "inner_sequence": self.inner_sequence.value,
            "inner_sequence_label": self.inner_sequence_label,
            "notes": list(self.notes),
        }


@dataclass(frozen=True, slots=True)
class ProgressionAnalysis:
    key: Key
    chords: tuple[RomanChord, ...]
    motions: tuple[Motion, ...]
    cadences: tuple[Cadence, ...]
    sequence: SequenceKind
    sequence_label: str
    notes: tuple[str, ...]
    nested_preparation: NestedPreparation | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key.to_dict(),
            "chords": [c.label() for c in self.chords],
            "motions": [m.to_dict() for m in self.motions],
            "cadences": [c.to_dict() for c in self.cadences],
            "sequence": self.sequence.value,
            "sequence_label": self.sequence_label,
            "notes": list(self.notes),
            "nested_preparation": (
                self.nested_preparation.to_dict() if self.nested_preparation is not None else None
            ),
        }


@dataclass(frozen=True, slots=True)
class PredominantOption:
    """Proposition de pré-dominante préparant une dominante cible."""

    roman: RomanChord
    label: str
    kind: str  # "diatonic" | "chromatic"
    role: str
    voice_notes: tuple[str, ...]
    target: str

    def to_dict(self) -> dict[str, object]:
        return {
            "label": self.label,
            "kind": self.kind,
            "role": self.role,
            "voice_notes": list(self.voice_notes),
            "target": self.target,
        }


# --------------------------------------------------------------------------- #
# Mouvements
# --------------------------------------------------------------------------- #


def _is_tonic(roman: RomanChord) -> bool:
    return function_of(roman) is HarmonyFunction.TONIC


def _is_deceptive_target(roman: RomanChord) -> bool:
    return _is_tonic(roman) and roman.degree == 6 and not roman.secondary


def classify_motion(source: RomanChord, target: RomanChord) -> Motion:
    """Classe le mouvement source -> target (index inconnu : -1)."""
    notes: list[str] = []
    source_fn = function_of(source)
    target_fn = function_of(target)
    label = f"{source.label()}-{target.label()}"
    prepared = False

    if describes_dominant(target):
        if is_cadential_64(source):
            kind = MotionKind.CADENTIAL_PREPARATION
            prepared = True
            notes.append(NOTE_CADENTIAL_64)
        elif source_fn is HarmonyFunction.PREDOMINANT:
            kind = MotionKind.PREDOMINANT_TO_DOMINANT
            prepared = True
            if is_neapolitan(source):
                notes.append(NOTE_NEAPOLITAN_DOUBLING)
            if is_augmented_sixth(source):
                notes.append(NOTE_AUG6_RESOLUTION)
            if target_fn is not HarmonyFunction.DOMINANT:  # pragma: no cover
                notes.append("cible non dominante malgré son chiffrage")
        elif source_fn is HarmonyFunction.TONIC:
            kind = MotionKind.TONIC_TO_DOMINANT
            notes.append(NOTE_UNPREPARED_V)
        elif source_fn is HarmonyFunction.DOMINANT:
            kind = MotionKind.DOMINANT_CHAIN
            notes.append("dominante après dominante (chaîne ou emboîtement)")
        else:
            kind = MotionKind.UNDETERMINED
            notes.append("mouvement vers une dominante depuis un accord indéterminé")
        return Motion(-1, source, target, kind, label, prepared, tuple(notes))

    if describes_dominant(source) and _is_tonic(target):
        if _is_deceptive_target(target):
            return Motion(
                -1, source, target, MotionKind.DECEPTIVE, label, True,
                ("cadence trompée : V résolue sur vi",),
            )
        return Motion(
            -1, source, target, MotionKind.DOMINANT_TO_TONIC, label, True,
            (NOTE_MELODY_TO_CHECK,),
        )

    if source_fn is HarmonyFunction.PREDOMINANT and _is_tonic(target):
        notes: list[str] = ["mouvement plagal (IV-I)"]
        if is_augmented_sixth(source):
            notes = ["résolution de la sixte augmentée sur la tonique (souvent via 6/4)"]
        return Motion(-1, source, target, MotionKind.PLAGAL, label, False, tuple(notes))

    if source_fn is target_fn and source_fn is not HarmonyFunction.UNDETERMINED:
        return Motion(-1, source, target, MotionKind.PROLONGATION, label, False, ())

    return Motion(-1, source, target, MotionKind.UNDETERMINED, label, False, ())


def _with_index(motion: Motion, index: int) -> Motion:
    return Motion(index, motion.source, motion.target, motion.kind, motion.label, motion.prepared, motion.notes)


# --------------------------------------------------------------------------- #
# Cadences
# --------------------------------------------------------------------------- #


def _is_plagal_source(source: RomanChord) -> bool:
    return function_of(source) is HarmonyFunction.PREDOMINANT


def _is_phrygian_pair(source: RomanChord, target: RomanChord) -> bool:
    """iv6 -> V : basse phrygienne (fa -> mi en mineur, demi-ton descendant)."""
    return (
        source.degree == 4
        and source.alter == 0
        and source.inversion == 1
        and source.quality is Quality.MIN
        and describes_dominant(target)
    )


def cadence_at(chords: Sequence[RomanChord], index: int) -> Cadence | None:
    """Cadence formée par chords[index] avec son prédécesseur, sinon None.

    Les demi-cadences (dont phrygienne) ne sont reconnues qu'en **fin** de
    suite : un V médian est un mouvement, pas une fermeture.
    """
    if index <= 0 or index >= len(chords):
        return None
    source, target = chords[index - 1], chords[index]

    if describes_dominant(source) and _is_tonic(target):
        if _is_deceptive_target(target):
            return Cadence(
                index,
                CadenceKind.DECEPTIVE,
                f"{source.label()}-{target.label()}",
                ("cadence trompée : V résolue sur vi",),
            )
        notes = [NOTE_MELODY_TO_CHECK]
        if target.degree == 1 and target.inversion == 0 and not target.secondary:
            notes.append("tonique fondamentale : candidat cadence authentique parfaite")
        return Cadence(index, CadenceKind.AUTHENTIC, f"{source.label()}-{target.label()}", tuple(notes))

    if describes_dominant(target):
        if index != len(chords) - 1:
            return None
        if _is_phrygian_pair(source, target):
            return Cadence(
                index,
                CadenceKind.PHRYGIAN,
                f"{source.label()}-{target.label()}",
                ("demi-cadence phrygienne (iv6-V en mineur)",),
            )
        notes = [NOTE_HALF_OPEN]
        if not classify_motion(source, target).prepared:
            notes.append(NOTE_UNPREPARED_V)
        return Cadence(index, CadenceKind.HALF, f"{source.label()}-{target.label()}", tuple(notes))

    if _is_plagal_source(source) and _is_tonic(target):
        return Cadence(index, CadenceKind.PLAGAL, f"{source.label()}-{target.label()}", ())

    return None


# --------------------------------------------------------------------------- #
# Analyse d'une suite
# --------------------------------------------------------------------------- #


def _as_roman(item: RomanChord | str, key: Key) -> RomanChord:
    return item if isinstance(item, RomanChord) else parse_roman(item, key)


def _is_literal_ii(a: RomanChord) -> bool:
    """`ii` littéral : triade ou septième diatonique de degré 2, hors napolitaine.

    En majeur : `ii` (mineure), `ii7` (mineure-septième) et leurs renversements.
    En mineur : `ii°` (diminuée), `iiø7` (demi-diminuée) et leurs renversements.
    La septième est admise (`ii7`, `iiø7`) ; un renversement à septième
    (`ii6/5`, `iiø6/5`, ...) reste littéral mais est nommé dans la note de
    suite (jamais silencieux).
    """
    return (
        a.degree == 2
        and a.alter == 0
        and not a.secondary
        and not is_neapolitan(a)
        and base_quality(a.quality) in (Quality.MIN, Quality.DIM)
    )


def _is_dom7_chord(roman: RomanChord) -> bool:
    """Septième de dominante écrite, hors dominante secondaire déclarée."""
    return roman.quality is Quality.DOM7 and not roman.secondary


def _tritone_substituted_dominant(
    a: RomanChord, b: RomanChord, c: RomanChord, key: Key | None
) -> tuple[SequenceKind, str, tuple[str, ...]] | None:
    """`ii – subV7 – I` : dominante substituée tritonique de la tonique `c`.

    La cible `c` doit être la tonique confirmée du centre `key` (degré 1) :
    sans centre ni cible, aucune substitution n'est retenue. La dominante
    ordinaire de `c` est le `V7` dont la racine est une quinte au-dessus de
    la tonique ; le candidat `b` doit être un DOM7 (hors secondaire) dont la
    racine — réalisée dans `key` — est à un triton de cette racine ordinaire
    et dont les classes de guides sont exactement celles de `V7`, au sens de
    `anamu.harmony.guides.tritone_substitute`. En `C` : `Db7` (racine 1,
    guides {5, 11}) est le substitut de `G7` (racine 7, mêmes guides).

    Cette lecture est **distincte** de `SequenceKind.SUBSTITUTED`, qui reste
    réservée aux pré-dominantes substituées (IV, N6, I6/4, sixtes augmentées)
    devant une dominante ordinaire : ici le `ii` est littéral et c'est la
    dominante qui est substituée.
    """
    if key is None:
        return None
    if not _is_literal_ii(a):
        return None
    if not _is_dom7_chord(b):
        return None
    if c.degree != 1 or c.secondary or not _is_tonic(c):
        return None

    target_root = realize(c, key).root
    ordinary_root = pc(target_root + 7)
    substitution = tritone_substitute(ordinary_root, Quality.DOM7)
    if substitution is None:
        return None
    candidate_root = realize(b, key).root
    if pc(candidate_root - ordinary_root) != 6:
        return None
    if candidate_root != substitution.substitute_root_pc:
        return None
    candidate_guides = guide_tones(candidate_root, Quality.DOM7)
    if candidate_guides is None or not candidate_guides.is_tritone:
        return None
    if candidate_guides.pcs != substitution.shared_guide_pcs:
        return None

    shared = ", ".join(str(value) for value in sorted(substitution.shared_guide_pcs))
    label = f"{a.label()}-{b.label()}-{c.label()}"
    notes = (
        NOTE_TRITONE_SUBSTITUTED_DOMINANT,
        f"guides partagés avec V7 : {{{shared}}}",
        f"ii-subV-I ({label}) : racine à un triton de V7 "
        f"({ordinary_root} -> {candidate_root}), cible {c.label()}",
    )
    return SequenceKind.SUBSTITUTED_DOMINANT_TRITONE, label, notes


def _unconfirmed_chromatic_pair(
    chords: Sequence[RomanChord],
) -> tuple[RomanChord, RomanChord] | None:
    """Paire terminale chromatique sans tonique cible confirmée, sinon `None`.

    Deux formes bornées : un `ii` littéral suivi d'un DOM7 chromatique en fin
    de suite (aucune tonique ne suit), ou un DOM7 chromatique suivi d'un accord
    qui n'est pas la tonique de degré 1. Une dominante ordinaire (`V7`
    littérale) et un DOM7 résolu sur la tonique de degré 1 ne sont jamais
    relevés ici : la paire seule ne suffit jamais à retenir `subV7`.
    """
    if len(chords) < 2:
        return None
    p, q = chords[-2], chords[-1]
    if _is_literal_ii(p) and _is_dom7_chord(q) and not describes_dominant(q):
        return p, q
    if (
        _is_dom7_chord(p)
        and not describes_dominant(p)
        and not (q.degree == 1 and not q.secondary and _is_tonic(q))
    ):
        return p, q
    return None


def _terminal_sequence(
    chords: Sequence[RomanChord], key: Key | None = None
) -> tuple[SequenceKind, str, tuple[str, ...]]:
    """Lecture de la fin de suite pré-dominante (ou 6/4 cadentiel) -> V -> tonique.

    Fenêtre terminale de trois accords conservée. Le `ii` littéral admet la
    septième (`ii7` majeur, `iiø7` mineur) ; un renversement à septième
    (`ii6/5`) garde la même lecture littérale mais l'explicite dans les notes.
    Les substitutions prédominantes IV, N6, I6/4 et sixtes augmentées restent
    `SUBSTITUTED` par le parcours historique, inchangé. À côté d'elles, un
    `ii` littéral suivi d'un DOM7 à racine tritonique de la dominante
    ordinaire de la tonique terminale confirmée est lu
    `SUBSTITUTED_DOMINANT_TRITONE` (`ii-subV7-I`, guides partagés). Sans
    centre confirmé (`key is None`) ou sans cible tonique confirmée, ce
    motif n'est pas retenu : une paire chromatique terminale reste
    `UNDETERMINED`, jamais une substitution fabriquée.
    """
    if len(chords) < 2:
        return SequenceKind.NONE, "", ()

    if len(chords) >= 3:
        a, b, c = chords[-3], chords[-2], chords[-1]
        prepared_slot = function_of(a) is HarmonyFunction.PREDOMINANT or is_cadential_64(a)
        if prepared_slot and describes_dominant(b) and _is_tonic(c):
            label = f"{a.label()}-{b.label()}-{c.label()}"
            if (
                _is_literal_ii(a)
                and b.degree == 5
                and not b.secondary
                and c.degree == 1
                and not c.secondary
            ):
                notes: list[str] = ["ii-V-I littéral"]
                if a.is_seventh:
                    notes.append(f"ii à septième littéral ({a.label()}-V-I)")
                if a.inversion > 0:
                    notes.append(
                        f"ii renversé littéral ({a.label()}-V-I) : renversement explicite"
                    )
                return SequenceKind.LITERAL_II_V_I, label, tuple(notes)

            notes = [NOTE_SUBSTITUTION]
            if is_cadential_64(a):
                notes.append("préparation par accord d'attente (I6/4-V-I)")
            elif is_neapolitan(a):
                notes.append("préparation napolitaine (bII6-V-I)")
            elif is_augmented_sixth(a):
                notes.append(f"préparation par sixte augmentée ({a.label()}-V-I)")
            elif a.degree == 4:
                notes.append("préparation par IV (IV-V-I)")
            elif a.degree == 2 and a.alter == -1 and not is_neapolitan(a):
                notes.append(f"préparation par bII non napolitain ({a.label()}-V-I)")
            return SequenceKind.SUBSTITUTED, label, tuple(notes)

        substituted = _tritone_substituted_dominant(a, b, c, key)
        if substituted is not None:
            return substituted

    pair = _unconfirmed_chromatic_pair(chords)
    if pair is not None:
        p, q = pair
        return (
            SequenceKind.UNDETERMINED,
            f"{p.label()}-{q.label()}",
            (
                NOTE_TRITONE_SUBSTITUTED_DOMINANT_UNCONFIRMED,
                f"paire {p.label()}-{q.label()} sans tonique confirmée : "
                "la racine chromatique ne suffit pas à retenir subV7",
            ),
        )
    return SequenceKind.NONE, "", ()


def _nested_preparation(
    chords: Sequence[RomanChord], sequence: SequenceKind, sequence_label: str
) -> NestedPreparation | None:
    """`V/ii -> ii` immédiatement avant la séquence terminale `ii–V–I`.

    Réutilise **telle quelle** la classification de `_terminal_sequence`
    (littérale `ii7`/`iiø7`, substitutions prédominantes et dominante
    substituée tritonique incluses) : aucune règle parallèle. L'accord
    appliqué doit être écrit `V/ii` (ou `V7/ii`) dans le chiffrage ; un
    `vii°/ii` ou un `V` ordinaire n'est jamais promu.
    """
    if sequence is SequenceKind.NONE or len(chords) < 4:
        return None
    ii_index = len(chords) - 3
    applied_index = ii_index - 1
    applied, ii = chords[applied_index], chords[ii_index]
    if ii.degree != 2 or not is_applied_dominant(applied) or not is_secondary_dominant_to(applied, 2):
        return None
    label = f"{applied.label()}-{ii.label()}"
    notes: list[str] = [
        f"préparation imbriquée : {label} (dominante secondaire déclarée, non inférée)"
    ]
    return NestedPreparation(
        applied=applied,
        target_ii=ii,
        applied_index=applied_index,
        target_index=ii_index,
        label=label,
        inner_sequence=sequence,
        inner_sequence_label=sequence_label,
        notes=tuple(notes),
    )


def analyze(key: Key, items: Iterable[RomanChord | str]) -> ProgressionAnalysis:
    """Analyse fonctionnelle d'une suite de chiffrages dans une tonalité."""
    chords = tuple(_as_roman(item, key) for item in items)
    if not chords:
        return ProgressionAnalysis(key, chords, (), (), SequenceKind.NONE, "", ("suite vide",))

    motions = tuple(
        _with_index(classify_motion(chords[i - 1], chords[i]), i) for i in range(1, len(chords))
    )
    cadences = tuple(
        cadence for index in range(1, len(chords)) if (cadence := cadence_at(chords, index)) is not None
    )
    sequence, sequence_label, notes = _terminal_sequence(chords, key)
    nested = _nested_preparation(chords, sequence, sequence_label)
    if nested is not None:
        notes = notes + nested.notes
        if key.mode == "minor":
            notes = notes + (NOTE_NESTED_MINOR,)

    # signalement global : dominante(s) non préparée(s)
    unprepared = [m.label for m in motions if m.kind is MotionKind.TONIC_TO_DOMINANT]
    if unprepared:
        notes = notes + (f"{NOTE_UNPREPARED_V} : {', '.join(unprepared)}",)

    return ProgressionAnalysis(
        key=key,
        chords=chords,
        motions=motions,
        cadences=cadences,
        sequence=sequence,
        sequence_label=sequence_label,
        notes=notes,
        nested_preparation=nested,
    )


# --------------------------------------------------------------------------- #
# Propositions de préparation de V
# --------------------------------------------------------------------------- #


def prepare_v(
    key: Key,
    *,
    target: str = "V",
    neapolitan: bool = True,
    aug6: bool = False,
    seventh: bool = False,
    only: Sequence[str] | None = None,
) -> tuple[PredominantOption, ...]:
    """Propose les pré-dominantes préparant `target`, du plus courant au plus marqué.

    `aug6` ajoute la famille chromatique des sixtes augmentées (It+6, Fr+6,
    Ger+6) ; `only` restreint aux libellés demandés (ex. `("ii6", "N6")`) ;
    une forme inconnue de la tonalité est ignorée plutôt que devinée.
    """
    target_roman = parse_roman(target, key)
    if not describes_dominant(target_roman):
        raise ValueError(f"cible non dominante: {target!r}")

    minor = key.mode == "minor"
    specs: list[tuple[str, str, str, tuple[str, ...]]] = []
    if not minor:
        specs.append(("ii", "diatonic", "pré-dominante usuelle du mode majeur", ()))
        specs.append(("ii6", "diatonic", "ii renversé : basse 4, préparation souple de V", ()))
    else:
        specs.append(("ii°", "diatonic", "supertonique diminuée du mineur", ()))
        specs.append(("ii°6", "diatonic", "ii° renversé : basse de 4e (fa)", ()))
    specs.append(("IV", "diatonic", "sous-dominante : préparation directe et plagale", ()))
    specs.append(("IV6", "diatonic", "IV renversé", ()))
    if minor:
        specs.append(("iv", "diatonic", "sous-dominante mineure (emprunt du relatif)", ()))
        specs.append(("iv6", "diatonic", "iv renversé : base de la demi-cadence phrygienne", ()))
    if neapolitan:
        specs.append(
            (
                "bII6",
                "chromatic",
                "napolitaine : pré-dominante chromatique, usage en 1re inversion",
                (NOTE_NEAPOLITAN_DOUBLING, "b2 (Db) -> sensible par 3e diminuée ou 2e : voir voices"),
            )
        )
    if aug6:
        specs.extend(
            [
                (
                    "It+6",
                    "chromatic",
                    "sixte augmentée italienne : la plus dépouillée",
                    (NOTE_AUG6_RESOLUTION, "doubler 1̂ (la note centrale)"),
                ),
                (
                    "Fr+6",
                    "chromatic",
                    "sixte augmentée française : contient 2̂ (froide, riche)",
                    (NOTE_AUG6_RESOLUTION,),
                ),
                (
                    "Ger+6",
                    "chromatic",
                    "sixte augmentée allemande : vers V exige une conduite fine "
                    "(quintes parallèles b6/b3 si elles restent en quinte) ; vers I6/4 plus sûre",
                    (NOTE_AUG6_RESOLUTION, "b3 peut sauter vers 7 pour éviter les quintes parallèles"),
                ),
            ]
        )
    if seventh:
        if minor:
            specs.append(("iiø7", "diatonic", "supertonique à septième", ()))
            specs.append(("iv7", "diatonic", "iv à septième", ()))
        else:
            specs.append(("ii7", "diatonic", "supertonique à septième (ii7-V)", ()))
            specs.append(("ii6/5", "diatonic", "ii7 renversé", ()))
            specs.append(("IV7", "diatonic", "IV à septième", ()))

    options: list[PredominantOption] = []
    seen: set[str] = set()
    for text, kind, role, voice_notes in specs:
        roman = parse_roman(text, key)
        if only is not None and text not in only and roman.label() not in only:
            continue
        if roman.label() in seen:
            continue
        seen.add(roman.label())
        if function_of(roman) is not HarmonyFunction.PREDOMINANT:
            continue
        options.append(
            PredominantOption(
                roman=roman,
                label=roman.label(),
                kind=kind,
                role=role,
                voice_notes=voice_notes,
                target=target_roman.label(),
            )
        )
    return tuple(options)


__all__ = [
    "Cadence",
    "CadenceKind",
    "Motion",
    "MotionKind",
    "NestedPreparation",
    "NOTE_AUG6_RESOLUTION",
    "NOTE_CADENTIAL_64",
    "NOTE_HALF_OPEN",
    "NOTE_MELODY_TO_CHECK",
    "NOTE_NESTED_MINOR",
    "NOTE_NEAPOLITAN_DOUBLING",
    "NOTE_SUBSTITUTION",
    "NOTE_TRITONE_SUBSTITUTED_DOMINANT",
    "NOTE_TRITONE_SUBSTITUTED_DOMINANT_UNCONFIRMED",
    "NOTE_UNPREPARED_V",
    "PredominantOption",
    "ProgressionAnalysis",
    "SequenceKind",
    "analyze",
    "cadence_at",
    "classify_motion",
    "prepare_v",
]
