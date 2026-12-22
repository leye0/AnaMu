#!/usr/bin/env python3
"""Calcule les 24 traits L1 definis dans analysis/knowledge/language/traits/
sur les 50 morceaux des analyses aveugles (banque-1000), par lecture MIDI
directe (mido). Sortie : corpus/pop/genre/traits-calcules-50.json, codes
a01-a50 uniquement (aucun titre dans ce fichier ; la correspondance code ->
morceau reste dans llm-analysis-blind50/MANIFESTE.md).

Les operateurs suivent les definitions commettees (quantification et seuils).
Simplifications documentees quand la definition demande une fenetre/section :
mesure = signature ecrite courante, section = groupe de 8 mesures, couche =
canal MIDI declare (canal 9 = batterie declaree, jamais une voix inferee).
"""
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
import mido

RACINE = Path(__file__).resolve().parents[3]
BANQUE = Path.home() / "projects/anamu-data/pop/banque-1000/midi"
SORTIE = RACINE / "corpus/pop/genre/traits-calcules-50.json"
MAPPING = RACINE / ".tmp-vague3/llm43_mapping.json"


def lire_chanson(chemin):
    mid = mido.MidiFile(str(chemin))
    tpq = mid.ticks_per_beat
    tempos = []  # (tick, bpm)
    signatures = []  # (tick, num, den)
    programmes = {}
    notes_par_canal = defaultdict(list)  # canal -> [(start,end,pitch,vel)]
    onsets_par_canal = defaultdict(list)
    lyrics = []  # (tick, texte)
    for tr in mid.tracks:
        tick = 0
        pendantes = {}  # (canal,pitch) -> (start,vel) pile simple
        for msg in tr:
            tick += msg.time
            if msg.type == "set_tempo":
                tempos.append((tick, round(60_000_000 / msg.tempo, 2)))
            elif msg.type == "time_signature":
                signatures.append((tick, msg.numerator, msg.denominator))
            elif msg.type == "program_change":
                programmes.setdefault(msg.channel, msg.program)
            elif msg.type == "lyrics":
                lyrics.append((tick, msg.text or ""))
            elif msg.type == "note_on" and msg.velocity > 0:
                pendantes.setdefault((msg.channel, msg.note), []).append((tick, msg.velocity))
                onsets_par_canal[msg.channel].append((tick, msg.note, msg.velocity))
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                pile = pendantes.get((msg.channel, msg.note))
                if pile:
                    start, vel = pile.pop(0)
                    notes_par_canal[msg.channel].append((start, tick, msg.note, vel))
    # notes encore ouvertes a la fin du fichier : fermees au tick max de leur piste (approximees au max global)
    tick_max = 0
    for canal, notes in notes_par_canal.items():
        tick_max = max([tick_max] + [e for (_, e, _, _) in notes])
    for (canal, pitch), pile in pendantes.items():
        for start, vel in pile:
            notes_par_canal[canal].append((start, tick_max, pitch, vel))
    if not tempos:
        tempos = [(0, 120.0)]
    tempos.sort()
    return {"tpq": tpq, "tempos": tempos, "signatures": sorted(set(signatures)),
            "programmes": programmes, "notes": dict(notes_par_canal),
            "onsets": dict(onsets_par_canal), "lyrics": lyrics, "tick_max": tick_max}


def en_secondes(ch, tick):
    tpq = ch["tpq"]
    s = 0.0
    tempos = ch["tempos"]
    for i, (t0, bpm) in enumerate(tempos):
        t1 = tempos[i+1][0] if i + 1 < len(tempos) else tick
        if t1 > t0:
            s += (min(t1, tick) - t0) / tpq * (60.0 / bpm)
        if t1 >= tick:
            break
    return s


def mesures(ch):
    tpq = ch["tpq"]
    sigs = ch["signatures"] or [(0, 4, 4)]
    res = []
    debut = 0
    idx = 0
    while debut < ch["tick_max"]:
        while idx + 1 < len(sigs) and sigs[idx+1][0] <= debut:
            idx += 1
        _, num, den = sigs[idx]
        longueur = num * tpq * 4 // den
        res.append((debut, debut + longueur, num, den))
        debut += longueur
    return res


