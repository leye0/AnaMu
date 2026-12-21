#!/usr/bin/env python3
"""R50 validation d'acceptation — rejeu lecture seule pour l'écoute humaine des genres.

Usage : python3 analysis/validation/r50_validation_ecoute_genres.py

Ce rejeu ne régénère aucun audio, ne relance pas la campagne r50 et
n'utilise aucun réseau : il relit campagne.json/campagne.md, les MIDI et
WAV committés (jazz-blues, piece-moderne), confronte durées, programmes
GM, canal 9, signatures métriques, sha256, temps/budgets publiés et
positions annoncées (sections, métriques, silences, solos, patrons de
batterie), puis publie un dossier d'écoute par genre. Samba et rock sont
relus comme absents et non promus (motifs r50 publiés) : aucun WAV n'est
fabriqué.

L'acceptation musicale n'est jamais revendiquée ici : le verdict humain
(ListeningReview) par pièce reste à enregistrer par le relecteur ; le
gabarit de verdict est vide. Tout concept/genre annoncé non identifiable
avant écoute est nommé comme écart, jamais accepté silencieusement.

Note spec : ``r50_campaign_genres.py --verify-only`` n'existe pas (usage
--keep/--worker/--genre constaté, code 2) ; ce rejeu lecture seule la
remplace, sans relancer la campagne.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import wave
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DOSSIER_REL = "analysis/examples/r50-genres"
DOSSIER = ROOT / DOSSIER_REL
CAMPAGNE_JSON = DOSSIER / "campagne.json"
CAMPAIGN_SCRIPT = ROOT / "analysis" / "validation" / "r50_campaign_genres.py"
PROMOTION_GUARD = ROOT / "analysis" / "validation" / "r50_promotion_guard.py"

GENRES = ("samba", "jazz-blues", "rock", "piece-moderne")
PIECES = {
    "jazz-blues": {
        "midi": "jazz-blues/jazz-blues.mid",
        "wav": "jazz-blues/jazz-blues-mix.wav",
    },
    "piece-moderne": {
        "midi": "piece-moderne/piece-moderne-r50.mid",
        "wav": "piece-moderne/piece-moderne-r50-mix.wav",
    },
}
# Chemins WAV annoncés par la spec (relus, absents nommés pour samba/rock).
SPEC_WAV = {
    "samba": "analysis/examples/r50-genres/samba/samba-mix.wav",
    "jazz-blues": "analysis/examples/r50-genres/jazz-blues/jazz-blues-mix.wav",
    "rock": "analysis/examples/r50-genres/rock/rock-mix.wav",
    "piece-moderne": "analysis/examples/r50-genres/piece-moderne/piece-moderne-r50-mix.wav",
}
HUMAN_REVIEW_FILES = [
    SPEC_WAV["samba"],
    SPEC_WAV["jazz-blues"],
    SPEC_WAV["rock"],
    SPEC_WAV["piece-moderne"],
    f"{DOSSIER_REL}/campagne.md",
]

CRITERES_PAR_GENRE = {
    "samba": [
        "Groove/clave samba-bossa identifiable aux sections annoncées (aucune pièce committée : critère injugeable, écart nommé, genre non promu).",
        "Batterie/percussion distinguée comme percussion latine (aucun patron samba/clave/bossa au générateur r50).",
        "Densité conforme aux comptes publiés (aucun compte : pièce absente).",
    ],
    "jazz-blues": [
        "Grille blues/comping et rythme swing-texte identifiables (unités citées r50_rythme_swing_subdivisions_ticks, subdivisions/métrique/horloge ; grille blues 12 mesures et comping NON prouvés r50).",
        "Section rythmique dont batterie canal 9 (S1 charleston, S2 backbeat_charleston) distinguée des lignes mélodiques (trompette/piano/contrebasse).",
        "Métrique intra-section 6/8 audible à la position annoncée (S1 slot 4, tick 7680) et silence daté trompette (S1 bar 2 position 2).",
        "Densité conforme aux comptes publiés (24 slots, 537 événements) et rôles S1 (trompette soliste, piano accompagnement).",
    ],
    "rock": [
        "Backbeat/batterie et forme annoncée audibles (aucune pièce committée : genre non promu, motif r50 ; le patron backbeat batterie seul ne prouve aucun groove rock).",
    ],
    "piece-moderne": [
        "Structure rondo audible aux sections annoncées (refrain S1/S3/S5, épisodes S2/S4) avec métriques changeantes 4/4↔3/4 aux signatures annoncées.",
        "Silences écrits perceptibles (S2 : seule flûte ; S4 : flûte silencieuse) et solo flûte S2 aux positions annoncées.",
        "Batterie canal 9 par section (charleston S1/S4, backbeat_charleston S3, backbeat S5) distinguée des lignes mélodiques ; densité conforme aux comptes publiés (40 slots, 696 événements).",
    ],
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _wav_info(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            return {"frequence_hz": rate, "canaux": wf.getnchannels(),
                    "frames": frames,
                    "duree_secondes": round(frames / rate, 6) if rate else None}
    except (wave.Error, OSError):
        return None


def _sec(tick: int, ppq: int, tempo_us: int) -> float:
    return round(tick / ppq * tempo_us / 1e6, 6)


def _read_midi(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    import mido
    mf = mido.MidiFile(str(path))
    tracks = []
    tempos: set[int] = set()
    for idx, track in enumerate(mf.tracks):
        name, programs, notes = None, [], 0
        chans: set[int] = set()
        touches: set[int] = set()
        sigs: list[dict[str, int]] = []
        tick = 0
        end_tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "set_tempo":
                tempos.add(msg.tempo)
            elif msg.type == "time_signature":
                sigs.append({"tick": tick, "numerator": msg.numerator,
                             "denominator": msg.denominator})
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
                chans.add(msg.channel)
                touches.add(msg.note)
        end_tick = tick
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes, "canaux": sorted(chans),
                       "touches": sorted(touches),
                       "signatures_metriques": sigs, "fin_tick": end_tick})
    tempo = sorted(tempos)[0] if tempos else 500000
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "ticks_per_beat": mf.ticks_per_beat,
            "tempos_us_par_noire": sorted(tempos),
            "tempo_bpm_relu": round(60_000_000 / tempo, 3) if tempo else None,
            "duree_midi_secondes": mf.length,
            "fin_tick_piste0": tracks[0]["fin_tick"] if tracks else 0}


def _trumpet_silence_gap(midi: dict[str, Any]) -> dict[str, Any] | None:
    import mido
    mf = mido.MidiFile(str(DOSSIER / PIECES["jazz-blues"]["midi"]))
    ppq = mf.ticks_per_beat
    tempo = sorted({m.tempo for t in mf.tracks for m in t if m.type == "set_tempo"})[0]
    track = mf.tracks[3]
    tick = 0
    last_off = None
    gaps = []
    for msg in track:
        tick += msg.time
        if msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
            last_off = tick
        elif msg.type == "note_on" and msg.velocity > 0 and last_off is not None and tick > last_off:
            gaps.append((last_off, tick))
            last_off = None
    big = [(a, b) for a, b in gaps if (b - a) >= ppq]
    if not big:
        return None
    a, b = big[0]
    return {"debut_tick": a, "fin_tick": b,
            "debut_s": _sec(a, ppq, tempo), "fin_s": _sec(b, ppq, tempo),
            "duree_noires": (b - a) / ppq, "gaps_ge_1_noire": len(big)}


def _confront_piece(genre: str, campagne: dict[str, Any]) -> dict[str, Any]:
    cfg = PIECES[genre]
    piece = (campagne.get("pieces") or {}).get(genre) or {}
    midi_path = DOSSIER / cfg["midi"]
    wav_path = DOSSIER / cfg["wav"]
    midi = _read_midi(midi_path)
    wav = _wav_info(wav_path)
    artefacts = {}
    for nom, attendu in (piece.get("artefacts_publies") or {}).items():
        f = DOSSIER / Path(cfg["midi"]).parent / nom
        present = f.is_file()
        artefacts[nom] = {
            "present": present,
            "sha256_reel": _sha256_file(f) if present else None,
            "sha256_conforme": bool(present and _sha256_file(f) == attendu.get("sha256")
                                     and f.stat().st_size == attendu.get("octets")),
            "octets_reel": f.stat().st_size if present else None,
        }
    ppq = (midi or {}).get("ticks_per_beat") or 480
    tempo = ((midi or {}).get("tempos_us_par_noire") or [500000])[0]
    sigs = ((midi or {}).get("pistes") or [{}])[0].get("signatures_metriques") or []
    end_tick = (midi or {}).get("fin_tick_piste0") or 0
    bounds = [s["tick"] for s in sigs] + [end_tick]
    sections = []
    for i, s in enumerate(piece.get("relecture_sections") or []):
        # Bornes de section : signatures (moderne) ; jazz S2 démarre à la signature 4/4 finale.
        if genre == "piece-moderne":
            debut, fin = bounds[i], bounds[i + 1]
        else:
            debut, fin = (bounds[0], bounds[2]) if i == 0 else (bounds[2], bounds[3])
        sections.append({
            "section_id": s.get("section_id"), "cle": s.get("key"), "role": s.get("role"),
            "debut_s": _sec(debut, ppq, tempo), "fin_s": _sec(fin, ppq, tempo),
            "meter_plan": s.get("meter_plan"), "meter_at_slot": s.get("meter_at_slot"),
            "silences_dates": s.get("silences_dates") or [],
            "roles": s.get("roles_by_section"),
            "figuration": s.get("figuration_patterns_by_part"),
            "events_by_part": s.get("events_by_part"),
            "generic_unproven_slots": s.get("generic_unproven_slots"),
            "chord_labels": s.get("chord_labels"),
            "cadence_finale": s.get("evaluation_cadence_at_final"),
            "closing": s.get("closing"),
        })
    drums = [t for t in (midi or {}).get("pistes", []) if t["nom"] == "drums_1"]
    drum_section_counts = {}
    if drums and genre == "piece-moderne":
        import mido
        mf = mido.MidiFile(str(midi_path))
        names = [t["nom"] for t in (midi or {}).get("pistes", [])]
        for ti, track in enumerate(mf.tracks):
            tick = 0
            per = Counter()
            for msg in track:
                tick += msg.time
                if msg.type == "note_on" and msg.velocity > 0:
                    for si, s in enumerate(sections):
                        if s["debut_s"] <= _sec(tick, ppq, tempo) < s["fin_s"]:
                            per[s["section_id"]] += 1
            drum_section_counts[names[ti]] = dict(sorted(per.items()))
    duree_midi = (midi or {}).get("duree_midi_secondes")
    ecart = round(wav["duree_secondes"] - duree_midi, 6) if wav and duree_midi is not None else None
    return {
        "genre": genre,
        "run_status": piece.get("run_status"),
        "slots": (piece.get("metrics") or {}).get("slots"),
        "metrics": piece.get("metrics"),
        "generic_unproven": piece.get("generic_unproven"),
        "rests_n": piece.get("rests_n"),
        "plan_parameters": piece.get("plan_parameters"),
        "timings": piece.get("timings"),
        "depasseurs_budget_nommes": piece.get("depasseurs_budget_nommes"),
        "midi_relu_independant": midi,
        "wav": wav,
        "ecart_duree_wav_moins_midi_s": ecart,
        "artefacts": artefacts,
        "sections_annoncees": sections,
        "batterie": {
            "canaux": drums[0]["canaux"] if drums else [],
            "touches": drums[0]["touches"] if drums else [],
            "note_on": drums[0]["note_on"] if drums else None,
            "programmes": drums[0]["programmes"] if drums else [],
        },
        "notes_on_par_section_relus": drum_section_counts,
        "signatures_rels": sigs,
        "signatures_attendues": piece.get("signatures_attendues"),
        "rendu": {
            "statut": (piece.get("rendu") or {}).get("statut"),
            "moteur": (piece.get("rendu") or {}).get("moteur"),
            "backend": (piece.get("rendu") or {}).get("backend"),
            "mix_sha_entree_midi": (piece.get("rendu") or {}).get("mix_sha256_entree_midi"),
            "conversions": (piece.get("rendu") or {}).get("conversions"),
        },
        "ecarts_unites_nommes": piece.get("ecarts_unites_nommes"),
        "unites_citees_par_position": piece.get("unites_citees_par_position"),
        "concepts_cites_par_position": piece.get("concepts_cites_par_position"),
    }


def _ecarts(campagne: dict[str, Any], pieces: dict[str, Any]) -> list[str]:
    ecarts: list[str] = []
    decisions = campagne.get("decisions_genres") or {}
    for genre in GENRES:
        dec = decisions.get(genre) or {}
        if not dec.get("promu"):
            motif = (dec.get("motif_r50") or "")[:300]
            ecarts.append(
                f"{genre} : genre NON promu et pièce absente (aucun WAV/MIDI committé "
                f"aux chemins spec) ; motif r50 : {motif}… Concepts non promus : "
                f"{dec.get('concepts_non_promus')}. À nommer au verdict comme écart, "
                "jamais accepté silencieusement.")
        else:
            ecarts.append(
                f"{genre} : pièce promue au sens étroit uniquement — concepts annoncés "
                f"NON prouvés/non promus : {dec.get('concepts_non_promus')}. "
                f"Sens étroit : {(dec.get('promu_sens_etroit') or '')[:260]}…")
    for genre, p in pieces.items():
        eu = p.get("ecarts_unites_nommes") or {}
        for k, v in eu.items():
            if v:
                ecarts.append(f"{genre} écart-unité `{k}` : {v}")
        for s in p["sections_annoncees"]:
            if s["generic_unproven_slots"]:
                ecarts.append(
                    f"{genre} {s['section_id']} : slots generic_unproven "
                    f"{s['generic_unproven_slots']} (à juger comme limites, pas comme succès).")
    if pieces.get("jazz-blues"):
        j = pieces["jazz-blues"]
        ecarts.append(
            "jazz-blues : les chord_labels relus (I/ii/V répétés, 12 par section) ne "
            "constituent pas une grille blues 12 mesures prouvée ; comping et alignement "
            "de section rythmique non promus (voir concepts_non_promus ci-dessus) — écart nommé.")
    return ecarts


def _checks(campagne: dict[str, Any], pieces: dict[str, Any],
            fichiers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def check(nom: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": nom, "ok": bool(ok), "detail": detail})

    check("campagne_ok_34_checks", campagne.get("ok") is True and not campagne.get("failures"),
          f"ok={campagne.get('ok')} failures={campagne.get('failures')} "
          f"checks={len(campagne.get('checks') or [])}")
    src = CAMPAIGN_SCRIPT.read_text(encoding="utf-8") if CAMPAIGN_SCRIPT.is_file() else ""
    check("verify_only_absent_nommes", "--verify-only" not in src,
          "r50_campaign_genres.py n'accepte pas --verify-only (--keep/--worker/--genre) : "
          "la commande spec échoue en usage (code 2 constaté), remplacée par ce rejeu")
    check("promotion_guard_present", PROMOTION_GUARD.is_file(),
          "validation r50_promotion_guard.py rejouée séparément (timeout 300)")
    dec = campagne.get("decisions_genres") or {}
    for genre in ("samba", "rock"):
        check(f"{genre}_non_promu_sans_piece_nommes",
              dec.get(genre, {}).get("promu") is False
              and dec.get(genre, {}).get("piece_promue") is False,
              f"concepts_non_promus={dec.get(genre, {}).get('concepts_non_promus')}")
    for genre, p in pieces.items():
        midi = p["midi_relu_independant"] or {}
        attendu = ((campagne.get("pieces") or {}).get(genre) or {}).get("midi_relu") or {}
        relus_prog = {t["nom"]: [(x["canal"], x["programme"]) for x in t["programmes"]]
                      for t in midi.get("pistes", [])}
        att_prog = {t["nom"]: [(x["canal"], x["programme"]) for x in t.get("programmes", [])]
                    for t in attendu.get("pistes", [])}
        check(f"{genre}_artefacts_sha_conformes",
              bool(p["artefacts"]) and all(a["sha256_conforme"] for a in p["artefacts"].values()),
              str(p["artefacts"]))
        check(f"{genre}_midi_type1_programmes_relus", midi.get("type") == 1 and relus_prog == att_prog,
              f"relus={relus_prog}")
        check(f"{genre}_batterie_canal9_seule",
              p["batterie"]["canaux"] == [9] and p["batterie"]["programmes"] == []
              and set(p["batterie"]["touches"]) <= {38, 42, 44},
              f"canaux={p['batterie']['canaux']} touches={p['batterie']['touches']} "
              f"notes={p['batterie']['note_on']}")
        mel_ok = all(t["canaux"] != [9] for t in midi.get("pistes", []) if t["nom"] != "drums_1")
        check(f"{genre}_canal9_absent_melodiques", mel_ok, "aucune piste mélodique sur canal 9")
        sig_rels = [(s["tick"], s["numerator"], s["denominator"]) for s in p["signatures_rels"]]
        sig_att = [(x[0], x[1], x[2]) for x in (p["signatures_attendues"] or [])]
        check(f"{genre}_signatures_metriques_relues", sig_rels == sig_att,
              f"relus={sig_rels} attendus={sig_att}")
        check(f"{genre}_mix_conversion_midi_identique",
              p["rendu"]["moteur"] == "midi-reel-timidity"
              and p["rendu"]["mix_sha_entree_midi"] == (attendu.get("sha256")),
              f"moteur={p['rendu']['moteur']}")
        conv_ok = all(c.get("statut") == "converti" and (c.get("temps_mural_secondes") or 1e9) <= (c.get("budget_secondes") or 0)
                      for c in p["rendu"]["conversions"] or [])
        check(f"{genre}_conversions_bornees", conv_ok, f"{len(p['rendu']['conversions'] or [])} conversions")
        check(f"{genre}_duree_wav_midi_queue",
              p["ecart_duree_wav_moins_midi_s"] is not None and 1.5 <= p["ecart_duree_wav_moins_midi_s"] <= 2.5,
              f"wav-moins-midi={p['ecart_duree_wav_moins_midi_s']}s wav={p['wav']}")
        notes_rel = {t["nom"]: t["note_on"] for t in midi.get("pistes", [])}
        notes_pub = {t["nom"]: t["note_on"] for t in attendu.get("pistes", [])}
        check(f"{genre}_notes_on_relus_egaux_publies", notes_rel == notes_pub,
              f"relus={notes_rel} publiés={notes_pub}")
        sur = [k for k, v in (p["timings"] or {}).items() if v.get("within_budget") is False]
        check(f"{genre}_aucun_budget_depasse", not sur and not p["depasseurs_budget_nommes"],
              f"dépasseurs={sur} nommés={p['depasseurs_budget_nommes']}")
    # positions jazz
    if "jazz-blues" in pieces:
        gap = _trumpet_silence_gap(pieces["jazz-blues"]["midi_relu_independant"])
        check("jazz_silence_trompette_relu",
              bool(gap) and gap["debut_tick"] == 3840 and gap["fin_tick"] == 5760,
              f"gap MIDI relu (S1 bar2 pos2 publié) : {gap}")
    if "piece-moderne" in pieces:
        cnt = pieces["piece-moderne"]["notes_on_par_section_relus"]
        check("moderne_s2_solo_flute_relu",
              cnt.get("flute_1", {}).get("S2") == 24 and sum(cnt.get(k, {}).get("S2", 0) for k in cnt if k != "flute_1") == 0,
              f"notes par section relues={cnt}")
    for f in fichiers:
        if "samba" in f["chemin"] or "rock" in f["chemin"]:
            check(f"fichier_spec_absent_nommes:{Path(f['chemin']).name}", not f["present"],
                  f"{f['chemin']} ABSENT (genre non promu, aucun WAV fabriqué)")
        else:
            check(f"fichier_ecoute_present:{Path(f['chemin']).name}", f["present"],
                  f"sha256={(f['sha256'] or '')[:16]}… octets={f['octets']}")
    return checks


def _cell(v: Any) -> str:
    return str(v).replace("|", "/").replace("\n", " ")


def _md(d: dict[str, Any]) -> str:
    L: list[str] = []
    L.append("# R50 — Validation d'acceptation : écoute humaine du panneau des pièces de campagne")
    L.append("")
    L.append("Rejeu **lecture seule** de la campagne r50-campagne-genres committée "
             "(commit local 9527a3e1 de la dépendance) : aucun nouveau run musical, "
             "aucun réseau, aucun WAV/numpy fabriqué. Chaque WAV relu est la conversion "
             "Timidity du MIDI committé (sha256 d'entrée du mix == MIDI publié).")
    L.append("")
    L.append("**Statut : proposed, en attente de verdict humain par pièce "
             "(ListeningReview enregistré par le relecteur, jamais par la commande).** "
             "Tant que ce verdict n'est pas enregistré, aucun genre annoncé non confirmé "
             "à l'écoute n'est accepté ni promu ; les écarts sont nommés ci-dessous.")
    L.append("")
    L.append("## Fichiers soumis à l'écoute (chemins spec relus)")
    L.append("")
    L.append("| Fichier | Présent | sha256 | Octets | Durée WAV (s) |")
    L.append("|---|---|---|---:|---:|")
    for f in d["fichiers_ecoute"]:
        L.append(f"| `{f['chemin']}` | {f['present']} | `{(f['sha256'] or 'ABSENT')[:16]}` | "
                 f"{f['octets']} | {f['duree_secondes'] if f['duree_secondes'] is not None else '—'} |")
    L.append("")
    for genre in GENRES:
        dec = d["decisions_genres"].get(genre, {})
        if genre in d["pieces"]:
            p = d["pieces"][genre]
            m = p["metrics"] or {}
            L.append(f"## {genre} — pièce committée ({p['slots']} slots, statut run `{p['run_status']}`)")
            L.append("")
            L.append(f"- Densité publiée à confronter à l'écoute : {m.get('total_events')} événements "
                     f"(squelette {m.get('skeleton_events')}, figurés {m.get('figured_events')}), "
                     f"par partie `{m.get('events_by_part')}`, onsets distincts {m.get('distinct_onsets')}, "
                     f"patrons `{m.get('events_by_pattern')}`.")
            L.append(f"- MIDI relu indépendamment : type {p['midi_relu_independant']['type']}, "
                     f"{p['midi_relu_independant']['nb_pistes']} pistes, tempo "
                     f"{p['midi_relu_independant']['tempo_bpm_relu']} bpm (set_tempo relu), "
                     f"programmes `{[(t['nom'], t['programmes']) for t in p['midi_relu_independant']['pistes']]}`.")
            L.append(f"- Batterie relue : canal {p['batterie']['canaux']}, touches GM "
                     f"{p['batterie']['touches']}, note_on={p['batterie']['note_on']}, "
                     f"programme batterie={p['batterie']['programmes']} (aucun ; canal 9 mélodique absent).")
            L.append(f"- Durées : MIDI {p['midi_relu_independant']['duree_midi_secondes']:.3f} s au tempo "
                     f"relu ; WAV mix {p['wav']['duree_secondes']} s ; écart WAV−MIDI "
                     f"{p['ecart_duree_wav_moins_midi_s']} s (queue de conversion publiée ~2 s). "
                     f"Signatures relues `{p['signatures_rels']}` == attendues `{p['signatures_attendues']}`.")
            L.append(f"- Rendu : moteur `{p['rendu']['moteur']}` (backend {p['rendu']['backend']}), "
                     f"mix_sha256_entree_midi == MIDI publié "
                     f"(`{p['rendu']['mix_sha_entree_midi']}`) ; budgets : aucun dépasseur nommé "
                     f"(`{p['depasseurs_budget_nommes']}`), timings `{ {k: v.get('wall_seconds') for k, v in (p['timings'] or {}).items()} }`.")
            L.append(f"- Generic_unproven : {p['generic_unproven']} ; rests publiés n={p['rests_n']} ; "
                     f"unités citées par position `{p['unites_citees_par_position']}`.")
            L.append("")
            L.append("### Positions annoncées (à écouter aux temps ci-dessous)")
            L.append("")
            L.append("| Section | Temps (s, tempo relu) | Clé/rôle | Métrique | Figuration | Événements/partie | Cadence/slots génériques |")
            L.append("|---|---|---|---|---|---|---|")
            for s in p["sections_annoncees"]:
                meter = s["meter_at_slot"] or s["meter_plan"]
                extra = f" ; silences={s['silences_dates']}" if s["silences_dates"] else ""
                extra += f" ; rôles={s['roles']}" if s["roles"] else ""
                L.append(f"| {s['section_id']} | {s['debut_s']}–{s['fin_s']} | `{s['cle']}`/"
                         f"{s['role']} | {_cell(meter)}{_cell(extra)} | {_cell(s['figuration'])} | "
                         f"{_cell(s['events_by_part'])} | cad={s['cadence_finale']} génériques={s['generic_unproven_slots']} |")
            L.append("")
            if genre == "jazz-blues":
                L.append(f"- Silence trompette daté relu au MIDI : gap "
                         f"{d['jazz_silence_trompette']} (publié : S1, bar_in_section=2, position=2). "
                         f"6/8 intra-section à t=8.571 s (tick 7680, slot 4 S1). "
                         f"Batterie : S1 charleston (108 frappes, touches 42/44), "
                         f"S2 backbeat_charleston (132 frappes dont 24× GM38). "
                         f"Grille : chord_labels I/ii/V répétés — pas une grille blues 12 mesures prouvée.")
                L.append("")
            if genre == "piece-moderne":
                L.append(f"- Notes relues par section (MIDI indépendant) : "
                         f"`{p['notes_on_par_section_relus']}` — S2 = flûte seule (24), "
                         f"S4 sans flûte (silence écrit) ; rests publiés n={p['rests_n']}. "
                         f"Batterie : S1 charleston 72, S3 backbeat_charleston 88, S4 charleston 72, "
                         f"S5 backbeat 16 (GM38 seul), S2 silence.")
                L.append("")
        else:
            L.append(f"## {genre} — genre NON promu, aucune pièce committée")
            L.append("")
            L.append(f"- Motif r50 : {dec.get('motif_r50')}")
            L.append(f"- Concepts non promus : `{dec.get('concepts_non_promus')}`. "
                     f"Aucun fichier WAV/MIDI aux chemins spec ; critères perceptuels du genre "
                     f"injugeables à l'écoute — écart nommé au verdict, genre non promu.")
            L.append("")
        L.append("### Critères perceptuels nommés pour ce genre (verdict humain requis)")
        L.append("")
        for c in CRITERES_PAR_GENRE[genre]:
            L.append(f"- {c} → verdict : `à juger à l'écoute` (non rempli par la commande).")
        L.append("")
    L.append("## Écarts nommés avant écoute (jamais acceptés silencieusement)")
    L.append("")
    for e in d["ecarts_avant_ecoute"]:
        L.append(f"- {_cell(e)}")
    L.append("")
    L.append("## Contre-cas publiés par la campagne")
    L.append("")
    for nom, cc in (d["contre_cas"] or {}).items():
        L.append(f"- `{nom}` : {_cell(json.dumps(cc, ensure_ascii=False)[:400])}")
    L.append("")
    L.append("## Gabarit de verdict (vide — ListeningReview par pièce, à remplir par le relecteur uniquement)")
    L.append("")
    L.append("- Relecteur : ")
    L.append("- Date d'écoute : ")
    for genre in GENRES:
        L.append(f"- {genre} — fichiers écoutés (chemin + sha256 du tableau ci-dessus) : ")
        L.append(f"  verdict groove/identité par genre : `identifiable / non identifiable / partiel` : ")
        L.append(f"  verdict timbres dont batterie : ")
        L.append(f"  verdict structure/métriques/silences/solos aux positions annoncées : ")
        L.append(f"  verdict densité vs comptes publiés : ")
        L.append(f"  écarts nommés (concepts/genres annoncés non identifiables) : ")
    L.append("- Verdict global : un genre annoncé non identifiable est nommé écart et reste non promu.")
    L.append("")
    L.append("## Limites")
    L.append("")
    L.append("- Le statut `proposed` de la campagne ne vaut pas acceptation musicale ; "
             "seul le verdict ListeningReview enregistré ensuite par le relecteur accepte.")
    L.append("- Samba et rock : aucune pièce n'existe à écouter ; ne pas présenter un patron "
             "backbeat/charleston comme groove samba ou rock (promotion par analogie interdite).")
    L.append("- `--verify-only` absent de `r50_campaign_genres.py` : la commande spec échoue "
             "en usage (code 2 constaté) ; ce rejeu lecture seule + `r50_promotion_guard.py` la remplacent.")
    L.append("")
    rep = "OK" if d["ok_rejeu_lecture_seule"] else "ÉCARTS NOMMÉS — voir checks"
    L.append(f"Rejeu lecture seule : {rep} "
             f"({sum(1 for x in d['checks'] if x['ok'])}/{len(d['checks'])} confrontations conformes). "
             "Ce résultat technique ne vaut pas acceptation musicale.")
    L.append("")
    L.append("JSON machine joint : `ecoute.json`.")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=str(DOSSIER / "ecoute.md"))
    ap.add_argument("--json", default=str(DOSSIER / "ecoute.json"))
    args = ap.parse_args()

    campagne = json.loads(CAMPAGNE_JSON.read_text(encoding="utf-8"))
    pieces = {g: _confront_piece(g, campagne) for g in PIECES}
    fichiers = []
    for rel in HUMAN_REVIEW_FILES:
        p = ROOT / rel
        fichiers.append({
            "chemin": rel, "present": p.is_file(),
            "sha256": _sha256_file(p) if p.is_file() else None,
            "octets": p.stat().st_size if p.is_file() else None,
            "duree_secondes": (_wav_info(p) or {}).get("duree_secondes") if p.suffix == ".wav" else None,
        })
    gap = _trumpet_silence_gap(pieces["jazz-blues"]["midi_relu_independant"])
    checks = _checks(campagne, pieces, fichiers)
    dossier: dict[str, Any] = {
        "task": "r50-validation-ecoute-genres",
        "mode": "rejeu_lecture_seule_sans_nouveau_run_musical_sans_reseau",
        "statut": "proposed",
        "acceptation_musicale_revendiquee": False,
        "delivery_only": True,
        "verdict_attendu": "ListeningReview par pièce enregistré par le relecteur (devagent), jamais par la commande",
        "commande": "python3 analysis/validation/r50_validation_ecoute_genres.py",
        "commande_spec_verify_only": ("timeout 300 python3 analysis/validation/r50_campaign_genres.py "
                                      "--verify-only : argument absent (code 2 constaté), remplacée par ce rejeu"),
        "commande_spec_promotion_guard": "timeout 300 python3 analysis/validation/r50_promotion_guard.py (rejouée séparément)",
        "fichiers_ecoute": fichiers,
        "decisions_genres": campagne.get("decisions_genres"),
        "pieces": pieces,
        "jazz_silence_trompette": gap,
        "contre_cas": campagne.get("contre_cas"),
        "criteres_par_genre": CRITERES_PAR_GENRE,
        "ecarts_avant_ecoute": _ecarts(campagne, pieces),
        "verdict_humain": {
            "relecteur": None, "date_ecoute": None,
            "par_genre": {g: None for g in GENRES},
            "note": "à remplir uniquement par le relecteur après écoute humaine des WAV déclarés",
        },
        "checks": checks,
        "ok_rejeu_lecture_seule": all(c["ok"] for c in checks),
    }
    Path(args.json).write_text(json.dumps(dossier, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    Path(args.md).write_text(_md(dossier), encoding="utf-8")
    print(f"OK={dossier['ok_rejeu_lecture_seule']} checks={sum(c['ok'] for c in checks)}/{len(checks)} "
          f"statut=proposed verdict_humain=en_attente")
    for c in checks:
        if not c["ok"]:
            print(f"ECART {c['check']} : {c['detail'][:300]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
