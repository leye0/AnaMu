"""Verticale de cocomposition réelle (chantier 9) — parcours natif, sans placeholder.

Un seul passage réel du corpus opéra (Mozart, Die Zauberflöte n°4
« O zittre nicht », segment MF4-ArieScore-1, piste vocale track 8 du
MIDI de partition) est importé avec provenance, verrouillé, harmonisé
par les opérateurs réels, comparé par les évaluateurs communs, puis
adopté atomiquement dans un projet SQLite temporaire. Aucun scénario
de référence placeholder n'est utilisé comme preuve : les seules
opérations exécutées sont

- l'import historique réel (`anamu_analysis.application_bridge.import_and_analyse`)
  et l'extraction d'évidence (`harmonic_evidence`) ;
- le verrouillage explicite des événements mélodiques (`Lock` C08) ;
- la proposition SATB réelle (`harmonization_document_proposals`) ;
- la comparaison de variantes (`compare_harmonization_variants`) avec
  l'intention harmonique explicite lue dans les observables du moteur
  (arrivée cadentielle observée à [3072, 3264) ticks) ;
- l'évaluation d'intention par le port unique via le client Python
  indépendant (`AnaMuClient.evaluate_harmonic_intent`, jamais un
  démonstrateur) ;
- l'adoption documentaire atomique idempotente
  (`ParcoursVertical.adopter_proposition_documentaire` → diff→patch→
  `verifier_verrous`, soprano verrouillée vérifiée à l'identique).

Trois contre-cas explicites sont exécutés, jamais promus en réussite :
révision obsolète (`RevisionConflict`), modification d'une mélodie
verrouillée dans la proposition (`LockViolation`), et modification
d'intention (nouvelle contrainte `avoid` sur la même arrivée →
conflit d'intention explicite, réévaluation sans adoption silencieuse).

Ce script n'est pas une suite de tests : il émet un rapport JSON
ligne par ligne (une étape par ligne) et termine par un statut global
lu dans les faits observés (`verticale_complete` seulement si chaque
étape attendue a effectivement eu lieu). Les limites sont conservées
dans le rapport ; une compilation réussie ne prouve rien à elle seule.

Exécution locale (depuis la racine du dépôt) :
    python analysis/validation/c09_vertical_native.py
"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir

SOURCE = "corpus/opera/items/mutopia-249-MF4-ArieScore-1/score.mid"
EXPECTED_SHA256 = "67c4d8cb7350a40edb8d736940c1b6afcc081eb413f8a084b1b2f20c919f2c24"
MANIFEST_ID = "mutopia-249-MF4-ArieScore-1"
VOCAL_TRACK = 8
LOCKED_IDS = (
    "track:8:event:11",
    "track:8:event:13",
    "track:8:event:15",
    "track:8:event:17",
    "track:8:event:19",
)
CHORDS = ("I", "I", "I", "V", "IV")
KEY = "Bb"
CADENTIAL_SPAN = [3072, 3264]
CADENTIAL_MATCH = {
    "candidate_tonic_pc": 7,
    "dominant_quality": "seventh",
    "mode": "minor",
    "relation": "imperfect_authentic_criteria_compatible",
}


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def _thaw(value):
    from anamu.application.model import _thaw_json

    return _thaw_json(value)


def _event_by_id(document, event_id: str) -> dict:
    for raw in document.payload.get("events") or ():
        if isinstance(raw, dict) and raw.get("id") == event_id:
            return _thaw(raw)
    raise ValueError(f"événement absent: {event_id!r}")


def main() -> int:
    from anamu.application.errors import LockViolation, RevisionConflict
    from anamu.application.facade import AnaMuClient
    from anamu.application.harmonization import harmonization_document_proposals
    from anamu.application.model import Intent, Lock, LockEffect, LockKind, MusicalDocument
    from anamu.application.store import SQLiteStore
    from anamu.application.variant_comparison import compare_harmonization_variants
    from anamu.integration.parcours import ParcoursVertical
    from anamu.integration.ports import default_registry
    from anamu_analysis.application_bridge import harmonic_evidence, import_and_analyse

    steps: list[dict] = []
    ok = True

    def step(name: str, status: str, **extra) -> None:
        nonlocal ok
        if status not in ("observed", "conflict_explicite", "reevalue"):
            ok = False
        row = {"step": name, "status": status}
        row.update(extra)
        steps.append(row)
        emit(row)

    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    emit({"checkout": commit, "source": SOURCE})

    # --- 1. import réel avec provenance et identités -------------------- #
    source_path = ROOT / SOURCE
    digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    manifest = json.loads((ROOT / "corpus/opera/manifest.json").read_text(encoding="utf-8"))
    entry = next(e for e in manifest["entries"] if e["id"] == MANIFEST_ID)
    imported = import_and_analyse(source_path, profile="gm1", repo=ROOT)
    document = imported.document
    locked_before = [_event_by_id(document, eid) for eid in LOCKED_IDS]
    step(
        "import",
        "observed" if digest == EXPECTED_SHA256 == document.payload.get("source_sha256") else "echec",
        source_sha256=digest,
        document_id=document.document_id,
        manifest_id=entry["id"],
        work=f"{entry['composer']} — {entry['opera']} — {entry['title']}",
        vocal_tracks_zero_based=entry.get("vocal_tracks_zero_based"),
        vocal_mapping_evidence=entry.get("vocal_mapping_evidence"),
        event_count=len(document.payload.get("events") or ()),
        locked_pitches=[e["pitch"] for e in locked_before],
        locked_starts=[e["start"] for e in locked_before],
        notes_without_release=list(imported.notes_without_release),
        projection_limits=document.payload.get("projection_limits"),
        conversion_losses=[
            {"field": loss.champ, "reason": loss.raison}
            for loss in imported.conversion.pertes
        ],
    )

    # --- 2. projet, intention et verrouillage explicite ----------------- #
    with _run_tempdir('c09-vertical') as tmp:
        store = SQLiteStore(Path(tmp) / "verticale.sqlite3")
        parcours = ParcoursVertical(store, default_registry(), principal="c09-verticale")
        project, revision0 = parcours.creer_projet(
            "MF4-ArieScore-1 — passage vocal verrouillé",
            document,
            meta={"source_sha256": digest, "manifest_id": MANIFEST_ID},
        )
        intent = Intent(
            intent_id="intent-cadence-bb",
            objective=(
                "harmoniser le passage vocal verrouillé (Bb majeur déclaré) "
                "sans modifier la mélodie ; arrivée cadentielle observée "
                f"{CADENTIAL_SPAN} conservée comme intention explicite"
            ),
        )
        parcours.declarer_intention(intent, project_id=project.project_id)
        head1 = parcours.head(project.project_id)
        lock = Lock(
            lock_id="lock-melodie-mf4",
            target_ids=LOCKED_IDS,
            kind=LockKind.CONTENT,
            effects=(LockEffect.MODIFY, LockEffect.DELETE, LockEffect.MOVE),
            origin_revision_id=head1.revision_id,
        )
        parcours.verrouiller(lock, project_id=project.project_id)
        head2 = parcours.head(project.project_id)
        step(
            "lock",
            "observed" if any(lk.lock_id == "lock-melodie-mf4" for lk in head2.locks) else "echec",
            project_id=project.project_id,
            revisions=[revision0.revision_id, head1.revision_id, head2.revision_id],
            lock=head2.locks[-1].to_dict() if head2.locks else None,
        )

        # --- 3. proposition réelle sous soprano verrouillée ------------- #
        outcome = harmonization_document_proposals(
            document, LOCKED_IDS, CHORDS, key=KEY, limit=4
        )
        base_unchanged = all(
            _event_by_id(document, eid) == before
            for eid, before in zip(LOCKED_IDS, locked_before)
        ) and len(document.payload.get("events") or ()) == len(
            imported.document.payload.get("events") or ()
        )
        step(
            "proposition",
            "observed" if outcome.feasible and base_unchanged else "echec",
            outcome_status=outcome.status,
            key=outcome.key.to_dict(),
            chords=[r.label() for r in outcome.romans],
            proposal_count=len(outcome.proposals),
            all_ok=[p.ok for p in outcome.proposals],
            locked_pitches_proposals=[
                [p.harmonization.voicings[i].soprano for i in range(len(LOCKED_IDS))]
                for p in outcome.proposals
            ],
            base_document_unchanged=base_unchanged,
            limits=list(outcome.limits),
        )
        if not outcome.proposals:
            emit({"status": "blocked", "reason": "aucune proposition réelle", "steps": steps})
            return 2
        proposals = outcome.proposals[:2]

        # --- 4. comparaison des variantes + intention explicite --------- #
        evidence = harmonic_evidence(imported)
        spec = {
            "coordinate_system": "midi_ticks",
            "constraints": [
                {
                    "id": "cad-arrival-3072",
                    "kind": "cadential_arrival",
                    "span_ticks": CADENTIAL_SPAN,
                    "expect": "require",
                    "match": dict(CADENTIAL_MATCH),
                }
            ],
        }
        report = compare_harmonization_variants(
            proposals,
            harmonic_intent_spec=spec,
            harmonic_observations_by_variant={0: evidence, 1: evidence},
            harmonic_profile="gm1",
            harmonic_end_tick=int(imported.analysis["features"]["end_tick"]),
        )
        intent_statuses = [
            (a.harmonic_intent or {}).get("evaluations", [{}])[0].get("harmonic_intent_status")
            for a in report.assessments
        ]
        step(
            "comparaison",
            "observed" if report.comparable else "echec",
            comparison_status=report.status,
            differences=[
                {"kind": d["kind"], "category": d["category"], "field": d.get("field")}
                for d in report.differences
            ],
            counter_cases=len(report.counter_cases),
            harmonic_intent_statuses=intent_statuses,
            limits=list(report.limits),
        )

        # --- 5. évaluation d'intention via le client indépendant -------- #
        client = AnaMuClient(store=store, principal="c09-verticale-client")
        catalogue = client.describe_operations()
        run = client.evaluate_harmonic_intent(
            spec=spec,
            project_id=project.project_id,
            observations=evidence,
            profile="gm1",
            end_tick=int(imported.analysis["features"]["end_tick"]),
        )
        eval0 = (run.result.evaluations[0] if run.result and run.result.evaluations else None)
        step(
            "evaluation_intention",
            "observed"
            if run.result is not None
            and eval0 is not None
            and str(eval0.measures.get("harmonic_intent_status")) == "supported"
            else "echec",
            placeholders_excluded=catalogue["placeholders_excluded"],
            operations=[o["operation_id"] for o in catalogue["operations"]],
            run_id=run.run_id,
            run_status=run.result.status.value if run.result else None,
            harmonic_intent_status=str(eval0.measures.get("harmonic_intent_status"))
            if eval0
            else None,
            summary=eval0.summary if eval0 else None,
        )

        # --- 6. adoption atomique (première variante) ------------------- #
        adopted = parcours.adopter_proposition_documentaire(
            proposals[0],
            project_id=project.project_id,
            proposal_id="mf4-harmonisation-0",
            expected_revision_id=head2.revision_id,
        )
        adopted_locked = [_event_by_id(adopted.document, eid) for eid in LOCKED_IDS]
        head3 = parcours.head(project.project_id)
        step(
            "adoption",
            "observed"
            if head3.revision_id == adopted.revision_id
            and adopted_locked == locked_before
            else "echec",
            adopted_revision_id=adopted.revision_id,
            parent_id=adopted.parent_id,
            locked_preserved_to_identical=adopted_locked == locked_before,
            produced_event_ids=list(proposals[0].produced_event_ids),
            patch_ops=len(adopted.patch.ops) if adopted.patch else 0,
            meta_adopted={k: adopted.meta.get(k) for k in sorted(adopted.meta) if k.startswith("adopted")},
        )
        again = parcours.adopter_proposition_documentaire(
            proposals[0],
            project_id=project.project_id,
            proposal_id="mf4-harmonisation-0",
            expected_revision_id=head2.revision_id,
        )
        step(
            "adoption_idempotente",
            "observed" if again.revision_id == adopted.revision_id else "echec",
            same_revision=again.revision_id == adopted.revision_id,
            head_revision_id=parcours.head(project.project_id).revision_id,
            revision_count=len(store.list_revisions(project.project_id)),
        )

        # --- 7. contre-cas : révision obsolète -------------------------- #
        try:
            parcours.adopter_proposition_documentaire(
                proposals[1],
                project_id=project.project_id,
                proposal_id="mf4-harmonisation-1-obsolete",
                expected_revision_id=head2.revision_id,
            )
            step("conflit_revision_obsolete", "echec", detail="aucun conflit levé")
        except RevisionConflict as exc:
            step(
                "conflit_revision_obsolete",
                "conflict_explicite",
                code=exc.code,
                expected_revision_id=exc.expected_revision_id,
                current_revision_id=exc.current_revision_id,
            )

        # --- 8. contre-cas : mélodie verrouillée modifiée -------------- #
        tampered_payload = copy.deepcopy(_thaw(proposals[1].document.payload))
        tampered_events = [dict(e) for e in tampered_payload["events"]]
        for ev in tampered_events:
            if isinstance(ev, dict) and ev.get("id") == LOCKED_IDS[0]:
                ev["pitch"] = int(ev["pitch"]) + 1
        tampered_payload["events"] = tampered_events
        # copie gelée par le codec du modèle, comme un document proposé réel
        tampered = MusicalDocument(payload=tampered_payload)
        head_now = parcours.head(project.project_id)
        try:
            parcours.adopter_proposition_documentaire(
                tampered,
                project_id=project.project_id,
                proposal_id="mf4-harmonisation-alteree",
                expected_revision_id=head_now.revision_id,
                locked_event_ids=LOCKED_IDS,
                produced_event_ids=proposals[1].produced_event_ids,
            )
            step("conflit_melodie_modifiee", "echec", detail="aucun conflit levé")
        except LockViolation as exc:
            step(
                "conflit_melodie_modifiee",
                "conflict_explicite",
                code=exc.code,
                violations=(exc.details or {}).get("violations"),
            )

        # --- 9. contre-cas : modification d'intention (réévaluation) ---- #
        avoid_spec = {
            "coordinate_system": "midi_ticks",
            "constraints": [
                {
                    "id": "cad-arrival-3072",
                    "kind": "cadential_arrival",
                    "span_ticks": CADENTIAL_SPAN,
                    "expect": "avoid",
                    "match": dict(CADENTIAL_MATCH),
                }
            ],
        }
        run_avoid = client.evaluate_harmonic_intent(
            spec=avoid_spec,
            project_id=project.project_id,
            observations=evidence,
            profile="gm1",
            end_tick=int(imported.analysis["features"]["end_tick"]),
            name="harmonic-intent-avoid",
        )
        eval_avoid = (
            run_avoid.result.evaluations[0]
            if run_avoid.result and run_avoid.result.evaluations
            else None
        )
        avoid_status = str(eval_avoid.measures.get("harmonic_intent_status")) if eval_avoid else None
        conflicts = [
            {"constraint_id": c.get("constraint_id"), "status": c.get("status")}
            for c in (run_avoid.result.conflicts or ())
        ] if run_avoid.result else []
        step(
            "reevaluation_intention_modifiee",
            "reevalue" if avoid_status == "avoidance_conflict" else "echec",
            expect="avoid",
            harmonic_intent_status=avoid_status,
            conflicts=conflicts,
            summary=eval_avoid.summary if eval_avoid else None,
            note="conflit conditionnel sur témoin exact observé, jamais une impossibilité",
        )

        store.close()

    emit(
        {
            "status": "verticale_complete" if ok else "verticale_incomplete",
            "steps": [s["step"] + ":" + s["status"] for s in steps],
            "limits": [
                "passage = mélodie vocale track 8 (manifest vocal_tracks_zero_based=[8]) de MF4-ArieScore-1 ; "
                "la tonalité Bb majeur des accords déclarés est une intention explicite du parcours, "
                "pas une clé certifiée de l'œuvre (l'arrivée cadentielle observée du moteur vise une "
                "lecture en sol mineur, conservée séparément)",
                "graphie et voix des événements source : inconnues (projection bridge), jamais inférées du canal",
                "les événements alto/ténor/basse produits sont des réalisations SATB du moteur sous soprano "
                "verrouillée ; ni jouabilité, ni style, ni valeur esthétique ne sont certifiés",
                "comparaison sans classement ni gagnant ; l'adoption retient la variante 0 par décision "
                "explicite du parcours, pas par score",
            ],
        }
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
