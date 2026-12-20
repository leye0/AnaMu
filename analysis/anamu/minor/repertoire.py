"""Confrontation des règles H08 à des lignes attestées du dépôt.

Module pur (sans I/O, sans réseau, sans lecture MIDI/MusicXML à l'exécution) :
les lignes ci-dessous sont des transcriptions de séquences orthographiées
lues dans des sources du dépôt — fiches de cours en français (solfège)
et, pour ET-112, corroborées par la fiche et le MIDI original du cours.
Chaque ligne porte une provenance vérifiable (chemin, localisation,
voix/piste quand identifiable) ; les extraits dont la graphie, la voix
ou la localisation ne sont pas attestées sans ambiguïté sont exclus du
jeu ou marqués ``UNKNOWN`` dans les limites nommées.

Aucune ligne n'est fabriquée et aucune règle n'est modifiée pour faire
concorder un verdict : la fonction de confrontation applique
``track_line``, ``validate_raised_sixth`` et ``variable_degree_report``
tels quels et rapporte inflexions, convention, verdict du VI haussé,
divergences et limites, sans correction.

Sources retenues (vérifiées dans le dépôt, chemins à la racine du dépôt) :

- ``docs/courses/mcgill/MUTH-304.md:244`` — Bach, fugue BWV 855 en mi
  mineur (cadre ``:196``), m. 39 : « mi–sol–si–mi en haut et
  mi–si–sol–mi en bas ».
- ``docs/courses/mcgill/MUTH-251.md:146-154`` — Chopin, Prélude en mi
  mineur op. 28 no 4, main gauche m. 1–5, trois voix lues de bas en haut
  dans le tableau (grave/milieu/haut) ; le texte précise que chaque
  groupe omet les réattaques identiques.
- ``docs/courses/berklee/ET-112.md:22,26`` + ``docs/courses/berklee/ET-112/exemple.mid``
  — flûte en la mineur, six mesures en 6/8 ; sol♯ (MIDI 80) aux mesures
  3 et 6, accord E majeur (mi–sol♯–si). La fiche avertit : « pas
  d'exemple distinct de mineur mélodique ».
- ``docs/courses/berklee/CM-221.md:70`` — atelier « Trois voix, une
  descente » (original AnaMu, pas une transcription de Chopin) : les
  trois descentes nommées et une détente commune en mi mineur à 15 s.
- ``docs/courses/berklee/CP-311.md:82`` — Bach, *L'Art de la fugue*
  Contrapunctus VII m. 1–9 : ténor « ré–la–sol–fa–mi–ré » et basse
  (m. 5) « ré–la–si–do–ré–mi ». Aucune tonique mineure n'est attestée
  dans le passage cité : la confrontation en ré y est une hypothèse
  nommée (limite), pas un centre attesté.

Exclus sans ligne fabriquée : les MusicXML de ``docs/courses/**`` (onze
fichiers, réductions en do majeur, quatre voix SATB, signatures à 0
dièse/bémol — aucune ligne mineure attestée) et les MIDI de
``corpus/**`` (opera/pop : pas de graphie orthographiée dans le dépôt,
voix chantée non identifiable sans ambiguïté à partir du seul fichier).
Ces exclusions sont consignées dans :data:`EXCLUDED_SOURCES`, pas
converties en lignes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .evidence import DistinctivenessState, variable_degree_report
from .lines import ConventionState, LineUsage, track_line

__all__ = [
    "EXCLUDED_SOURCES",
    "REPERTOIRE_LINES",
    "AttestationStatus",
    "ConfrontationEntry",
    "ConfrontationReport",
    "ExcludedSource",
    "RepertoireLine",
    "confront_repertoire",
    "repertoire_report",
]


class AttestationStatus(str, Enum):
    """Statut d'attestation d'une ligne transcrite depuis le dépôt."""

    ATTESTED = "attested"
    #: Tonicité mineure non attestée dans le passage : confrontation en
    #: hypothèse nommée, centre non présenté comme attesté.
    UNKNOWN_TONIC = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class RepertoireLine:
    """Séquence orthographiée transcrite d'une source du dépôt.

    ``notes`` sont des graphies sans octave quand la source n'en donne
    pas (solfège français sans registre) ; la confrontation consigne
    alors la limite ``octave_not_attested`` plutôt que d'en inventer.
    ``tonic`` est la tonique de référence de la confrontation : attestée
    par la source (``ATTESTED``) ou hypothèse nommée (``UNKNOWN_TONIC``).
    """

    line_id: str
    tonic: str
    notes: tuple[str, ...]
    source_path: str
    source_location: str
    voice: str
    course_or_work: str
    attestation: AttestationStatus = AttestationStatus.ATTESTED
    source_note: str = ""
    limits: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.notes:
            raise ValueError(f"ligne vide: {self.line_id}")
        if not self.source_path.startswith(("docs/courses/", "corpus/")):
            raise ValueError(f"provenance hors docs/courses ou corpus: {self.source_path!r}")
        if not self.source_location:
            raise ValueError(f"localisation manquante: {self.line_id}")


@dataclass(frozen=True, slots=True)
class ConfrontationEntry:
    """Résultat sérialisable de la confrontation d'une ligne attestée."""

    line: RepertoireLine
    variable_inflections: tuple[dict[str, object], ...]
    outside_inflections: tuple[dict[str, object], ...]
    convention: ConventionState
    usage: LineUsage | None
    divergences: tuple[str, ...]
    raised_sixth_verdict: DistinctivenessState
    raised_sixth_evidence: dict[str, object]
    whole_line_forms: tuple[str, ...]
    is_classical_melodic: bool
    limits: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "line_id": self.line.line_id,
            "tonic": self.line.tonic,
            "notes": list(self.line.notes),
            "provenance": {
                "path": self.line.source_path,
                "location": self.line.source_location,
                "voice": self.line.voice,
                "course_or_work": self.line.course_or_work,
                "attestation": self.line.attestation.value,
                "source_note": self.line.source_note,
            },
            "variable_inflections": [dict(e) for e in self.variable_inflections],
            "outside_inflections": [dict(e) for e in self.outside_inflections],
            "convention": self.convention.value,
            "usage": self.usage.value if self.usage is not None else None,
            "divergences": list(self.divergences),
            "raised_sixth_verdict": self.raised_sixth_verdict.value,
            "raised_sixth_evidence": dict(self.raised_sixth_evidence),
            "whole_line_forms": list(self.whole_line_forms),
            "is_classical_melodic": self.is_classical_melodic,
            "limits": list(self.limits),
        }


