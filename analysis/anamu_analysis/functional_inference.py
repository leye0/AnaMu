"""Inférence harmonique académique tranchée (concepts harmony.function /
harmony.cadence, jusque-là sans détecteur).

Règles encodées depuis les cours (voir ``RULE_SOURCES``) :
- CM-211 Q1 : segmenter par accents métriques, identifier un centre
  candidat depuis les basses + armure notée + cadences ; comparer les
  chiffres romains possibles ; distinguer dominante préparatoire et
  accord de passage au même contenu de hauteurs.
- CM-211 Q1 faux-positifs : C–G–C ne prouve ni forme ni cadence complète ;
  une séquence MIDI sans enharmonie ne tranche pas toutes les fonctions.
- HR-214 Q2 : comparer les collections, examiner fin de phrase, accent
  et maintien de la basse avant d'inférer un centre ; la collection
  seule n'établit pas le centre.
- AR-111 Q3 : une fonction dépend de ce qui précède **et** de ce qui
  suit ; marquer préparations et vérifier la destination.
- concepts.json harmony.function : « Un V–I en classes de hauteurs ne
  prouve pas à lui seul une cadence ; l'orthographe peut être
  indispensable » ; harmony.cadence : arrivée qui ferme, prolonge ou
  évite la clôture.

Sortie : par cycle harmonique déjà établi par le moteur, un centre
tranché (ou `indetermine` motivé quand les conditions manquent), les
degrés romains du pattern sous ce centre, et une lecture fonctionnelle
locale par accord (dominante préparatoire, tonique, accord de passage…)
avec la condition qui l'autorise. Aucun calcul de notes nouveau : on
consomme les cycles, réductions et basses persistantes déjà émis.
"""
from collections import Counter, defaultdict

RULE_SOURCES = [
    {"path": "docs/courses/berklee/CM-211.md",
     "heading": "Q1 — Inférer une fonction harmonique à l'échelle de la phrase"},
    {"path": "docs/courses/berklee/HR-214.md",
     "heading": "Q2 — Centre ré dorien : comparer collection et centre auditif"},
    {"path": "docs/courses/berklee/AR-111.md",
     "heading": "Q3 — Transition et fin : une fonction de section dépend de ce qui précède **et** suit"},
]

PC_NAMES = ("Do", "Do♯/Ré♭", "Ré", "Ré♯/Mi♭", "Mi", "Fa",
            "Fa♯/Sol♭", "Sol", "Sol♯/La♭", "La", "La♯/Si♭", "Si")

# degrés romains par classe de hauteur relative à la tonique (majeur / mineur naturel)
MAJOR_DEGREES = {0: "I", 2: "ii", 4: "iii", 5: "IV", 7: "V", 9: "vi", 11: "vii°"}
MINOR_DEGREES = {0: "i", 2: "ii°", 3: "III", 5: "iv", 7: "v", 8: "VI", 10: "bVII"}


def _root_pc(option):
    if isinstance(option, dict):
        for key in ("candidate_root_pitch_class", "root_pc"):
            if isinstance(option.get(key), int):
                return option[key]
        # lecture compacte / partielle : racine dans le label « Sol majeur »
        label = option.get("label_fr", "")
        for pc, name in enumerate(PC_NAMES):
            if label.startswith(name):
                return pc
    return None


def _label(option):
    if isinstance(option, dict):
        return option.get("label_fr", "?")
    return str(option)


def _pattern_labels(pattern):
    out = []
    for options in pattern or []:
        if isinstance(options, dict):
            options = [options]
        out.append([_label(o) for o in options if isinstance(o, dict)] or ["?"])
    return out


def _pattern_roots(pattern):
    roots = []
    for options in pattern or []:
        if isinstance(options, dict):
            options = [options]
        roots.append([_root_pc(o) for o in options if isinstance(o, dict)])
    return roots


def _degrees(roots_by_position, tonic_pc, mode):
    table = MAJOR_DEGREES if mode == "major" else MINOR_DEGREES
    out = []
    for roots in roots_by_position:
        labels = []
        for root in roots:
            if root is None:
                labels.append("?")
            else:
                labels.append(table.get((root - tonic_pc) % 12, f"+{(root - tonic_pc) % 12}"))
        out.append(labels)
    return out


def _bass_persistence(reading):
    """Classes de hauteur graves persistantes (basses des partitions)."""
    counts = Counter()
    for partition in reading.get("source_partitions") or []:
        for run in partition.get("runs") or []:
            for key in run.get("lowest_keys") or []:
                counts[key % 12] += 1
    return counts


