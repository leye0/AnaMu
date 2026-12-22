#!/usr/bin/env python3
"""Garde-fou des projections pop v2 (chantier 56) — schéma, budget, rejeu.

Verrouille le format v2 par un contrôle rejouable : toute projection future
hors schéma, hors budget ou gonflée de notes échoue nommément.

Contribution à l'usage idéal : les réponses du lookup reposent sur des
projections dont les bornes sont prouvées, pas déclarées — tempo en bpm,
signatures, histogramme canal 9 et densités retrouvables trouvent leurs
valeurs dans des enregistrements ≤ 65 536 o, sans liste de notes, avec
chaque absence nommée par une raison de la liste fermée du schéma.

Contrôle (lecture seule, hors rejeu d'échantillon borné) :
1. schéma fermé lu dans ``corpus/pop/projection-v2/schema.json`` (source de
   vérité : liste des champs, budget, raisons ``non_porte`` fermées) —
   toute clé hors schéma, tout champ manquant, tout ``non_porte`` hors liste
   fermée, toute liste au-delà des cardinalités du schéma, tout champ de type
   notes, tout rapport de cohérence interne rompu (totaux, conversions bpm,
   alignements) échoue avec un code nommé ;
2. budget : taille sérialisée compacte UTF-8 de chaque projection committée
   (noyau, hors métadonnées de run du déposeur) ≤ 65 536 o, et égalité avec
   ``octets_serialises_v2`` publié quand il est présent ;
3. contre-cas synthétiques en mémoire : projection gonflée au-delà du budget
   et projection avec liste de notes fabriquée font échouer nommément, cas
   juste = un noyau committé réel passe ;
4. rejeu d'échantillon : sur 3 chansons du lot (rangs 1, 2, 3), ré-extraction
   MIDI-directe depuis ``lot-01/`` via ``pop_projection_v2.extract_midi_direct``
   (sha256 confronté au catalogue) comparée champ par champ à la projection
   committée (tempo, histogrammes, signatures, densités, patron de basse…) —
   égalité exacte exigée, tout écart nommé. La moitié traits (répétitions,
   effectifs) n'est pas rejouée ici : elle exige le run ``analyse-piece``
   complet, déjà prouvé par le rejeu du lot ; le garde-fou la valide donc
   structurellement (bornes, totaux) sans la régénérer.

Validation bornée (sorties stdout seulement) ::

    timeout 600 python3 analysis/validation/r56_pop_projection_v2_guard.py

Code de sortie 0 = PASS, 1 = FAIL (chaque échec nommé, un par ligne ``FAIL``).
Aucun fichier écrit, aucun réseau.
"""
import copy
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANALYSIS_DIR = REPO / "analysis"
if str(ANALYSIS_DIR) not in sys.path:
    sys.path.insert(0, str(ANALYSIS_DIR))

SCHEMA_PATH = REPO / "corpus/pop/projection-v2/schema.json"
PROJECTIONS_PATH = REPO / "corpus/pop/lot100/projections-v2.json"
SELECTION_PATH = REPO / "corpus/pop/lot100/selection.json"
BUDGET_BYTES = 65536

# Métadonnées du run de dépôt (pas des champs du schéma v2) tolérées aux
# côtés du noyau committé ; elles ne font pas partie de la projection bornée
# par le budget et sont donc exclues du contrôle de taille et de schéma.
RUN_METADATA_KEYS = frozenset({
    "purge_verifiee", "wall_seconds_caller_total",
    "octets_serialises_v2", "octets_serialises_partie_midi",
})