@dataclass(frozen=True, slots=True)
class ConfrontationReport:
    """Rapport sérialisable de confrontation du jeu de lignes attestées."""

    entries: tuple[ConfrontationEntry, ...]
    excluded: tuple[ExcludedSource, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "entries": [e.to_dict() for e in self.entries],
            "excluded_sources": [
                {
                    "path": e.path,
                    "reason": e.reason,
                    "status": e.status,
                }
                for e in self.excluded
            ],
            "entry_count": len(self.entries),
            "excluded_count": len(self.excluded),
        }


# ---------------------------------------------------------------------------
# Jeu de confrontation : transcriptions de lignes attestées du dépôt
# ---------------------------------------------------------------------------

REPERTOIRE_LINES: tuple[RepertoireLine, ...] = (
    RepertoireLine(
        line_id="bwv855-m39-upper",
        tonic="E",
        notes=("E", "G", "B", "E"),
        source_path="docs/courses/mcgill/MUTH-304.md",
        source_location="ligne 244, m. 39 (BWV 855, mi mineur cadre ligne 196)",
        voice="soprano (en haut)",
        course_or_work="Bach, fugue BWV 855 en mi mineur — MUTH-304",
        source_note="« mi–sol–si–mi en haut », quatre attaques initiales synchrones de m. 39.",
        limits=("octave_not_attested",),
    ),
    RepertoireLine(
        line_id="bwv855-m39-lower",
        tonic="E",
        notes=("E", "B", "G", "E"),
        source_path="docs/courses/mcgill/MUTH-304.md",
        source_location="ligne 244, m. 39 (BWV 855, mi mineur cadre ligne 196)",
        voice="partie grave (en bas)",
        course_or_work="Bach, fugue BWV 855 en mi mineur — MUTH-304",
        source_note="« mi–si–sol–mi en bas », mouvement contraire avec la voix supérieure.",
        limits=("octave_not_attested",),
    ),
    RepertoireLine(
        line_id="chopin-e-minor-lh-upper-m1-m5",
        tonic="E",
        notes=("E", "E", "Eb", "Eb", "D", "D", "D", "C#", "C"),
        source_path="docs/courses/mcgill/MUTH-251.md",
        source_location="lignes 146-154, tableau main gauche m. 1–5, voix haute",
        voice="main gauche, voix haute (haut du tableau grave/milieu/haut)",
        course_or_work="Chopin, Prélude en mi mineur op. 28 no 4 — étude AnaMu MUTH-251",
        source_note=(
            "Haut : E (m.1), E puis Eb (m.2), Eb puis D (m.3), D tenu puis C# "
            "(m.4), C (m.5). Le texte précise : chaque groupe omet les réattaques "
            "identiques ; la ligne transcrite garde les changements de hauteur."
        ),
        limits=("octave_not_attested", "repeated_attacks_omitted_in_source"),
    ),
    RepertoireLine(
        line_id="chopin-e-minor-lh-middle-m1-m5",
        tonic="E",
        notes=("B", "A", "A", "A", "A", "G#", "G#", "G", "G", "G", "F#"),
        source_path="docs/courses/mcgill/MUTH-251.md",
        source_location="lignes 146-154, tableau main gauche m. 1–5, voix médiane",
        voice="main gauche, voix médiane (milieu du tableau grave/milieu/haut)",
        course_or_work="Chopin, Prélude en mi mineur op. 28 no 4 — étude AnaMu MUTH-251",
        source_note=(
            "Milieu : B (m.1), A (m.2), A puis G# (m.3), G# puis G (m.4), "
            "G puis F# (m.5). Réattaques identiques omises par la source."
        ),
        limits=("octave_not_attested", "repeated_attacks_omitted_in_source"),
    ),
    RepertoireLine(
        line_id="chopin-e-minor-lh-bass-m1-m5",
        tonic="E",
        notes=("G", "F#", "F", "E", "E"),
        source_path="docs/courses/mcgill/MUTH-251.md",
        source_location="lignes 146-154, tableau main gauche m. 1–5, voix grave",
        voice="main gauche, voix grave (grave du tableau grave/milieu/haut)",
        course_or_work="Chopin, Prélude en mi mineur op. 28 no 4 — étude AnaMu MUTH-251",
        source_note="Grave : G (m.1), F# (m.2), F (m.3), E (m.4, tenu en m.5).",
        limits=("octave_not_attested", "repeated_attacks_omitted_in_source"),
    ),
    RepertoireLine(
        line_id="et112-flute-m3-sixth-measure",
        tonic="A",
        notes=("A", "C", "E", "G#", "E", "C"),
        source_path="docs/courses/berklee/ET-112.md",
        source_location="lignes 22 et 26 ; fichier ET-112/exemple.mid (flûte, canal mélodique)",
        voice="flûte",
        course_or_work="ET-112 Ear Training 2 (Berklee) — MIDI original AnaMu du cours",
        source_note=(
            "Mesures 3 et 6 en 6/8 : A–C–E–G#–E–C (MIDI 69-72-76-80-76-72), "
            "sol♯ sensible sur accord E majeur mi–sol♯–si. La fiche avertit "
            "qu'il n'y a pas d'exemple distinct de mineur mélodique : aucune "
            "sixte haussée n'est présentée comme attestée ici."
        ),
        limits=(),
    ),
    RepertoireLine(
        line_id="cm221-descents-piano-upper",
        tonic="E",
        notes=("E", "Eb", "D"),
        source_path="docs/courses/berklee/CM-221.md",
        source_location="ligne 70, atelier « Trois voix, une descente »",
        voice="piano, ligne intérieure aiguë",
        course_or_work="Atelier original AnaMu CM-221 (pas une transcription de Chopin) — mi mineur à la détente de 15 s",
        source_note="« mi–mi♭–ré » ; atelier original, ni transcription ni style revendiqué.",
        limits=("octave_not_attested",),
    ),
    RepertoireLine(
        line_id="cm221-descents-piano-lower",
        tonic="E",
        notes=("Bb", "A", "G#"),
        source_path="docs/courses/berklee/CM-221.md",
        source_location="ligne 70, atelier « Trois voix, une descente »",
        voice="piano, ligne intérieure grave",
        course_or_work="Atelier original AnaMu CM-221 (pas une transcription de Chopin) — mi mineur à la détente de 15 s",
        source_note="« si♭–la–sol♯ » ; troisième ligne intérieure de l'atelier.",
        limits=("octave_not_attested",),
    ),
    RepertoireLine(
        line_id="cm221-descents-cello",
        tonic="E",
        notes=("F#", "F", "E"),
        source_path="docs/courses/berklee/CM-221.md",
        source_location="ligne 70, atelier « Trois voix, une descente »",
        voice="violoncelle",
        course_or_work="Atelier original AnaMu CM-221 (pas une transcription de Chopin) — mi mineur à la détente de 15 s",
        source_note="« fa♯–fa–mi » descending cello line of the workshop.",
        limits=("octave_not_attested",),
    ),
    RepertoireLine(
        line_id="contrapunctus-vii-tenor-m1",
        tonic="D",
        notes=("D", "A", "G", "F", "E", "D"),
        source_path="docs/courses/berklee/CP-311.md",
        source_location="ligne 82, Contrapunctus VII m. 1–9, ténor en ouverture",
        voice="ténor",
        course_or_work="Bach, L'Art de la fugue BWV 1080, Contrapunctus VII — cas CP-311",
        attestation=AttestationStatus.UNKNOWN_TONIC,
        source_note=(
            "« ré–la–sol–fa–mi–ré ». Le passage cité n'atteste pas de centre "
            "mineur en ré : confrontation en D sous hypothèse nommée "
            "UNKNOWN, pas comme tonique attestée."
        ),
        limits=("octave_not_attested", "tonic_not_attested_in_cited_passage"),
    ),
    RepertoireLine(
        line_id="contrapunctus-vii-bass-m5",
        tonic="D",
        notes=("D", "A", "B", "C", "D", "E"),
        source_path="docs/courses/berklee/CP-311.md",
        source_location="ligne 82, Contrapunctus VII m. 5, basse",
        voice="basse (contour contraire, valeurs allongées)",
        course_or_work="Bach, L'Art de la fugue BWV 1080, Contrapunctus VII — cas CP-311",
        attestation=AttestationStatus.UNKNOWN_TONIC,
        source_note=(
            "« ré–la–si–do–ré–mi » à m. 5. Centre mineur en ré non attesté "
            "dans le passage cité : confrontation en D sous hypothèse "
            "nommée UNKNOWN."
        ),
        limits=("octave_not_attested", "tonic_not_attested_in_cited_passage"),
    ),
)


