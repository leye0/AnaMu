"""Brief musical anglais, déterministe, destiné au LLM rédacteur.

Transforme le paquet culturel (JSON du moteur) en texte musical
anglais lisible : dates en mm:ss seulement, aucun tick, canal, numéro
de programme, hash ou nom de champ. Aucun calcul musical nouveau,
aucun appel LLM : uniquement des traductions de faits déjà établis,
des reformulations qualitatives bornées (densité relative, fréquences
de batterie) et des phrases de limites fixes.
"""
import re

_TS = re.compile(r"(\d{1,2}):(\d{2})(?:[.,](\d))?")
_FR_ROOT = {"Do": "C", "Ré": "D", "Mi": "E", "Fa": "F", "Sol": "G", "La": "A", "Si": "B"}
_PC_EN = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_QUALITY = {
    "majeur": "major", "mineur": "minor", "septième majeure": "major seventh",
    "septième": "seventh", "diminué": "diminished", "augmenté": "augmented",
    "quinte sans tierce": "open fifth (no third)",
}
_INSTRUMENT = {
    "acoustic grand piano": "grand piano", "bright acoustic piano": "bright piano",
    "harpsichord": "harpsichord", "drawbar organ": "organ",
    "acoustic guitar (nylon)": "nylon guitar", "acoustic guitar (steel)": "steel guitar",
    "electric guitar (jazz)": "jazz electric guitar",
    "electric guitar (clean)": "clean electric guitar",
    "electric guitar (muted)": "muted electric guitar",
    "overdriven guitar": "overdriven guitar", "distortion guitar": "distorted guitar",
    "acoustic bass": "acoustic bass", "electric bass (finger)": "fingered electric bass",
    "electric bass (pick)": "picked electric bass", "fretless bass": "fretless bass",
    "synth bass 1": "synth bass", "violin": "violins", "viola": "violas",
    "cello": "cellos", "contrabass": "double basses", "tremolo strings": "tremolo strings",
    "pizzicato strings": "pizzicato strings", "orchestral harp": "harp",
    "string ensemble 1": "string ensemble", "string ensemble 2": "string ensemble",
    "synthstring 1": "synth strings", "synthstring 2": "synth strings",
    "choir aahs": "synth choir", "voice oohs": "synth voices", "trumpet": "trumpets",
    "trombone": "trombones", "tuba": "tuba", "muted trumpet": "muted trumpet",
    "french horn": "horns", "synth brass 1": "synth brass", "soprano sax": "soprano saxophone",
    "alto sax": "alto saxophone", "tenor sax": "tenor saxophone",
    "baritone sax": "baritone saxophone", "oboe": "oboe", "english horn": "english horn",
    "bassoon": "bassoon", "clarinet": "clarinet", "piccolo": "piccolo", "flute": "flute",
    "recorder": "recorder", "pan flute": "pan flute", "blown bottle": "blown bottle",
    "shakuhachi": "shakuhachi", "whistle": "whistle", "ocarina": "ocarina",
    "lead 1 (square)": "square-wave synth lead", "lead 2 (sawtooth)": "sawtooth synth lead",
    "lead 3 (calliope)": "bright synth lead", "pad 1 (new age)": "soft synth pad",
    "pad 2 (warm)": "warm synth pad", "pad 3 (polysynth)": "polysynth pad",
    "fx 1 (rain)": "atmospheric effect sounds", "fx 2 (soundtrack)": "atmospheric effect sounds",
    "fx 3 (crystal)": "crystal synth effects", "synth drum": "synth drums",
    "synth tom": "synth toms", "fx 7 (echoes)": "echoing synth effects",
    "fx 8 (sci-fi)": "science-fiction synth effects",
}
_HIHAT = {42: "closed hi-hat", 44: "pedal hi-hat", 46: "open hi-hat"}
_FINDING_LABEL = {
    "axes_formels_independants": "independent formal return spans",
    "recurrences_exactes": "exact recurrence spans",
    "recurrences_maximales": "maximal recurrence spans",
    "texture_orchestrale": "orchestral texture spans",
    "disposition_percussion": "drum-layout spans",
}