# Cardinalités maximales par chemin pointé, codées depuis schema.json
# (section « borne » de chaque champ) ; appliquées par validate_projection.
MAX_LIST_LENGTHS = {
    "tempo.changements": 64,
    "tempo.positions_changement_ticks": 64,
    "tempo.etendue_us_per_quarter": 2,
    "tempo.etendue_bpm": 2,
    "signatures_metriques.distinctes": 16,
    "signatures_metriques.positions_premiere_occurrence": 16,
    "signatures_metriques.positions_changement_ticks": 64,
    "batterie_canal_9.histogramme": 128,
    "patron_basse.par_signature": 16,
    "patron_basse.attaques_par_slot": 24,
    "densites_par_canal": 16,
    "etendues_hauteurs_par_canal": 16,
    "velocites_par_canal": 16,
    "repetitions_mesurees.positions_debut_ticks": 512,
    "effectifs_par_kind_detecteur": 96,
    "degres_distincts": 12,
}
REPETITION_KINDS = frozenset({
    "source_partition_recurrence",
    "source_partition_maximal_recurrence",
    "source_partition_recurrence_scope",
    "measure_period_recurrence",
    "hypermetric_dynamic_recurrence",
})
DUREE_BASES = frozenset({
    "declare",
    "defaut_smf_500000_us_per_quarter_non_declare",
    "mixte_declare_et_defaut_smf",
})
MODES_TONAUX = frozenset({
    "major", "natural_minor", "harmonic_minor", "melodic_minor",
})
# Clés qui trahiraient une liste de notes (onsets/pitches individuels),
# interdite par construction par le schéma (« aucune liste de notes »).
NOTE_LIST_KEYS = frozenset({
    "notes", "note", "onsets", "onset", "pitches", "pitch_list",
    "midi_keys", "note_on", "events",
})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class Failure:
    def __init__(self, code, message):
        self.code = code
        self.message = message

    def line(self):
        return f"FAIL {self.code}: {self.message}"


def is_non_porte(value):
    return isinstance(value, dict) and set(value) == {"non_porte"}


def compact_size(obj):
    return len(json.dumps(obj, ensure_ascii=False,
                           separators=(",", ":")).encode("utf-8"))


def core_projection(proj):
    """Noyau v2 d'une projection committée (métadonnées de run exclues)."""
    return {k: v for k, v in proj.items() if k not in RUN_METADATA_KEYS}


def flatten_schema_fields(schema_obj):
    """Ensemble des chemins pointés fermés déduits de schema.json."""
    paths = set()
    for field in schema_obj.get("fields", []):
        paths.add(field["name"])
    return paths


def dotted_paths(obj, prefix=""):
    """Tous les chemins pointés d'un dict (listes traversées par élément)."""
    paths = set()
    if isinstance(obj, dict):
        for key, value in obj.items():
            path = f"{prefix}.{key}" if prefix else key
            paths.add(path)
            paths |= dotted_paths(value, path)
    elif isinstance(obj, list):
        for item in obj:
            paths |= dotted_paths(item, prefix)
    return paths


def check_list_bounds(obj, path, failures, label):
    """Échoue si une liste nommée au schéma dépasse sa cardinalité fermée."""
    if isinstance(obj, list):
        limit = MAX_LIST_LENGTHS.get(path)
        if limit is not None and len(obj) > limit:
            failures.append(Failure(
                "LIST_TOO_LONG",
                f"[{label}] {path}: {len(obj)} > borne du schéma ({limit}) — "
                "liste de notes ou dérive de cardinalité"))
        for item in obj:
            # attaques_par_slot vit sous patron_basse.par_signature[]
            subpath = path
            if path == "patron_basse.par_signature" and isinstance(item, dict):
                check_list_bounds(item.get("attaques_par_slot"), "patron_basse.attaques_par_slot", failures, label)
            check_list_bounds(item, subpath, failures, label)
    elif isinstance(obj, dict):
        for key, value in obj.items():
            subpath = f"{path}.{key}" if path else key
            check_list_bounds(value, subpath, failures, label)


