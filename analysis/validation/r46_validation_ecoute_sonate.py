#!/usr/bin/env python3
"""R46 validation d'acceptation — rejeu lecture seule pour l'écoute humaine.

Usage : python3 analysis/validation/r46_validation_ecoute_sonate.py

Ce rejeu ne régénère aucun audio, ne relance pas la campagne et n'utilise
aucun réseau : il relit les run-reports, plans, MIDI et WAV publiés par la
campagne r46, confronte temps/budgets, programmes GM, sha256 et table
d'instanciation section par section, puis publie un dossier d'écoute.
L'acceptation musicale n'est jamais revendiquée ici : le statut reste
``proposed`` en attente d'un verdict d'écoute humaine (ListeningReview)
enregistré par le relecteur.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import wave
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "analysis" / "examples"
VOCAB_PATH = ROOT / "analysis" / "knowledge" / "composition_vocabulary.json"
CAMPAIGN_JSON = EXAMPLES / "r46-campagne-sonate.json"

CASES: dict[str, dict[str, str]] = {
    "sonate": {
        "dossier": "r46-sonate-violon-piano",
        "mix_ecoute": "sonate-violon-piano-mix.wav",
        "midi": "sonate-violon-piano.mid",
    },
    "trio": {
        "dossier": "r46-trio",
        "mix_ecoute": "trio-mix.wav",
        "midi": "trio.mid",
    },
    "vocale": {
        "dossier": "r46-piece-vocale",
        "mix_ecoute": "piece-vocale-mix.wav",
        "midi": "piece-vocale.mid",
    },
}

SONATE_STEMS_ECOUTE = {
    "violin_1": "sonate-violon-piano-violin.wav",
    "piano_1": "sonate-violon-piano-piano.wav",
}

HUMAN_REVIEW_FILES = [
    "analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-mix.wav",
    "analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-violin.wav",
    "analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-piano.wav",
    "analysis/examples/r46-sonate-violon-piano/sonate-violon-piano.mid",
    "analysis/examples/r46-trio/trio-mix.wav",
    "analysis/examples/r46-piece-vocale/piece-vocale-mix.wav",
]

CRITERIA_ECOUTE = [
    {
        "id": "identite_timbres",
        "critere": (
            "Identite des timbres : dans le mix converti de la sonate, le violon "
            "se distingue nettement du piano (programmes GM differents, aucun "
            "oscillateur generique unique) ; les stems separes confirment "
            "l'identite de chaque partie."
        ),
    },
    {
        "id": "densite_figuration",
        "critere": (
            "Densite et figuration audibles : la ligne de violon est continue "
            "et subdivisee (pas de bloc homorythmique), le piano alterne les "
            "patrons declares par section ; la longueur entendue correspond "
            "aux creneaux/evenements publies."
        ),
    },
    {
        "id": "forme_cadences",
        "critere": (
            "Forme et cadences audibles : exposition, developpement et "
            "reexposition identifiables a l'ecoute, modulation et cadences "
            "aux articulations audibles ; trio et piece vocale distinguables "
            "par leurs instrumentations declarees."
        ),
    },
    {
        "id": "temps_budgets_limites",
        "critere": (
            "Temps et budgets publies conformes aux run-reports joints ; tout "
            "reste non prouve (palier moindre, idiomatisme limite au GM, "
            "moteur absent ailleurs) est nomme et juge comme limite, jamais "
            "comme succes."
        ),
    },
    {
        "id": "identifiabilite_concepts",
        "critere": (
            "Identifiabilite des concepts du vocabulaire : les motifs, schemas "
            "de cadence aux articulations formelles et patrons de figuration "
            "annonces dans la table d'instanciation section par section sont "
            "identifiables a l'ecoute ; tout concept annonce non identifiable, "
            "ou zone declaree generique/en hypothese dans la table, est nomme "
            "au verdict plutot que compte comme langage prouve."
        ),
    },
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _wav_duration(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate()
            return round(wf.getnframes() / rate, 3) if rate else None
    except (wave.Error, OSError):
        return None


def _read_midi(path: Path) -> dict[str, Any] | None:
    try:
        import mido
    except ImportError:
        return None
    mf = mido.MidiFile(str(path))
    tracks = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes = None, [], 0
        for msg in track:
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks}


def _vocab_index() -> dict[str, dict[str, Any]]:
    data = json.loads(VOCAB_PATH.read_text(encoding="utf-8"))
    index: dict[str, dict[str, Any]] = {}
    for unit in data.get("units_prouvees") or []:
        index[str(unit["id"])] = {"statut_vocabulaire": unit.get("status"),
                                  "niveau": unit.get("niveau"),
                                  "concept_ids": unit.get("concept_ids") or []}
    for unit in data.get("unites_hypotheses") or []:
        index.setdefault(str(unit.get("id")),
                         {"statut_vocabulaire": unit.get("status"),
                          "niveau": unit.get("niveau"),
                          "concept_ids": unit.get("concept_ids") or []})
    return index


def _check_artefact(path: Path, attendu: dict[str, Any]) -> dict[str, Any]:
    present = path.is_file()
    reel = {"fichier": attendu.get("fichier"), "present": present,
            "sha256_reel": _sha256_file(path) if present else None,
            "octets_reel": path.stat().st_size if present else None}
    reel["sha256_conforme"] = bool(
        present and reel["sha256_reel"] == attendu.get("sha256")
        and reel["octets_reel"] == attendu.get("octets"))
    return reel


def _confront_case(case: str, cfg: dict[str, str],
                     vocab: dict[str, dict[str, Any]]) -> dict[str, Any]:
    dossier = EXAMPLES / cfg["dossier"]
    report = json.loads((dossier / "run-report.json").read_text(encoding="utf-8"))
    artefacts = {}
    for cle, attendu in (report.get("artefacts_publies") or {}).items():
        artefacts[cle] = _check_artefact(dossier / attendu["fichier"], attendu)
    stems = {}
    for part, attendu in (report.get("stems_publies") or {}).items():
        stems[part] = _check_artefact(dossier / attendu["fichier"], attendu)
    stems_ecoute = {}
    if case == "sonate":
        for part, nom in SONATE_STEMS_ECOUTE.items():
            attendu = (report.get("stems_publies") or {})[part]
            stems_ecoute[nom] = _check_artefact(dossier / nom, attendu)
    midi_relu = _read_midi(dossier / cfg["midi"])
    attendu_midi = report.get("midi_relu") or {}
    programmes_relus = {
        t["nom"]: [p["programme"] for p in t["programmes"]]
        for t in (midi_relu or {}).get("pistes", [])}
    programmes_attendus = {
        t["nom"]: [p["programme"] for p in t.get("programmes", [])]
        for t in attendu_midi.get("pistes", [])}
    rendu = report.get("rendu") or {}
    inst = report.get("instanciation") or {}
    sections = []
    for sec in inst.get("sections") or []:
        details = sec.get("vocabulary_unit_details") or {}
        unites = []
        for unit_id, det in details.items():
            vocab_entry = vocab.get(unit_id)
            unites.append({
                "unite": unit_id,
                "presente_dans_vocabulaire": vocab_entry is not None,
                "statut_vocabulaire": (vocab_entry or {}).get("statut_vocabulaire"),
                "statut_relecture": det.get("status"),
                "niveau": det.get("niveau"),
                "concepts": det.get("concepts") or [],
                "citations": det.get("citations"),
            })
        fig = sec.get("figuration") or {}
        patrons = {part: det.get("declared_pattern")
                   for part, det in (fig.get("patterns_by_part") or {}).items()}
        sections.append({
            "section_id": sec.get("section_id"),
            "role": sec.get("role"),
            "cle": sec.get("key"),
            "creneaux": sec.get("bars"),
            "cloture": sec.get("closing"),
            "remplissage": sec.get("chord_label_fill"),
            "zones_generiques": len(sec.get("generic_unproven_slots") or []),
            "unites_annoncees": unites,
            "patrons_figuration": patrons,
            "figuration_statut": fig.get("status"),
            "cadence_finale": sec.get("evaluation_cadence_at_final"),
            "cadences": [{"at": c.get("at"), "kind": c.get("kind"),
                          "label": c.get("label")}
                         for c in sec.get("evaluation_cadences") or []],
        })
    mix_path = dossier / cfg["mix_ecoute"]
    return {
        "case": case,
        "dossier": cfg["dossier"],
        "run_status": report.get("run_status"),
        "status_claimed": report.get("status_claimed"),
        "slots": report.get("slots"),
        "palier_moins_de_60_nomme": bool((report.get("slots") or 999) < 60),
        "metrics": report.get("metrics"),
        "timings": report.get("timings"),
        "budgets": report.get("budgets"),
        "midi_relu_independant": midi_relu,
        "programmes_conformes": programmes_relus == programmes_attendus,
        "programmes_relus": programmes_relus,
        "programmes_attendus": programmes_attendus,
        "rendu": {
            "statut": rendu.get("statut"),
            "moteur": rendu.get("moteur"),
            "midi_entree_sha256": rendu.get("midi_entree_sha256"),
            "mix_sha256_entree_midi": rendu.get("mix_sha256_entree_midi"),
            "conversions": rendu.get("conversions"),
            "soundfont_sha256": (rendu.get("soundfont") or {}).get("sha256"),
            "soundfont_licence": (rendu.get("soundfont") or {}).get("licence"),
        },
        "modulation": report.get("modulation"),
        "critique_status": report.get("critique_status"),
        "reanalyse_status": report.get("reanalyse_status"),
        "artefacts": artefacts,
        "stems": stems,
        "stems_ecoute_noms_human_review": stems_ecoute,
        "mix_duree_secondes": _wav_duration(mix_path),
        "instanciation": {
            "ecarts": inst.get("ecarts"),
            "vocabulary_anomalies": inst.get("vocabulary_anomalies"),
            "motifs_relus": inst.get("motifs"),
            "limites_plan": inst.get("limits_plan"),
            "sections": sections,
        },
    }


def _confrontations(cases: dict[str, dict[str, Any]],
                    campagne: dict[str, Any]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def check(nom: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": nom, "ok": bool(ok), "detail": detail})

    for case, c in cases.items():
        check(f"{case}_statut_proposed_sans_acceptation",
              c["run_status"] == "proposed"
              and "aucune acceptation" in (c["status_claimed"] or ""),
              f"run_status={c['run_status']}")
        check(f"{case}_artefacts_sha_conformes",
              all(a["sha256_conforme"] for a in c["artefacts"].values())
              and all(s["sha256_conforme"] for s in c["stems"].values()),
              str({k: v["sha256_conforme"] for k, v in c["artefacts"].items()}))
        if c["stems_ecoute_noms_human_review"]:
            check("sonate_stems_aux_noms_ecoute_conformes",
                  all(s["present"] and s["sha256_conforme"]
                      for s in c["stems_ecoute_noms_human_review"].values()),
                  str({k: v.get("sha256_reel")
                       for k, v in c["stems_ecoute_noms_human_review"].items()}))
        check(f"{case}_programmes_gm_relus",
              c["programmes_conformes"],
              f"relus={c['programmes_relus']} attendus={c['programmes_attendus']}")
        rendu = c["rendu"]
        midi_sha = (c["artefacts"].get("midi") or {}).get("sha256_reel")
        check(f"{case}_mix_conversion_timidity_midi_identique",
              rendu["moteur"] == "midi-reel-timidity"
              and rendu["mix_sha256_entree_midi"] == midi_sha
              and rendu["midi_entree_sha256"] == midi_sha,
              f"moteur={rendu['moteur']} entree={rendu['midi_entree_sha256']}")
        conv_ok = all(
            conv.get("statut") == "converti"
            and conv.get("temps_mural_secondes", 1e9) <= conv.get("budget_secondes", 0)
            for conv in rendu["conversions"] or [])
        check(f"{case}_conversions_bornees_sans_artefact_numpy",
              conv_ok and rendu["moteur"] == "midi-reel-timidity",
              f"{len(rendu['conversions'] or [])} conversions, "
              "aucun WAV numpy présenté comme conversion MIDI")
        sur_budget = [nom for nom, s in (c["timings"] or {}).items()
                      if s.get("within_budget") is False]
        check(f"{case}_aucun_budget_depasse", not sur_budget,
              f"depasse={sur_budget} slots={c['slots']} "
              f"palier_moins_de_60_nomme={c['palier_moins_de_60_nomme']}")
        inst = c["instanciation"]
        check(f"{case}_instanciation_sans_ecart_relue",
              inst["ecarts"] == [] and inst["vocabulary_anomalies"] == [],
              f"ecarts={inst['ecarts']} anomalies={inst['vocabulary_anomalies']}")
        toutes_generiques = all(
            s["zones_generiques"] == s["creneaux"]
            and s["remplissage"] == "generic_unproven"
            for s in inst["sections"])
        check(f"{case}_zones_generiques_nommes",
              toutes_generiques,
              "toutes les sections : remplissage generic_unproven sur "
              "100 % des créneaux, à nommer au verdict d'écoute")
        unites_connues = all(
            u["presente_dans_vocabulaire"]
            for s in inst["sections"] for u in s["unites_annoncees"])
        check(f"{case}_unites_annoncees_dans_vocabulaire", unites_connues,
              "unités citées présentes dans composition_vocabulary.json "
              "(prouvées ou hypothèse selon statut_vocabulaire)")
    contre = campagne.get("contre_cas") or {}
    check("contre_moteur_absent_sans_wav_promes",
          (contre.get("moteur_absent_simule") or {}).get("aucun_wav") is True,
          str((contre.get("moteur_absent_simule") or {}).get("motif")))
    check("contre_palier_depasse_refuse",
          (contre.get("plan_123_creaneaux") or {}).get("wav_present") is False
          and (contre.get("plan_123_creaneaux") or {}).get("midi_present") is False,
          str((contre.get("plan_123_creaneaux") or {}).get("error", ""))[:200])
    check("contre_sans_programme_gm_refuse",
          (contre.get("sans_programme_gm") or {}).get("wav_present") is False
          or "gm" in json.dumps(contre.get("sans_programme_gm") or {}).lower(),
          json.dumps(contre.get("sans_programme_gm") or {},
                     ensure_ascii=False)[:300])
    for rel in HUMAN_REVIEW_FILES:
        p = ROOT / rel
        check(f"fichier_ecoute_present:{Path(rel).name}",
              p.is_file(),
              f"sha256={_sha256_file(p)[:16]}…" if p.is_file() else "ABSENT")
    return checks


def _cell(value: Any) -> str:
    return str(value).replace("|", "/").replace("\n", " ")


def _md(dossier: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# R46 — Validation d'acceptation : dossier d'écoute humaine (sonate, trio, pièce vocale)")
    lines.append("")
    lines.append(
        "Rejeu **lecture seule** de la campagne publiée "
        "(`analysis/validation/r46_validation_ecoute_sonate.py`) : aucun nouvel "
        "audio généré, aucun réseau, campagne non relancée. Chaque création "
        "confrontée est celle du parcours réel publié (plan → symbolique "
        "figuré → MIDI à programmes GM → conversion Timidity/SoundFont GM) ; "
        "aucun artefact numpy n'est présenté comme conversion MIDI — le moteur "
        "relu est `midi-reel-timidity` et le sha256 d'entrée du mix est "
        "identique au MIDI publié.")
    lines.append("")
    lines.append("**Statut : proposed, en attente de verdict humain explicite.** "
                 "Aucune acceptation musicale n'est revendiquée par la commande : "
                 "l'acceptation de la sonate (et des variantes) vaut uniquement "
                 "après verdict d'écoute humaine (`ListeningReview`) enregistré "
                 "par le relecteur sur les fichiers déclarés ci-dessous. "
                 "Tant que ce verdict n'est pas enregistré, tout concept annoncé "
                 "non confirmé à l'écoute reste « à juger », jamais prouvé.")
    lines.append("")
    lines.append("## Fichiers soumis à l'écoute humaine")
    lines.append("")
    lines.append("| Fichier | Présent | sha256 | Octets | Durée WAV (s) |")
    lines.append("|---|---|---|---:|---:|")
    for f in dossier["fichiers_ecoute"]:
        lines.append(f"| `{f['chemin']}` | {f['present']} | "
                     f"`{(f['sha256'] or '')[:16]}…` | {f['octets']} | "
                     f"{f['duree_secondes'] if f['duree_secondes'] is not None else '— (MIDI)'} |")
    lines.append("")
    lines.append("Copies d'écoute des stems de la sonate : les fichiers aux noms "
                 "`sonate-violon-piano-violin.wav` / `sonate-violon-piano-piano.wav` "
                 "sont des copies octet-pour-octet des stems publiés "
                 "`sonate-violon-piano_violin.wav` / `sonate-violon-piano_piano.wav` "
                 "(sha256 identiques, vérifiés contre le run-report) ; aucun autre "
                 "fichier audio n'a été créé par ce rejeu.")
    lines.append("")
    for case, c in dossier["creations"].items():
        lines.append(f"## {case} — proposed ({c['slots']} créneaux, "
                     f"palier <60 nommé : {c['palier_moins_de_60_nomme']})")
        lines.append("")
        m = c["metrics"] or {}
        lines.append(f"- Densité publiée : {m.get('total_events')} événements "
                     f"(squelette {m.get('skeleton_events')}, figurés "
                     f"{m.get('figured_events')}), par partie "
                     f"`{m.get('events_by_part')}`, onsets distincts "
                     f"{m.get('distinct_onsets')}, partition des durées "
                     f"ok={m.get('duration_partition', {}).get('ok')} ; "
                     f"figuration par section `{m.get('figuration_patterns_by_section')}`.")
        lines.append(f"- Programmes GM relus dans le MIDI publié : "
                     f"`{c['programmes_relus']}` (conformes au run-report : "
                     f"{c['programmes_conformes']}). Moteur "
                     f"`{c['rendu']['moteur']}`, SoundFont sha256 "
                     f"`{(c['rendu']['soundfont_sha256'] or '')[:16]}…` "
                     f"(licence {c['rendu']['soundfont_licence']}).")
        conv = "; ".join(
            f"{x['label']}={x['statut']} {x['temps_mural_secondes']} s/"
            f"{x['budget_secondes']} s" for x in c["rendu"]["conversions"] or [])
        lines.append(f"- Conversions MIDI : {conv}.")
        if c.get("modulation"):
            mod = c["modulation"]
            lines.append(f"- Modulation : chaîne réévaluée confirmée="
                         f"{mod.get('reevaluation_confirmed')} étiquettes="
                         f"{mod.get('harmony_labels')} (source "
                         f"{mod.get('proposed_labels_source')}).")
        lines.append(f"- Critique : `{c['critique_status']}` ; écarts "
                     f"d'instanciation relus : `{c['instanciation']['ecarts']}` ; "
                     f"motifs relus : `{c['instanciation']['motifs_relus']}` "
                     "(liste vide : aucun motif réalisé n'est confirmé par ce rejeu).")
        lines.append("")
        lines.append("### Temps par étape vs budgets publiés du palier prouvé")
        lines.append("")
        lines.append("| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |")
        lines.append("|---|---|---:|---:|---|")
        for nom, s in (c["timings"] or {}).items():
            lines.append(f"| {nom} | {s.get('status')} | {s.get('wall_seconds')} | "
                         f"{s.get('budget_seconds')} | {s.get('within_budget')} |")
        b = c["budgets"] or {}
        lines.append("")
        lines.append(f"Budgets publiés du palier : symbolique ≤ "
                     f"{b.get('symbolic_seconds_palier')} s pour {c['slots']} "
                     f"créneaux, plan ≤ {b.get('plan_seconds')} s, critique ≤ "
                     f"{b.get('critique_seconds')} s, conversion MIDI ≤ "
                     f"{b.get('conversion_midi_par_conversion_seconds')} s par "
                     f"conversion, réanalyse séparée ≤ "
                     f"{b.get('reanalyse_seconds_separee')} s (ici `skipped`, "
                     "non relancée — chantier séparé), LLM séparé : "
                     f"{b.get('llm_separe')}. Tout dépassement serait nommé "
                     "ici ; palier moindre que 60 créneaux nommé ci-dessus "
                     "sans partiel promu.")
        lines.append("")
        lines.append("### Table d'instanciation section par section — à confronter à l'écoute")
        lines.append("")
        lines.append("| Section | Rôle | Créneaux | Remplissage | Patrons annoncés | Zones génériques | Cadence finale relue | Unités r47 annoncées (statut vocabulaire / concepts) |")
        lines.append("|---|---|---:|---|---|---:|---|---|")
        for s in c["instanciation"]["sections"]:
            unites = "; ".join(
                f"{u['unite']} [{u['statut_vocabulaire']}/{u['statut_relecture']}] "
                f"concepts={u['concepts']}" for u in s["unites_annoncees"])
            cad = s["cadence_finale"]
            lines.append(
                f"| {s['section_id']} `{s['cle']}` | {s['role']} | {s['creneaux']} | "
                f"`{s['remplissage']}` | {_cell(s['patrons_figuration'])} | "
                f"{s['zones_generiques']}/{s['creneaux']} | {cad} | {_cell(unites)} |")
        lines.append("")
        lines.append("Cadences relues par section (à juger à l'écoute aux articulations) : "
                     + "; ".join(
                         f"{s['section_id']}="
                         + ",".join(f"@{x['at']}:{x['kind']}/{x['label']}"
                                    for x in s["cadences"])
                         for s in c["instanciation"]["sections"]) + ".")
        lines.append("")
        lines.append("Écart nommé avant écoute : le remplissage intérieur est "
                     "`generic_unproven` sur la totalité des créneaux de chaque "
                     "section et les unités sont relues en statut "
                     "`annonce_sans_relecture_critique` ; les motifs relus sont "
                     "vides alors que des unités de motif sont annoncées. Tout "
                     "concept ainsi annoncé mais non identifiable à l'écoute, "
                     "et toute zone générique/en hypothèse, doit être nommé au "
                     "verdict plutôt que compté comme langage prouvé.")
        lines.append("")
    lines.append("## Refus publiés par la campagne (contre-cas, aucun WAV promu)")
    lines.append("")
    for nom, cc in (dossier["contre_cas"] or {}).items():
        lines.append(f"- `{nom}` : {_cell(json.dumps(cc, ensure_ascii=False)[:400])}")
    lines.append("")
    lines.append("## Critères du verdict d'écoute (ListeningReview, à enregistrer par le relecteur)")
    lines.append("")
    for crit in dossier["criteres_verdict"]:
        lines.append(f"- **{crit['id']}** — {crit['critere']} "
                     "→ verdict : `à juger à l'écoute` (non rempli par la commande).")
    lines.append("")
    lines.append("## Gabarit de verdict (vide — à remplir par le relecteur uniquement)")
    lines.append("")
    lines.append("- Relecteur : ")
    lines.append("- Date d'écoute : ")
    lines.append("- Fichiers effectivement écoutés (chemins + sha256 ci-dessus) : ")
    lines.append("- Verdict global sur la sonate : `acceptée / refusée / acceptée avec limites nommées` : ")
    lines.append("- Verdict par critère (identité des timbres, densité/figuration, "
                 "forme/cadences, temps/budgets et limites, identifiabilité des concepts) : ")
    lines.append("- Concepts annoncés non identifiables à l'écoute (nommés un par un, "
                 "section par section) : ")
    lines.append("- Zones generic_unproven / hypothèse jugées comme limites (pas comme succès) : ")
    lines.append("")
    lines.append("## Limites restantes nommées")
    lines.append("")
    lines.append("- Seule la sonate (96 créneaux) est dans le palier long prouvé "
                 "(65–120 créneaux ≤16 s) ; le trio (36) et la pièce vocale (16) "
                 "sont nommés comme paliers moindres que 60 créneaux, sans "
                 "partiel promu en longueur prouvée.")
    lines.append("- Réanalyse complète non relancée dans ce rejeu (`skipped`) : "
                 "la relecture est la critique de la réalisation et la "
                 "relecture indépendante du MIDI/WAV publiés.")
    lines.append("- Idiomatisme limité à la table GM unique (programmes relus) : "
                 "aucun doigté ni écriture instrumentale réelle n'est prouvé ; "
                 "un moteur MIDI absent ailleurs est un échec nommé sans WAV "
                 "(contre-cas publiés ci-dessus).")
    lines.append("- Pièce vocale : patrons `none` partout (homorythmique par "
                 "défaut), aucune figuration à juger au-delà du squelette.")
    lines.append("")
    rep = "OK" if dossier["ok_rejeu_lecture_seule"] else "ÉCARTS NOMMÉS — voir checks"
    lines.append(f"Rejeu lecture seule : {rep} "
                 f"({sum(1 for x in dossier['checks'] if x['ok'])}/"
                 f"{len(dossier['checks'])} confrontations conformes). "
                 "Ce résultat technique ne vaut pas acceptation musicale.")
    lines.append("")
    lines.append("JSON machine joint : `r46-validation-ecoute-sonate.json`.")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=str(EXAMPLES / "r46-validation-ecoute-sonate.md"))
    ap.add_argument("--json", default=str(EXAMPLES / "r46-validation-ecoute-sonate.json"))
    args = ap.parse_args()

    vocab = _vocab_index()
    cases = {case: _confront_case(case, cfg, vocab) for case, cfg in CASES.items()}
    campagne = json.loads(CAMPAIGN_JSON.read_text(encoding="utf-8"))
    fichiers = []
    for rel in HUMAN_REVIEW_FILES:
        p = ROOT / rel
        fichiers.append({
            "chemin": rel,
            "present": p.is_file(),
            "sha256": _sha256_file(p) if p.is_file() else None,
            "octets": p.stat().st_size if p.is_file() else None,
            "duree_secondes": _wav_duration(p) if p.suffix == ".wav" else None,
        })
    checks = _confrontations(cases, campagne)
    dossier: dict[str, Any] = {
        "task": "r46-validation-ecoute-sonate",
        "mode": "rejeu_lecture_seule_sans_nouvel_audio_sans_reseau",
        "statut": "proposed",
        "acceptation_musicale_revendiquee": False,
        "verdict_attendu": "ListeningReview enregistré par le relecteur après écoute humaine",
        "commande": "python3 analysis/validation/r46_validation_ecoute_sonate.py",
        "fichiers_ecoute": fichiers,
        "creations": cases,
        "contre_cas": campagne.get("contre_cas"),
        "budgets_publies_campagne": campagne.get("budgets_publies"),
        "criteres_verdict": CRITERIA_ECOUTE,
        "verdict_humain": {
            "relecteur": None,
            "date_ecoute": None,
            "decision": None,
            "concepts_non_identifiables_nommes": None,
            "note": "à remplir uniquement par le relecteur après écoute des WAV déclarés",
        },
        "checks": checks,
        "ok_rejeu_lecture_seule": all(c["ok"] for c in checks),
    }
    Path(args.json).write_text(
        json.dumps(dossier, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    Path(args.md).write_text(_md(dossier), encoding="utf-8")
    print(f"OK={dossier['ok_rejeu_lecture_seule']} "
          f"checks={sum(1 for c in checks if c['ok'])}/{len(checks)} "
          f"statut=proposed (verdict humain en attente)")
    for c in checks:
        if not c["ok"]:
            print(f"ECART {c['check']} : {c['detail']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
