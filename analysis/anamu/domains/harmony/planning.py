"""Plans de cadence, propositions de réalisation et arrivées évitées volontaires.

Le même savoir que `cadences.py` sert la construction : un plan décrit la
cadence voulue, les propositions produisent des suites d'accords candidates,
et l'évaluation recontrôle le réel par les mêmes règles que l'analyse.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from anamu.domains.harmony.cadences import (
    CadenceKind,
    CadenceSubtype,
    CadenceVerdict,
    classify_cadence,
    is_cadential_six_four,
    is_dominant_function,
    is_tonic,
)
from anamu.domains.harmony.chords import (
    ChordQuality,
    TonalChord,
    format_roman,
    parse_roman,
)
from anamu.domains.harmony.tonal import Degree, Key, Mode
from anamu.harmony.chords import Quality as GuideQuality
from anamu.harmony.guides import resolve_guides, tritone_substitute


@dataclass(frozen=True, slots=True)
class CadencePlan:
    """Intention de cadence : type voulu, tonalité, contraintes locales.

    `subtype` sélectionne un geste précis (emprunté, napolitain, mixolydien,
    éolien...) quand plusieurs gestes partagent le même `kind`.
    """

    kind: CadenceKind
    key: Key
    soprano_at_arrival: Degree | None = None
    strict: bool = False
    allow_cadential_six_four: bool = True
    subtype: CadenceSubtype | None = None
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "kind": self.kind.value,
            "key": self.key.to_dict(),
            "strict": self.strict,
            "allow_cadential_six_four": self.allow_cadential_six_four,
            "label": self.label,
        }
        if self.soprano_at_arrival is not None:
            data["soprano_at_arrival"] = self.soprano_at_arrival.to_dict()
        if self.subtype is not None:
            data["subtype"] = self.subtype.value
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CadencePlan:
        soprano = data.get("soprano_at_arrival")
        subtype = data.get("subtype")
        return cls(
            kind=CadenceKind(str(data["kind"])),
            key=Key.from_dict(data["key"]),
            soprano_at_arrival=Degree.from_dict(soprano) if soprano else None,
            strict=bool(data.get("strict", False)),
            allow_cadential_six_four=bool(data.get("allow_cadential_six_four", True)),
            subtype=CadenceSubtype(str(subtype)) if subtype else None,
            label=str(data.get("label", "")),
        )


@dataclass(frozen=True, slots=True)
class CadenceRealization:
    """Suite d'accords candidate pour un plan, avec verdict recalculé."""

    chords: tuple[TonalChord, ...]
    verdict: CadenceVerdict
    notes: tuple[str, ...] = ()

    def symbols(self) -> tuple[str, ...]:
        return tuple(format_roman(c) for c in self.chords)

    def to_dict(self) -> dict[str, Any]:
        return {
            "chords": [c.to_dict() for c in self.chords],
            "verdict": self.verdict.to_dict(),
            "notes": list(self.notes),
        }


@dataclass(frozen=True, slots=True)
class CadenceIssue:
    """Écart entre plan et réalisation."""

    code: str
    severity: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "severity": self.severity, "message": self.message}


@dataclass(frozen=True, slots=True)
class EvasionOption:
    """Façon d'éviter une arrivée prévue tout en restant lisible."""

    chords: tuple[TonalChord, ...]
    verdict: CadenceVerdict
    strategy: str
    notes: tuple[str, ...] = ()

    def symbols(self) -> tuple[str, ...]:
        return tuple(format_roman(c) for c in self.chords)

    def to_dict(self) -> dict[str, Any]:
        return {
            "chords": [c.to_dict() for c in self.chords],
            "verdict": self.verdict.to_dict(),
            "strategy": self.strategy,
            "notes": list(self.notes),
        }


def _deg(n: int, alteration: int = 0) -> Degree:
    return Degree(n, alteration)


def _chorus(key: Key, *symbols: str, soprano: Sequence[Degree | None] = ()) -> tuple[TonalChord, ...]:
    chords: list[TonalChord] = []
    for idx, symbol in enumerate(symbols):
        chord = parse_roman(symbol, key)
        if idx < len(soprano) and soprano[idx] is not None:
            chord = chord.with_soprano(soprano[idx])  # type: ignore[arg-type]
        chords.append(chord)
    return tuple(chords)


def _tonic_quality(key: Key) -> str:
    return "i" if key.mode is Mode.MINOR else "I"