def check_no_note_lists(obj, path, failures, label):
    """Échoue nommément sur tout champ dont le nom trahit une liste de notes."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            subpath = f"{path}.{key}" if path else key
            if key in NOTE_LIST_KEYS:
                failures.append(Failure(
                    "NOTE_LIST",
                    f"[{label}] champ de type notes interdit par le schéma v2: {subpath}"))
            check_no_note_lists(value, subpath, failures, label)
    elif isinstance(obj, list):
        for item in obj:
            check_no_note_lists(item, path, failures, label)


def check_non_porte_reasons(obj, path, closed_reasons, failures, label):
    if is_non_porte(obj):
        reason = obj["non_porte"]
        if reason not in closed_reasons:
            failures.append(Failure(
                "NON_PORTE_REASON",
                f"[{label}] {path or '<racine>'}: raison non_porte hors liste fermée: {reason!r}"))
        return
    if isinstance(obj, dict):
        for key, value in obj.items():
            check_non_porte_reasons(value, f"{path}.{key}" if path else key,
                                    closed_reasons, failures, label)
    elif isinstance(obj, list):
        for item in obj:
            check_non_porte_reasons(item, path, closed_reasons, failures, label)


def validate_projection(proj, schema_obj, label):
    """Contrôle fermé d'une projection v2 (noyau). Retourne la liste de Failure."""
    failures = []
    closed_reasons = frozenset(schema_obj.get("closed_non_porte_reasons", []))

    # --- budget sérialisé (avant écriture, JSON compact UTF-8) ---
    size = compact_size(proj)
    budget = int(schema_obj.get("budget_bytes", BUDGET_BYTES))
    if size > budget:
        failures.append(Failure(
            "OVER_BUDGET",
            f"[{label}] projection sérialisée {size} o > budget du schéma ({budget} o)"))

    # --- champs fermés : aucun champ hors schéma, aucun champ manquant ---
    schema_paths = flatten_schema_fields(schema_obj)
    present_paths = dotted_paths(proj)
    # Un sous-chemin d'un champ du schéma (ex. tempo.changements[].tick,
    # repetitions_mesurees.comptes_par_kind.<kind fermé>) est dans le schéma ;
    # tout autre chemin est hors schéma.
    for path in sorted(present_paths):
        if not any(path == s or path.startswith(s + ".") or s.startswith(path + ".") for s in schema_paths):
            failures.append(Failure(
                "UNKNOWN_FIELD",
                f"[{label}] champ hors schéma: {path}"))
    for path in sorted(schema_paths - present_paths):
        failures.append(Failure(
            "MISSING_FIELD",
            f"[{label}] champ du schéma absent de la projection: {path}"))

    # --- raisons non_porte de la liste fermée ---
    check_non_porte_reasons(proj, "", closed_reasons, failures, label)

    # --- listes bornées + absence de listes de notes ---
    check_list_bounds(proj, "", failures, label)
    check_no_note_lists(proj, "", failures, label)

    # --- cohérence interne (totaux, conversions, alignements publiés) ---
    def chk(cond, code, detail):
        if not cond:
            failures.append(Failure(code, f"[{label}] {detail}"))

    tempo = proj.get("tempo") or {}
    if isinstance(tempo, dict):
        mediane_us = tempo.get("mediane_us_per_quarter")
        if isinstance(mediane_us, int):
            chk(tempo.get("mediane_bpm") == round(60000000 / mediane_us, 3),
                "BPM_CONVERSION", "tempo.mediane_bpm != 60000000/us (3 décimales)")
            chk(tempo.get("nombre_evenements_declares") == len(tempo.get("changements") or []),
                "TEMPO_COUNT", "nombre_evenements_declares != len(tempo.changements)")
            etendue = tempo.get("etendue_us_per_quarter")
            if isinstance(etendue, list) and len(etendue) == 2:
                chk(etendue[0] <= etendue[1], "ETENDUE_ORDER", "etendue_us_per_quarter désordonnée")
                chk(tempo.get("etendue_bpm") == [round(60000000 / etendue[1], 3),
                                                  round(60000000 / etendue[0], 3)],
                    "BPM_CONVERSION", "etendue_bpm incohérente avec etendue_us_per_quarter")
        elif is_non_porte(mediane_us):
            chk(tempo.get("nombre_evenements_declares") == 0,
                "TEMPO_COUNT", "médiane non_porte mais nombre_evenements_declares != 0")
        chk(tempo.get("nombre_changements") == len(tempo.get("positions_changement_ticks") or []),
            "TEMPO_COUNT", "nombre_changements != len(positions_changement_ticks)")
        chk(tempo.get("conversion") == "bpm = 60000000 / microseconds_per_quarter",
            "BPM_CONVERSION", "tempo.conversion != constante publiée")

    sig = proj.get("signatures_metriques") or {}
    if isinstance(sig, dict):
        chk(len(sig.get("distinctes") or []) == len(sig.get("positions_premiere_occurrence") or []),
            "SIG_ALIGN", "positions_premiere_occurrence non aligné sur distinctes")
        chk(sig.get("nombre_changements") == len(sig.get("positions_changement_ticks") or []),
            "SIG_ALIGN", "nombre_changements != len(signatures.positions_changement_ticks)")

    batt = proj.get("batterie_canal_9") or {}
    if isinstance(batt, dict):
        hist = batt.get("histogramme") or []
        ok_hist = (all(isinstance(p, list) and len(p) == 2 and 0 <= p[0] <= 127 and p[1] > 0
                       for p in hist)
                   and [p[0] for p in hist] == sorted(p[0] for p in hist)
                   and len({p[0] for p in hist}) == len(hist))
        chk(ok_hist, "HISTOGRAM", "batterie_canal_9.histogramme: clés 0..127 distinctes triées, comptes > 0")
        chk(batt.get("total_attaques") == sum(p[1] for p in hist if isinstance(p, list) and len(p) == 2),
            "HISTOGRAM_TOTAL", "total_attaques != somme de l'histogramme")
        chk(batt.get("nombre_touches_distinctes") == len(hist),
            "HISTOGRAM_TOTAL", "nombre_touches_distinctes != len(histogramme)")

    rep = proj.get("repetitions_mesurees") or {}
    if isinstance(rep, dict):
        comptes = rep.get("comptes_par_kind") or {}
        chk(set(comptes) == set(REPETITION_KINDS),
            "REPETITION_KEYS", f"comptes_par_kind clés != 5 kinds fermés: {sorted(comptes)}")
        chk(rep.get("total") == sum(comptes.values()),
            "REPETITION_TOTAL", "repetitions_mesurees.total != somme des comptes")
        positions = rep.get("positions_debut_ticks")
        if isinstance(positions, list):
            chk(positions == sorted(positions), "REPETITION_SORT", "positions_debut_ticks non triées")

    effectifs = proj.get("effectifs") or {}
    liste_eff = proj.get("effectifs_par_kind_detecteur") or []
    if isinstance(effectifs, dict):
        chk(effectifs.get("traits_total") == sum(e.get("count", 0) for e in liste_eff if isinstance(e, dict)),
            "EFFECTIFS_TOTAL", "effectifs.traits_total != somme des counts")
    for entree in liste_eff if isinstance(liste_eff, list) else []:
        if isinstance(entree, dict):
            chk(len(str(entree.get("kind", ""))) <= 40 and len(str(entree.get("detector", ""))) <= 32,
                "EFFECTIFS_BOUND", f"kind/detector au-delà des bornes du schéma: {entree!r}")

    for champ in ("densites_par_canal", "etendues_hauteurs_par_canal", "velocites_par_canal"):
        liste = proj.get(champ) or []
        if isinstance(liste, list):
            canaux = [e.get("channel_zero_based") for e in liste if isinstance(e, dict)]
            chk(canaux == sorted(canaux) and len(set(canaux)) == len(canaux),
                "CHANNEL_ORDER", f"{champ}: canaux non triés ou dupliqués")

    chk(proj.get("schema") == schema_obj.get("schema"),
        "SCHEMA_CONST", f"schema != {schema_obj.get('schema')!r}")
    sha = proj.get("midi_sha256")
    chk(isinstance(sha, str) and SHA256_RE.match(sha) is not None,
        "SHA_FORMAT", "midi_sha256 != 64 hexadécimaux minuscules")
    catalogue = proj.get("catalogue") or {}
    if isinstance(catalogue, dict):
        for nom in ("titre", "artiste"):
            valeur = catalogue.get(nom)
            chk(isinstance(valeur, str) and 0 < len(valeur.encode("utf-8")) <= 256,
                "CATALOGUE_BOUND", f"catalogue.{nom} hors borne 256 o UTF-8")
    chk(proj.get("duree_secondes_base") in DUREE_BASES,
        "DUREE_BASE", f"duree_secondes_base hors ensemble fermé: {proj.get('duree_secondes_base')!r}")
    provenance = proj.get("provenance") or {}
    if isinstance(provenance, dict):
        chk(isinstance(provenance.get("genere_le_utc"), str)
            and len(provenance["genere_le_utc"]) == 20,
            "PROVENANCE", "provenance.genere_le_utc != 20 caractères")
        chk(isinstance(provenance.get("schema_version_rapport"), str)
            and len(provenance["schema_version_rapport"]) <= 32,
            "PROVENANCE", "provenance.schema_version_rapport > 32 caractères")

    tonalite = proj.get("tonalite_mode")
    if isinstance(tonalite, dict) and not is_non_porte(tonalite):
        chk(set(tonalite) == {"tonic_pc", "mode"}
            and isinstance(tonalite.get("tonic_pc"), int) and 0 <= tonalite["tonic_pc"] <= 11
            and tonalite.get("mode") in MODES_TONAUX,
            "TONAL_FORM", f"tonalite_mode hors forme réservée du schéma: {tonalite!r}")
    degres = proj.get("degres_distincts")
    if isinstance(degres, list):
        chk(all(isinstance(x, int) and 0 <= x <= 11 for x in degres)
            and degres == sorted(set(degres)),
            "DEGRES_BOUND", "degres_distincts: entiers 0..11 distincts triés attendus")

    return failures