@dataclass(frozen=True, slots=True)
class ExcludedSource:
    """Source du dépôt examinée et exclue faute d'attestation sans ambiguïté."""

    path: str
    reason: str
    status: str = "UNKNOWN"


#: Sources examinées et volontairement exclues : aucune ligne n'en est
#: tirée, aucune graphie n'est fabriquée à partir d'un numéro MIDI seul.
EXCLUDED_SOURCES: tuple[ExcludedSource, ...] = (
    ExcludedSource(
        path="docs/courses/**/*.musicxml",
        reason=(
            "Onze partitions du dépôt : réductions à quatre voix en do "
            "(signature 0), aucune ligne mineure attestée ; les parties "
            "percussion/batterie n'ont pas de hauteur mélodique."
        ),
    ),
    ExcludedSource(
        path="corpus/**/*.mid",
        reason=(
            "MIDI d'opéra/pop du corpus : classes de hauteurs seulement, "
            "graphie orthographiée absente du dépôt et voix chantée non "
            "identifiable sans ambiguïté depuis le seul fichier."
        ),
    ),
    ExcludedSource(
        path="docs/courses/berklee/ET-112.md",
        reason=(
            "Fiche ET-112 ligne 26 : « pas d'exemple distinct de mineur "
            "mélodique » — la sixte haussée n'y est pas attestée et n'est "
            "donc pas transcrite comme ligne mélodique."
        ),
    ),
)