def _fmt_s(seconds):
    if seconds is None:
        return "?"
    total = round(float(seconds))
    return f"{total // 60}:{total % 60:02d}"


def _span_text(value):
    """'01:10.9–01:49.7 (ticks ...)' -> '1:11–1:50' (secondes seulement)."""
    if not isinstance(value, str):
        return "?"
    stamps = []
    for m in _TS.finditer(value):
        sec = int(m.group(1)) * 60 + int(m.group(2))
        if m.group(3):
            sec += int(m.group(3)) / 10
        stamps.append(_fmt_s(sec))
    if len(stamps) >= 2:
        return f"{stamps[0]}–{stamps[1]}"
    return stamps[0] if stamps else "?"


def _pitch_en(fr):
    """'Fa♯5' / 'Do♯/Ré♭4' -> 'F#5' / 'C#/Db4'."""
    if not fr or fr == "?":
        return "?"
    m = re.match(r"^(.+?)(\d+)$", fr.strip())
    if not m:
        return fr
    root, octave = m.group(1), m.group(2)
    parts = []
    for side in root.split("/"):
        side = side.strip()
        base = side[:3] if side.startswith(("Sol", "Ré♯", "Ré♭")) else side[:2]
        for name in ("Sol", "Do", "Ré", "Mi", "Fa", "La", "Si"):
            if side.startswith(name):
                base = name
                rest = side[len(name):]
                break
        else:
            return fr
        acc = rest.replace("♯", "#").replace("♭", "b").replace("#", "#")
        parts.append(_FR_ROOT[base] + acc)
    return "/".join(parts) + octave


def _chord_en(fr_label):
    if not fr_label or fr_label == "?":
        return "?"
    bits = fr_label.strip().split(" ", 1)
    root_fr = bits[0]
    quality_fr = bits[1] if len(bits) > 1 else ""
    roots = []
    for side in root_fr.split("/"):
        side = side.strip()
        for name in ("Sol", "Do", "Ré", "Mi", "Fa", "La", "Si"):
            if side.startswith(name):
                acc = side[len(name):].replace("♯", "#").replace("♭", "b")
                roots.append(_FR_ROOT[name] + acc)
                break
    root_en = "/".join(roots) if roots else root_fr
    quality_en = _QUALITY.get(quality_fr, quality_fr)
    return f"{root_en} {quality_en}".strip()


def _plain_instrument(name):
    low = name.strip().lower()
    if low.startswith("programme "):
        return "a sound without a name"
    if low in _INSTRUMENT:
        return _INSTRUMENT[low]
    cleaned = re.sub(r"\s*\(.*?\)\s*", " ", low).strip()
    return _INSTRUMENT.get(cleaned, cleaned or "a sound")


def _layer_label(pair, inventory):
    try:
        track, channel = pair[0], pair[1]
    except Exception:
        return "a new sound"
    row = inventory.get((track, channel))
    if row and row.get("noms_gm1"):
        plain = _plain_instrument(row["noms_gm1"][0])
        if plain.startswith("a sound without a name"):
            rng = row.get("plage_hauteur") or []
            if len(rng) == 2:
                mid = (rng[0] + rng[1]) / 2
                word = "low" if mid < 45 else "mid-range" if mid < 68 else "high"
                return f"a {word} sound"
            return plain
        return plain
    return "a new sound"


