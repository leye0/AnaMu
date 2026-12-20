"""Parcours exécutable H13 — substitutions tritoniques et notes-guides.

`python -m anamu.harmony.guides_example [--json] [<fichier.mid>]`

Sur le patron de `aug6_example` : pour do majeur et la mineur, démonstrations
de la substitution V7 -> subV7, de la coquille sans racine (`read_guide_tones`),
des graphies (B/Cb en do majeur, G#/Ab en la mineur), des résolutions
concurrentes énumérées, du contraste avec les sixtes augmentées (+6) hors des
guides, de la reconnaissance ii-subV7-I dans `progression`, et de la variante
subV proposée en composition par `planning`. Rapport sérialisable, rendu
déterministe.

Témoin réel (patron `augmented_midi`) : le MIDI pédagogique HR-211 existant
(`docs/courses/berklee/HR-211/substitution-deux-notes-guides.mid`) est lu par le
lecteur existant (`anamu_analysis.midi_io.read_midi`), converti en événements
sixfour (`notes_to_sixfour_events`), tranché aux attaques (`build_slices`) ;
les fenêtres de substitution sont les paires de dominantes à septième
consécutives dans la suite des tranches lues dont les racines sont distantes
d'un triton. Aucune fenêtre n'est inventée : un fichier illisible rend le
statut `unreadable`, un fichier sans substitution le statut
`no_tritone_substitution`, collections lues conservées dans les deux cas.
Pour le fichier HR-211 canonique, les hauteurs lues sont confrontées aux
valeurs de la partition existante (classes communes {5, 11}, hauteurs 59 et
65 constantes entre G7 et Db7, 43/50 remplacées par 49/56) : tout écart est
listé dans `deviations`, jamais corrigé.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from anamu.harmony.augmented_midi import notes_to_sixfour_events
from anamu.harmony.chords import Quality
from anamu.harmony.guides import (
    compare_guide_spellings,
    confront_aug6_and_tritone_substitute,
    enumerate_guide_resolutions,
    guide_tones,
    read_guide_tones,
    spell_guide_resolution,
    spell_tritone_substitution,
    tritone_substitute,
)
from anamu.harmony.pitch import Key, pc
from anamu.sixfour.events import build_slices

#: tonalités contrastées du parcours (majeur / mineur)
KEYS: tuple[str, ...] = ("C", "Am")

#: témoin MIDI pédagogique existant (aucun nouveau fichier MIDI produit)
DEFAULT_WITNESS_PATH = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "courses"
    / "berklee"
    / "HR-211"
    / "substitution-deux-notes-guides.mid"
)

#: valeurs de la partition HR-211 existante (confrontation du témoin canonique)
HR211_EXPECTED: dict[str, object] = {
    "shared_guide_pcs": [5, 11],
    "constant_guide_midis": [59, 65],
    "replaced_source_midis": [43, 50],
    "replaced_substitute_midis": [49, 56],
}


class GuideMidiStatus(str, Enum):
    """Issue de la lecture du témoin MIDI (jamais de fenêtre inventée)."""

    OK = "ok"
    NO_NOTES = "no_notes"
    NO_TRITONE_SUBSTITUTION = "no_tritone_substitution"
    UNREADABLE = "unreadable"


@dataclass(frozen=True, slots=True)
class GuideSubstitutionWindow:
    """Paire lue de dominantes à septième à racines distantes d'un triton.

    `shared_guide_pcs` sont les classes communes des deux tranches ;
    `constant_guide_midis` les hauteurs des guides présentes inchangées des
    deux côtés ; `replaced_*_midis` les hauteurs propres à chaque tranche.
    `deviations` liste tout écart à la théorie du substitut (et, pour le
    fichier HR-211 canonique, à la partition) — jamais corrigé.
    """

    source_slice_index: int
    substitute_slice_index: int
    source_onset: str
    substitute_onset: str
    source_root_pc: int
    substitute_root_pc: int
    source_pcs: tuple[int, ...]
    substitute_pcs: tuple[int, ...]
    source_midis: tuple[int, ...]
    substitute_midis: tuple[int, ...]
    shared_guide_pcs: tuple[int, ...]
    constant_guide_midis: tuple[int, ...]
    replaced_source_midis: tuple[int, ...]
    replaced_substitute_midis: tuple[int, ...]
    target_root_pc: int
    next_slice: dict[str, object] | None = None
    deviations: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "source_slice_index": self.source_slice_index,
            "substitute_slice_index": self.substitute_slice_index,
            "source_onset": self.source_onset,
            "substitute_onset": self.substitute_onset,
            "source_root_pc": self.source_root_pc,
            "substitute_root_pc": self.substitute_root_pc,
            "source_pcs": list(self.source_pcs),
            "substitute_pcs": list(self.substitute_pcs),
            "source_midis": list(self.source_midis),
            "substitute_midis": list(self.substitute_midis),
            "shared_guide_pcs": list(self.shared_guide_pcs),
            "constant_guide_midis": list(self.constant_guide_midis),
            "replaced_source_midis": list(self.replaced_source_midis),
            "replaced_substitute_midis": list(self.replaced_substitute_midis),
            "target_root_pc": self.target_root_pc,
            "next_slice": dict(self.next_slice) if self.next_slice else None,
            "contains_target_root_pc": (
                self.target_root_pc in self.next_slice["pcs"]  # type: ignore[index]
                if self.next_slice
                else None
            ),
            "deviations": list(self.deviations),
        }


@dataclass(frozen=True, slots=True)
class GuideMidiReport:
    """Rapport de lecture d'un MIDI réel à la recherche de substitutions."""

    path: str
    status: GuideMidiStatus
    ppq: int | None
    sha256: str | None
    note_count: int
    event_count: int
    slice_count: int
    slices: tuple[dict[str, object], ...]
    windows: tuple[GuideSubstitutionWindow, ...]
    errors: tuple[str, ...]
    saturations: tuple[dict[str, object], ...] = ()
    expected_hr211: dict[str, object] | None = None

    @property
    def deviations(self) -> tuple[str, ...]:
        return tuple(d for window in self.windows for d in window.deviations)

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "status": self.status.value,
            "ppq": self.ppq,
            "sha256": self.sha256,
            "note_count": self.note_count,
            "event_count": self.event_count,
            "slice_count": self.slice_count,
            "slices": [dict(s) for s in self.slices],
            "windows": [w.to_dict() for w in self.windows],
            "window_count": len(self.windows),
            "errors": list(self.errors),
            "saturations": [dict(s) for s in self.saturations],
            "expected_hr211": dict(self.expected_hr211) if self.expected_hr211 else None,
            "deviations": list(self.deviations),
        }


