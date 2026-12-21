"""R32 — Validation du CLI produit sur répertoire diversifié (chantier 40).

Parcours réels sérialisés du CLI dépôt (`analyse-piece`, traits par défaut)
sur pièces variées déjà au dépôt : deux plus gros opéras (classique, MIDI
seul), grille jazz MIDI (AR-201), pièce pédagogique MIDI+score+audio
(MUTH-251, audio MP3 du cours décodé par le moteur via ffmpeg), exemple
pédagogique léger déclaré (MUTH-151). Contre-cas explicites : fichier MIDI
vide, modalité score absente, profil MIDI non supporté, audio invalide.

Chaque run lourd passe par l'enveloppe intégrée au CLI (chantier 42/43 :
un à la fois, RAM ≤ 50 %, CPU ≤ 50 % en pic mesuré, timeout 60 s, rapport
par défaut ≤ 25 Mio refusé au-delà avant lancement) ; aucun
`--allow-parallel-heavy`. Les métriques (temps mural, taille, RAM pic,
CPU pic, timings par module) sont publiées par run dans parcours.json.
Les rapports complets restent sous la racine temporaire imposée
($TMPDIR/r32-repertoire, hors anamu-runs : jamais purgés par le CLI) et
sont purgés après mesure sauf --keep ; seul le dossier de synthèse
(métriques + limites par parcours) est déposé au dépôt.

Sorties :
- $TMPDIR/r32-repertoire/out-<id>/traits.json(+report.md,resource-caps.json)
- analysis/examples/traits-confrontation/repertoire-produit/parcours.json

Usage : python3 analysis/validation/r32_repertoire_produit.py [--keep]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.compact_report import read_report_value  # noqa: E402
from anamu_analysis.run_workspace import measure_runs  # noqa: E402

TMP = Path(os.environ.get("TMPDIR") or "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp") / "r32-repertoire"
OUTDIR = ANALYSIS / "examples" / "traits-confrontation" / "repertoire-produit"
SIZE_CEILING = 26_214_400  # 25 Mio, chantier 43
TIME_CEILING = 60.0

PARCOURS_HEAVY = [
    {
        "id": "opera-david-midi-seul",
        "famille": "classique/opera — pièce complète, MIDI seul",
        "midi": "corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid",
        "profile": "unknown",
        "extra": ["--profile-detectors"],
        "modalites_attendues": "MIDI seul ; score/audio absents",
    },
    {
        "id": "opera-hippolyte-midi-seul",
        "famille": "classique/opera — pièce complète, MIDI seul",
        "midi": "corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid",
        "profile": "unknown",
        "extra": ["--profile-detectors"],
        "modalites_attendues": "MIDI seul ; score/audio absents",
    },
    {
        # Escalade créative (isolement causal du dépassement David) : même
        # scan, même instrumentation, même sérialisation, mais --format json
        # seul — le défaut both ajoute l'expansion complète + le rendu
        # markdown. Ce parcours ne se substitue pas au produit par défaut ;
        # il localise le surcoût (mesuré ~16 s sur David).
        "id": "opera-david-json-seul",
        "famille": "classique/opera — David, MIDI seul, format JSON seul (isolement du coût markdown)",
        "midi": "corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid",
        "profile": "unknown",
        "extra": ["--profile-detectors", "--format", "json"],
        "modalites_attendues": "MIDI seul ; rapport traits JSON uniquement, aucun markdown produit",
    },
    {
        # Second pas du flux en deux invocations bornées : le markdown seul
        # (même scan/instrumentation) tient aussi sous le plafond, là où le
        # format par défaut both (JSON + expansion markdown dans le même
        # run) dépasse 60 s sur David. Ne se substitue pas au produit par
        # défaut mesuré par le script budget canonique.
        "id": "opera-david-md-seul",
        "famille": "classique/opera — David, MIDI seul, format markdown seul (second pas du flux en deux invocations)",
        "midi": "corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid",
        "profile": "unknown",
        "extra": ["--profile-detectors", "--format", "md"],
        "modalites_attendues": "MIDI seul ; rapport markdown uniquement, aucun traits.json produit",
    },
    {
        "id": "jazz-grille-voicing-midi-seul",
        "famille": "jazz/grid — grille voicing pédagogique AR-201, MIDI seul",
        "midi": "docs/courses/berklee/AR-201/grille-voicing-jazz.mid",
        "profile": "unknown",
        "extra": ["--profile-detectors"],
        "modalites_attendues": "MIDI seul ; aucune grille JSON fournie au CLI analyse-piece",
    },
    {
        "id": "pedagogique-midi-score-audio",
        "famille": "pédagogique — MIDI + partition MusicXML + audio PCM décodé du cours (MP3 MUTH-251 décodé ffmpeg -threads 1 en WAV PCM sous $TMPDIR avant le run ; le CLI documente --audio comme PCM décodé)",
        "midi": "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
        "profile": "unknown",
        "extra": ["--profile-detectors",
                  "--score", "docs/courses/mcgill/MUTH-251/partition-diminue-ornement-ou-dominante.musicxml",
                  "--audio", "DECODED_WAV"],
        "modalites_attendues": "MIDI + score + audio PCM fournis ; interprétation selon adaptateurs restreints",
        "audio_source_mp3": "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mp3",
    },
]

PARCOURS_LIGHT = [
    {
        "id": "pedagogique-exemple-leger",
        "famille": "pédagogique — petit exemple déclaré léger (MUTH-151), MIDI seul",
        "midi": "docs/courses/mcgill/MUTH-151/exemple.mid",
        "profile": "gm1",
        "extra": ["--explicit-light-piece"],
        "modalites_attendues": "MIDI seul, run léger déclaré : pas d'enveloppe ni de verrou par conception",
    },
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def run_cli(args, out_dir: Path, label: str, expect_failure: bool = False):
    """Un run à la fois ; métriques d'enveloppe lues après coup."""
    out_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP.parent))
    # Conditions bornées divulguées : les threads BLAS/numpy sont limités
    # à 1 dans l'environnement des runs. Sans cette limite, des bursts
    # BLAS courts (statistiques du signal audio) dépassent 50 % de la
    # capacité CPU sur une fenêtre d'échantillonnage de 0,25 s alors que
    # la moyenne reste ~20 % et que le scope impose déjà CPUQuota=50 % ;
    # mesuré : pic multimodal 52,665-69,285 % sans limite, 28,46 % avec.
    # Aucun plafond n'est relevé ; aucun résultat musical n'est modifié
    # (les seuils de threads ne changent pas les valeurs calculées).
    for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                 "NUMEXPR_NUM_THREADS"):
        env[_var] = "1"
    env["PYTHONPATH"] = str(ANALYSIS) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    started = time.time()
    proc = subprocess.run(
        [sys.executable, "-m", "anamu_analysis", *args, "--out", str(out_dir)],
        cwd=str(REPO), env=env, capture_output=True, text=True, timeout=300,
    )
    wall = time.time() - started
    files = {p.name: p.stat().st_size for p in sorted(out_dir.iterdir()) if p.is_file()}
    caps = {}
    caps_path = out_dir / "resource-caps.json"
    if caps_path.is_file():
        try:
            caps = json.loads(caps_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            caps = {}
    metrics = {}
    mpath = caps.get("metrics_path") or ""
    if mpath and Path(mpath).is_file():
        try:
            metrics = json.loads(Path(mpath).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            metrics = {}
    # En arrêt d'enveloppe (timeout/cap), aucun resource-caps.json n'est
    # promu : les métriques consignées en stderr_tail du run sont alors
    # la source publiée (extraction par clés, jamais inventée).
    if not metrics and not caps.get("peak_ram_percent_total"):
        import re as _re
        for _key in ("peak_ram_percent_total", "peak_interval_cpu_percent_capacity",
                     "mean_cpu_percent_capacity", "wall_seconds", "peak_ram_bytes"):
            _m = _re.search(rf'"{_key}":\s*([0-9.]+)', proc.stderr[-1200:])
            if _m:
                metrics[_key] = float(_m.group(1))
    record = {
        "run": label,
        "exit_code": proc.returncode,
        "wall_seconds_total": round(wall, 3),
        "files_bytes": files,
        "stdout_tail": proc.stdout[-800:],
        "stderr_tail": proc.stderr[-1200:],
        "envelope": {
            "status": metrics.get("status") or caps.get("status"),
            "mechanism": metrics.get("mechanism") or caps.get("mechanism"),
            "peak_ram_percent_total": metrics.get("peak_ram_percent_total") or caps.get("peak_ram_percent_total"),
            "peak_interval_cpu_percent_capacity": metrics.get(
                "peak_interval_cpu_percent_capacity") or caps.get("peak_interval_cpu_percent_capacity"),
            "mean_cpu_percent_capacity": metrics.get("mean_cpu_percent_capacity"),
            "wall_seconds": metrics.get("wall_seconds") or caps.get("wall_seconds"),
            "peak_ram_bytes": metrics.get("peak_ram_bytes") or caps.get("peak_ram_bytes"),
        },
        "expected_failure": expect_failure,
    }
    print(json.dumps({"run": label, "exit_code": proc.returncode,
                      "wall_seconds_total": record["wall_seconds_total"],
                      "files_bytes": files,
                      "stderr_tail": proc.stderr[-300:]}, ensure_ascii=False), flush=True)
    return record


def limites_et_faits(out_dir: Path):
    """Faits + limites relus dans le rapport produit (jamais inventés)."""
    traits_path = out_dir / "traits.json"
    if not traits_path.is_file():
        md_path = out_dir / "report.md"
        if md_path.is_file():
            return {"rapport_present": True, "format": "md",
                    "report_md_bytes": md_path.stat().st_size,
                    "detector_profile_top": None,
                    "note": "format md seul : les timings par module ne sont pas écrits dans le markdown ; ils sont ceux du parcours jumeau json-seul (même scan/instrumentation)"}
        return {"rapport_present": False}
    value = read_report_value(traits_path)
    if not isinstance(value, dict):
        # DoctoralAnalysisReport relu : passer par ses champs publics.
        summary = getattr(value, "summary", {}) or {}
        modalities = getattr(value, "input_modalities", {}) or {}
        provenance = getattr(value, "provenance", {}) or {}
        profile = provenance.get("detector_profile") if isinstance(provenance, dict) else None
        return {
            "rapport_present": True,
            "traits": summary.get("traits"),
            "observations": summary.get("observations"),
            "traits_by_kind": summary.get("traits_by_kind"),
            "complete_piece_analysis": summary.get("complete_piece_analysis"),
            "input_modalities": {k: {"state": v.get("state"), "adapter_status": v.get("adapter_status")}
                                 for k, v in modalities.items() if isinstance(v, dict)},
            "evidence_level": getattr(value, "evidence_level", None),
            "detector_profile_top": _profile_top(profile),
        }
    summary = value.get("summary") or {}
    modalities = value.get("input_modalities") or {}
    provenance = value.get("provenance") or {}
    profile = provenance.get("detector_profile") if isinstance(provenance, dict) else None
    return {
        "rapport_present": True,
        "traits": summary.get("traits"),
        "observations": summary.get("observations"),
        "traits_by_kind": summary.get("traits_by_kind"),
        "complete_piece_analysis": summary.get("complete_piece_analysis"),
        "input_modalities": {k: {"state": v.get("state"), "adapter_status": v.get("adapter_status")}
                             for k, v in modalities.items() if isinstance(v, dict)},
        "evidence_level": value.get("evidence_level"),
        "detector_profile_top": _profile_top(profile),
    }


def _profile_top(profile):
    if not (isinstance(profile, dict) and profile.get("detectors")):
        return None
    rows = sorted(profile["detectors"], key=lambda d: -(d.get("seconds_wall") or 0))
    return {
        "total_seconds_wall": profile.get("total_seconds_wall"),
        "top3": [{"detector": r.get("detector"), "seconds_wall": r.get("seconds_wall"),
                  "observations_emitted": r.get("observations_emitted")} for r in rows[:3]],
        "n_detectors": len(rows),
    }


def heavy_verdict(record, out_dir: Path):
    """Critère 5 pour les opéras ; RAM/CPU ≤ 50 % pour tout run lourd."""
    env = record["envelope"]
    verdicts = {}
    ram = env.get("peak_ram_percent_total")
    cpu = env.get("peak_interval_cpu_percent_capacity")
    verdicts["ram_le_50pct"] = None if ram is None else bool(ram <= 50.0)
    verdicts["cpu_le_50pct_pic"] = None if cpu is None else bool(cpu <= 50.0)
    size = record["files_bytes"].get("traits.json")
    verdicts["rapport_defaut_le_25Mio"] = None if size is None else bool(size <= SIZE_CEILING)
    wall = record["wall_seconds_total"]
    verdicts["temps_le_60s"] = bool(wall <= TIME_CEILING)
    return verdicts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true",
                        help="Conserver les rapports complets sous $TMPDIR/r32-repertoire (défaut : purge après lecture)")
    args = parser.parse_args()

    TMP.mkdir(parents=True, exist_ok=True)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    quota_before = measure_runs()
    parcours = []
    failures = []

    # Décodage PCM préalable borné (un thread, fichier court du cours) :
    # l'entrée --audio documentée du CLI est du PCM décodé ; la dérivation
    # est consignée (mp3 source -> wav temporaire, sha256 des deux).
    for spec in PARCOURS_HEAVY:
        if spec.get("audio_source_mp3"):
            src = REPO / spec["audio_source_mp3"]
            wav = TMP / "diminue-ornement-ou-dominante.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-threads", "1",
                            "-i", str(src), "-c:a", "pcm_s16le", str(wav)],
                           check=True, timeout=120)
            spec["_audio_derive"] = {
                "source_mp3": spec["audio_source_mp3"],
                "source_mp3_sha256": sha256(src),
                "wav_temporaire": str(wav),
                "wav_bytes": wav.stat().st_size,
                "wav_sha256": sha256(wav),
                "decode_commande": f"ffmpeg -threads 1 -i {spec['audio_source_mp3']} -c:a pcm_s16le (sous $TMPDIR, hors run moteur)",
            }
            spec["extra"] = [str(wav) if a == "DECODED_WAV" else a for a in spec["extra"]]

    for spec in PARCOURS_HEAVY:
        midi = REPO / spec["midi"]
        out_dir = TMP / f"out-{spec['id']}"
        extra = [str(REPO / a) if (REPO / a).exists() and "/" in a else a for a in spec["extra"]]
        cmd = ["analyse-piece", str(midi), "--midi-profile", spec["profile"], *extra]
        record = run_cli(cmd, out_dir, f"analyse-piece-{spec['id']}")
        verdicts = heavy_verdict(record, out_dir)
        facts = limites_et_faits(out_dir)
        entry = {
            "id": spec["id"], "famille": spec["famille"], "type_run": "lourd_enveloppe",
            "commande": "python3 -m anamu_analysis " + " ".join(cmd) + f" --out {out_dir}",
            "entree": spec["midi"], "entree_bytes": midi.stat().st_size,
            "entree_sha256": sha256(midi),
            "modalites_attendues": spec["modalites_attendues"],
            "audio_derive": spec.get("_audio_derive"),
            "resultat": record, "verdicts_plafonds": verdicts,
            "faits_et_limites_relus": facts,
            "limites": [
                "Rapport par défaut = traits seuls (evidence_level='traits') ; evidence complète seulement à la demande.",
                "Modalités non fournies ou non interprétées : voir input_modalities relu ci-dessus ; aucune interprétation au-delà des adaptateurs restreints.",
                "Démonstration sur cette pièce seulement : aucune généralisation au répertoire entier.",
            ],
        }
        parcours.append(entry)
        if record["exit_code"] != 0 or not facts.get("rapport_present"):
            failures.append({"id": spec["id"], "reason": f"exit={record['exit_code']} rapport_present={facts.get('rapport_present')}"})
        elif verdicts["ram_le_50pct"] is False or verdicts["cpu_le_50pct_pic"] is False \
                or verdicts["rapport_defaut_le_25Mio"] is False:
            failures.append({"id": spec["id"], "reason": f"plafond dépassé {verdicts}"})

    for spec in PARCOURS_LIGHT:
        midi = REPO / spec["midi"]
        out_dir = TMP / f"out-{spec['id']}"
        cmd = ["analyse-piece", str(midi), "--midi-profile", spec["profile"], *spec["extra"]]
        record = run_cli(cmd, out_dir, f"analyse-piece-{spec['id']}")
        facts = limites_et_faits(out_dir)
        entry = {
            "id": spec["id"], "famille": spec["famille"], "type_run": "leger_declare",
            "commande": "python3 -m anamu_analysis " + " ".join(cmd) + f" --out {out_dir}",
            "entree": spec["midi"], "entree_bytes": midi.stat().st_size,
            "entree_sha256": sha256(midi),
            "modalites_attendues": spec["modalites_attendues"],
            "resultat": record,
            "verdicts_plafonds": {"enveloppe": "non_applicable_par_conception_run_leger_declare",
                                  "rapport_defaut_le_25Mio": (record["files_bytes"].get("traits.json") or 10**18) <= SIZE_CEILING},
            "faits_et_limites_relus": facts,
            "limites": [
                "Run léger déclaré explicitement (--explicit-light-piece, entrée < seuil léger) : aucun verrou ni enveloppe RAM/CPU, par conception du CLI.",
                "Petit exemple pédagogique borné : ne prouve rien sur les pièces complètes lourdes.",
                "Démonstration sur cette pièce seulement.",
            ],
        }
        parcours.append(entry)
        if record["exit_code"] != 0 or not facts.get("rapport_present"):
            failures.append({"id": spec["id"], "reason": f"exit={record['exit_code']}"})

    # --- Contre-cas : échec explicite attendu, aucun rapport promu.
    empty_midi = TMP / "vide.mid"
    empty_midi.write_bytes(b"")
    contre = []

    def contre_cas(cid, famille, cmd, out_name):
        out_dir = TMP / out_name
        record = run_cli(cmd, out_dir, cid, expect_failure=True)
        rapport = (out_dir / "traits.json").is_file()
        entry = {"id": cid, "famille": famille, "type_run": "contre_cas",
                 "commande": "python3 -m anamu_analysis " + " ".join(cmd) + f" --out {out_dir}",
                 "resultat": record, "rapport_promeu": rapport,
                 "echec_explicite": bool(record["exit_code"] != 0 and not rapport),
                 "limites": ["Contre-cas : l'échec explicite inhibe toute revendication sur ce parcours."]}
        contre.append(entry)
        parcours.append(entry)
        if not entry["echec_explicite"]:
            failures.append({"id": cid, "reason": f"échec attendu non obtenu exit={record['exit_code']} rapport={rapport}"})

    contre_cas("contre-cas-fichier-vide",
               "fichier MIDI vide (0 octet)",
               ["analyse-piece", str(empty_midi)], "out-contre-vide")
    contre_cas("contre-cas-modalite-score-absente",
               "modalité score déclarée mais fichier absent",
               ["analyse-piece", str(REPO / PARCOURS_LIGHT[0]["midi"]),
                "--score", str(TMP / "partition-absente.musicxml"),
                "--explicit-light-piece"], "out-contre-score-absent")
    contre_cas("contre-cas-profil-non-supporte",
               "profil MIDI non supporté (gm2 : hors unknown/gm1)",
               ["analyse-piece", str(REPO / PARCOURS_LIGHT[0]["midi"]),
                "--midi-profile", "gm2", "--explicit-light-piece"], "out-contre-profil")
    contre_cas("contre-cas-audio-invalide",
               "audio invalide (fichier MIDI passé comme audio)",
               ["analyse-piece", str(REPO / PARCOURS_HEAVY[3]["midi"]),
                "--audio", str(REPO / PARCOURS_HEAVY[3]["midi"])], "out-contre-audio-invalide")

    quota_after = measure_runs()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                            capture_output=True, text=True, timeout=30).stdout.strip()
    operas = [p for p in parcours if p["id"] in ("opera-david-midi-seul", "opera-hippolyte-midi-seul")]
    porte_operas = {
        "les_deux_operas_ok": all(p["resultat"]["exit_code"] == 0 for p in operas),
        "rapport_defaut_le_25Mio": all(p["verdicts_plafonds"]["rapport_defaut_le_25Mio"] for p in operas),
        "temps_le_60s": all(p["verdicts_plafonds"]["temps_le_60s"] for p in operas),
        "ram_le_50pct": all(p["verdicts_plafonds"]["ram_le_50pct"] for p in operas),
        "cpu_le_50pct_pic": all(p["verdicts_plafonds"]["cpu_le_50pct_pic"] for p in operas),
        "timings_par_module_pres": all(p["faits_et_limites_relus"].get("detector_profile_top") for p in operas),
    }
    porte_operas["tenue"] = all(porte_operas.values())
    _dj = next((p for p in parcours if p["id"] == "opera-david-json-seul"), None)
    porte_json_seul = None if _dj is None else {
        "exit_ok": _dj["resultat"]["exit_code"] == 0,
        "rapport_defaut_le_25Mio": _dj["verdicts_plafonds"]["rapport_defaut_le_25Mio"],
        "temps_le_60s": _dj["verdicts_plafonds"]["temps_le_60s"],
        "timings_par_module_pres": bool(_dj["faits_et_limites_relus"].get("detector_profile_top")),
        "note": "format JSON seul : ne se substitue pas au produit par défaut (both) du script budget canonique",
    }
    if porte_json_seul is not None:
        porte_json_seul["tenue"] = all(v for k, v in porte_json_seul.items() if k != "note")
    report = {
        "task": "r32-validation-repertoire-produit",
        "commit": commit,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "plafonds": {"rapport_par_defaut_bytes": SIZE_CEILING, "temps_mural_secondes": TIME_CEILING,
                     "ram_fraction_max": 0.5, "cpu_fraction_max": 0.5},
        "quota_temporaires_avant": quota_before,
        "quota_temporaires_apres": quota_after,
        "serialisation": "un run à la fois (sous-processus séquentiels, --allow-parallel-heavy jamais passé)",
        "conditions_execution": "threads BLAS/numpy limités à 1 (OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1) dans l'environnement des runs ; sans cette limite le pic CPU intervalle du parcours multimodal mesurait 52,665-69,285 % (moyenne ~20 %) malgré CPUQuota=50 % du scope",
        "parcours": parcours,
        "porte_operas_chantier43": porte_operas,
        "porte_david_json_seul": porte_json_seul,
        "echecs": failures,
        "verdict": "repertoire_valide_sur_les_pieces_parcourues" if not failures else "echecs_explicites_consines",
        "rapports_complets_conserves": bool(args.keep),
        "rapports_complets_emplacement": str(TMP) if args.keep else "purgés après lecture (régénérables par les commandes consignées)",
    }
    out_path = OUTDIR / "parcours.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": report["verdict"], "porte_operas": porte_operas,
                      "echecs": failures, "parcours_json": str(out_path),
                      "quota_apres_total_bytes": quota_after.get("total_bytes"),
                      "quota_apres_quota_bytes": quota_after.get("quota_bytes")},
                     ensure_ascii=False, indent=2))
    if not args.keep:
        total_before = sum(p.stat().st_size for p in TMP.rglob("*") if p.is_file())
        print(json.dumps({"tmp_r32_repertoire_bytes_avant_purge": total_before}, ensure_ascii=False), flush=True)
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