def statut(seuil, valeur):
    if seuil.get("type") == "aucune_conclusion":
        return None
    v = seuil.get("valeur")
    if v is None:
        return None
    return "present" if valeur >= v else "absent"


def calculer_traits(ch):
    tpq = ch["tpq"]
    notes_toutes = [n for lst in ch["notes"].values() for n in lst]
    onsets_toutes = [(t, p, v, c) for c, lst in ch["onsets"].items() for (t, p, v) in lst]
    nb_notes = len(notes_toutes)
    duree_s = en_secondes(ch, ch["tick_max"])
    duree_noires = ch["tick_max"] / tpq if tpq else 0
    mes = mesures(ch)
    canaux_hors9 = sorted(c for c in ch["notes"] if c != 9)
    T = {}

    def ajoute(tid, valeur, preuve, seuil):
        v_num = valeur
        if isinstance(valeur, dict):
            v_num = valeur.get("densite_par_noire", 0) or 0
        st = statut(seuil, v_num if isinstance(v_num, (int, float)) else 0)
        if st is None:
            st = "present" if (valeur not in (0, None, {}, [])) else "absent"
        T[tid] = {"valeur": valeur, "statut": st, "preuve": preuve}

    # meta.*
    # Mediane ponderee par la duree (ticks) de chaque segment tempo :
    # un tempo d'intro bref ne doit pas peser autant que le tempo principal.
    segments = []
    for i, (t0, bpm) in enumerate(ch["tempos"]):
        t1 = ch["tempos"][i+1][0] if i + 1 < len(ch["tempos"]) else ch["tick_max"]
        segments.append((bpm, max(0, min(t1, ch["tick_max"]) - t0)))
    total_poids = sum(w for _, w in segments) or 1
    cumule = 0
    bpm_pondere = segments[0][0] if segments else 0
    for bpm, w in sorted(segments):
        cumule += w
        if cumule >= total_poids / 2:
            bpm_pondere = bpm
            break
    bpms = [b for _, b in ch["tempos"]]
    ajoute("meta.tempo_ecrit_mediane", round(bpm_pondere, 2),
           {"nb_tempos_ecrits": len(bpms), "mediane_non_ponderee": round(statistics.median(bpms), 2)},
           {"type": "aucune_conclusion"})
    sig_distinctes = sorted(set((n, d) for _, n, d in ch["signatures"]))
    ajoute("meta.signatures_metriques_ecrites",
           {"distinctes": len(sig_distinctes), "changements": max(0, len(ch["signatures"]) - 1),
            "signatures": [f"{n}/{d}" for n, d in sig_distinctes]},
           {"evenements_signature": len(ch["signatures"])}, {"type": "aucune_conclusion"})
    densite = round(nb_notes / duree_noires, 4) if duree_noires else 0
    ajoute("meta.duree_densite_globale", densite,
           {"attaques": nb_notes, "duree_secondes": round(duree_s, 1)},
           {"type": "relatif_lot", "valeur": 10.3472})

    # rythme.*
    def position_mesure(tick):
        for (d, f, num, den) in mes:
            if d <= tick < f:
                return d, (tick - d) % tpq == 0, ((tick - d) // tpq) % num if tpq else 0
        return (mes[-1][0] if mes else 0), False, 0

    mesures_44 = [(d, f) for (d, f, n_, d_) in mes if n_ == 4 and d_ == 4]
    if mesures_44 and 9 in ch["onsets"]:
        avec = 0
        onsets9 = ch["onsets"][9]
        for (d, f) in mesures_44:
            battements = {((t - d) // tpq) for (t, p, v) in onsets9 if d <= t < f and (t - d) % tpq == 0 and p in (38, 40)}
            if 1 in battements and 3 in battements:
                avec += 1
        ratio_bb = round(avec / len(mesures_44), 4)
    else:
        ratio_bb = 0.0
        avec = 0
    ajoute("rythme.backbeat_caisse_claire", ratio_bb,
           {"mesures_44": len(mesures_44), "mesures_avec_backbeat": avec},
           {"type": "absolu", "valeur": 0.5})

    subdiv = sum(1 for (t, p, v, c) in onsets_toutes if (t % tpq) != 0 and (t % max(tpq // 4, 1)) == 0)
    ajoute("rythme.subdivisions_par_section", subdiv,
           {"definition": "attaques hors noire sur grille de 16e"},
           {"type": "relatif_lot", "valeur": 135})
    hors = sum(1 for (t, p, v, c) in onsets_toutes if (t % tpq) != 0 or not position_mesure(t)[1] or position_mesure(t)[2] != 0)
    # definition signee: attaques sur positions faibles; on compte celles hors temps fort de mesure
    def est_temps_fort(t):
        debut, sur_noire, battement = position_mesure(t)
        return t == debut
    hors_fort = sum(1 for (t, p, v, c) in onsets_toutes if not est_temps_fort(t))
    ajoute("rythme.attaques_hors_temps_forts", hors_fort,
           {"attaques_totales": len(onsets_toutes)},
           {"type": "relatif_lot", "valeur": 130.5})
    lacunes = 0
    for canal, notes in ch["notes"].items():
        notes_tries = sorted(notes)
        for (s1, e1, _, _), (s2, _, _, _) in zip(notes_tries, notes_tries[1:]):
            if s2 - e1 >= 4 * tpq:
                lacunes += 1
    ajoute("rythme.silences_par_couche_declaree", lacunes,
           {"definition": "lacune >= 1 mesure 4/4 entre notes d'un meme canal"},
           {"type": "aucune_conclusion"})

    # hauteur.*
    ensembles_mesure = []
    for (d, f, n_, d_) in mes:
        pcs = frozenset(p % 12 for lst in ch["notes"].values() for (s, e, p, v) in lst if s < f and e > d)
        ensembles_mesure.append(pcs)
    top_set, top_n = (Counter(ensembles_mesure).most_common(1) or [(frozenset(), 0)])[0]
    ajoute("hauteur.sonorite_classes_fenetre",
           {"classes_dominantes": sorted(top_set), "mesures": top_n},
           {"total_mesures": len(mes)}, {"type": "aucune_conclusion"})

    def canal_basse():
        if not canaux_hors9:
            return None
        return min(canaux_hors9, key=lambda c: statistics.median([p for (_, _, p, _) in ch["notes"][c]]) if ch["notes"][c] else 999)

    canal_bas = canal_basse()
    run_max = 0
    if canal_bas is not None:
        suite = []
        for (d, f, n_, d_) in mes:
            pitches = [p for (s, e, p, v) in ch["notes"][canal_bas] if s < f and e > d]
            suite.append(Counter(pitches).most_common(1)[0][0] if pitches else None)
        courant = 0
        precedent = object()
        for p in suite:
            courant = courant + 1 if p is not None and p == precedent else (1 if p is not None else 0)
            precedent = p
            run_max = max(run_max, courant)
    ajoute("hauteur.basse_declaree_persistante", run_max,
           {"canal_basse_declare": canal_bas}, {"type": "absolu", "valeur": 2})

    # repetition de suite de sonorites (sequences de >=2 mesures)
    max_rep = 0
    n = len(ensembles_mesure)
    for L in range(2, min(16, n) + 1):
        vus = Counter(tuple(ensembles_mesure[i:i+L]) for i in range(n - L + 1))
        if any(v >= 2 for v in vus.values()):
            max_rep = L
    ajoute("hauteur.grille_accords_repetee", max_rep,
           {"definition": "plus longue suite de mesures repetees a l'identique (classes)"},
           {"type": "aucune_conclusion"})

    # notes etrangeres preparees-resolues (approximation pattern melodique)
    candidats = 0
    for canal in canaux_hors9:
        seq = [p for (_, _, p, _) in sorted(ch["notes"][canal])]
        for i in range(1, len(seq) - 2):
            if seq[i] == seq[i-1] and abs(seq[i+1] - seq[i]) in (1, 2) and abs(seq[i+2] - seq[i]) == 1:
                candidats += 1
    ajoute("hauteur.notes_etrangeres_preparees_resolues", candidats,
           {"definition": "pattern preparation-voisine-resolution dans un canal declare"},
           {"type": "aucune_conclusion"})

    ambitus_max = 0
    canal_ambitus = None
    for canal in canaux_hors9:
        pitches = [p for (_, _, p, _) in ch["notes"][canal]]
        if pitches and max(pitches) - min(pitches) > ambitus_max:
            ambitus_max = max(pitches) - min(pitches)
            canal_ambitus = canal
    ajoute("hauteur.ambitus_tessiture_canal_declare", ambitus_max,
           {"canal": canal_ambitus}, {"type": "relatif_lot", "valeur": 31})

    # melodie.*
    def fenetres_melodiques(canal, L=4):
        notes = sorted(ch["notes"].get(canal, []))
        seq = [(p, e - s) for (s, e, p, v) in notes]
        return [seq[i:i+L] for i in range(len(seq) - L + 1)]

    paires_exactes = set()
    paires_transposees = set()
    for canal in canaux_hors9:
        fen = fenetres_melodiques(canal)
        signatures = {}
        for idx, f in enumerate(fen):
            cle_exacte = tuple(f)
            if cle_exacte in signatures:
                paires_exactes.add(cle_exacte)
            signatures.setdefault(cle_exacte, idx)
            intervalles = tuple(f[k+1][0] - f[k][0] for k in range(len(f)-1))
            durees = tuple(d for _, d in f)
            cle_tr = (intervalles, durees)
            # transposition: meme intervalles+durees, depart different
            for (cle2, depart) in [(c2, d2) for c2, d2 in signatures.items() if False]:
                pass
            signatures.setdefault(cle_tr, f[0][0])
        # transpositions comptees a part (simplement)
        vus = {}
        for f in fen:
            intervalles = tuple(f[k+1][0] - f[k][0] for k in range(len(f)-1))
            durees = tuple(d for _, d in f)
            cle_tr = (intervalles, durees)
            if cle_tr in vus and vus[cle_tr] != f[0][0]:
                paires_transposees.add(cle_tr)
            vus.setdefault(cle_tr, f[0][0])
    ajoute("melodie.motif_repete_identique", len(paires_exactes),
           {"definition": "fenetres de 4 notes identiques (hauteur+duree) repetees"},
           {"type": "absolu", "valeur": 3})
    ajoute("melodie.motif_transpose", len(paires_transposees),
           {"definition": "fenetres de 4 notes transposes a durees egales"},
           {"type": "absolu", "valeur": 3})

    contours = Counter()
    for canal in canaux_hors9:
        seq = [p for (_, _, p, _) in sorted(ch["notes"][canal])]
        for i in range(len(seq) - 3):
            f = seq[i:i+4]
            if max(f) - min(f) <= 2:
                contours["recto_tono"] += 1
            elif any(abs(f[k+1] - f[k]) >= 5 for k in range(3)):
                contours["avec_sauts"] += 1
            else:
                contours["conjoint"] += 1
    ajoute("melodie.contour_sauts_recto_tono", dict(contours),
           {"fenetres": sum(contours.values())}, {"type": "aucune_conclusion"})

    if onsets_toutes:
        t_max_pitch, p_max = max(((t, p) for (t, p, v, c) in onsets_toutes if c != 9), key=lambda x: x[1])
        ajoute("melodie.culminant_localise",
               {"secondes": round(en_secondes(ch, t_max_pitch), 1), "hauteur_midi": p_max,
                "position_ratio": round(en_secondes(ch, t_max_pitch) / duree_s, 3) if duree_s else None},
               {}, {"type": "aucune_conclusion"})
    else:
        ajoute("melodie.culminant_localise", None, {}, {"type": "aucune_conclusion"})

    # forme.*
    repetitions_mesures = sum(1 for i, s in enumerate(ensembles_mesure) if s in ensembles_mesure[:i] and ensembles_mesure[:i])
    ajoute("forme.sections_repetees_mespans", repetitions_mesures,
           {"definition": "mesures dont l'ensemble de classes a deja ete entendu"},
           {"type": "relatif_lot", "valeur": 46})
    transitions = 0
    couches_par_mesure = []
    for (d, f, n_, d_) in mes:
        actives = frozenset(c for c, lst in ch["onsets"].items() if any(d <= t < f for (t, _, _) in lst))
        couches_par_mesure.append(actives)
    transitions = sum(1 for a, b in zip(couches_par_mesure, couches_par_mesure[1:]) if a != b)
    ajoute("forme.entree_sortie_couches", transitions,
           {"definition": "changements d'inventaire de canaux entre mesures adjacentes"},
           {"type": "aucune_conclusion"})
    meilleur = None
    for idx, (d, f, n_, d_) in enumerate(mes):
        notes_m = [(s, e, p, v) for lst in ch["notes"].values() for (s, e, p, v) in lst if s < f and e > d]
        if notes_m:
            dens = len(notes_m) / max((f - d) / tpq, 1)
            score = dens * statistics.mean([p for (_, _, p, _) in notes_m])
            if meilleur is None or score > meilleur[0]:
                meilleur = (score, idx, dens)
    ajoute("forme.climax_mesure_densite_registre",
           {"mesure_index": meilleur[1] if meilleur else None,
            "secondes_debut": round(en_secondes(ch, mes[meilleur[1]][0]), 1) if meilleur else None,
            "densite_par_noire": round(meilleur[2], 3) if meilleur else None},
           {}, {"type": "relatif_lot", "valeur": 10.3472})

    # texture.*
    effectifs = [len(c) for c in couches_par_mesure]
    eff_med = statistics.median(effectifs) if effectifs else 0
    ajoute("texture.effectif_pistes_actives", eff_med,
           {"max_par_mesure": max(effectifs) if effectifs else 0},
           {"type": "relatif_lot", "valeur": 10})
    paires_co = set()
    par_canal_temps = {}
    for canal, lst in ch["onsets"].items():
        par_canal_temps[canal] = {(t, p) for (t, p, v) in lst}
    canaux = sorted(par_canal_temps)
    for i, ca in enumerate(canaux):
        for cb in canaux[i+1:]:
            if len(par_canal_temps[ca] & par_canal_temps[cb]) >= 3:
                paires_co.add((ca, cb))
    ajoute("texture.doublages_meme_hauteur", len(paires_co),
           {"paires": [list(p) for p in sorted(paires_co)]},
           {"type": "absolu", "valeur": 3})
    onsets9 = ch["onsets"].get(9, [])
    ratio_kick = round(sum(1 for (_, p, _) in onsets9 if p in (35, 36)) / len(onsets9), 6) if onsets9 else 0.0
    ajoute("texture.batterie_role_grosse_caisse", ratio_kick,
           {"attaques_canal9": len(onsets9)}, {"type": "relatif_lot", "valeur": 0.200972})
    ecart_vel = 0
    canal_vel = None
    for canal in canaux_hors9:
        vels = [v for (s, e, p, v) in ch["notes"][canal]]
        if vels and max(vels) - min(vels) > ecart_vel:
            ecart_vel = max(vels) - min(vels)
            canal_vel = canal
    ajoute("texture.velocites_canal_declare", ecart_vel,
           {"canal": canal_vel}, {"type": "relatif_lot", "valeur": 53})
    ajoute("texture.paroles_alignees", len(ch["lyrics"]),
           {"caracteres": sum(len(t) for _, t in ch["lyrics"])},
           {"type": "aucune_conclusion"})
    return T


def main():
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    resultats = {}
    codes = sorted(mapping)
    print(f"calcul des traits sur {len(codes)} morceaux...", flush=True)
    for n, code in enumerate(codes, 1):
        info = mapping[code]
        chemin = BANQUE / f"{info['source_id']}.mid"
        if not chemin.exists():
            print(f"[{n}/{len(codes)}] {code} MIDI_ABSENT", flush=True)
            continue
        ch = lire_chanson(chemin)
        traits = calculer_traits(ch)
        resultats[code] = {"source_id": info["source_id"],
                           "duree_midi_secondes": round(en_secondes(ch, ch["tick_max"]), 1),
                           "tick_max": ch["tick_max"],
                           "nb_canaux_declares": len(ch["notes"]),
                           "traits": traits}
        if n % 5 == 0 or n == len(codes):
            print(f"  {n}/{len(codes)} traits calcules ({code})", flush=True)
    SORTIE.write_text(json.dumps({"methode": "traits L1 calcules depuis les MIDI de la banque (script calculer_traits50)",
                                  "resultats": resultats}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("TERMINE ->", SORTIE)


if __name__ == "__main__":
    main()