def _join(items):
    items = [i for i in items if i]
    if not items:
        return "none"
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def musical_brief(paquet):
    """Paquet culturel -> brief musical anglais (texte déterministe)."""
    blocs = paquet.get("blocs") or {}
    ident = blocs.get("identification") or {}
    structure = blocs.get("structure") or {}
    lines = ["Musical brief — facts about the music. "
             "Write the analysis only from these facts; where a fact is "
             "missing, state it as a limit instead of inventing it.", ""]

    # --- Basic facts -------------------------------------------------------
    lines.append("## Basic facts")
    lines.append(f"- Duration: {_span_text(ident.get('duree'))}.")
    tempos = ident.get("tempos_ecrits_bpm") or []
    if tempos:
        lines.append("- Tempo: " + ", ".join(
            f"{t:g} BPM" for t in sorted(set(tempos))) + ".")
    meters = ident.get("metriques_declarees") or []
    if meters:
        lines.append("- Meter: " + ", ".join(sorted(set(meters))) + ".")
    clock = ident.get("horloge_tempo") or ""
    if clock == "conflicting_tempo_events":
        lines.append("- Tempo information conflicts at one point, so absolute "
                     "times are approximate there.")
    n_lyrics = ident.get("evenements_paroles_lus") or 0
    phrases = ident.get("phrases_horodatees") or []
    phrases = [p for p in phrases
               if "@" not in str(p.get("texte", ""))
               and not str(p.get("texte", "")).strip().lower().startswith("sequenced by")]
    if phrases:
        lines.append(f"- Sung phrases with times are present "
                     f"({len(phrases)} phrases, listed below).")
    elif n_lyrics:
        lines.append("- Sung phrases are present but could not be "
                     "reconstructed as lines.")
    else:
        lines.append("- The music carries no sung words.")
    lines.append("")

    # --- Form and texture ----------------------------------------------------
    inventory = {}
    for row in blocs.get("orchestration_gm_declaree") or []:
        inventory[(row.get("piste"), row.get("canal_zero_based"))] = row
    passages = structure.get("passages_texture") or []
    densities = sorted(p["attaques_par_noire_ecrite"] for p in passages
                       if isinstance(p.get("attaques_par_noire_ecrite"), (int, float)))
    lines.append("## Form and texture over time")
    if passages:
        def density_label(value):
            if not densities or not isinstance(value, (int, float)):
                return ""
            lo = densities[len(densities) // 3]
            hi = densities[(2 * len(densities)) // 3]
            return "sparse" if value <= lo else "dense" if value >= hi else "moderate"
        for passage in passages[:80]:
            bits = []
            label = density_label(passage.get("attaques_par_noire_ecrite"))
            if label:
                bits.append(label)
            entered = list(dict.fromkeys(
                _layer_label(p, inventory) for p in passage.get("entrees") or []))
            exited = list(dict.fromkeys(
                _layer_label(p, inventory) for p in passage.get("sorties") or []))
            if entered:
                bits.append("entrances: " + _join(entered))
            if exited:
                bits.append("exits: " + _join(exited))
            sig = passage.get("signature")
            if sig:
                bits.append("meter " + sig)
            lines.append(f"- {_span_text(passage.get('span'))}: "
                         + ("; ".join(bits) if bits else "no change of forces") + ".")
    else:
        lines.append("- No texture passages were established.")
    for prep in structure.get("preparations") or []:
        starts = [_span_text(o).split("–")[0] for o in prep]
        lines.append("- Repeated preparation passages begin at "
                     + ", ".join(starts) + ".")
    for region in structure.get("regions_intermediaires") or []:
        lines.append(f"- An intervening contrasting region runs {_span_text(region)}.")
    sf = blocs.get("structure_findings") or {}
    for key, label in _FINDING_LABEL.items():
        block = sf.get(key) or {}
        obs = block.get("observations") or []
        if block.get("trou") or not obs:
            continue
        first = _span_text(obs[0].get("span_ticks")) if obs[0].get("span_secondes") else "?"
        if obs[0].get("span_secondes"):
            a, b = obs[0]["span_secondes"]
            first = f"{_fmt_s(a)}–{_fmt_s(b)}"
        lines.append(f"- {label.capitalize()}: {len(obs)} recorded"
                     f"{' (list continues)' if len(obs) >= block.get('bornes', 10**9) else ''}, "
                     f"first {first}.")
    lines.append("")

    # --- Harmony -------------------------------------------------------------
    lines.append("## Harmony")
    inference = blocs.get("inference_fonctionnelle") or {}
    inf_by_index = {c.get("famille_index"): c for c in inference.get("cycles") or []}
    cycles = blocs.get("cycles_harmoniques") or []
    if not cycles:
        lines.append("- No recurring chord cycle was established.")
    for idx, cycle in enumerate(cycles):
        pattern = " – ".join(_chord_en(p) for p in cycle.get("pattern_accords") or [])
        blocs_txt = "; ".join(_span_text(b) for b in cycle.get("blocs") or [])
        reps = [r for r in cycle.get("repetitions_par_bloc") or [] if r]
        rep_txt = f", repeated {reps[0]} times per block" if reps else ""
        lines.append(f"- Chord cycle at {blocs_txt}{rep_txt}: {pattern or 'unclassified'}")
        inf = inf_by_index.get(idx) or {}
        decided = inf.get("centre_tranche") if isinstance(inf, dict) else None
        if decided:
            tonic = _PC_EN[decided["tonique_pc"]] if isinstance(decided.get("tonique_pc"), int) else "?"
            mode = "major" if decided.get("mode") == "major" else "natural minor"
            degs = "–".join((d[0] if d else "?") for d in decided.get("degres") or [])
            lines.append(f"  Centre: {tonic} {mode} (degrees {degs}), "
                         f"supported by the bass line.")
            for fn in (inf.get("fonctions_locales") or [])[:8]:
                role_fr = fn.get("fonction_locale") or ""
                if "dominante" in role_fr and "can only" not in role_fr and "tierce" not in role_fr:
                    role = "dominant — possible preparation of a cadence"
                elif "tonique" in role_fr:
                    role = "tonic — possible arrival, not a proven cadence"
                elif "hors collection" in role_fr:
                    role = "outside the centre collection — borrowing or modulation possible"
                else:
                    role = "centre chord, local function undecided"
                lines.append(f"  {_chord_en(fn.get('accord', '?'))} "
                             f"({fn.get('degre', '?')}): {role}.")
        centres = cycle.get("centres_conditionnels") or []
        for centre in centres:
            tonic_pc = centre.get("tonique_pc", centre.get("tonic_pc"))
            decided_pc = inf["centre_tranche"].get(
                "tonique_pc", inf["centre_tranche"].get("tonic_pc")) if inf.get("centre_tranche") else None
            if inf.get("centre_tranche") and tonic_pc == decided_pc \
                    and centre.get("mode") == inf["centre_tranche"].get("mode"):
                continue
            tonic = _PC_EN[tonic_pc] if isinstance(tonic_pc, int) else "?"
            mode = "major" if centre.get("mode") == "major" else "natural minor"
            lines.append(f"  Alternative centre kept open: {tonic} {mode} "
                         f"(degrees {centre.get('degres', '?')}).")
        if not decided and not centres:
            lines.append("  Centre undecided: open fifths without thirds, or "
                         "unclassified collections — no mode can be decided "
                         "without inventing the missing third.")
        elif not decided and centres:
            lines.append("  Centre undecided: competing centres above cannot "
                         "be separated with certainty.")
    lines.append("")

    # --- Melody --------------------------------------------------------------
    lines.append("## Melodic lines and motifs")
    mel_lines = blocs.get("lignes_monophoniques") or []
    if not mel_lines:
        lines.append("- No single-note melodic line was established.")
    for line in mel_lines:
        lo, hi = (line.get("registre") or ["?", "?"])[:2]
        peaks = ", ".join(line.get("extreme_aigu_a") or [])
        lines.append(
            f"- A single-note line ranges from {_pitch_en(lo)} to {_pitch_en(hi)} "
            f"({line.get('ambitus_demi_tons')} semitones); highest notes at {peaks or 'no dated peak'}. "
            f"This line is not presented as the singing voice.")
    for motif in (blocs.get("motifs_exemples") or [])[:12]:
        ref = "–".join(_pitch_en(p) for p in motif.get("reference") or [])
        occ = ", ".join((motif.get("occurrences_a") or [])[:8])
        lines.append(f"- Recurring melodic figure {ref} ({motif.get('attaques')} attacks) "
                     f"occurs at {occ}.")
    lines.append("")

    # --- Rhythm and drums ------------------------------------------------------
    lines.append("## Rhythm and drums")
    groove = blocs.get("groove") or {}
    surfaces = groove.get("surfaces_nominales") or []
    if surfaces:
        def freq(n):
            n = n or 0
            return "frequent" if n >= 150 else "regular" if n >= 40 else "occasional" if n >= 5 else "rare"
        for surf in surfaces:
            name = surf.get("surface_nominale_gm1") or ""
            if name.startswith("hors "):
                name = "unmapped drum sound"
            name = name.replace("hi hat", "hi-hat").replace("bass drum 1", "bass drum")
            lines.append(f"- {name.capitalize()}: {freq(surf.get('attaques'))}, "
                         f"first at {surf.get('premiere_attaque')}.")
        hats = groove.get("emplois_charleston") or []
        used = [_HIHAT.get(h.get("raw_midi_key"), "hi-hat sound")
                for h in hats if (h.get("note_attack_count") or 0) > 0]
        unused = [_HIHAT.get(h.get("raw_midi_key"), "hi-hat sound")
                  for h in hats if not (h.get("note_attack_count") or 0)]
        if used:
            lines.append(f"- Hi-hat writing present: {_join(used)}.")
        elif unused:
            lines.append("- No hi-hat commands (closed, pedal or open) are recorded.")
    else:
        lines.append("- No drum sounds were established.")
    for trait in blocs.get("traits_l1") or []:
        if "backbeat" not in (trait.get("trait_id") or ""):
            continue
        detail = (trait.get("effectifs") or {}).get("detail") or {}
        if trait.get("statut") == "indetermine":
            lines.append("- Snare backbeat on beats 2 and 4 could not be measured "
                         "reliably for this music.")
        elif detail:
            verdict = "present" if trait.get("statut") == "present" else "not reaching the presence level"
            lines.append(
                f"- Snare backbeat on beats 2 and 4 is {verdict}: "
                f"{detail.get('mesures_avec_backbeat')} of "
                f"{detail.get('mesures_avec_batterie')} measures with drums present "
                f"(median {detail.get('frappe_gm38_mediane')} snare strikes per measure).")
    lines.append("")

    # --- Instrumentation -----------------------------------------------------
    lines.append("## Sounds")
    families = []
    for row in blocs.get("orchestration_gm_declaree") or []:
        for name in row.get("noms_gm1") or []:
            fam = _plain_instrument(name)
            if fam.startswith("a sound without a name"):
                rng = row.get("plage_hauteur") or []
                if len(rng) == 2:
                    mid = (rng[0] + rng[1]) / 2
                    word = "low" if mid < 45 else "mid-range" if mid < 68 else "high"
                    fam = f"a {word} sound"
            if fam not in families:
                families.append(fam)
    if families:
        lines.append(f"- Sounds used in the music: {_join(families)}.")
    else:
        lines.append("- No instrumental sounds were established.")
    lines.append("")

    # --- Lyrics --------------------------------------------------------------
    lines.append("## Lyrics")
    if phrases:
        for phrase in phrases[:40]:
            text = " ".join(str(phrase.get("texte", "")).split())
            lines.append(f"- {_fmt_s(phrase.get('secondes_debut'))}: \"{text[:180]}\"")
        if len(phrases) > 40:
            lines.append(f"- …and {len(phrases) - 40} further phrases in the same "
                         "time-aligned sequence.")
    else:
        lines.append("- There are no sung phrases: do not claim sung words "
                     "or a vocal line.")
    lines.append("")

    # --- Limits ----------------------------------------------------------------
    lines.append("## Limits to state")
    lines.append("- Written notes are not proof of sounding timbre, loudness "
                 "or a perceived climax; density figures describe the encoding.")
    lines.append("- Note spelling is not recovered: pitch classes only, "
                 "enharmonic alternatives remain display alternatives.")
    lines.append("- A tonic arrival is not a proven cadence; local functions "
                 "above state their conditions.")
    trous = {t.get("concept_id") for t in paquet.get("trous_culturels") or []}
    if "orchestration.register" in trous:
        lines.append("- Ranges above describe written pitches only; playable "
                     "tessitura for a real instrument or voice is not established.")
    if "vocal.text_alignment" in trous and not phrases:
        lines.append("- Sung-word alignment is not established.")
    lines.append("- Genre, composer intention and perceived emotion are not inferred.")
    return "\n".join(lines) + "\n"