def _subdominant_symbol(key: Key) -> str:
    return "iv" if key.mode is Mode.MINOR else "IV"


def _templates_for(
    plan: CadencePlan,
) -> list[tuple[tuple[str, ...], tuple[Degree | None, ...], str, CadenceSubtype]]:
    """Gabarits (symboles, sopranos, note, sous-type) selon le geste voulu.

    Les gestes empruntés (plagale mixture, phrygienne mixture, napolitaine,
    mixolydienne, éolienne) sont proposés dans les modes qui les accueillent ;
    `plan.subtype` peut restreindre la sélection à un geste précis.
    """
    tonic = _tonic_quality(plan.key)
    subdom = _subdominant_symbol(plan.key)
    one = _deg(1)
    three = _deg(3)
    five = _deg(5)
    wanted = plan.subtype
    templates: list[
        tuple[tuple[str, ...], tuple[Degree | None, ...], str, CadenceSubtype]
    ] = []

    def keep(gesture: CadenceSubtype) -> bool:
        return wanted is None or wanted is gesture

    if plan.kind is CadenceKind.PERFECT_AUTHENTIC:
        if keep(CadenceSubtype.ROOT_SOPRANO_ONE):
            templates.append(
                (("V", tonic), (None, one), "authentique parfaite basique", CadenceSubtype.ROOT_SOPRANO_ONE)
            )
            templates.append(
                (("V7", tonic), (None, one), "septieme de dominante", CadenceSubtype.ROOT_SOPRANO_ONE)
            )
        if plan.allow_cadential_six_four and keep(CadenceSubtype.CADENTIAL_SIX_FOUR):
            templates.append(
                (
                    ("I64", "V", tonic),
                    (None, None, one),
                    "quarte-et-sixte cadentielle",
                    CadenceSubtype.CADENTIAL_SIX_FOUR,
                )
            )
    elif plan.kind is CadenceKind.IMPERFECT_AUTHENTIC:
        if keep(CadenceSubtype.SOPRANO_THIRD):
            templates.append(
                (("V", tonic), (None, three), "soprano sur tierce", CadenceSubtype.SOPRANO_THIRD)
            )
        if keep(CadenceSubtype.SOPRANO_FIFTH):
            templates.append(
                (("V", tonic), (None, five), "soprano sur quinte", CadenceSubtype.SOPRANO_FIFTH)
            )
        if keep(CadenceSubtype.INVERTED_TONIC):
            templates.append(
                (
                    ("V", f"{tonic}6"),
                    (None, five),
                    "tonique renversee",
                    CadenceSubtype.INVERTED_TONIC,
                )
            )
        if plan.key.mode is Mode.MINOR and keep(CadenceSubtype.AEOLIAN_V):
            templates.append(
                (
                    ("v", tonic),
                    (None, None),
                    "cadence éolienne (dominante mineure sans sensible)",
                    CadenceSubtype.AEOLIAN_V,
                )
            )
    elif plan.kind is CadenceKind.HALF:
        if keep(CadenceSubtype.NOT_APPLICABLE):
            templates.append((("I", "V"), (None, None), "demi-cadence basique", CadenceSubtype.NOT_APPLICABLE))
            templates.append(
                (
                    ("V/V", "V"),
                    (None, None),
                    "demi-cadence avec dominante appliquée",
                    CadenceSubtype.NOT_APPLICABLE,
                )
            )
            templates.append(
                (
                    ("V/V/V", "V/V"),
                    (None, None),
                    "demi-cadence appliquée en chaîne",
                    CadenceSubtype.NOT_APPLICABLE,
                )
            )
    elif plan.kind is CadenceKind.PHRYGIAN_HALF:
        if plan.key.mode is Mode.MINOR and keep(CadenceSubtype.PHRYGIAN_IV6):
            templates.append(
                (("iv6", "V"), (None, None), "demi-cadence phrygienne", CadenceSubtype.PHRYGIAN_IV6)
            )
        if plan.key.mode is Mode.MAJOR and keep(CadenceSubtype.MIXTURE_PHRYGIAN_IV6):
            templates.append(
                (
                    ("iv6", "V"),
                    (None, None),
                    "demi-cadence phrygienne empruntée (mixture)",
                    CadenceSubtype.MIXTURE_PHRYGIAN_IV6,
                )
            )
        if keep(CadenceSubtype.NAPOLITAN_BII6):
            templates.append(
                (
                    ("bII6", "V"),
                    (None, None),
                    "phrygienne napolitaine (bII6)",
                    CadenceSubtype.NAPOLITAN_BII6,
                )
            )
    elif plan.kind is CadenceKind.DECEPTIVE:
        if keep(CadenceSubtype.DECEPTIVE_TO_VI):
            templates.append((("V", "vi"), (None, None), "rompue vers vi", CadenceSubtype.DECEPTIVE_TO_VI))
            templates.append(
                (("V7", "vi"), (None, None), "rompue avec septieme", CadenceSubtype.DECEPTIVE_TO_VI)
            )
    elif plan.kind is CadenceKind.PLAGAL:
        if keep(CadenceSubtype.NOT_APPLICABLE):
            templates.append(
                ((subdom, tonic), (None, None), "plagale directe", CadenceSubtype.NOT_APPLICABLE)
            )
        if plan.key.mode is Mode.MAJOR and keep(CadenceSubtype.MIXTURE_PLAGAL_IV):
            templates.append(
                (
                    ("iv", tonic),
                    (None, None),
                    "plagale empruntée (mixture)",
                    CadenceSubtype.MIXTURE_PLAGAL_IV,
                )
            )
        if keep(CadenceSubtype.MIXOLYDIAN_BVII):
            templates.append(
                (
                    ("bVII", tonic),
                    (None, None),
                    "cadence mixolydienne sur sous-tonique",
                    CadenceSubtype.MIXOLYDIAN_BVII,
                )
            )
    elif plan.kind is CadenceKind.AVOIDED:
        if keep(CadenceSubtype.UNRESOLVED_DOMINANT):
            templates.append(
                (
                    ("V", "V/V"),
                    (None, None),
                    "dominante prolongee par applique",
                    CadenceSubtype.UNRESOLVED_DOMINANT,
                )
            )
            templates.append(
                (
                    ("V", "ii"),
                    (None, None),
                    "retour vers la sous-dominante",
                    CadenceSubtype.UNRESOLVED_DOMINANT,
                )
            )
            templates.append(
                (
                    ("V/V", "V/V/V"),
                    (None, None),
                    "prolongation par dominante appliquée en chaîne",
                    CadenceSubtype.UNRESOLVED_DOMINANT,
                )
            )
            templates.append(
                (
                    ("V/V/V", "V"),
                    (None, None),
                    "évasion par saut d'objectif en chaîne",
                    CadenceSubtype.UNRESOLVED_DOMINANT,
                )
            )
    elif plan.kind is CadenceKind.ELIDED and keep(CadenceSubtype.ELIDED_ARRIVAL):
        templates.append(
            (("V", tonic), (None, one), "tonique elidee", CadenceSubtype.ELIDED_ARRIVAL)
        )
    return templates