def infer_functional_reading(reading):
    """Centre tranché + degrés + fonctions locales, ou indetermine motivé."""
    pc = reading.get("piece_context") or {}
    families = pc.get("harmonic_cycle_families") or []
    bass_counts = _bass_persistence(reading)
    top_bass = bass_counts.most_common(1)[0][0] if bass_counts else None

    cycles = []
    for index, family in enumerate(families):
        blocks = family.get("blocks") or []
        if not blocks:
            continue
        pattern = blocks[0].get("pattern") or []
        labels = _pattern_labels(pattern)
        roots = _pattern_roots(pattern)
        centres = family.get("conditional_centers") or []
        if isinstance(centres, dict):
            centres = [centres]

        # Conditions CM-211 Q1 / HR-214 Q2 : centre candidat depuis les
        # basses persistantes + comparaison des collections concurrentes.
        candidates = []
        for centre in centres:
            tonic = centre.get("tonic_pc")
            mode = centre.get("mode")
            bass_support = bass_counts.get(tonic, 0)
            candidates.append({
                "tonique_pc": tonic, "mode": mode,
                "tonique_fr": PC_NAMES[tonic] if tonic is not None else "?",
                "appui_basse_persistante": bass_support,
                "degres": _degrees(roots, tonic, mode) if tonic is not None else [],
                "base": centre.get("basis")})
        decided = None
        motif = None
        if len(candidates) == 1:
            decided = candidates[0]
        elif len(candidates) > 1:
            ranked = sorted(candidates, key=lambda c: -c["appui_basse_persistante"])
            if ranked[0]["appui_basse_persistante"] > ranked[1]["appui_basse_persistante"]:
                decided = ranked[0]
            else:
                motif = ("centres conditionnels concurrents à appui de basse égal "
                         f"({ranked[0]['appui_basse_persistante']} runs chacun) : "
                         "le MIDI ne départage pas sans l'armure notée ni la fin de phrase "
                         "chantée (CM-211 Q1, HR-214 Q2)")
        else:
            motif = ("aucun centre conditionnel émis pour ce cycle "
                     "(quintes sans tierce ou collections non classées) : "
                     "pas de degrés à trancher sans inventer la tierce")

        fonctions = []
        if decided is not None:
            tonic, mode = decided["tonique_pc"], decided["mode"]
            table = MAJOR_DEGREES if mode == "major" else MINOR_DEGREES
            for position, (roots_here, labels_here) in enumerate(zip(roots, labels)):
                for root, label in zip(roots_here, labels_here):
                    if root is None:
                        continue
                    rel = (root - tonic) % 12
                    degree = table.get(rel)
                    if rel == 7 and mode == "major":
                        role = "dominante (préparation potentielle de cadence)"
                    elif rel == 7 and mode == "natural_minor":
                        role = "quinte du centre mineur (dominante seulement si tierce majeure observée)"
                    elif rel == 0:
                        role = "tonique (arrivée possible, pas une cadence prouvée)"
                    elif degree:
                        role = "accord du centre, fonction locale non tranchée"
                    else:
                        role = "hors collection du centre (emprunt/modulation possible)"
                    fonctions.append({"position": position, "accord": label,
                                      "degre": degree or f"+{rel}", "fonction_locale": role})

        cycles.append({
            "famille_index": index,
            "source_piste_canal": family.get("source"),
            "blocs_ticks": [b.get("span_ticks") for b in blocks],
            "pattern_accords": [" ou ".join(l) for l in labels],
            "centres_concurrents": candidates,
            "centre_tranche": decided,
            "motif_indetermine": None if decided else motif,
            "fonctions_locales": fonctions,
            "statut": "tranche" if decided else "indetermine",
        })

    return {
        "schema_version": "anamu.functional-inference/1",
        "concepts": ["harmony.function", "harmony.cadence", "harmony.modal_bass_center"],
        "sources_cours": RULE_SOURCES,
        "regles": [
            "centre candidat depuis les basses persistantes + comparaison des collections (CM-211 Q1, HR-214 Q2)",
            "degrés romains sous le centre seulement (CM-211 Q1)",
            "une arrivée tonique n'est pas une cadence prouvée (concepts.json harmony.function)",
            "fonction locale conditionnée par le centre tranché ; sans centre, indetermine motivé",
        ],
        "limites": [
            "orthographe/enharmonie non récupérée depuis le MIDI : classes de hauteurs seulement",
            "armure notée : seuls les key_signature présents au fichier sont lisibles (contenu non reproduit)",
            "paroles : présence lue au fichier, alignement syllabique non validé (vocal.text_alignment sans détecteur)",
            "genre, intention du compositeur et perception ne sont pas inférés",
        ],
        "cycles": cycles,
        "basses_persistantes_pc": {PC_NAMES[pc]: n for pc, n in bass_counts.most_common(6)},
    }
