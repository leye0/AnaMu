"""H33 parcours: predicat d'intention par mecanisme d'intervention.

Execute le moteur natif (``analyse --harmonic-intent`` via
``anamu_analysis.engine.analyse``) sur HR-212, HR-112 et CM-212 avec les
specs versionnees sous ``analysis/validation/intents/``, relit les statuts
et les temoins, et ecrit les rapports sous le repertoire tmp demande.
Aucune suite de tests : parcours musical reel sur les entrees du depot.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
from anamu_analysis.engine import analyse  # noqa: E402

TMP = Path("/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h33")
TMP.mkdir(parents=True, exist_ok=True)

HR212_HIST = ROOT / "analysis/validation/intents/hr212.json"
H33_SPEC = ROOT / "analysis/validation/intents/h33-intervention-kind.json"
HR212_MID = ROOT / "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid"
HR112_MID = ROOT / "docs/courses/berklee/HR-112/exemple.mid"
CM212_MID = ROOT / "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid"


def _by_id(report):
    return {c["id"]: c for c in report["harmonic_intent"]["constraints"]}


def _split(spec_path, prefix, out_name):
    spec = json.loads(spec_path.read_text())
    sub = {"coordinate_system": spec["coordinate_system"],
           "constraints": [c for c in spec["constraints"] if c["id"].startswith(prefix)]}
    out = TMP / out_name
    out.write_text(json.dumps(sub, indent=1))
    return out


def main():
    checks = []

    def check(label, ok, detail=""):
        checks.append({"check": label, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + label + (f" — {detail}" if detail else ""))

    # 1. Six intentions historiques HR-212 inchangees.
    hist = analyse(HR212_MID, profile="gm1", harmonic_intent=HR212_HIST)
    (TMP / "hr212-historique.json").write_text(json.dumps(hist["harmonic_intent"], indent=1))
    by = _by_id(hist)
    check("hr212-hist-iv-v-i-supported", by["iv-v-i"]["status"] == "supported", by["iv-v-i"]["status"])
    check("hr212-hist-strict-substitution_only", by["strict-ii-v-i"]["status"] == "substitution_only", by["strict-ii-v-i"]["status"])
    check("hr212-hist-alternative-supported", by["alternative-slot"]["status"] == "supported", by["alternative-slot"]["status"])
    check("hr212-hist-avoid-conflict", by["avoid-iv-v-i"]["status"] == "avoidance_conflict", by["avoid-iv-v-i"]["status"])
    check("hr212-hist-deceptive-supported", by["deceptive-arrival"]["status"] == "supported", by["deceptive-arrival"]["status"])
    check("hr212-hist-unfulfilled-not_demonstrated", by["unfulfilled-authentic"]["status"] == "not_demonstrated", by["unfulfilled-authentic"]["status"])

    # 2. Predicat interpolé : portée exacte -> supported, décalée d'une ancre -> not_demonstrated.
    cm_spec = _split(H33_SPEC, "cm212", "cm212-spec.json")
    cm = analyse(CM212_MID, profile="gm1", harmonic_intent=cm_spec)
    (TMP / "cm212-h33.json").write_text(json.dumps(cm["harmonic_intent"], indent=1))
    by = _by_id(cm)
    exact = by["cm212-interpolated-iv-v-i-exact"]
    wits = exact.get("matching_witnesses") or []
    check("cm212-interpolated-exact-supported", exact["status"] == "supported", exact["status"])
    check("cm212-interpolated-exact-witness-kind",
          bool(wits) and wits[0].get("intervention_kind") == "adjacent_predominant_interpolation_candidate"
          and isinstance(wits[0].get("observation_index"), int),
          str(wits[0].get("intervention_anchors") if wits else None))
    shifted = by["cm212-interpolated-shifted-one-anchor"]
    check("cm212-interpolated-shifted-not_demonstrated", shifted["status"] == "not_demonstrated", shifted["status"])
    check("cm212-pleonastic-supported", by["cm212-pleonastic-exact"]["status"] == "supported", by["cm212-pleonastic-exact"]["status"])
    check("cm212-interpolated-position-supported", by["cm212-interpolated-position-exact"]["status"] == "supported", by["cm212-interpolated-position-exact"]["status"])
    check("cm212-avoid-conflict", by["cm212-avoid-interpolation-exact"]["status"] == "avoidance_conflict", by["cm212-avoid-interpolation-exact"]["status"])

    # 3. Substitution seule -> substitution_only sans allow, supported avec allow.
    hr112_spec = _split(H33_SPEC, "hr112", "hr112-spec.json")
    hr112 = analyse(HR112_MID, profile="gm1", harmonic_intent=hr112_spec)
    (TMP / "hr112-h33.json").write_text(json.dumps(hr112["harmonic_intent"], indent=1))
    by = _by_id(hr112)
    check("hr112-applied-substitution-only", by["hr112-applied-substitution-only"]["status"] == "substitution_only", by["hr112-applied-substitution-only"]["status"])
    check("hr112-applied-substitution-allowed", by["hr112-applied-substitution-allowed"]["status"] == "supported", by["hr112-applied-substitution-allowed"]["status"])

    hr212_spec = _split(H33_SPEC, "hr212", "hr212-spec.json")
    hr212 = analyse(HR212_MID, profile="gm1", harmonic_intent=hr212_spec)
    (TMP / "hr212-h33.json").write_text(json.dumps(hr212["harmonic_intent"], indent=1))
    by = _by_id(hr212)
    check("hr212-iv-for-ii-substitution_only", by["hr212-iv-for-ii-substitution-only"]["status"] == "substitution_only", by["hr212-iv-for-ii-substitution-only"]["status"])
    check("hr212-interpolated-alone-not-supported", by["hr212--interpolated-alone-not-supported"]["status"] == "not_demonstrated", by["hr212--interpolated-alone-not-supported"]["status"])

    # 4. Profil non-gm1 sur midi_ticks -> blocked_input_or_detector.
    unk = analyse(CM212_MID, profile="unknown", harmonic_intent=cm_spec)
    (TMP / "cm212-h33-unknown.json").write_text(json.dumps(unk["harmonic_intent"], indent=1))
    check("cm212-unknown-blocked", all(c["status"] == "blocked_input_or_detector" for c in unk["harmonic_intent"]["constraints"]),
          str([c["status"] for c in unk["harmonic_intent"]["constraints"]]))

    # 5. Kind hors vocabulaire -> rejet a la validation de la spec.
    bad = {"coordinate_system": "midi_ticks", "constraints": [{
        "id": "bad-kind", "kind": "formula", "span_ticks": [15360, 21120], "expect": "require",
        "match": {"name": "subdominant_dominant_tonic", "tonic_pc": 0, "mode": "major",
                  "terminal": "tonic_arrival", "intervention_kind": "not_an_emitted_kind"}}]}
    bad_path = TMP / "bad-kind.json"
    bad_path.write_text(json.dumps(bad))
    try:
        analyse(CM212_MID, profile="gm1", harmonic_intent=bad_path)
        check("bad-kind-rejected", False, "aucune erreur")
    except ValueError as exc:
        check("bad-kind-rejected", "intervention" in str(exc), str(exc))

    # 6. Kind formula (avec intervention_kind) rejete sur score_ticks.
    score = {"coordinate_system": "score_ticks", "constraints": [{
        "id": "score-formula", "kind": "formula", "span_ticks": [0, 1000], "expect": "require",
        "match": {"name": "subdominant_dominant_tonic", "intervention_kind": "pleonastic_pair_candidate"}}]}
    score_path = TMP / "score-spec.json"
    score_path.write_text(json.dumps(score))
    try:
        analyse(CM212_MID, profile="gm1", harmonic_intent=score_path)
        check("score-ticks-formula-rejected", False, "aucune erreur")
    except ValueError as exc:
        check("score-ticks-formula-rejected", "score_ticks" in str(exc), str(exc))

    summary = {"checks": checks, "passed": sum(1 for c in checks if c["ok"]), "total": len(checks)}
    (TMP / "h33-summary.json").write_text(json.dumps(summary, indent=1))
    print(f"== {summary['passed']}/{summary['total']} controles ; rapports sous {TMP}")
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