@dataclass(frozen=True, slots=True)
class KeyDemonstration:
    """Démonstrations H13 dans une tonalité (même savoir, deux usages)."""

    key_name: str
    key: dict[str, object]
    substitution: dict[str, object]
    spelled_substitution: dict[str, object]
    spelling_comparison: dict[str, object]
    spelled_resolutions: dict[str, object]
    shell_readings: dict[str, object]
    concurrent_resolutions: dict[str, object]
    aug6_confrontation: dict[str, object]
    progression_recognition: dict[str, object]
    composition_variants: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "key_name": self.key_name,
            "key": dict(self.key),
            "substitution": dict(self.substitution),
            "spelled_substitution": dict(self.spelled_substitution),
            "spelling_comparison": dict(self.spelling_comparison),
            "spelled_resolutions": dict(self.spelled_resolutions),
            "shell_readings": dict(self.shell_readings),
            "concurrent_resolutions": dict(self.concurrent_resolutions),
            "aug6_confrontation": dict(self.aug6_confrontation),
            "progression_recognition": dict(self.progression_recognition),
            "composition_variants": dict(self.composition_variants),
        }


@dataclass(frozen=True, slots=True)
class GuidesWalkthrough:
    """Rapport du parcours : une démonstration par tonalité + le témoin MIDI."""

    keys: tuple[str, ...]
    demonstrations: tuple[KeyDemonstration, ...]
    midi_witness: GuideMidiReport

    def to_dict(self) -> dict[str, object]:
        return {
            "keys": list(self.keys),
            "demonstrations": [item.to_dict() for item in self.demonstrations],
            "hr211_witness": self.midi_witness.to_dict(),
        }

    def summary(self) -> dict[str, object]:
        progressions = [
            item.progression_recognition["confirmed"]["sequence"]
            for item in self.demonstrations
        ]
        return {
            "keys": len(self.demonstrations),
            "witness_status": self.midi_witness.status.value,
            "witness_windows": len(self.midi_witness.windows),
            "witness_deviations": len(self.midi_witness.deviations),
            "progression_sequences": progressions,
        }