def propose_realizations(plan: CadencePlan) -> tuple[CadenceRealization, ...]:
    """Propose des réalisations paramétrées du plan, évaluées par la règle d'analyse."""
    out: list[CadenceRealization] = []
    for symbols, sopranos, note, _gesture in _templates_for(plan):
        try:
            chords = _chorus(plan.key, *symbols, soprano=sopranos)
        except ValueError:
            continue
        if plan.soprano_at_arrival is not None and len(chords) >= 1:
            last = chords[-1]
            if last.soprano != plan.soprano_at_arrival:
                chords = chords[:-1] + (last.with_soprano(plan.soprano_at_arrival),)
        preceded_64 = len(chords) >= 3 and is_cadential_six_four(chords[-3])
        elided = plan.kind is CadenceKind.ELIDED
        verdict = classify_cadence(
            chords[-2],
            chords[-1],
            plan.key,
            elided=elided,
            preceded_by_cadential_six_four=preceded_64,
        )
        if plan.strict:
            if verdict.kind is not plan.kind:
                continue
            if plan.subtype is not None and verdict.subtype is not plan.subtype:
                continue
        out.append(CadenceRealization(chords=chords, verdict=verdict, notes=(note,)))
        if _is_dominant_seventh_template(symbols, len(chords)):
            substituted = _substituted_realization(plan, chords, note)
            if substituted is not None:
                out.append(substituted)
    return tuple(out)


def _is_dominant_seventh_template(
    symbols: Sequence[str], n_chords: int
) -> bool:
    return n_chords >= 2 and symbols[-2] in ("V7", "V65", "V43", "V42")


