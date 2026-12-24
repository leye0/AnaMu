"""Declarative L1 trait projection over already-emitted reading findings.

The trait definitions live in ``analysis/knowledge/language/traits/*.json``
(schema ``analysis/knowledge/language/schema.json``). This module contains no
musical rule of its own: it reads a trait definition, selects the findings the
trait names, applies the trait's own quantification and threshold, and emits a
``resultat_trait`` document. A finding never produces a result unless the
trait names its ``(detector, kind)`` couple.
"""
from bisect import bisect_left
from statistics import median

from .knowledge import MODULE_ROOT

TRAIT_PATH = MODULE_ROOT / "knowledge/language/traits/rythme.backbeat_caisse_claire.json"

LIMIT_PHRASE = ("Backbeat non mesurable dans ce fichier : {detail} "
                "(rythme.backbeat_caisse_claire, statut indetermine)")

GABARIT = ("Backbeat de caisse claire sur les temps 2 et 4 dans {mesures_avec_backbeat} "
           "mesures sur {mesures_avec_batterie} éligibles "
           "(ratio {ratio} >= seuil {seuil} ; frappe GM38 médiane {frappe_gm38_mediane}), "
           "spans ticks {span_debut_ticks}-{span_fin_ticks} "
           "({span_secondes}) — {conclusion} (backbeat_placement_context / rhythmic_context, "
           "touches {touches}, canal 9 déclaré)")


def _seconds(clock, span):
    return [round(float(clock.at(t) / 1_000_000), 6) for t in span] if clock else None


def _num(value, digits=4):
    return round(value, digits)