def _dom7_root(pcs: frozenset[int]) -> int | None:
    """Racine si la collection est exactement une septième de dominante."""
    for root in sorted(pcs):
        guides = guide_tones(root, Quality.DOM7)
        if guides is None:
            continue
        if pcs == {root, guides.third_pc, pc(root + 7), guides.seventh_pc}:
            return root
    return None


def _guide_window(
    source_index: int,
    substitute_index: int,
    slices: tuple[dict[str, object], ...],
    *,
    check_hr211: bool,
) -> GuideSubstitutionWindow | None:
    """Fenêtre entre deux tranches DOM7 consécutives à racines distantes d'un triton."""
    source = slices[source_index]
    substitute = slices[substitute_index]
    source_root = _dom7_root(frozenset(source["pcs"]))  # type: ignore[arg-type]
    substitute_root = _dom7_root(frozenset(substitute["pcs"]))  # type: ignore[arg-type]
    if source_root is None or substitute_root is None:
        return None
    if pc(substitute_root - source_root) != 6:
        return None
    sub = tritone_substitute(source_root, Quality.DOM7)
    if sub is None or sub.substitute_root_pc != substitute_root:
        return None
    shared = tuple(sorted(sub.shared_guide_pcs & set(substitute["pcs"])))  # type: ignore[arg-type]
    source_midis = tuple(source["midis"])  # type: ignore[arg-type]
    substitute_midis = tuple(substitute["midis"])  # type: ignore[arg-type]
    constant = tuple(
        sorted(
            m
            for m in source_midis
            if m in substitute_midis and (m % 12) in shared
        )
    )
    deviations: list[str] = []
    source_guide_midis = {m for m in source_midis if (m % 12) in shared}
    if not source_guide_midis <= set(substitute_midis):
        deviations.append(
            "hauteurs de guides non constantes entre les deux tranches : "
            f"{sorted(source_guide_midis)} -> {sorted(set(substitute_midis) & source_guide_midis)}"
        )
    if check_hr211:
        replaced_from = tuple(sorted(set(source_midis) - set(substitute_midis)))
        replaced_to = tuple(sorted(set(substitute_midis) - set(source_midis)))
        checks = (
            ("shared_guide_pcs", shared, HR211_EXPECTED["shared_guide_pcs"]),
            ("constant_guide_midis", constant, HR211_EXPECTED["constant_guide_midis"]),
            ("replaced_source_midis", replaced_from, HR211_EXPECTED["replaced_source_midis"]),
            (
                "replaced_substitute_midis",
                replaced_to,
                HR211_EXPECTED["replaced_substitute_midis"],
            ),
        )
        for label, actual, expected in checks:
            if list(actual) != expected:
                deviations.append(
                    f"partition HR-211 : {label} lu {list(actual)} != attendu {expected}"
                )
    next_slice = (
        dict(slices[substitute_index + 1])
        if substitute_index + 1 < len(slices)
        else None
    )
    return GuideSubstitutionWindow(
        source_slice_index=source_index,
        substitute_slice_index=substitute_index,
        source_onset=str(source["onset"]),
        substitute_onset=str(substitute["onset"]),
        source_root_pc=source_root,
        substitute_root_pc=substitute_root,
        source_pcs=tuple(source["pcs"]),  # type: ignore[arg-type]
        substitute_pcs=tuple(substitute["pcs"]),  # type: ignore[arg-type]
        source_midis=source_midis,
        substitute_midis=substitute_midis,
        shared_guide_pcs=shared,
        constant_guide_midis=constant,
        replaced_source_midis=tuple(sorted(set(source_midis) - set(substitute_midis))),
        replaced_substitute_midis=tuple(sorted(set(substitute_midis) - set(source_midis))),
        target_root_pc=sub.target_root_pc,
        next_slice=next_slice,
        deviations=tuple(deviations),
    )