def _entry_for(line: RepertoireLine) -> ConfrontationEntry:
    report = variable_degree_report(line.notes, line.tonic)
    analysis = report.analysis
    evidence = report.raised_sixth

    variable_inflections = tuple(
        {
            "position": e.position,
            "pitch": e.pitch.name,
            "label": e.label,
            "degree": e.inflection.degree,
            "inflection": e.inflection.inflection.value,
            "explaining_forms": [f.value for f in e.explaining_forms],
        }
        for e in analysis.variable_events
    )
    outside_inflections = tuple(e.summary() for e in analysis.outside_events)

    limits = list(line.limits)
    if line.attestation is AttestationStatus.UNKNOWN_TONIC:
        limits.append("tonic_UNKNOWN_not_attested")
    if analysis.ambiguous_steps:
        limits.append("ambiguous_tritone_step_without_octave")
    if any(step.note.octave is None for step in analysis.steps):
        if "octave_not_attested" not in limits:
            limits.append("octave_not_attested")
    if not analysis.variable_events:
        limits.append("no_variable_degrees_in_transcribed_span")

    return ConfrontationEntry(
        line=line,
        variable_inflections=variable_inflections,
        outside_inflections=outside_inflections,
        convention=analysis.convention,
        usage=analysis.usage,
        divergences=analysis.divergences,
        raised_sixth_verdict=evidence.state,
        raised_sixth_evidence=evidence.summary(),
        whole_line_forms=tuple(f.value for f in analysis.whole_line_forms),
        is_classical_melodic=analysis.is_classical_melodic,
        limits=tuple(dict.fromkeys(limits)),
    )


def confront_repertoire(
    lines: tuple[RepertoireLine, ...] = REPERTOIRE_LINES,
) -> ConfrontationReport:
    """Applique les règles H08 existantes à chaque ligne attestée.

    Aucune correction : divergences, explications concurrentes du VI
    haussé et limites sont rapportées telles quelles. Les lignes dont
    la tonique mineure n'est pas attestée dans le passage cité restent
    dans le jeu avec ``attestation = UNKNOWN`` et leur limite nommée.
    """
    return ConfrontationReport(
        entries=tuple(_entry_for(line) for line in lines),
        excluded=EXCLUDED_SOURCES,
    )


def repertoire_report() -> dict[str, object]:
    """Rapport sérialisable complet du jeu de confrontation."""
    return confront_repertoire().to_dict()