def backbeat_trait_result(features, observations, clock, clock_status):
    """Project trait ``rythme.backbeat_caisse_claire`` (L1) from reading findings.

    Returns a ``resultat_trait`` dict, or ``None`` when the trait file cannot
    be read (the caller then records the trait as not produced). No detector
    is run here: every number comes from the findings already emitted in the
    reading scope.
    """
    import json

    trait = json.loads(TRAIT_PATH.read_bytes())
    seuil = trait["seuil"]
    touches = trait["operateur"]["parametres"]["touches_candidates"]
    metrique = trait["quantification"]["metrique"]

    base = {
        "type_document": "resultat_trait",
        "trait_id": trait["trait_id"],
        "version": trait["version"],
        "chanson": {"identifiant": features.get("name") or "sans_nom",
                    "midi_sha256": features["sha256"]},
        "pistes_declarees_concernees": [{
            "canal_zero_based": 9,
            "statut_identification": "canal_9",
            "description": ("Attaques canal 9 déclarées, touches "
                            + "/".join(str(t) for t in touches)
                            + " candidates caisse claire au sens du détecteur ; "
                            "canal 9 seul ne prouve pas une batterie effective."),
        }],
    }
    def indetermine(motif, detail):
        row = dict(base, statut="indetermine", motif=motif, motif_detail=detail)
        row["rendu_fr"] = {"phrase": LIMIT_PHRASE.format(detail=detail)}
        return row

    if features.get("profile_declared") != "gm1":
        return indetermine(
            "profil_non_gm1",
            "profil GM1 non déclaré : les appuis de caisse claire sont conditionnels "
            "à GM1 déclaré, le trait rend indetermine, jamais absent")
    from .percussion_relations import measure_grid

    grid = [bar for bar in measure_grid(features)
            if not bar["partial"] and bar["signature"] == [4, 4]]
    if not grid:
        return indetermine(
            "signature_non_4_4",
            "aucune mesure 4/4 complète écrite : portée du trait limitée aux "
            "mesures complètes écrites en 4/4")
    ppq = features["ticks_per_quarter"]
    notes = [n for n in features["notes"]
             if n["channel"] == 9 and n["midi_key"] in touches]
    onsets = [n["onset_tick"] for n in notes]
    eligible, with_battery = [], []
    for bar in grid:
        a, b = bar["span_ticks"]
        local = notes[bisect_left(onsets, a):bisect_left(onsets, b)]
        if local:
            eligible.append(bar)
            with_battery.append((bar, local))
    if not with_battery:
        return indetermine(
            "fenetres_eligibles_absentes",
            "aucune attaque de caisse claire candidate (touches "
            + "/".join(str(t) for t in touches)
            + ", canal 9) dans les mesures 4/4 complètes")

    span_to_bar = {tuple(bar["span_ticks"]): bar for bar in grid}
    backed = {}
    for obs in observations:
        if obs.get("detector") != "rhythmic_context":
            continue
        if obs.get("kind") != "backbeat_placement_context":
            continue
        observed = obs.get("observed") or {}
        span = tuple(obs.get("span_ticks") or observed.get("span_ticks") or ())
        if span not in span_to_bar:
            continue
        for cand in (observed.get("evidence") or {}).get("candidates") or []:
            if cand.get("pattern") in ("backbeat_2_4", "half_time_3"):
                backed[span] = True
    gm38_counts = {}
    for bar, local in with_battery:
        gm38_counts[tuple(bar["span_ticks"])] = sum(
            1 for n in local if n["midi_key"] == 38)
    num = sum(1 for bar, _ in with_battery if backed.get(tuple(bar["span_ticks"])))
    den = len(with_battery)
    ratio = num / den if den else 0.0
    frappe_mediane = int(median([c for c in gm38_counts.values()])) if gm38_counts else 0

    spans_ticks = sorted(backed)
    if clock is not None:
        spans_seconds = [_seconds(clock, list(span)) for span in spans_ticks]
        if clock_status == "conflicting_tempo_events":
            conversion = {"regle": "non_porte",
                          "detail": "événements de tempo contradictoires au même tick : "
                                    "conversion refusée plutôt que résolue en silence"}
        else:
            conversion = {"regle": "carte_tempo_fichier" if clock_status == "declared_tempo_map"
                          else "tempo_ecrit_fichier",
                          "detail": f"{ppq} ticks par noire, carte de tempo du fichier "
                                    f"(statut {clock_status})"}
    else:
        spans_seconds = None
        conversion = {"regle": "non_porte",
                      "detail": "horloge de tempo du fichier indisponible "
                                f"(statut {clock_status})"}

    statut = "present" if ratio >= seuil["valeur"] else "absent"
    conclusion = ("présence mesurée au seuil du trait" if statut == "present"
                  else "présence non atteinte au seuil du trait")
    if spans_ticks:
        debit, fin = spans_ticks[0][0], spans_ticks[-1][1]
    else:
        debit, fin = grid[0]["span_ticks"]
    if spans_seconds:
        debut_s, fin_s = _seconds(clock, [debit, fin])
        span_secondes = (f"secondes {debut_s:.1f}-{fin_s:.1f} s par tempo écrit au fichier")
    elif not spans_ticks:
        debut_s, fin_s = _seconds(clock, [debit, fin])
        span_secondes = (
            f"secondes {debut_s:.1f}-{fin_s:.1f} s par tempo écrit au fichier "
            f"(plage des mesures éligibles, aucun backbeat soutenu)") if clock else (
            "secondes non portées (horloge de tempo indisponible, voir conversion)")
    else:
        span_secondes = "secondes non portées (conversion refusée, voir conversion)"
    phrase = GABARIT.format(
        mesures_avec_backbeat=num, mesures_avec_batterie=den,
        ratio=_num(ratio), seuil=seuil["valeur"],
        frappe_gm38_mediane=frappe_mediane,
        span_debut_ticks=debit, span_fin_ticks=fin,
        span_secondes=span_secondes,
        conclusion=conclusion,
        touches="/".join(str(t) for t in touches))

    row = dict(base, statut=statut,
               valeur={"metrique": metrique, "nombre": _num(ratio), "unite": "ratio"},
               effectifs={"numerateur": num, "denominateur": den,
                          "fenetres_eligibles": len(eligible),
                          "detail": {"mesures_avec_backbeat": num,
                                     "mesures_avec_batterie": den,
                                     "mesures_4_4_explicites": len(grid),
                                     "frappe_gm38_mediane": frappe_mediane}},
               pistes_declarees_concernees=base["pistes_declarees_concernees"],
               rendu_fr={"phrase": phrase})
    spans = {"spans_ticks": [list(s) for s in spans_ticks]}
    if spans_seconds:
        spans["spans_secondes"] = spans_seconds
        spans["conversion"] = conversion
    row["spans"] = spans
    return row