def _substituted_realization(
    plan: CadencePlan,
    chords: tuple[TonalChord, ...],
    note: str,
) -> CadenceRealization | None:
    """Variante subV d'une réalisation ordinaire à dominante à septième.

    La dominante penultième (V7) est remplacée par son substitut tritonique
    (bII7 en note romaine) : même triton de notes-guides (rôles permutés),
    racine à un triton, basse qui descend d'un demi-ton vers la tonique
    (bII7 -> I, racine 1 en Do). Le substitut est représenté comme dominante
    appliquée résolue sur la tonique (`applied_to` = degré 1), de sorte que
    `classify_cadence` et `evaluate_realization` le jugent par les mêmes
    règles que la variante ordinaire, sans remplacement silencieux : les deux
    réalisations coexistent comme options explicites du même plan.

    Les qualités sans triton de guides (triades, MAJ7, MIN7, HALFDIM7, DIM7)
    ne produisent aucun substitut : `tritone_substitute` renvoie `None` et la
    variante n'est pas inventée. L'arrivée est la tonique du plan, soprano
    héritée de la réalisation ordinaire (degré 1 pour une parfaite).
    """
    dom = chords[-2]
    final = chords[-1]
    if dom.quality is not ChordQuality.DOMINANT_SEVENTH:
        return None
    if not is_tonic(final, plan.key):
        return None
    source_root_pc = plan.key.degree_pc(dom.degree)
    sub = tritone_substitute(source_root_pc, GuideQuality.DOM7)
    if sub is None:
        return None
    # racine du substitut en notation romaine : un demi-ton au-dessus de la
    # tonique, soit bII (Db7 en Do), à un triton de la fondamentale de V7 ;
    # la cible appliquée est la tonique du plan. Le degré est déduit de la
    # racine du substitut fournie par `tritone_substitute`.
    sub_root_degree = Degree(2, -1)
    if plan.key.degree_pc(sub_root_degree) != sub.substitute_root_pc:
        sub_root_degree = plan.key.degree_from_pc(sub.substitute_root_pc)
    sub_chord = TonalChord(
        degree=sub_root_degree,
        quality=ChordQuality.DOMINANT_SEVENTH,
        applied_to=Degree(1),
        applied_chain=(Degree(1),),
    )
    if sub_chord.soprano is not None:
        sub_chord = replace(sub_chord, soprano=dom.soprano)
    preceded_64 = len(chords) >= 3 and is_cadential_six_four(chords[-3])
    preceded = chords[:-2] + (sub_chord, final) if len(chords) >= 2 else chords
    verdict = classify_cadence(
        preceded[-2],
        preceded[-1],
        plan.key,
        elided=plan.kind is CadenceKind.ELIDED,
        preceded_by_cadential_six_four=preceded_64,
    )
    # contrôle par le même évaluateur que la réalisation ordinaire
    issues = evaluate_realization(plan, preceded)
    if issues:
        return None
    # résolution des guides du substitut vers la tonique : les rôles sont
    # permutés par rapport à la dominante ordinaire — la septième du substitut
    # (même classe que la tierce de V7) monte à la fondamentale, sa tierce
    # (même classe que la septième de V7) descend à la tierce de la cible. Le
    # triton partagé se résout donc toujours vers l'intérieur.
    target_quality = (
        GuideQuality.MIN if plan.key.mode is Mode.MINOR else GuideQuality.MAJ
    )
    resolution = resolve_guides(
        sub.source_guides, plan.key.tonic_pc, target_quality
    )
    guide_note = (
        f"{format_roman(sub_chord)}: guides {sorted(sub.shared_guide_pcs)} "
        f"(septieme->{resolution.third_to}, tierce->{resolution.seventh_to}, "
        f"{resolution.motion.value}) vers {format_roman(final)}; "
        f"basse chromatique -1 vers la tonique"
    )
    return CadenceRealization(
        chords=preceded,
        verdict=verdict,
        notes=(
            f"substitution tritonique de {format_roman(dom)}",
            note,
        )
        + (guide_note,),
    )