def analyze_guide_midi(path: str | Path) -> GuideMidiReport:
    """Lit un MIDI réel et cherche des substitutions tritoniques (patron augmented_midi).

    Fichier illisible -> statut `unreadable`, collections et fenêtres vides ;
    fichier sans paire de dominantes à septième consécutives à racines
    distantes d'un triton -> statut `no_tritone_substitution`, tranches lues
    conservées. Aucune fenêtre n'est jamais fabriquée.
    """
    target = Path(path)
    empty = dict(ppq=None, sha256=None, note_count=0, event_count=0, slice_count=0,
                 slices=(), windows=())
    try:
        from anamu_analysis.midi_io import read_midi

        features = read_midi(target, "unknown")
    except FileNotFoundError as exc:
        return GuideMidiReport(
            path=str(target),
            status=GuideMidiStatus.UNREADABLE,
            errors=(f"fichier introuvable : {target} ({exc})",),
            **empty,
        )
    except Exception as exc:  # noqa: BLE001 - illisible : rapporté, jamais masqué
        return GuideMidiReport(
            path=str(target),
            status=GuideMidiStatus.UNREADABLE,
            errors=(
                f"fichier MIDI illisible : {target} : {type(exc).__name__}: {exc}",
            ),
            **empty,
        )
    notes = features.get("notes") or ()
    saturations = tuple(dict(w) for w in (features.get("warnings") or ()))
    base = dict(
        ppq=features.get("ticks_per_quarter"),
        sha256=features.get("sha256"),
        note_count=len(notes),
        saturations=saturations,
    )
    events = notes_to_sixfour_events(notes)
    if not events:
        return GuideMidiReport(
            path=str(target),
            status=GuideMidiStatus.NO_NOTES,
            event_count=0,
            slice_count=0,
            slices=(),
            windows=(),
            errors=(
                "aucun événement figé : toutes les notes sont sans fin de clé "
                "ou de durée nulle (aucune fin inventée)",
            ),
            **base,
        )
    slices = build_slices(events, beat=1)
    slice_dicts: list[dict[str, object]] = []
    for index, record in enumerate(slices):
        midis = tuple(sorted({p.midi for p in record.pitches}))
        pcs = tuple(sorted({pc(m) for m in midis}))
        slice_dicts.append(
            {"index": index, "onset": str(record.onset), "midis": list(midis), "pcs": list(pcs)}
        )
    slice_tuple = tuple(slice_dicts)
    check_hr211 = target.resolve() == DEFAULT_WITNESS_PATH.resolve()

    dom7_indices = [
        i for i, s in enumerate(slice_tuple) if _dom7_root(frozenset(s["pcs"])) is not None  # type: ignore[arg-type]
    ]
    windows: list[GuideSubstitutionWindow] = []
    for before, after in zip(dom7_indices, dom7_indices[1:]):
        window = _guide_window(before, after, slice_tuple, check_hr211=check_hr211)
        if window is not None:
            windows.append(window)
    status = (
        GuideMidiStatus.OK if windows else GuideMidiStatus.NO_TRITONE_SUBSTITUTION
    )
    errors = (
        ()
        if windows
        else (
            "aucune paire de dominantes à septième consécutives à racines "
            "distantes d'un triton dans les tranches lues",
        )
    )
    return GuideMidiReport(
        path=str(target),
        status=status,
        event_count=len(events),
        slice_count=len(slices),
        slices=slice_tuple,
        windows=tuple(windows),
        errors=errors,
        expected_hr211=dict(HR211_EXPECTED) if check_hr211 else None,
        **base,
    )