def load_json(path, failures):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        failures.append(Failure("REPORT_MISSING", f"fichier committé absent: {path.relative_to(REPO)}"))
    except (OSError, ValueError) as exc:
        failures.append(Failure("REPORT_UNREADABLE", f"{path.relative_to(REPO)}: {exc}"))
    return None


def synthetic_cases(committed_core, schema_obj):
    """Contre-cas synthétiques en mémoire : le rouge échoue nommément, le juste passe."""
    results = []

    def run(label, proj, expect_code):
        failures = validate_projection(proj, schema_obj, label)
        codes = {f.code for f in failures}
        if expect_code is None:
            ok = not failures
            detail = "passe" if ok else f"échec inattendu: {[f.line() for f in failures]}"
        else:
            ok = expect_code in codes
            detail = f"motif {expect_code} {'présent' if ok else 'ABSENT'} (codes={sorted(codes)})"
        results.append((ok, label, detail))

    # Cas juste : le noyau committé réel (déjà validé sur le lot).
    run("synthetique-juste", copy.deepcopy(committed_core), None)

    # Gonflée au-delà du budget : titre catalogue répété jusqu'à dépasser 65536 o
    # (le bound 256 o de catalogue.titre est aussi violé, mais le motif budget
    # doit apparaître nommément : OVER_BUDGET).
    gonflee = copy.deepcopy(committed_core)
    gonflee["catalogue"]["titre"] = "X" * 70000
    run("synthetique-gonflee-budget", gonflee, "OVER_BUDGET")

    # Liste de notes fabriquée sous un champ « notes » (hors schéma).
    avec_notes = copy.deepcopy(committed_core)
    avec_notes["notes"] = [[60, 0, 100], [64, 10, 100], [67, 20, 100]]
    run("synthetique-liste-notes", avec_notes, "NOTE_LIST")

    # Liste excédant la borne du schéma dans un champ légitime.
    trop_longue = copy.deepcopy(committed_core)
    trop_longue["repetitions_mesurees"]["positions_debut_ticks"] = list(range(600))
    run("synthetique-liste-trop-longue", trop_longue, "LIST_TOO_LONG")

    # non_porte hors liste fermée.
    mauvaise_raison = copy.deepcopy(committed_core)
    mauvaise_raison["tonalite_mode"] = {"non_porte": "raison_inventee"}
    run("synthetique-non-porte-hors-liste", mauvaise_raison, "NON_PORTE_REASON")

    # Champ hors schéma sans rapport avec les notes.
    champ_inconnu = copy.deepcopy(committed_core)
    champ_inconnu["champ_hors_schema"] = 42
    run("synthetique-champ-hors-schema", champ_inconnu, "UNKNOWN_FIELD")

    return results