def with_locked_soprano(
    plan: CadencePlan,
    realization: CadenceRealization,
    locked_degrees: Sequence[Degree],
) -> CadenceRealization:
    """Reclasse une réalisation sous degrés de soprano verrouillés explicites.

    Les degrés verrouillés remplacent les sopranos de gabarit accord par
    accord (même longueur exigée), puis le verdict est **recalculé** par
    `classify_cadence` — le même opérateur que `propose_realizations` et
    `evaluate_realization`, aucune seconde règle de cadence. L'élision suit
    le type du plan et la quarte-et-sixte cadentielle précédant le couple
    final est redétectée sur les accords verrouillés, comme dans
    `propose_realizations`. Les notes de gabarit sont conservées.
    """
    if len(locked_degrees) != len(realization.chords):
        raise ValueError(
            f"sopranos verrouillées ({len(locked_degrees)}) et accords "
            f"({len(realization.chords)}) de longueurs différentes"
        )
    if len(realization.chords) < 2:
        raise ValueError("il faut au moins deux accords pour juger une cadence")
    chords = tuple(
        chord.with_soprano(degree)
        for chord, degree in zip(realization.chords, locked_degrees)
    )
    preceded_64 = len(chords) >= 3 and is_cadential_six_four(chords[-3])
    verdict = classify_cadence(
        chords[-2],
        chords[-1],
        plan.key,
        elided=plan.kind is CadenceKind.ELIDED,
        preceded_by_cadential_six_four=preceded_64,
    )
    return CadenceRealization(chords=chords, verdict=verdict, notes=realization.notes)


def evaluate_realization(
    plan: CadencePlan, chords: Sequence[TonalChord]
) -> tuple[CadenceIssue, ...]:
    """Contrôle une réalisation contre le plan et les règles de cadence."""
    issues: list[CadenceIssue] = []
    if len(chords) < 2:
        issues.append(
            CadenceIssue(
                code="too_short",
                severity="error",
                message="il faut au moins deux accords pour juger une cadence",
            )
        )
        return tuple(issues)

    preceded_64 = len(chords) >= 3 and is_cadential_six_four(chords[-3])
    elided = plan.kind is CadenceKind.ELIDED
    verdict = classify_cadence(
        chords[-2],
        chords[-1],
        plan.key,
        elided=elided,
        preceded_by_cadential_six_four=preceded_64,
    )
    if verdict.kind is not plan.kind:
        severity = "error" if plan.strict else "warning"
        issues.append(
            CadenceIssue(
                code="kind_mismatch",
                severity=severity,
                message=(
                    f"cadence obtenue {verdict.kind.value}, "
                    f"plan {plan.kind.value} ({verdict.reason})"
                ),
            )
        )
    if plan.subtype is not None and verdict.subtype is not plan.subtype:
        severity = "error" if plan.strict else "warning"
        issues.append(
            CadenceIssue(
                code="subtype_mismatch",
                severity=severity,
                message=(
                    f"sous-type obtenu {verdict.subtype.value}, "
                    f"plan {plan.subtype.value} ({verdict.reason})"
                ),
            )
        )
    if plan.soprano_at_arrival is not None:
        last = chords[-1]
        if last.soprano is None:
            issues.append(
                CadenceIssue(
                    code="soprano_unknown",
                    severity="warning",
                    message="soprano d'arrivée non renseigné",
                )
            )
        elif last.soprano != plan.soprano_at_arrival:
            issues.append(
                CadenceIssue(
                    code="soprano_mismatch",
                    severity="error",
                    message=(
                        f"soprano d'arrivée {last.soprano} "
                        f"au lieu de {plan.soprano_at_arrival}"
                    ),
                )
            )
    final = chords[-1]
    if plan.kind in (
        CadenceKind.PERFECT_AUTHENTIC,
        CadenceKind.IMPERFECT_AUTHENTIC,
    ) and is_dominant_function(final, plan.key):
        issues.append(
            CadenceIssue(
                code="unresolved_dominant",
                severity="error",
                message="la cadence authentique s'arrête sur une dominante",
            )
        )
    if plan.kind is CadenceKind.PERFECT_AUTHENTIC and int(final.inversion) != 0:
        issues.append(
            CadenceIssue(
                code="inverted_tonic",
                severity="error",
                message="la cadence parfaite exige la tonique fondamentale",
            )
        )
    return tuple(issues)


def propose_evasions(
    key: Key,
    *,
    target: CadenceKind = CadenceKind.PERFECT_AUTHENTIC,
    note: str = "",
) -> tuple[EvasionOption, ...]:
    """Propose des façons d'éviter une arrivée prévue (rompue, prolongée, élidée)."""
    options: list[EvasionOption] = []
    deceptive = propose_realizations(CadencePlan(kind=CadenceKind.DECEPTIVE, key=key))
    for real in deceptive:
        options.append(
            EvasionOption(
                chords=real.chords,
                verdict=real.verdict,
                strategy="substitution_rompue",
                notes=real.notes + (note,) if note else real.notes,
            )
        )
    avoided = propose_realizations(CadencePlan(kind=CadenceKind.AVOIDED, key=key))
    for real in avoided:
        options.append(
            EvasionOption(
                chords=real.chords,
                verdict=real.verdict,
                strategy="prolongation_ou_derivation",
                notes=real.notes + (note,) if note else real.notes,
            )
        )
    elided = propose_realizations(CadencePlan(kind=CadenceKind.ELIDED, key=key))
    for real in elided:
        options.append(
            EvasionOption(
                chords=real.chords,
                verdict=real.verdict,
                strategy="elision",
                notes=real.notes + (note,) if note else real.notes,
            )
        )
    return tuple(options)