def _key_demonstration(key_name: str) -> KeyDemonstration:
    """Démonstrations H13 complètes dans une tonalité."""
    from anamu.domains.harmony.cadences import CadenceKind
    from anamu.domains.harmony.planning import CadencePlan, propose_realizations
    from anamu.domains.harmony.tonal import Key as DomainKey
    from anamu.harmony.progression import analyze as analyze_progression

    key = Key.parse(key_name)
    tonic = key.tonic
    minor = key.mode == "minor"
    target_quality = Quality.MIN if minor else Quality.MAJ
    dominant_root = pc(tonic + 7)
    sub = tritone_substitute(dominant_root, Quality.DOM7)
    assert sub is not None  # V7 a toujours son substitut tritonique

    spelled = spell_tritone_substitution(dominant_root, Quality.DOM7, key)
    assert spelled is not None
    comparison = compare_guide_spellings(
        sub.source_guides, sub.substitute_guides, key=key
    )
    source_target_tones = (tonic, pc(tonic + (3 if minor else 4)))
    concurrent = {
        "source_incomplete_target": [
            item.to_dict()
            for item in enumerate_guide_resolutions(
                sub.source_guides,
                tonic,
                target_quality,
                target_tones=source_target_tones,
            )
        ],
        "substitute_full_target": [
            item.to_dict()
            for item in enumerate_guide_resolutions(
                sub.substitute_guides, tonic, target_quality
            )
        ],
    }
    full_source_pcs = sorted(
        {dominant_root, sub.source_guides.third_pc, pc(dominant_root + 7), sub.source_guides.seventh_pc}
    )
    shell = {
        "shell_without_root": read_guide_tones(
            sorted(sub.shared_guide_pcs), expected_quality=Quality.DOM7
        ).to_dict(),
        "single_guide_insufficient": read_guide_tones(
            [sub.source_guides.third_pc], expected_quality=Quality.DOM7
        ).to_dict(),
        "full_chord_single_root": read_guide_tones(
            full_source_pcs, expected_quality=Quality.DOM7
        ).to_dict(),
    }

    if minor:
        items = ("iiø7", "bII7", "i")
        tonic_symbol = "i"
    else:
        items = ("ii7", "bII7", "I")
        tonic_symbol = "I"
    confirmed = analyze_progression(key, items)
    unconfirmed = analyze_progression(key, items[:2])
    progression_recognition = {
        "confirmed": {
            "items": list(items),
            "sequence": confirmed.sequence.value,
            "sequence_label": confirmed.sequence_label,
            "notes": list(confirmed.notes),
        },
        "unconfirmed_pair": {
            "items": list(items[:2]),
            "sequence": unconfirmed.sequence.value,
            "sequence_label": unconfirmed.sequence_label,
            "notes": list(unconfirmed.notes),
        },
    }

    plan = CadencePlan(
        kind=CadenceKind.PERFECT_AUTHENTIC, key=DomainKey.from_name(key_name)
    )
    ordinary: dict[str, object] | None = None
    variant: dict[str, object] | None = None
    for realization in propose_realizations(plan):
        entry = {
            "symbols": list(realization.symbols()),
            "notes": list(realization.notes),
            "verdict": realization.verdict.to_dict(),
        }
        if ordinary is None and realization.symbols() == ("V7", tonic_symbol):
            ordinary = entry
        if variant is None and any(
            note.startswith("substitution tritonique") for note in realization.notes
        ):
            variant = entry
    composition = {"ordinary": ordinary, "subv_variant": variant}

    return KeyDemonstration(
        key_name=key_name,
        key=key.to_dict(),
        substitution=sub.to_dict(),
        spelled_substitution=spelled.to_dict(),
        spelling_comparison=comparison.to_dict(),
        spelled_resolutions={
            "source": spell_guide_resolution(
                sub.source_guides, tonic, target_quality, key=key
            ).to_dict(),
            "substitute": spell_guide_resolution(
                sub.substitute_guides, tonic, target_quality, key=key
            ).to_dict(),
        },
        shell_readings=shell,
        concurrent_resolutions=concurrent,
        aug6_confrontation=confront_aug6_and_tritone_substitute(key).to_dict(),
        progression_recognition=progression_recognition,
        composition_variants=composition,
    )


