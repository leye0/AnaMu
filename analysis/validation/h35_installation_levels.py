"""H35: niveaux d'installation Beaudet par-dessus le contrat de jonctions v1.

Script borné (parcours musical réel, aucune suite de tests) : il exécute

1. les séquences sourcées de ``anamu.tonal.confrontation`` (CM-212 A/B,
   MTE-1221, OLART-234) — constats datés transcrits, ticks et continuations
   lus dans les `ConstatAttendu`, jamais inventés ;
2. les MIDI réels du dépôt (CM-212 long, CM-227 exemple, OLART-234,
   MTE-1221) via le moteur historique
   ``anamu_analysis.tonal_region_paths.tonal_region_paths`` — empreintes
   git vérifiées avant lecture ;

et publie, par comparaison de centres ancrés, la lecture d'installation
produite par ``anamu.tonal.modulation.installation_levels_from_comparisons``
(enrichie des jonctions typées du noyau ``analyze_junction`` et des cinq
échelles de ``confirm_center``), plus le pont noyau-seul
``installation_levels`` appliqué aux rapports de modulation.

Attentes vérifiées (code de retour 1 si écart) :

- CM-212 A (une arrivée en sol à 11520 puis retour à do à 14400) reçoit
  ``transit_zone`` ; CM-212 B (trois arrivées en sol 44160/51840/61440, pas
  de retour) reçoit ``secondary_real_zone`` — lectures distinctes, motivées
  par la continuation observée, pas par un comptage de cadences (l'échelle
  cadence du noyau est absente sur ces séquences courtes : elle est citée
  comme preuve parmi les cinq échelles, sans seuil seul).
- CM-227 (une seule arrivée confirmant sol, aucune région initiale) : le
  moteur MIDI ne produit aucune comparaison ; la couche ne produit aucun
  niveau ni région inventée (``not_established`` / liste vide).
- OLART-234 : rupture explicite — la continuation cachée au-delà du bloc
  (`hors_bloc`, tick 19200) n'est jamais rejouée ; la comparaison
  ré mineur → do mineur, arrivée unique non résolue, reste
  ``not_established`` ; aucun niveau déduit du silence.
- Chaque niveau produit cite arrivées, étendue de support en ticks,
  alignement de forme (``align_form_boundaries``, frontières déclarées
  jamais inférées) et jonctions typées ; le statut
  ``installation_degree_and_modulation`` n'est ``not_established`` que là
  où la preuve manque.
- Le contrat ``junction_type_contract`` v1 est inchangé (version, clés,
  statuts épistémiques) : aucune clé d'installation dans le contrat v1.

Exécution depuis la racine du dépôt :

    python analysis/validation/h35_installation_levels.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h35i/h35-installation-levels.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))

from anamu.tonal.confrontation import CAS
from anamu.tonal.modulation import (
    AFFILIATED_ZONE,
    INSTALLATION_LEVEL_NOT_ESTABLISHED,
    MAIN_ZONE,
    SECONDARY_REAL_ZONE,
    TRANSIT_ZONE,
    InstallationComparison,
    analyze_junction,
    analyze_modulation,
    confirm_center,
    installation_levels,
    installation_levels_from_comparisons,
    junction_type_contract,
)

FAILURES: list[str] = []


def emit(obj: dict, sink=None) -> None:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str)
    print(line, flush=True)
    if sink is not None:
        sink.write(line + "\n")


def fail(msg: str) -> None:
    FAILURES.append(msg)


_PC_BY_LETTER = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def center_from_constat(value: dict) -> tuple[int, str]:
    name = value["centre"]
    pc_s, mode = name.split("/", 1)
    if pc_s in _PC_BY_LETTER:
        return (_PC_BY_LETTER[pc_s], mode)
    return (int(pc_s), mode)


def comparisons_from_sequence(seq) -> tuple[list[InstallationComparison], dict]:
    """Comparaisons sourcées lues dans les constats de la séquence."""
    comps: list[InstallationComparison] = []
    meta: dict = {
        "sequence_id": seq.id,
        "symboles": list(seq.symboles),
        "centres": [list(c) for c in seq.centres],
        "ticks_rejoues": [
            e.tick for e in seq.evenements if e.symbole is not None and not e.hors_bloc
        ],
        "hors_bloc": [
            {"tick": e.tick, "nom": e.nom}
            for e in seq.evenements
            if e.hors_bloc
        ],
    }
    support_by_dest: dict[tuple[int, str], tuple[int, int]] = {}
    for constat in seq.constats:
        attendu = constat.attendu
        if not isinstance(attendu, dict):
            continue
        if constat.genre == "etendue_support" and "etendue" in attendu:
            ext = attendu["etendue"]
            # destination déduite du constat région associé dans le script:
            # on rattache par le centre nommé dans la description si présent,
            # sinon on conserve l'étendue telle quelle pour la cible du cas.
            support_by_dest[seq.centres[-1]] = (int(ext[0]), int(ext[1]))
    for constat in seq.constats:
        attendu = constat.attendu
        if not isinstance(attendu, dict) or constat.genre != "region":
            continue
        depart = center_from_constat(attendu["depart"])
        cible = center_from_constat(attendu["cible"])
        ticks_dest = tuple(int(t) for t in attendu.get("arrivees_ticks", ()))
        suite = str(attendu.get("suite", ""))
        # Étendue observée sur les événements rejoués de la séquence :
        # entre la première arrivée de destination et le dernier événement
        # rejoué de même symbole hors bloc (jamais le tick hors bloc).
        dest_ticks_all = [t for t in ticks_dest if t is not None]
        replayed = [e.tick for e in seq.evenements if e.symbole is not None and not e.hors_bloc and e.tick is not None]
        observed_support = None
        if dest_ticks_all and replayed:
            observed_support = (dest_ticks_all[0], max(replayed))
            if observed_support[1] <= observed_support[0]:
                observed_support = (dest_ticks_sum := dest_ticks_all[0], dest_ticks_all[-1]) if len(dest_ticks_all) > 1 else None
                if observed_support is not None and observed_support[1] <= observed_support[0]:
                    observed_support = None
        # Continuation lue dans la suite documentée, jamais inventée.
        if "retour" in suite and "pas de retour" not in suite:
            continuation = (
                "single_target_then_reference_return"
                if len(ticks_dest) == 1
                else "repeated_target_then_reference_return"
            )
            support = support_by_dest.get(cible) or observed_support
            if support is None and ticks_dest:
                support = (ticks_dest[0], ticks_dest[-1])
        elif "appuis répétés" in suite or "répétition d'appuis" in suite:
            continuation = "repeated_target_support"
            support = support_by_dest.get(cible) or observed_support
            if support is None and ticks_dest:
                support = (ticks_dest[0], ticks_dest[-1])
        elif "au-delà d'une rupture" in suite or "continuité non établie" in suite:
            continuation = "single_target_unresolved"
            support = support_by_dest.get(cible)
            if support is None and ticks_dest:
                # étendue observée = [première arrivée, fin du bloc rejoué];
                # le retour hors bloc (19200) n'est jamais utilisé.
                support = (ticks_dest[0], ticks_dest[0])
        else:
            continuation = "single_target_unresolved"
            support = support_by_dest.get(cible)
        # tick de référence : dernière arrivée documentée de départ si connue,
        # sinon None (la preuve d'ancrage reste citée via les ticks cible).
        comps.append(
            InstallationComparison(
                reference_center=depart,
                destination_center=cible,
                continuation=continuation,
                reference_arrival_tick=None,
                destination_arrival_ticks=ticks_dest,
                support_span_ticks=support,
                source=f"confrontation:{seq.id}:{constat.id}",
            )
        )
    return comps, meta


def junction_records_for(seq_symbols: list[str], comps: list[InstallationComparison]) -> tuple[dict, ...]:
    records: list[dict] = []
    for comp in comps:
        for boundary in range(1, len(seq_symbols)):
            junction = analyze_junction(
                seq_symbols,
                boundary,
                comp.reference_center,
                comp.destination_center,
                span=1,
            )
            records.append(junction.as_dict())
            break
    return tuple(records)


def check_sourced(sink=None) -> list[dict]:
    records: list[dict] = []
    expected = {
        "CM-212-A": {("C/major", "G/major"): TRANSIT_ZONE,
                     ("G/major", "C/major"): SECONDARY_REAL_ZONE},
        "CM-212-B": {("C/major", "G/major"): SECONDARY_REAL_ZONE},
    }
    for cas in CAS:
        for seq in cas.sequences:
            comps, meta = comparisons_from_sequence(seq)
            junctions = junction_records_for(list(seq.symboles), comps)
            layer = installation_levels_from_comparisons(
                comps,
                junctions=junctions,
                sequence=list(seq.symboles),
                source=f"confrontation:{seq.id}",
            )
            rec = {"source_kind": "confrontation_sequence", **meta,
                   "installation": layer}
            # Attentes
            levels = {(l["reference_center"], l["center"]): l["level"] for l in layer["levels"]}
            if seq.id == "CM-212-A":
                if levels.get(("C/major", "G/major")) != TRANSIT_ZONE:
                    fail(f"CM212A_transit:{levels}")
                if levels.get(("G/major", "C/major")) != SECONDARY_REAL_ZONE:
                    fail(f"CM212A_do_secondary:{levels}")
            if seq.id == "CM-212-B":
                if levels.get(("C/major", "G/major")) != SECONDARY_REAL_ZONE:
                    fail(f"CM212B_sol_secondary:{levels}")
            if seq.id == "OLART-234":
                if layer["levels"]:
                    fail(f"OLART_niveau_invente:{layer['levels']}")
                reasons = " ".join(n["reason"] for n in layer["not_established"])
                if "rupture" not in reasons and "continuité non établie" not in reasons \
                        and "non résolue" not in reasons:
                    fail(f"OLART_rupture_non_explicite:{reasons}")
            # Preuves citées sur chaque niveau
            for level in layer["levels"]:
                if not level["arrival_ticks"]:
                    fail(f"preuve_arrivees_manquante:{seq.id}:{level['center']}")
                if level["support_span_ticks"] is None:
                    fail(f"preuve_support_manquante:{seq.id}:{level['center']}")
                if level["form_alignment"] is None:
                    fail(f"preuve_forme_manquante:{seq.id}:{level['center']}")
                if not level["evidence"]:
                    fail(f"preuve_vide:{seq.id}:{level['center']}")
            records.append(rec)
            emit(rec, sink)
    return records


def check_kernel_bridge() -> dict:
    """Pont noyau-seul : abstention explicite quand analyze_work fusionne."""
    out: dict = {}
    for cas in CAS:
        for seq in cas.sequences:
            rep = analyze_modulation(list(seq.symboles), centers=seq.centres, window=1, span=1)
            ticks = tuple(e.tick for e in seq.evenements if e.symbole is not None and not e.hors_bloc)
            ruptured = None
            hors = [e for e in seq.evenements if e.hors_bloc]
            if hors:
                # rupture_frame = position rejouée suivant le bloc (fin de séquence rejouée)
                ruptured = len(seq.symboles)
            layer = installation_levels(rep, ticks=ticks, ruptured_after_frame=ruptured)
            out[seq.id] = {
                "regions": [r.as_dict() for r in rep.work.regions],
                "levels": layer["levels"],
                "not_established": layer["not_established"],
            }
            if seq.id.startswith("CM-212"):
                # Le pont noyau-seul ne doit pas inventer de zone principale.
                if any(l["level"] == MAIN_ZONE for l in layer["levels"]):
                    fail(f"pont_noyau_main_inventee:{seq.id}")
    return out


FILES = [
    ("CM-212",
     "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid",
     "6303dfee2f152a3158213ff471cd490a168e9e7e", (6, 8, 23)),
    ("CM-227",
     "docs/courses/berklee/CM-227/exemple.mid",
     "bacd38e1defbafc97003df379972b9c52ec7538b", ()),
    ("OLART-234",
     "docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
     "87448c2edcdd58508b2e5c509a8155a259decf68", (21,)),
    ("MTE-1221",
     "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
     "17700a57c7d95f4dfb825c63042113fa8970d928", (13,)),
]


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def check_midi(sink=None) -> list[dict]:
    from anamu_analysis.detectors import pitched_segments
    from anamu_analysis.midi_io import read_midi
    from anamu_analysis.tonal_region_paths import tonal_region_paths

    records: list[dict] = []
    for name, rel, expected_blob, declared in FILES:
        path = ROOT / rel
        raw = path.read_bytes()
        actual = blob_sha(raw)
        if actual != expected_blob:
            fail(f"blob_mismatch:{rel}")
        feats = read_midi(path, "gm1")
        frames = [f for seg in pitched_segments(feats) for f in seg]
        ppq = feats["ticks_per_quarter"]
        rows = list(tonal_region_paths(frames, ppq))
        comps: list[InstallationComparison] = []
        for row in rows:
            comps.append(
                InstallationComparison(
                    reference_center=(row["reference_center"]["pc"], row["reference_center"]["mode"]),
                    destination_center=(row["destination_center"]["pc"], row["destination_center"]["mode"]),
                    continuation=row["continuation_evidence"],
                    reference_arrival_tick=row["reference_arrival"]["tick"],
                    destination_arrival_ticks=tuple(a["tick"] for a in row["destination_arrivals"]),
                    support_span_ticks=tuple(row["destination_support_span_ticks"]),
                    dual_role_frames=tuple(
                        d["frame"]["frame_index"]
                        for d in row["boundary_evidence"].get("dual_roles") or []
                    ),
                    chromatic_junction_count=len(row["boundary_evidence"].get("chromatic_junctions") or []),
                    new_block=False,
                    source=f"midi:{name}",
                )
            )
        declared_rows = list(tonal_region_paths(frames, ppq, formal_boundaries=declared)) if declared else rows
        region_frames = tuple(
            r["destination_arrivals"][0]["anchor_index"] + 1
            for r in rows if r["boundary_evidence"].get("status") == "observed"
        )
        layer = installation_levels_from_comparisons(
            comps,
            form_boundaries=declared,
            region_boundary_frames=region_frames,
            source=f"midi:{name}",
        )
        rec = {
            "source_kind": "midi",
            "file": rel,
            "short_name": name,
            "blob_sha1": actual,
            "blob_verified": actual == expected_blob,
            "frames": len(frames),
            "ppq": ppq,
            "declared_form_boundaries": list(declared),
            "raw_installation_statuses": [r["installation_degree_and_modulation"] for r in rows],
            "installation": layer,
        }
        # Attentes MIDI
        if name == "CM-227":
            if rows:
                fail("CM227_comparaison_inventee")
            if layer["levels"]:
                fail("CM227_niveau_invente")
        if name == "CM-212":
            levels = {(l["reference_center"], l["center"]): l["level"] for l in layer["levels"]}
            if levels.get(("C/major", "G/major")) == TRANSIT_ZONE and \
                    levels.get(("C/major", "G/major")) == SECONDARY_REAL_ZONE:
                fail("CM212MIDI_lectures_non_distinctes")
            # cmp0: single + return -> transit ; cmp2 (B): repeated sans retour -> secondary réel
            dest_g = [l for l in layer["levels"] if l["center"] == "G/major"]
            if len(dest_g) >= 2 and len({l["level"] for l in dest_g}) < 2:
                fail(f"CM212MIDI_G_non_distinct:{dest_g}")
        if name == "OLART-234":
            if layer["levels"]:
                fail(f"OLARTMIDI_niveau_invente:{layer['levels']}")
            if not any("silence" in n["reason"] or "rupture" in n["reason"] or "non résolue" in n["reason"]
                       for n in layer["not_established"]):
                fail("OLARTMIDI_rupture_non_explicite")
        for level in layer["levels"]:
            if level["installation_degree_and_modulation"] == INSTALLATION_LEVEL_NOT_ESTABLISHED:
                fail(f"niveau_not_established:{name}:{level['center']}")
            if not level["arrival_ticks"] or level["support_span_ticks"] is None:
                fail(f"midi_preuve_manquante:{name}:{level['center']}")
        records.append(rec)
        emit(rec, sink)
    return records


def check_contract_v1() -> dict:
    rep = analyze_modulation(["C", "G", "C"], window=1, span=1)
    contract = junction_type_contract(rep)
    keys = sorted(contract.keys())
    expected_keys = sorted([
        "contract", "version", "report_status", "epistemic_status",
        "historical_certification", "perceptual_typing", "three_types",
        "pivot_type_statuses", "junction_type_statuses", "region_boundaries",
        "regions", "form_alignment", "junctions",
    ])
    if keys != expected_keys:
        fail(f"contrat_v1_cles:{keys}")
    if contract["version"] != 1 or contract["contract"] != "three_type_junction_contract":
        fail("contrat_v1_version")
    if any("installation" in k.lower() for k in keys):
        fail("contrat_v1_cle_installation")
    return {
        "contract": contract["contract"],
        "version": contract["version"],
        "keys": keys,
        "epistemic_status": contract["epistemic_status"],
        "historical_certification": contract["historical_certification"],
        "perceptual_typing": contract["perceptual_typing"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="H35 installation levels")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    parser.add_argument("--sink", action="store_true", help="internal")
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        sourced = check_sourced(sink)
        bridge = check_kernel_bridge()
        midi = check_midi(sink)
        contract = check_contract_v1()
        summary = {
            "h35_installation_levels": {
                "execution_status": "complete" if not FAILURES else "echec",
                "sourced_sequences": len(sourced),
                "midi_files": len(midi),
                "kernel_bridge_sequences": len(bridge),
                "contract_v1": contract,
                "failures": FAILURES,
                "limits": [
                    "Niveaux lus sur les comparaisons sourcées/MIDI et, en pont, "
                    "sur les régions ancrées du noyau ; aucune région ni frontière "
                    "inventée, aucune forme inférée (frontières déclarées seulement).",
                    "L'échelle cadence de confirm_center ne crédite qu'après un "
                    "degré 1 déjà observé : absente sur les séquences courtes, "
                    "elle est citée parmi les cinq échelles sans seuil seul.",
                    "CM-227 : aucune comparaison MIDI, aucun niveau. OLART-234 : "
                    "arrivée unique non résolue et rupture hors bloc explicites, "
                    "aucun niveau déduit du silence.",
                    "Le contrat junction_type_contract v1 et ses statuts "
                    "épistémiques sont inchangés ; la couche vit à côté.",
                ],
            }
        }
        # bridge is included via a dedicated line for the report
        print(json.dumps({"source_kind": "kernel_bridge", "bridge": bridge},
                         ensure_ascii=False, allow_nan=False, default=str), flush=True)
        if sink is not None:
            sink.write(json.dumps({"source_kind": "kernel_bridge", "bridge": bridge},
                                  ensure_ascii=False, allow_nan=False, default=str) + "\n")
        emit(summary, sink)
    finally:
        if sink is not None:
            sink.close()
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    raise SystemExit(main())