MIDI_DIRECT_KEYS = (
    "ticks_per_quarter", "tempo", "signatures_metriques", "duree_ticks",
    "duree_noires", "duree_secondes", "duree_secondes_base", "tonalite_mode",
    "degres_distincts", "batterie_canal_9", "patron_basse",
    "densites_par_canal", "etendues_hauteurs_par_canal", "velocites_par_canal",
)


def replay_sample(committed_by_rank, selection_songs, failures):
    """Rejeu borné sur 3 chansons depuis lot-01/ (MIDI-direct, sha confronté).

    Ré-extraction via l'extracteur publié ``pop_projection_v2`` et comparaison
    exacte champ par champ à la projection committée ; tout écart est nommé.
    Retourne la liste des (rang, catalogue_id, conforme).
    """
    results = []
    lot_items = Path.home() / "projects/anamu-data/pop/lot-01/items"
    sys.path.insert(0, str(REPO / "corpus/pop/tools"))
    from pop_projection_v2 import extract_midi_direct  # noqa: E402

    for rank in (1, 2, 3):
        committed = committed_by_rank.get(rank)
        song = next((s for s in selection_songs if s.get("rank_in_lot") == rank), None)
        if committed is None or song is None:
            failures.append(Failure(
                "REPLAY_SAMPLE", f"rang {rank}: projection committée ou entrée de sélection introuvable"))
            results.append((rank, "?", False))
            continue
        cid = committed["catalogue_id"]
        raw = lot_items / cid / "score.mid"
        if not raw.exists():
            failures.append(Failure(
                "REPLAY_MISSING", f"rang {rank} {cid}: lot-01 introuvable: {raw}"))
            results.append((rank, cid, False))
            continue
        try:
            bloc = extract_midi_direct(raw, expected_sha256=committed["midi_sha256"],
                                       expected_bytes=committed["midi_octets"])
        except Exception as exc:  # refus nommé de l'extracteur publié
            failures.append(Failure(
                "REPLAY_REFUSAL", f"rang {rank} {cid}: {exc}"))
            results.append((rank, cid, False))
            continue
        ecarts = []
        for key in MIDI_DIRECT_KEYS:
            relu = bloc.get(key)
            publie = committed.get(key)
            # tonalite_mode/degres_distincts committés peuvent différer de la
            # seule moitié MIDI quand l'assemblage traits les a portés ; sur ce
            # lot ils valent non_porte pas_de_centre_tonal_etabli des deux côtés.
            if relu != publie:
                ecarts.append(key)
        if bloc.get("midi_sha256") != committed["midi_sha256"]:
            ecarts.append("midi_sha256")
        if bloc.get("midi_octets") != committed["midi_octets"]:
            ecarts.append("midi_octets")
        ok = not ecarts
        tempo = committed.get("tempo") or {}
        detail = ("tempo médiane_bpm=%r histogramme=%d paires" % (
            tempo.get("mediane_bpm") if isinstance(tempo, dict) else None,
            len((committed.get("batterie_canal_9") or {}).get("histogramme") or [])))
        if not ok:
            failures.append(Failure(
                "REPLAY_MISMATCH",
                f"rang {rank} {cid}: écarts de rejeu sur {ecarts}"))
        results.append((rank, cid, ok, detail))
    return results