def render(report: GuidesWalkthrough) -> str:
    """Rendu texte déterministe du parcours."""
    lines: list[str] = [
        "notes-guides et substitution tritonique — V7/subV7, coquilles, graphies, "
        "résolutions concurrentes, contraste +6, ii-subV-I, variante de composition"
    ]
    for item in report.demonstrations:
        source = item.spelled_substitution["source"]  # type: ignore[index]
        substitute = item.spelled_substitution["substitute"]  # type: ignore[index]
        src_guides = " ".join(
            source[k]["spelling"] for k in ("third", "seventh")  # type: ignore[index]
        )
        sub_guides = " ".join(
            substitute[k]["spelling"] for k in ("third", "seventh")  # type: ignore[index]
        )
        lines.append(
            f"  {item.key_name} : {source['root_spelling']}7 ({src_guides}) -> "
            f"{substitute['root_spelling']}7 ({sub_guides}), cible "
            f"{item.spelled_substitution['target_spelling']}"
        )
        shell = item.shell_readings["shell_without_root"]  # type: ignore[index]
        lines.append(
            f"    coquille : statut {shell['status']}, racine {shell['root_pc']}, "
            f"{len(shell['candidates'])} candidates"
        )
        lines.append(
            f"    résolutions concurrentes : "
            f"{len(item.concurrent_resolutions['substitute_full_target'])} (substitut, cible complète), "
            f"{len(item.concurrent_resolutions['source_incomplete_target'])} (source, cible incomplète)"
        )
        confrontation = item.aug6_confrontation
        lines.append(
            f"    contraste +6 : destinations distinctes "
            f"{confrontation['destinations_distinct']}, substitut du +6 refusé "
            f"{confrontation['aug6_tritone_substitute_refused']}"
        )
        lines.append(
            f"    progression : {item.progression_recognition['confirmed']['sequence']} "
            f"({item.progression_recognition['confirmed']['sequence_label']}) ; "
            f"paire sans cible : {item.progression_recognition['unconfirmed_pair']['sequence']}"
        )
        variant = item.composition_variants["subv_variant"]
        ordinary = item.composition_variants["ordinary"]
        lines.append(
            f"    composition : ordinaire {'-'.join(ordinary['symbols']) if ordinary else 'absente'} ; "
            f"subV {'-'.join(variant['symbols']) if variant else 'absente'}"
        )
    witness = report.midi_witness
    lines.append(
        f"  témoin HR-211 : statut {witness.status.value}, "
        f"{len(witness.windows)} fenêtre(s), écarts {len(witness.deviations)}"
    )
    for window in witness.windows:
        lines.append(
            f"    tranches {window.source_slice_index} -> {window.substitute_slice_index} : "
            f"classes communes {list(window.shared_guide_pcs)}, hauteurs constantes "
            f"{list(window.constant_guide_midis)}, remplacées "
            f"{list(window.replaced_source_midis)} -> "
            f"{list(window.replaced_substitute_midis)}"
        )
    return "\n".join(lines)


def walkthrough(midi_path: str | Path | None = None) -> GuidesWalkthrough:
    """Construit le parcours déterministe et lit le témoin MIDI HR-211."""
    return GuidesWalkthrough(
        keys=KEYS,
        demonstrations=tuple(_key_demonstration(name) for name in KEYS),
        midi_witness=analyze_guide_midi(
            midi_path if midi_path is not None else DEFAULT_WITNESS_PATH
        ),
    )


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée CLI : rendu texte ou JSON (`--json`), MIDI optionnel en positionnel."""
    args = list(argv) if argv is not None else sys.argv[1:]
    positional = [arg for arg in args if not arg.startswith("--")]
    report = walkthrough(positional[0] if positional else None)
    if "--json" in args:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


__all__ = [
    "DEFAULT_WITNESS_PATH",
    "HR211_EXPECTED",
    "KEYS",
    "GuideMidiReport",
    "GuideMidiStatus",
    "GuideSubstitutionWindow",
    "GuidesWalkthrough",
    "KeyDemonstration",
    "analyze_guide_midi",
    "main",
    "render",
    "walkthrough",
]


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
