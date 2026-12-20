"""Parcours exécutable des septièmes diminuées — chantier 10 (H10).

Démonstration déterministe : symétrie (quatre lectures), graphies réelles,
note commune (voisinage), fonction de passage, résolutions **différées vers V**,
triples SATB **de passage** et réinterprétation enharmonique vers une région
éloignée. Rapport sérialisable.

Usage : `python -m anamu.diminished [--json]`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from anamu.diminished.core import (
    DiminishedCollection,
    RegisteredDiminishedCollection,
    RegisteredDiminishedReading,
    all_collections,
    common_tones,
    is_diminished7,
    readings,
    readings_from_keys,
)
from anamu.diminished.interpretation import (
    CandidateKind,
    ContextualComparison,
    PassageAnalysis,
    Role,
    SupportStatus,
    TargetReading,
    compare_contextual_candidates,
    leading_tone_targets,
    passage_function,
    reinterpretation_routes,
)
from anamu.diminished.resolution import (
    ResolutionPath,
    deferred_toward_v,
    direct_resolution,
    reinterpret_path,
)
from anamu.diminished.satb import (
    DeferredResolutionSatb,
    PassageSatb,
    realize_deferred_resolution,
    realize_passage,
)
from anamu.diminished.spellings import DiminishedSpelling, spelling_candidates
from anamu.harmony.chords import Quality, RomanChord, recognize
from anamu.harmony.pitch import Key

#: collection de référence : {C#, E, G, Bb}
COLLECTION_PCS: tuple[int, ...] = (1, 4, 7, 10)

#: cas contrastés de fonction de passage (prev, dim, next)
PASSAGE_CASES: tuple[tuple[str, tuple[int, ...], tuple[int, ...], tuple[int, ...]], ...] = (
    ("voisinage autour de do", (0, 4, 7), (1, 4, 7, 10), (0, 4, 7)),
    ("passage do -> ré mineur", (0, 4, 7), (1, 4, 7, 10), (2, 5, 9)),
    ("passage avec un ton tenu", (0, 4, 7), (1, 4, 7, 10), (2, 5, 7)),
)

#: cas de registre réel : touches MIDI enregistrées {C, Eb, F#, A} en gras
REGISTERED_KEYS: tuple[int, ...] = (48, 54, 57, 63)

#: cas contextuels Ger+6 / V7 / diminuée (chantier 10, tâche dépendante) :
#: touches réelles — Ger Ab-C-Eb-F#, V suivante (G-B-D), Db suivante, F#°7 -> V
GER_KEYS: tuple[int, ...] = (56, 60, 63, 54)
GER_NEXT_V: tuple[int, ...] = (55, 59, 62)
GER_NEXT_DB: tuple[int, ...] = (61, 53, 56)
DIM_KEYS: tuple[int, ...] = (54, 57, 60, 63)


def deferred_satb_cases() -> tuple[tuple[str, DeferredResolutionSatb], ...]:
    """Cas SATB différés : chaque intermédiaire de do majeur, iv6 en la mineur."""
    cases: list[tuple[str, DeferredResolutionSatb]] = []
    c_major = Key(0, "major")
    for path in deferred_toward_v(0, quality="major"):
        if not path.deferred:
            continue
        cases.append(
            (path.steps[1], realize_deferred_resolution(path, c_major, quality="major"))
        )
    a_minor = Key(9, "minor")
    for path in deferred_toward_v(9, quality="minor"):
        if path.steps[1].startswith("iv6"):
            cases.append(
                (path.steps[1], realize_deferred_resolution(path, a_minor, quality="minor"))
            )
    return tuple(cases)


def passage_satb_cases() -> tuple[tuple[str, PassageSatb], ...]:
    """Triples SATB des cas contrastés `PASSAGE_CASES` (pcs) en do majeur.

    Les pcs de chaque cas sont traduits en romans par le vocabulaire existant
    (`harmony.chords.recognize`) : `I`, `ii` — et, pour le cas au ton tenu
    dont les pcs {2, 5, 7} ne sont aucun accord du vocabulaire, `V7`, dont
    ils sont exactement les pcs sans la tierce. La lecture de la collection
    est la première (`readings(dim)[0]`, racine pc1) ; le rôle SATB est celui
    mesuré par `passage_function`, conservé dans les trois cas.
    """
    key = Key(0, "major")
    cases: list[tuple[str, PassageSatb]] = []
    for name, prev_pcs, dim_pcs, nxt_pcs in PASSAGE_CASES:
        reading = readings(dim_pcs)[0]
        prev_roman = recognize(prev_pcs, key).roman
        next_roman = recognize(nxt_pcs, key).roman
        cases.append((name, realize_passage(reading, key, prev_roman, next_roman)))
    return tuple(cases)


def contextual_cases() -> tuple[tuple[str, ContextualComparison], ...]:
    """Cas Ger+6 et cas diminuée exposés dans le --json (candidats et supports)."""
    key = Key(0)
    return (
        ("ger6_vers_V", compare_contextual_candidates(GER_KEYS, key, GER_NEXT_V)),
        ("ger6_vers_Db", compare_contextual_candidates(GER_KEYS, key, GER_NEXT_DB)),
        ("diminuee_vers_V", compare_contextual_candidates(DIM_KEYS, key, GER_NEXT_V)),
        ("ger6_sans_suivant", compare_contextual_candidates(GER_KEYS, key)),
    )


@dataclass(frozen=True, slots=True)
class WalkthroughReport:
    """Rapport du parcours : lectures, graphies, fonctions, chemins."""

    collections: tuple[dict[str, object], ...]
    spellings: tuple[DiminishedSpelling, ...]
    targets: tuple[TargetReading, ...]
    passage: tuple[dict[str, object], ...]
    deferred_v: tuple[ResolutionPath, ...]
    reinterprets: tuple[dict[str, object], ...]
    registered: tuple[RegisteredDiminishedReading, ...]
    contextual: tuple[tuple[str, ContextualComparison], ...] = ()
    deferred_satb: tuple[tuple[str, DeferredResolutionSatb], ...] = ()
    passage_satb: tuple[tuple[str, PassageSatb], ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "collections": list(self.collections),
            "spellings": [s.to_dict() for s in self.spellings],
            "targets": [t.to_dict() for t in self.targets],
            "passage": list(self.passage),
            "deferred_v": [p.to_dict() for p in self.deferred_v],
            "reinterprets": list(self.reinterprets),
            "register": [r.to_dict() for r in self.registered],
            "contextual": {name: cmp.to_dict() for name, cmp in self.contextual},
            "deferred_satb": {
                name: satb.to_dict() for name, satb in self.deferred_satb
            },
            "passage_satb": {
                name: satb.to_dict() for name, satb in self.passage_satb
            },
        }

    def summary(self) -> dict[str, object]:
        return {
            "collections": len(self.collections),
            "spellings": len(self.spellings),
            "targets": len(self.targets),
            "passage_roles": sorted({row["role"] for row in self.passage}),
            "deferred_paths": len(self.deferred_v),
            "reinterprets": len(self.reinterprets),
            "registered_readings": len(self.registered),
            "contextual_cases": len(self.contextual),
            "passage_satb_cases": len(self.passage_satb),
            "passage_satb_roles": sorted(
                {satb.role.value for _name, satb in self.passage_satb}
            ),
        }


def walkthrough() -> WalkthroughReport:
    """Parcours déterministe sur les cas contrastés du chantier 10."""
    collections = tuple(c.to_dict() for c in all_collections())
    spellings = spelling_candidates(COLLECTION_PCS)
    targets = leading_tone_targets(COLLECTION_PCS, quality="both")
    passage_rows: list[dict[str, object]] = []
    for name, prev, dim, nxt in PASSAGE_CASES:
        analysis: PassageAnalysis = passage_function(prev, dim, nxt)
        row = analysis.to_dict()
        row["case"] = name
        row["common_prev_next"] = sorted(common_tones(prev, nxt))
        passage_rows.append(row)
    deferred = deferred_toward_v(0, quality="major")
    reinterprets: list[dict[str, object]] = []
    for route in reinterpretation_routes(COLLECTION_PCS)[:3]:
        entry = route.to_dict()
        path = reinterpret_path(COLLECTION_PCS, toward_tonic_pc=route.to_root_pc + 1)
        entry["path"] = path.to_dict() if path else None
        reinterprets.append(entry)
    direct = direct_resolution(targets[0])
    del direct  # démontré via les chemins différés et les guides des cibles
    registered = readings_from_keys(REGISTERED_KEYS)
    return WalkthroughReport(
        collections=collections,
        spellings=spellings,
        targets=targets,
        passage=tuple(passage_rows),
        deferred_v=deferred,
        reinterprets=tuple(reinterprets),
        registered=registered,
        contextual=contextual_cases(),
        deferred_satb=deferred_satb_cases(),
        passage_satb=passage_satb_cases(),
    )


def render(report: WalkthroughReport) -> str:
    """Rendu texte stable du parcours."""
    lines: list[str] = ["Septiemes diminuees — symetrie, note commune, reinterpretation", ""]
    lines.append(f"Collections distinctes : {len(report.collections)}")
    for spelling in report.spellings:
        lines.append(f"  graphie {spelling.name():8} = {', '.join(n.name() for n in spelling.notes)}")
    lines.append("")
    lines.append(f"Lectures et cibles : {len(report.targets)}")
    for target in report.targets[:4]:
        lines.append(
            f"  {target.spelling.name():8} -> {'i' if target.target_quality == 'minor' else 'I'}"
            f"@{target.target_tonic_pc} ({target.roman})"
        )
    lines.append("")
    lines.append("Fonctions de passage :")
    for row in report.passage:
        lines.append(f"  {row['case']}: {row['role']} — {row['detail']}")
    lines.append("")
    lines.append(f"Chemins vers V (do majeur) : {len(report.deferred_v)}")
    for path in report.deferred_v:
        marker = "differe" if path.deferred else "direct"
        lines.append(f"  [{marker}] {' -> '.join(path.steps)}")
    lines.append("")
    lines.append(f"Reinterpretations : {len(report.reinterprets)}")
    for entry in report.reinterprets:
        pairs = ", ".join(f"{a}->{b}" for a, b in entry["respelled"])
        lines.append(f"  {entry['from']} => {entry['to']} ({pairs})")
    lines.append("")
    lines.append(f"Registre réel (touches {list(REGISTERED_KEYS)}) : {len(report.registered)} lectures")
    for reading in report.registered:
        lines.append(
            f"  root_pc={reading.root_pc} root_key={reading.root_key} bass_key={reading.bass_key}"
            f" pcs={sorted(reading.pcs)} keys={list(reading.keys)}"
        )
    lines.append("")
    lines.append("SATB différé vii°7/V -> intermédiaire -> V :")
    for name, satb in report.deferred_satb:
        romans = " -> ".join(satb.to_dict()["romans"])  # type: ignore[arg-type]
        ok = all(pair.check.ok for pair in satb.pairs)
        lines.append(
            f"  [{name}] {romans} voicings={len(satb.voicings)}"
            f" sans_violation={ok} pertes={list(satb.losses)}"
        )
    lines.append("")
    lines.append("SATB de passage prev -> diminuée -> next :")
    for name, satb in report.passage_satb:
        romans = " -> ".join(satb.to_dict()["romans"])  # type: ignore[arg-type]
        ok = all(pair.check.ok for pair in satb.pairs)
        lines.append(
            f"  [{name}] {romans} rôle={satb.role.value} voicings={len(satb.voicings)}"
            f" sans_violation={ok} pertes={list(satb.losses)}"
        )
    lines.append("")
    lines.append("Candidats contextuels Ger+6 / V7 / diminuée :")
    for name, cmp_ in report.contextual:
        for cand in cmp_.candidates:
            sup = cand.support.value
            lines.append(
                f"  [{name}] {cand.kind.value} {cand.label} support={sup}"
                f" lignes={[(m.from_pc, m.to_pc) for m in cand.motions]} pertes={list(cand.losses)}"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import sys

    args = list(sys.argv[1:] if argv is None else argv)
    report = walkthrough()
    if "--json" in args:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))
    # garde-fous de validite du parcours
    assert is_diminished7(COLLECTION_PCS)
    assert len(report.spellings) == 4
    assert len(report.targets) == 8
    assert DiminishedCollection.from_root(1).rotate(1).pcs == DiminishedCollection.from_root(1).pcs
    # registre réel : touches, pcs, fondamentale et basse rattachées aux touches
    assert len(report.registered) == 4
    for reading in report.registered:
        assert reading.pcs == frozenset({0, 3, 6, 9})
        assert reading.root_key in REGISTERED_KEYS
        assert reading.bass_key == 48
        assert isinstance(reading.collection, RegisteredDiminishedCollection)
    # candidats contextuels : Ger+6/V7 simultanés, diminuée sans Ger+6, pertes déclarées
    by_name = dict(report.contextual)
    ger_v = by_name["ger6_vers_V"]
    assert len(ger_v.of_kind(CandidateKind.GER6)) == 1
    assert len(ger_v.of_kind(CandidateKind.DOM7_ENHARMONIC)) == 1
    ger_cand = ger_v.of_kind(CandidateKind.GER6)[0]
    assert ger_cand.support is SupportStatus.SUPPORTED
    assert {(m.from_pc, m.to_pc) for m in ger_cand.motions} == {(8, 7), (6, 7)}
    ger_db = by_name["ger6_vers_Db"]
    assert ger_db.of_kind(CandidateKind.DOM7_ENHARMONIC)[0].support is SupportStatus.SUPPORTED
    assert ger_db.of_kind(CandidateKind.GER6)[0].support is not SupportStatus.SUPPORTED
    dim_v = by_name["diminuee_vers_V"]
    assert not dim_v.of_kind(CandidateKind.GER6)
    vii = [c for c in dim_v.candidates if c.label == "vii°7/V"]
    assert vii and vii[0].support is SupportStatus.SUPPORTED
    assert any(m.from_pc == 6 and m.to_pc == 7 for m in vii[0].motions)
    no_next = by_name["ger6_sans_suivant"]
    assert all(c.support is SupportStatus.UNESTABLISHED and c.losses for c in no_next.candidates)
    # SATB différé : 3 voicings chaînés, intermédiaire partagé, aucune violation dure
    assert len(report.deferred_satb) == 4
    for _name, satb in report.deferred_satb:
        assert len(satb.pairs) == 2 and len(satb.voicings) == 3
        assert satb.pairs[0].second == satb.pairs[1].first == satb.voicings[1]
        assert all(pair.check.ok and not pair.check.violations for pair in satb.pairs)
    # SATB de passage : les trois cas contrastés, rôles conservés, central partagé
    assert [name for name, _satb in report.passage_satb] == [
        name for name, _prev, _dim, _nxt in PASSAGE_CASES
    ]
    assert [satb.role.value for _name, satb in report.passage_satb] == [
        "neighbor",
        "passing",
        "common_tone",
    ]
    for (name, satb), (_cname, prev_pcs, dim_pcs, nxt_pcs) in zip(
        report.passage_satb, PASSAGE_CASES, strict=True
    ):
        assert satb.role is passage_function(prev_pcs, dim_pcs, nxt_pcs).role, name
        assert satb.realized and len(satb.pairs) == 2 and len(satb.voicings) == 3
        assert satb.pairs[0].second == satb.pairs[1].first == satb.voicings[1]
        assert all(pair.check.ok and not pair.check.violations for pair in satb.pairs)
    # rôle undetermined (IV -> diminuée -> IV, aucun ton commun) : aucune triple
    undetermined = realize_passage(
        readings(COLLECTION_PCS)[0],
        Key(0, "major"),
        RomanChord(4, quality=Quality.MAJ),
        RomanChord(4, quality=Quality.MAJ),
    )
    assert undetermined.role is Role.UNDETERMINED
    assert not undetermined.realized and not undetermined.pairs and not undetermined.voicings
    assert undetermined.losses
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
