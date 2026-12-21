#!/usr/bin/env python3
"""R48 validation d'acceptation — rejeu lecture seule pour l'écoute humaine.

Usage : python3 analysis/validation/r48_validation_ecoute_vocabulaire.py

Ce rejeu ne régénère aucun audio, ne relance pas la campagne r48 et
n'utilise aucun réseau : il relit campagne.json, les run-reports, plans,
MIDI et WAV publiés par la campagne r48 via le vocabulaire par défaut
(commit 61990dd3), confronte temps/budgets et refus publiés, programmes
GM, durées MIDI/WAV, sha256, table d'instanciation_hv section par section
et slots génériques restants nommés, puis publie un dossier d'écoute.
L'acceptation musicale n'est jamais revendiquée ici : le statut reste
``proposed`` en attente d'un verdict d'écoute humaine (ListeningReview)
enregistré par le relecteur. Aucun concept annoncé non identifiable à
l'écoute n'est maquillé : les écarts avant écoute sont nommés dans le
dossier et le gabarit de verdict reste vide.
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
DOSSIER_REL = "analysis/examples/r48-via-vocabulaire"
DOSSIER = ROOT / DOSSIER_REL
CAMPAGNE_JSON = DOSSIER / "campagne.json"
CAMPAIGN_SCRIPT = ROOT / "analysis" / "validation" / "r48_campaign_vocabulaire.py"

CASES: dict[str, dict[str, str]] = {
    "sonate": {
        "prefixe": "sonate-violon-piano",
        "mix_ecoute": "sonate-violon-piano-mix.wav",
        "midi": "sonate-violon-piano.mid",
    },
    "trio": {
        "prefixe": "variation-trio",
        "mix_ecoute": "variation-trio-mix.wav",
        "midi": "variation-trio.mid",
    },
}

HUMAN_REVIEW_FILES = [
    f"{DOSSIER_REL}/sonate-violon-piano-mix.wav",
    f"{DOSSIER_REL}/variation-trio-mix.wav",
    f"{DOSSIER_REL}/campagne.md",
    f"{DOSSIER_REL}/sonate-violon-piano.mid",
    f"{DOSSIER_REL}/variation-trio.mid",
]

CRITERIA_ECOUTE = [
    {
        "id": "identite_timbres",
        "critere": (
            "Identité audible des timbres aux pistes déclarées : violon "
            "programme GM 40 vs piano 0 (sonate) ; violon 40, violoncelle 42 "
            "et piano 0 distinguables (variation trio) ; les stems séparés "
            "confirment l'identité de chaque partie."
        ),
    },
    {
        "id": "motifs_transformations",
        "critere": (
            "Motifs annoncés et leurs transformations identifiables aux "
            "sections annoncées par la table d'instanciation ; sinon écart "
            "nommé au verdict, jamais accepté silencieusement."
        ),
    },
    {
        "id": "cadences_articulations",
        "critere": (
            "Cadences audibles aux articulations annoncées : cadence finale "
            "relue par section (half / authentic / None) et cadences "
            "intermédiaires publiées à juger à l'écoute aux positions nommées."
        ),
    },
    {
        "id": "textures_couches",
        "critere": (
            "Textures par couches distinguables : patron de figuration par "
            "partie et par section (plaque/pulsation/arpege/passage/none) "
            "perceptible couche par couche dans le mix et les stems."
        ),
    },
    {
        "id": "densite_benchmark",
        "critere": (
            "Densité/figuration perceptible conforme aux comptes publiés "
            "(événements par créneau, par partie, patrons) et au benchmark "
            "figé d02b2c02 (avant défaut 100 % générique, avant explicite "
            "0 % labellé, r48 via défaut 85/96 génériques nommés)."
        ),
    },
    {
        "id": "budgets_refus",
        "critere": (
            "Temps par étape conformes aux budgets publiés et refus publiés "
            "présents : moteur MIDI absent = échec nommé sans WAV ; plan "
            "123 créneaux > palier 120 = refus explicite sans artefact."
        ),
    },
    {
        "id": "identifiabilite_concepts",
        "critere": (
            "Identifiabilité des concepts du vocabulaire consommé par "
            "défaut : unités pilotantes, zones hv génériques restantes par "
            "niveau et slots generic_unproven nommés section par section ; "
            "tout concept annoncé non identifiable à l'écoute est nommé "
            "comme écart au verdict."
        ),
    },
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _wav_info(path: Path) -> dict[str, Any] | None:
    try:
        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            return {"frequence_hz": rate, "canaux": wf.getnchannels(),
                    "frames": frames,
                    "duree_secondes": round(frames / rate, 6) if rate else None}
    except (wave.Error, OSError):
        return None


def _read_midi(path: Path) -> dict[str, Any] | None:
    try:
        import mido
    except ImportError:
        return None
    mf = mido.MidiFile(str(path))
    tracks = []
    tempos = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes = None, [], 0
        for msg in track:
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
            elif msg.type == "set_tempo":
                tempos.append(msg.tempo)
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "ticks_per_beat": mf.ticks_per_beat,
            "duree_midi_secondes_tempo_par_defaut": mf.length,
            "tempos_declarees": tempos}


def _check_artefact(path: Path, attendu: dict[str, Any]) -> dict[str, Any]:
    present = path.is_file()
    reel = {"fichier": attendu.get("fichier"), "present": present,
            "sha256_reel": _sha256_file(path) if present else None,
            "octets_reel": path.stat().st_size if present else None}
    reel["sha256_conforme"] = bool(
        present and reel["sha256_reel"] == attendu.get("sha256")
        and reel["octets_reel"] == attendu.get("octets"))
    return reel


def _confront_case(case: str, cfg: dict[str, str]) -> dict[str, Any]:
    prefixe = cfg["prefixe"]
    report = json.loads(
        (DOSSIER / f"{prefixe}-run-report.json").read_text(encoding="utf-8"))
    plan = json.loads(
        (DOSSIER / f"{prefixe}-plan.json").read_text(encoding="utf-8"))
    artefacts = {}
    for cle, attendu in (report.get("artefacts_publies") or {}).items():
        artefacts[cle] = _check_artefact(DOSSIER / attendu["fichier"], attendu)
    stems = {}
    for part, attendu in (report.get("stems_publies") or {}).items():
        stems[part] = _check_artefact(DOSSIER / attendu["fichier"], attendu)
    midi_relu = _read_midi(DOSSIER / cfg["midi"])
    attendu_midi = report.get("midi_relu") or {}
    programmes_relus = {
        t["nom"]: [p["programme"] for p in t["programmes"]]
        for t in (midi_relu or {}).get("pistes", [])}
    programmes_attendus = {
        t["nom"]: [p["programme"] for p in t.get("programmes", [])]
        for t in attendu_midi.get("pistes", [])}
    rendu = report.get("rendu") or {}
    inst = report.get("instanciation") or {}
    hv = report.get("instanciation_hv_run_block") or {}
    sections = []
    for sec in inst.get("sections") or []:
        fig = sec.get("figuration_patterns_by_part") or {}
        patrons = {part: {"pattern": det.get("pattern"),
                          "statut": det.get("status")}
                   for part, det in fig.items()}
        sections.append({
            "section_id": sec.get("section_id"),
            "role": sec.get("role"),
            "cle": sec.get("key"),
            "creneaux": sec.get("bars"),
            "remplissage": sec.get("chord_label_fill"),
            "zones_generiques_slots": sec.get("generic_count"),
            "slots_generic_unproven": sec.get("generic_unproven_slots"),
            "unites_pilotantes": sec.get("pilot_units") or [],
            "positions_pilotees_retrouvees": sec.get("pilot_positions_retrouvees"),
            "positions_pilotees_manquantes": sec.get("pilot_positions_manquantes"),
            "patrons_figuration": patrons,
            "cadence_finale": sec.get("evaluation_cadence_at_final"),
            "cadences": [{"at": c.get("at"), "kind": c.get("kind"),
                          "label": c.get("label")}
                         for c in sec.get("evaluation_cadences") or []],
            "zones_hv_generiques": sec.get("hv_zones_generiques") or [],
            "hv_statuts_par_niveau": sec.get("hv_statuts_par_niveau") or {},
        })
    mix_path = DOSSIER / cfg["mix_ecoute"]
    wav_mix = _wav_info(mix_path)
    duree_midi = (midi_relu or {}).get("duree_midi_secondes_tempo_par_defaut")
    ecart = None
    if wav_mix and duree_midi is not None:
        ecart = round(wav_mix["duree_secondes"] - duree_midi, 6)
    tempo_plan = ((plan.get("plan_parameters") or {}).get("effective") or {}).get("tempo_bpm")
    return {
        "case": case,
        "prefixe": prefixe,
        "run_status": report.get("run_status"),
        "status_claimed": report.get("status_claimed"),
        "slots": report.get("slots"),
        "palier_moins_de_60_nomme": bool((report.get("slots") or 999) < 60),
        "tempo_bpm_plan": tempo_plan,
        "tempo_bpm_none_nomme": tempo_plan is None,
        "metrics": report.get("metrics"),
        "timings": report.get("timings"),
        "budgets": report.get("budgets"),
        "midi_relu_independant": midi_relu,
        "programmes_conformes": programmes_relus == programmes_attendus,
        "programmes_relus": programmes_relus,
        "programmes_attendus": programmes_attendus,
        "duree_wav_mix_secondes": (wav_mix or {}).get("duree_secondes"),
        "ecart_duree_wav_moins_midi_secondes": ecart,
        "rendu": {
            "statut": rendu.get("statut"),
            "moteur": rendu.get("moteur"),
            "midi_entree_sha256": rendu.get("midi_entree_sha256"),
            "mix_sha256_entree_midi": rendu.get("mix_sha256_entree_midi"),
            "conversions": rendu.get("conversions"),
            "soundfont_chemin": (rendu.get("soundfont") or {}).get("chemin"),
            "soundfont_licence": (rendu.get("soundfont") or {}).get("licence"),
        },
        "modulation": report.get("modulation"),
        "critique_status": report.get("critique_status"),
        "reanalyse_status": report.get("reanalyse_status"),
        "artefacts": artefacts,
        "stems": stems,
        "wav_mix": wav_mix,
        "instanciation": {
            "ecarts": inst.get("ecarts"),
            "vocabulary_anomalies": inst.get("vocabulary_anomalies"),
            "motifs_relus": inst.get("motifs"),
            "compteur_zones_hv_generiques": hv.get("compteur_zones_generiques"),
            "sections": sections,
        },
    }


def _ecarts_avant_ecoute(cases: dict[str, dict[str, Any]]) -> list[str]:
    ecarts: list[str] = []
    for case, c in cases.items():
        inst = c["instanciation"]
        if not inst["motifs_relus"]:
            ecarts.append(
                f"{case} : motifs relus vides ({inst['motifs_relus']!r}) alors "
                "que le critère motifs/transformations est annoncé — niveau "
                "hv motif=generic_unproven sur toutes les sections ; tout "
                "motif annoncé non identifiable doit être nommé au verdict.")
        for s in inst["sections"]:
            ecarts.append(
                f"{case} {s['section_id']} : remplissage "
                f"{s['remplissage']} ({s['zones_generiques_slots']}/"
                f"{s['creneaux']} slots génériques), zones hv non prouvées "
                f"{[(z['niveau'], z['statut']) for z in s['zones_hv_generiques']]}"
                f" ; cadence finale relue={s['cadence_finale']} ; patrons "
                f"{s['patrons_figuration']}.")
        if c["tempo_bpm_none_nomme"]:
            ecarts.append(
                f"{case} : tempo_bpm=None au plan et aucun set_tempo au MIDI "
                "relu ; la cohérence de durée est constatée au tempo par "
                "défaut du lecteur MIDI (500000 µs/noire), pas à un tempo "
                "de demande déclaré.")
        if c["palier_moins_de_60_nomme"]:
            ecarts.append(
                f"{case} : palier moindre ({c['slots']} créneaux < 60), "
                "nommé sans partiel promu en longueur prouvée.")
        if inst["motifs_relus"] is None:
            ecarts.append(
                f"{case} : instanciation.motifs=None (aucun motif réalisé "
                "confirmé par ce rejeu).")
    return ecarts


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
              bool(c["artefacts"]) and all(
                  a["sha256_conforme"] for a in c["artefacts"].values())
              and all(s["sha256_conforme"] for s in c["stems"].values()),
              str({k: v["sha256_conforme"] for k, v in c["artefacts"].items()}))
        check(f"{case}_programmes_gm_relus_independamment",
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
        check(f"{case}_conversions_bornees",
              conv_ok and rendu["moteur"] == "midi-reel-timidity",
              f"{len(rendu['conversions'] or [])} conversions")
        ecart_conv = [conv.get("ecart_duree_secondes")
                      for conv in rendu["conversions"] or []]
        check(f"{case}_duree_wav_coherente_midi_plus_queue_conversion",
              c["ecart_duree_wav_moins_midi_secondes"] is not None
              and ecart_conv
              and all(abs((c["ecart_duree_wav_moins_midi_secondes"] or 0) - e) < 0.01
                      for e in ecart_conv if e is not None),
              f"wav-moins-midi={c['ecart_duree_wav_moins_midi_secondes']}s "
              f"ecarts_conversion_publies={ecart_conv} "
              f"tempo_bpm_plan={c['tempo_bpm_plan']} "
              f"tempos_declarees_midi="
              f"{(c['midi_relu_independant'] or {}).get('tempos_declarees')}")
        sur_budget = [nom for nom, s in (c["timings"] or {}).items()
                      if s.get("within_budget") is False]
        check(f"{case}_aucun_budget_depasse", not sur_budget,
              f"depasse={sur_budget} slots={c['slots']} "
              f"palier_moins_de_60_nomme={c['palier_moins_de_60_nomme']}")
        inst = c["instanciation"]
        check(f"{case}_instanciation_sans_ecart_relue",
              inst["ecarts"] == [] and inst["vocabulary_anomalies"] == [],
              f"ecarts={inst['ecarts']} anomalies={inst['vocabulary_anomalies']}")
        check(f"{case}_motifs_relus_vides_nommes",
              not inst["motifs_relus"],
              f"motifs_relus={inst['motifs_relus']!r} (None ou []) : aucun "
              "motif confirmé avant écoute, à nommer au verdict")
        zones_ok = all(
            (s["zones_generiques_slots"] or 0) <= (s["creneaux"] or 0)
            and s["zones_hv_generiques"]
            for s in inst["sections"])
        check(f"{case}_slots_generiques_et_zones_hv_nommes", zones_ok,
              str([(s["section_id"], s["zones_generiques_slots"],
                    s["creneaux"]) for s in inst["sections"]]))
    contre = campagne.get("contre_cas") or {}
    check("campagne_ok_sans_failure",
          campagne.get("ok") is True and not campagne.get("failures"),
          f"ok={campagne.get('ok')} failures={campagne.get('failures')}")
    check("contre_moteur_absent_sans_wav",
          (contre.get("moteur_absent_simule") or {}).get("aucun_wav") is True,
          str((contre.get("moteur_absent_simule") or {}).get("motif")))
    check("contre_palier_depasse_refuse",
          (contre.get("plan_123_creaneaux") or {}).get("wav_present") is False
          and (contre.get("plan_123_creaneaux") or {}).get("midi_present") is False,
          str((contre.get("plan_123_creaneaux") or {}).get("error", ""))[:200])
    src = CAMPAIGN_SCRIPT.read_text(encoding="utf-8") if CAMPAIGN_SCRIPT.is_file() else ""
    check("verify_only_absent_nommes",
          "--verify-only" not in src and "verify_only" not in src,
          "analysis/validation/r48_campaign_vocabulaire.py n'accepte pas "
          "--verify-only (usage only --keep/--worker constaté) : la "
          "vérification lecture seule annoncée par la spec est remplacée "
          "par ce rejeu et par r48_consumption_guard.py, jamais par une "
          "relance de la campagne")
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
    lines.append("# R48 — Validation d'acceptation : écoute humaine via le vocabulaire")
    lines.append("")
    lines.append(
        "Rejeu **lecture seule** de la campagne r48 publiée "
        "(`analysis/validation/r48_validation_ecoute_vocabulaire.py`) : aucun "
        "nouvel audio généré, aucun réseau, campagne non relancée. Chaque "
        "pièce confrontée est celle produite via le vocabulaire consommé par "
        "défaut (commit `61990dd3`, aucun `vocabulary=` explicite : plan → "
        "symbolique figuré → MIDI à programmes GM → conversion "
        "Timidity/SoundFont GM) ; le moteur relu est `midi-reel-timidity` et "
        "le sha256 d'entrée du mix est identique au MIDI publié.")
    lines.append("")
    lines.append("**Statut : proposed, en attente de verdict humain explicite.** "
                 "Aucune acceptation musicale n'est revendiquée par la commande : "
                 "l'acceptation de la sonate et de la variation vaut uniquement "
                 "après verdict d'écoute humaine (`ListeningReview`) enregistré "
                 "par le relecteur sur les fichiers déclarés ci-dessous. Tant "
                 "que ce verdict n'est pas enregistré, tout concept annoncé non "
                 "confirmé à l'écoute reste « à juger », jamais prouvé.")
    lines.append("")
    lines.append("## Fichiers soumis à l'écoute humaine")
    lines.append("")
    lines.append("| Fichier | Présent | sha256 | Octets | Durée WAV (s) |")
    lines.append("|---|---|---|---:|---:|")
    for f in dossier["fichiers_ecoute"]:
        lines.append(f"| `{f['chemin']}` | {f['present']} | "
                     f"`{(f['sha256'] or '')[:16]}…` | {f['octets']} | "
                     f"{f['duree_secondes'] if f['duree_secondes'] is not None else '— (non-WAV)'} |")
    lines.append("")
    lines.append("Les stems publiés (`*_piano_1.wav`, `*_violin_1.wav`, "
                 "`*_cello_1.wav`) dans le même dossier servent à l'identité "
                 "des timbres par partie ; leurs sha256 sont vérifiés contre "
                 "les run-reports ci-dessous.")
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
                     f"figuration par section "
                     f"`{m.get('figuration_patterns_by_section')}`.")
        lines.append(f"- Programmes GM relus indépendamment dans le MIDI "
                     f"publié : `{c['programmes_relus']}` (conformes au "
                     f"run-report : {c['programmes_conformes']}). Moteur "
                     f"`{c['rendu']['moteur']}`, SoundFont "
                     f"`{c['rendu']['soundfont_chemin']}` "
                     f"(licence {c['rendu']['soundfont_licence']}).")
        lines.append(f"- Durées : WAV mix {c['duree_wav_mix_secondes']} s ; "
                     f"MIDI relu "
                     f"{(c['midi_relu_independant'] or {}).get('duree_midi_secondes_tempo_par_defaut')} s "
                     f"au tempo par défaut du lecteur (aucun `set_tempo` "
                     f"déclaré : {(c['midi_relu_independant'] or {}).get('tempos_declarees')}) ; "
                     f"écart WAV−MIDI {c['ecart_duree_wav_moins_midi_secondes']} s "
                     f"(queue de conversion publiée) ; tempo_bpm au plan = "
                     f"`{c['tempo_bpm_plan']}` (non déclaré, nommé).")
        conv = "; ".join(
            f"{x['label']}={x['statut']} {x['temps_mural_secondes']} s/"
            f"{x['budget_secondes']} s" for x in c["rendu"]["conversions"] or [])
        lines.append(f"- Conversions MIDI : {conv}.")
        if c.get("modulation"):
            mod = c["modulation"]
            lines.append(f"- Modulation : confirmée="
                         f"{mod.get('reevaluation_confirmed')} étiquettes="
                         f"{mod.get('harmony_labels')} (source "
                         f"{mod.get('proposed_labels_source')}).")
        lines.append(f"- Critique : `{c['critique_status']}` ; écarts "
                     f"d'instanciation relus : `{c['instanciation']['ecarts']}` ; "
                     f"motifs relus : `{c['instanciation']['motifs_relus']}` "
                     "(vide/None : aucun motif réalisé n'est confirmé par ce "
                     "rejeu — écart nommé ci-dessous, à juger au verdict).")
        lines.append("")
        lines.append("### Temps par étape vs budgets publiés")
        lines.append("")
        lines.append("| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |")
        lines.append("|---|---|---:|---:|---|")
        for nom, s in (c["timings"] or {}).items():
            lines.append(f"| {nom} | {s.get('status')} | {s.get('wall_seconds')} | "
                         f"{s.get('budget_seconds')} | {s.get('within_budget')} |")
        b = c["budgets"] or {}
        lines.append("")
        lines.append(f"Budgets publiés : symbolique ≤ "
                     f"{b.get('symbolic_seconds_palier')} s pour {c['slots']} "
                     f"créneaux, plan ≤ {b.get('plan_seconds')} s, critique ≤ "
                     f"{b.get('critique_seconds')} s, conversion MIDI ≤ "
                     f"{b.get('conversion_midi_par_conversion_seconds')} s par "
                     f"conversion, réanalyse séparée ≤ "
                     f"{b.get('reanalyse_seconds_separee')} s (ici `skipped`, "
                     "non relancée). Tout dépassement serait nommé ; palier "
                     "moindre que 60 créneaux nommé ci-dessus sans partiel "
                     "promu.")
        lines.append("")
        lines.append("### Table d'instanciation_hv section par section — à confronter à l'écoute")
        lines.append("")
        lines.append("| Section | Rôle | Créneaux | Remplissage | Patrons par couche | Slots génériques | Cadence finale relue | Unités pilotantes | Zones hv non prouvées |")
        lines.append("|---|---|---:|---|---|---:|---|---|---|")
        for s in c["instanciation"]["sections"]:
            patrons = "; ".join(
                f"{part}:{det['pattern']}[{det['statut']}]"
                for part, det in s["patrons_figuration"].items())
            zones = "; ".join(
                f"{z['niveau']}={z['statut']}" for z in s["zones_hv_generiques"])
            lines.append(
                f"| {s['section_id']} `{s['cle']}` | {s['role']} | {s['creneaux']} | "
                f"`{s['remplissage']}` | {_cell(patrons)} | "
                f"{s['zones_generiques_slots']}/{s['creneaux']} | "
                f"{s['cadence_finale']} | {_cell(s['unites_pilotantes'])} "
                f"pos={s['positions_pilotees_retrouvees']} | {_cell(zones)} |")
        lines.append("")
        lines.append("Cadences relues par section (à juger à l'écoute aux articulations) : "
                     + "; ".join(
                         f"{s['section_id']}="
                         + ",".join(f"@{x['at']}:{x['kind']}/{x['label']}"
                                    for x in s["cadences"])
                         for s in c["instanciation"]["sections"]) + ".")
        lines.append("")
    lines.append("## Avant/après vs benchmark r48 figé (commit d02b2c02)")
    lines.append("")
    lines.append(f"```json\n{_cell(json.dumps(dossier['avant_apres'], ensure_ascii=False))}\n```")
    lines.append("")
    lines.append("## Refus publiés par la campagne (contre-cas, aucun WAV promu)")
    lines.append("")
    for nom, cc in (dossier["contre_cas"] or {}).items():
        lines.append(f"- `{nom}` : {_cell(json.dumps(cc, ensure_ascii=False)[:400])}")
    lines.append("")
    lines.append("## Écarts nommés avant écoute (à confronter au verdict, jamais maquillés)")
    lines.append("")
    for ecart in dossier["ecarts_avant_ecoute"]:
        lines.append(f"- {ecart}")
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
    lines.append("- Verdict global par pièce (sonate, trio) : `acceptée / refusée / acceptée avec limites nommées` : ")
    lines.append("- Verdict par critère (identité des timbres, motifs/transformations, cadences aux articulations, textures par couches, densité/benchmark, budgets/refus, identifiabilité des concepts) : ")
    lines.append("- Concepts annoncés non identifiables à l'écoute (nommés un par un, section par section) : ")
    lines.append("- Zones generic_unproven / hv non prouvées jugées comme limites (pas comme succès) : ")
    lines.append("")
    lines.append("## Limites restantes nommées")
    lines.append("")
    lines.append("- Seule la sonate (96 créneaux) est dans le palier long prouvé (65–120 créneaux ≤16 s) ; la variation trio (36 créneaux) est un palier moindre, nommé sans partiel promu.")
    lines.append("- Réanalyse complète non relancée dans ce rejeu (`skipped`) : la relecture est la critique de la réalisation et la relecture indépendante du MIDI/WAV publiés.")
    lines.append("- Tempo non déclaré au plan (`tempo_bpm=None`) ni au MIDI (aucun `set_tempo`) : cohérence de durée seulement au tempo par défaut du lecteur MIDI, plus queue de conversion publiée.")
    lines.append("- Idiomatisme limité à la table GM unique (programmes relus) : aucun doigté ni écriture instrumentale réelle n'est prouvé ; un moteur MIDI absent ailleurs est un échec nommé sans WAV (contre-cas publiés ci-dessus).")
    lines.append("- `--verify-only` absent de `r48_campaign_vocabulaire.py` : la commande de validation annoncée par la spec échoue en usage (code 2) ; ce rejeu lecture seule et `r48_consumption_guard.py` la remplacent, sans relancer la campagne.")
    lines.append("")
    rep = "OK" if dossier["ok_rejeu_lecture_seule"] else "ÉCARTS NOMMÉS — voir checks"
    lines.append(f"Rejeu lecture seule : {rep} "
                 f"({sum(1 for x in dossier['checks'] if x['ok'])}/"
                 f"{len(dossier['checks'])} confrontations conformes). "
                 "Ce résultat technique ne vaut pas acceptation musicale.")
    lines.append("")
    lines.append("JSON machine joint : `r48-validation-ecoute-via-vocabulaire.json`.")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=str(EXAMPLES / "r48-validation-ecoute-via-vocabulaire.md"))
    ap.add_argument("--json", default=str(EXAMPLES / "r48-validation-ecoute-via-vocabulaire.json"))
    args = ap.parse_args()

    cases = {case: _confront_case(case, cfg) for case, cfg in CASES.items()}
    campagne = json.loads(CAMPAGNE_JSON.read_text(encoding="utf-8"))
    fichiers = []
    for rel in HUMAN_REVIEW_FILES:
        p = ROOT / rel
        fichiers.append({
            "chemin": rel,
            "present": p.is_file(),
            "sha256": _sha256_file(p) if p.is_file() else None,
            "octets": p.stat().st_size if p.is_file() else None,
            "duree_secondes": (_wav_info(p) or {}).get("duree_secondes")
            if p.suffix == ".wav" else None,
        })
    checks = _confrontations(cases, campagne)
    dossier: dict[str, Any] = {
        "task": "r48-validation-ecoute-via-vocabulaire",
        "mode": "rejeu_lecture_seule_sans_nouvel_audio_sans_reseau",
        "statut": "proposed",
        "acceptation_musicale_revendiquee": False,
        "verdict_attendu": "ListeningReview enregistré par le relecteur après écoute humaine",
        "commande": "python3 analysis/validation/r48_validation_ecoute_vocabulaire.py",
        "commande_spec_verify_only": (
            "timeout 300 python3 analysis/validation/"
            "r48_campaign_vocabulaire.py --verify-only : argument absent "
            "(code 2 constaté), remplacée par ce rejeu lecture seule"),
        "fichiers_ecoute": fichiers,
        "creations": cases,
        "contre_cas": campagne.get("contre_cas"),
        "avant_apres": campagne.get("avant_apres"),
        "budgets_publies_campagne": campagne.get("budgets_publies"),
        "ecarts_avant_ecoute": _ecarts_avant_ecoute(cases),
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