def main():
    failures = []
    schema_obj = load_json(SCHEMA_PATH, failures)
    doc = load_json(PROJECTIONS_PATH, failures)
    selection = load_json(SELECTION_PATH, failures)
    if schema_obj is None or doc is None or selection is None:
        for f in failures:
            print(f.line())
        print("RESULT FAIL")
        return 1

    projections = doc.get("projections") or []
    print(f"schema: {schema_obj.get('schema')} budget={schema_obj.get('budget_bytes')} o "
          f"champs={len(schema_obj.get('fields', []))} raisons_fermees={len(schema_obj.get('closed_non_porte_reasons', []))}")
    print(f"projections committées: {len(projections)} (refus nommés au run: {len(doc.get('refus_nommes') or [])})")

    # --- garde-fou sur chaque projection committée ---
    sizes = []
    for proj in projections:
        label = str(proj.get("catalogue_id", "?"))
        core = core_projection(proj)
        failures += validate_projection(core, schema_obj, label)
        size = compact_size(core)
        sizes.append(size)
        if "octets_serialises_v2" in proj and proj["octets_serialises_v2"] != size:
            failures.append(Failure(
                "SIZE_REPORTED",
                f"[{label}] octets_serialises_v2 publié={proj['octets_serialises_v2']} != mesuré={size}"))
    # totaux publiés du run confrontés à la mesure (médiane statistique,
    # tronquée à l'entier par le run : int(médiane) sur effectif pair)
    totaux = doc.get("totaux") or {}
    if sizes:
        tries = sorted(sizes)
        n = len(tries)
        mediane = tries[n // 2] if n % 2 else int((tries[n // 2 - 1] + tries[n // 2]) / 2)
        print(f"tailles sérialisées: min={min(sizes)} o médiane={mediane} o "
              f"max={max(sizes)} o (budget {BUDGET_BYTES} o)")
    if sizes and totaux:
        attendus = {"octets_v2_min": min(sizes), "octets_v2_max": max(sizes),
                    "octets_v2_median": mediane}
        for cle, mesure in attendus.items():
            if totaux.get(cle) not in (None, mesure):
                failures.append(Failure(
                    "SIZE_REPORTED",
                    f"totaux.{cle} publié={totaux.get(cle)} != mesuré={mesure}"))
        if totaux.get("toutes_dans_budget") is False:
            failures.append(Failure("OVER_BUDGET", "totaux.toutes_dans_budget=false au run committé"))

    # --- contre-cas synthétiques rouges / cas juste ---
    synth_failures = 0
    if projections:
        for ok, label, detail in synthetic_cases(core_projection(projections[0]), schema_obj):
            print(f"SYNTH {'OK' if ok else 'FAIL'} {label}: {detail}")
            if not ok:
                synth_failures += 1
                failures.append(Failure("SYNTHETIC", f"{label}: {detail}"))

    # --- rejeu d'échantillon sur 3 chansons depuis lot-01/ ---
    committed_by_rank = {p["rank_in_lot"]: core_projection(p)
                         for p in projections if isinstance(p.get("rank_in_lot"), int)}
    for item in replay_sample(committed_by_rank, selection.get("songs") or [], failures):
        rank, cid, ok = item[0], item[1], item[2]
        detail = f" ({item[3]})" if len(item) > 3 else ""
        print(f"REPLAY {'OK' if ok else 'FAIL'} rang {rank} {cid}: "
              f"{'égalité MIDI-directe exacte' if ok else 'écart nommé ci-dessous'}{detail}")

    for f in failures:
        print(f.line())
    print(f"RESULT {'FAIL' if failures else 'PASS'} ({len(failures)} échec(s), "
          f"{synth_failures} cas synthétique(s) en défaut)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