def propose_closing_extension(
    existing: Sequence[TonalChord],
    plan: CadencePlan,
) -> tuple[CadenceRealization, ...]:
    """Prolonge une progression existante par une clôture conforme au plan.

    Les accords déjà présents sont conservés en tête ; le verdict porte sur
    la cadence ajoutée, recalculée par les règles d'analyse.
    """
    out: list[CadenceRealization] = []
    base = tuple(existing)
    for real in propose_realizations(plan):
        full = base + real.chords
        notes = real.notes + (f"extension d'une progression de {len(base)} accord(s)",)
        out.append(CadenceRealization(chords=full, verdict=real.verdict, notes=notes))
    return tuple(out)


_ARRIVAL_TONES: dict[CadenceKind, frozenset[int]] = {
    CadenceKind.PERFECT_AUTHENTIC: frozenset({1}),
    CadenceKind.IMPERFECT_AUTHENTIC: frozenset({1, 3, 5}),
    CadenceKind.PLAGAL: frozenset({1, 3, 5}),
    CadenceKind.DECEPTIVE: frozenset({6, 1, 3}),
    CadenceKind.HALF: frozenset({5, 7, 2}),
    CadenceKind.PHRYGIAN_HALF: frozenset({5, 7, 2}),
    CadenceKind.AVOIDED: frozenset(range(1, 8)),
    CadenceKind.ELIDED: frozenset(range(1, 8)),
}

_FALLBACK_ORDER: tuple[CadenceKind, ...] = (
    CadenceKind.PERFECT_AUTHENTIC,
    CadenceKind.IMPERFECT_AUTHENTIC,
    CadenceKind.PLAGAL,
    CadenceKind.DECEPTIVE,
    CadenceKind.HALF,
)


def check_arrival_melody(plan: CadencePlan, melody: Degree) -> tuple[CadenceIssue, ...]:
    """Vérifie qu'une fin mélodique verrouillée permet la cadence du plan.

    Scénario directeur d'ARCHITECTURE.md : la mélodie réelle empêche la
    cadence envisagée ; l'écart est retourné pour déclencher une révision
    ascendante au lieu d'échouer silencieusement.
    """
    issues: list[CadenceIssue] = []
    allowed = _ARRIVAL_TONES.get(plan.kind)
    if allowed is not None and melody.number not in allowed:
        issues.append(
            CadenceIssue(
                code="melody_blocks_cadence",
                severity="error",
                message=(
                    f"le soprano verrouille sur {melody} n'appartient pas a "
                    f"l'accord d'arrivee pour {plan.kind.value}"
                ),
            )
        )
    if plan.soprano_at_arrival is not None and plan.soprano_at_arrival != melody:
        issues.append(
            CadenceIssue(
                code="soprano_mismatch",
                severity="error",
                message=(
                    f"soprano verrouille {melody} au lieu du plan "
                    f"{plan.soprano_at_arrival}"
                ),
            )
        )
    return tuple(issues)


def propose_compatible_plans(
    plan: CadencePlan, melody: Degree
) -> tuple[CadencePlan, ...]:
    """Alternatives de cadence compatibles avec une fin mélodique verrouillée.

    Retourne les plans les plus forts d'abord ; vide si aucune cadence du
    vocabulaire n'accueille cette note.
    """
    out: list[CadencePlan] = []
    for kind in _FALLBACK_ORDER:
        if kind is plan.kind:
            continue
        allowed = _ARRIVAL_TONES.get(kind, frozenset())
        if melody.number in allowed:
            out.append(
                CadencePlan(
                    kind=kind,
                    key=plan.key,
                    soprano_at_arrival=melody,
                    strict=plan.strict,
                    allow_cadential_six_four=plan.allow_cadential_six_four,
                    label=f"{plan.label} -> alternative {kind.value}".strip(),
                )
            )
    return tuple(out)
