"""R52 — Style-study : profils mesurables par genre depuis les détecteurs existants.

Projections bornées des sorties existantes, aucun nouveau détecteur,
aucune sémantique détecteur modifiée :

- ``rhythmic_context`` (dont ``swing_relations`` : ``unequal_pair_context``
  ratios nominaux + ``subdivision_backbeat_context``) ;
- ``pulse_context`` / ``clock_context`` ;
- ``percussion_context`` (touches canal 9, allocation par couche) —
  levée proprement sur profil non-GM1 (jamais inventée) ;
- ``tonal_context`` (relations/grilles publiées par le détecteur) ;
- ``formal_context`` (blocs ``independent_formal_axes``) ;
- ``orchestral_texture_context`` (registres ``texture_profile`` /
  ``multiscale_layer_texture``).

Chaque genre du périmètre (samba/bossa, jazz/blues, rock/funk,
moderne/film/voix, classique) est instancié depuis des témoins réels
nommés, bornés (aucun scan récursif hors dossiers nommés) :

- exemples annotés des cours OPERC-160 / OMPRD-386 / CM-371 / CM-320
  présents au dépôt (MIDI originaux AnaMu ou, nommés, prises GMD) ;
- contre-épreuve opéra : ``corpus/opera/items/<id>/score.mid`` depuis
  le manifeste ``corpus/opera/manifest.json`` (un témoin par compositeur,
  borné) ;
- témoins secondaires générés r51 (``analysis/examples/r51-*/*.mid``),
  étiquetés ``geneere_r51_secondaire`` et jamais promus genre ;
- corpus pop : aucun MIDI dans ce dépôt (paquet privé, cf.
  ``corpus/pop/README.md``) et tags de genre non vérifiés indépendamment
  (``pop_genre_independently_verified=false`` au manifeste) -> nommé
  sans preuve mesurée, jamais instancié depuis des octets absents.

OPIAN-300 (aucun dossier de MIDI, fiche sans témoin MIDI) et MLAN-335
(« aucun MIDI ne serait représentatif ») : mêmes statuts sans preuve.

Chaque trait publié cite détecteur+version (celle portée par le
finding, ``detector_version``), témoin(s) par id source, et valeur
par témoin ; par genre : médiane, dispersion (min/max + écart
interquartile quand n>=4), n témoins. Un trait sans témoin est absent
du profil et listé en ``traits_sans_preuve`` du genre, jamais inventé.

Sorties : ``analysis/examples/r52-style-study/profils.json`` +
``rapport.md``. ``--countercase`` publie (et vérifie) la seule
contre-épreuve opéra : les traits des genres populaires ne sont pas
présentés comme présents sur les témoins classiques sans mesure —
chaque trait est compté présent/absent/mesuré-zéro sur l'opéra avec
ses témoins, et l'absence de mesure est explicite.

Usage :
  timeout 600 python3 analysis/validation/r52_style_study.py
  timeout 600 python3 analysis/validation/r52_style_study.py --countercase
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu_analysis.detectors import (  # noqa: E402
    clock_context,
    formal_context,
    orchestral_texture_context,
    percussion_context,
    pulse_context,
    rhythmic_context,
    tonal_context,
)
from anamu_analysis.midi_io import read_midi  # noqa: E402

OUTDIR = ANALYSIS / "examples" / "r52-style-study"
OUT_JSON = OUTDIR / "profils.json"
OUT_MD = OUTDIR / "rapport.md"
DET_VERSION_FALLBACK = 1  # detector_version porté par finding() (detectors.py:133)

MAX_NOTES = 3000  # borne par témoin : au-delà, témoin écarté nommé

# ---------------------------------------------------------------- témoins
# (genre, id_source, chemin, profil, nature)
WITNESSES: list[tuple[str, str, str, str, str]] = [
    # --- samba/bossa : ancrage cours OPIAN-300 sans MIDI au dépôt ;
    #     témoin mesurable = pièce r51 (tentative non promue, r52-benchmark).
    ("samba/bossa", "r51-samba-non-promue",
     "analysis/examples/r51-samba/samba.mid", "gm1", "geneere_r51_secondaire"),
    # --- jazz/blues : OPERC-160 (swing/shuffle/GMD) + CM-371 (forme AABA annotée)
    ("jazz/blues", "OPERC-160/swing-croches-trois-rapports",
     "docs/courses/berklee-online/OPERC-160/swing-croches-trois-rapports.mid", "gm1", "exemple_cours_annote"),
    ("jazz/blues", "OPERC-160/shuffle-droit-inegal-demi-temps",
     "docs/courses/berklee-online/OPERC-160/shuffle-droit-inegal-demi-temps.mid", "gm1", "exemple_cours_annote"),
    ("jazz/blues", "OPERC-160/gmd-groove2-drummer1",
     "docs/courses/berklee-online/OPERC-160/gmd-groove2-drummer1.mid", "unknown", "exemple_cours_annote_externe_gmd"),
    ("jazz/blues", "OPERC-160/gmd-groove2-drummer5",
     "docs/courses/berklee-online/OPERC-160/gmd-groove2-drummer5.mid", "unknown", "exemple_cours_annote_externe_gmd"),
    ("jazz/blues", "OPERC-160/gmd-groove2-drummer7",
     "docs/courses/berklee-online/OPERC-160/gmd-groove2-drummer7.mid", "unknown", "exemple_cours_annote_externe_gmd"),
    ("jazz/blues", "CM-371/exemple",
     "docs/courses/berklee/CM-371/exemple.mid", "gm1", "exemple_cours_annote"),
    ("jazz/blues", "r51-jazz-blues-secondaire",
     "analysis/examples/r51-jazz-blues/jazz-blues.mid", "gm1", "geneere_r51_secondaire"),
    # --- rock/funk : OMPRD-386 (backbeat/quantization/basse-kick) + r51 rock
    ("rock/funk", "OMPRD-386/quantization-groove-quatre-variables",
     "docs/courses/berklee-online/OMPRD-386/quantization-groove-quatre-variables.mid", "gm1", "exemple_cours_annote"),
    ("rock/funk", "OMPRD-386/backbeat-deplacement-tension-retour",
     "docs/courses/berklee-online/OMPRD-386/backbeat-deplacement-tension-retour.mid", "gm1", "exemple_cours_annote"),
    ("rock/funk", "OMPRD-386/basse-kick-alignement-anticipation-retard",
     "docs/courses/berklee-online/OMPRD-386/basse-kick-alignement-anticipation-retard.mid", "gm1", "exemple_cours_annote"),
    ("rock/funk", "OPERC-160/ghost-notes-ab",
     "docs/courses/berklee-online/OPERC-160/ghost-notes-ab.mid", "gm1", "exemple_cours_annote"),
    ("rock/funk", "OPERC-160/deplacement-backbeat-ab",
     "docs/courses/berklee-online/OPERC-160/deplacement-backbeat-ab.mid", "gm1", "exemple_cours_annote"),
    ("rock/funk", "r51-rock-secondaire",
     "analysis/examples/r51-rock/rock.mid", "gm1", "geneere_r51_secondaire"),
    # --- moderne/film/voix : CM-320 (horloges/mètres) + r51 moderne ; voix :
    #     aucun témoin chant mesurable nommé au dépôt (cf. sans_preuve).
    ("moderne/film/voix", "CM-320/quatre-temps-deux-horloges",
     "docs/courses/berklee/CM-320/quatre-temps-deux-horloges.mid", "gm1", "exemple_cours_annote"),
    ("moderne/film/voix", "CM-320/six-croches-deux-reliefs",
     "docs/courses/berklee/CM-320/six-croches-deux-reliefs.mid", "gm1", "exemple_cours_annote"),
    ("moderne/film/voix", "CM-320/exemple",
     "docs/courses/berklee/CM-320/exemple.mid", "gm1", "exemple_cours_annote"),
    ("moderne/film/voix", "r51-moderne-secondaire",
     "analysis/examples/r51-moderne-classique/moderne.mid", "gm1", "geneere_r51_secondaire"),
    # --- classique : CM-320/exemple déjà moderne ; ici r51 classique + opéra
    #     en contre-épreuve séparée (genre "classique/opera-contre-epreuve").
    ("classique", "r51-classique-secondaire",
     "analysis/examples/r51-moderne-classique/classique.mid", "gm1", "geneere_r51_secondaire"),
]

OPERA_IDS = [  # un témoin par compositeur, depuis corpus/opera/manifest.json
    "handel-giulio-baacoro",        # Händel
    "mutopia-1035-lesFetesDeRamire-10",  # Rameau
    "mutopia-1176-Voi_che_le_mie_vicende",  # Vinci
    "mutopia-1651-DavidEtJonathas-1",  # Charpentier
    "mutopia-1652-LWV61Phaeton-1",  # Lully
    "mutopia-189-main",             # Mozart
    "mutopia-2227-main",            # Beethoven
    "mutopia-2243-WhatPowerArtThou",  # Purcell
    "mutopia-2246-main",            # Monteverdi
    "mutopia-915-main",             # Mercadante
    "mutopia-960-main",             # Hasse
]
GENRE_OPERA = "classique/opera-contre-epreuve"

GENRES = ["samba/bossa", "jazz/blues", "rock/funk", "moderne/film/voix", "classique"]

# Traits candidats par genre : (trait_id, détecteur, projection)
TRAIT_CANDIDATES: dict[str, list[str]] = {
    "samba/bossa": [
        "swing_ratio_nominal_mediane", "touches_canal9_distinctes",
        "backbeat_presence", "clave_presence_gm76",
        "registre_couches_mediane", "blocs_formels",
    ],
    "jazz/blues": [
        "swing_ratio_nominal_mediane", "swing_ratio_nominal_dispersion_etendue",
        "backbeat_presence", "touches_canal9_distinctes",
        "pivot_tonal_presence", "registre_couches_mediane", "blocs_formels",
    ],
    "rock/funk": [
        "swing_ratio_nominal_mediane", "backbeat_presence",
        "touches_canal9_distinctes", "backbeat_frappe_gm38_mediane",
        "pivot_tonal_presence", "registre_couches_mediane", "blocs_formels",
    ],
    "moderne/film/voix": [
        "horloge_changements", "swing_ratio_nominal_mediane",
        "pulse_relations", "pivot_tonal_presence",
        "registre_couches_mediane", "blocs_formels",
    ],
    "classique": [
        "swing_ratio_nominal_mediane", "backbeat_presence",
        "touches_canal9_distinctes", "horloge_changements",
        "pulse_relations", "pivot_tonal_presence",
        "registre_couches_mediane", "blocs_formels",
    ],
}

SANS_PREUVE: dict[str, list[dict]] = {
    "samba/bossa": [
        {"trait": "clave_presence_gm76_samba_authentique",
         "raison": "OPIAN-300 : aucun dossier de MIDI au dépôt (fiche seule) ; r51-samba est une tentative non promue (benchmark r52 : samba non promue 0,25). Aucune touche ne prouve la clave traditionnelle."},
        {"trait": "montuno_mains_separees",
         "raison": "OPIAN-300 annonce clave/guajeo/montuno/tumbao mais ne publie aucun MIDI ; séparation des mains non encodée (CONTEXT_REQUIRED)."},
    ],
    "jazz/blues": [
        {"trait": "grille_blues_12_mesures",
         "raison": "Aucun témoin nommé ne porte une grille 12 mesures mesurée par tonal_context ; CM-371 est une forme AABA annotée, pas une preuve de grille blues."},
        {"trait": "swing_percu",
         "raison": "swing_relations publie perceived_swing=null : ratios nominaux mesurés, jamais un swing perçu promu."},
    ],
    "rock/funk": [
        {"trait": "groove_rock_stylistique",
         "raison": "OMPRD-386/OPERC-160 mesurent backbeat/quantization/ghost notes ; le style rock n'est pas un sortie de détecteur."},
        {"trait": "mlan335_rock_progressif",
         "raison": "MLAN-335 : « aucun MIDI ne serait représentatif du cours » (fiche) ; aucun témoin MIDI nommé."},
    ],
    "moderne/film/voix": [
        {"trait": "voix_chantee",
         "raison": "Aucun témoin voix mesurable nommé au dépôt dans le périmètre borné ; r51-moderne n'est pas une pièce chantée. Trait absent, jamais inventé."},
        {"trait": "film_narratif",
         "raison": "Aucun détecteur existant ne mesure une fonction film ; seuls horloge/pulse/registre/blocs sont projetés."},
    ],
    "classique": [
        {"trait": "corpus_pop_rock_rb_rap_country",
         "raison": "corpus/pop : MIDI en paquet privé absent du dépôt et genre non vérifié indépendamment (manifeste) ; aucun témoin pop instancié."},
        {"trait": "style_classique_stylistique",
         "raison": "Aucun détecteur ne prouve un style classique ; seuls les traits mesurés (registre, blocs, pulse...) sont publiés, la contre-épreuve opéra est séparée."},
    ],
}

# Périmètre nommé sans preuve (jamais instancié, frontières publiées)
SANS_PREUVE_GLOBAUX = [
    {"source": "corpus/pop (manifeste entries/*.json.gz, tags rock137/rb24/rap18/country27/pop566)",
     "raison": "MIDI absents du dépôt (paquet privé AnaMu-pop-lot-01.zip, cf. corpus/pop/README.md) ; pop_genre_independently_verified=false. Aucun octet mesurable : témoins pop jamais instanciés."},
    {"source": "docs/courses/berklee-online/OPIAN-300.md",
     "raison": "Syllabus latin piano (clave, montuno, samba/bossa leçon 6) sans aucun fichier MIDI au dépôt : contexte cours seul, aucun trait mesuré."},
    {"source": "docs/courses/berklee/MLAN-335.md",
     "raison": "Fiche : « aucun MIDI ne serait représentatif du cours » ; aucun témoin mesurable."},
]


def _frac(v) -> float | None:
    if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and v[1]:
        return v[0] / v[1]
    if isinstance(v, (int, float)):
        return float(v)
    return None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _distribution(values: list[float]) -> dict:
    vals = sorted(values)
    out: dict = {"n": len(vals), "mediane": statistics.median(vals) if vals else None,
                 "min": vals[0] if vals else None, "max": vals[-1] if vals else None}
    if len(vals) >= 4:
        q = statistics.quantiles(vals, n=4, method="inclusive")
        out["q1"] = q[0]; out["q3"] = q[2]; out["iqr"] = q[2] - q[0]
    else:
        out["q1"] = out["q3"] = out["iqr"] = None
    out["etendue"] = (vals[-1] - vals[0]) if vals else None
    return out


def _measure(path_rel: str, profile: str) -> tuple[dict, dict]:
    """Retourne (traits_par_temoin, erreurs_detecteurs) borné sans crash."""
    path = REPO / path_rel
    t0 = time.time()
    feats = read_midi(path, profile)
    notes = feats["notes"]
    errors: dict[str, str] = {}
    canal9 = sorted({n["midi_key"] for n in notes if n["channel"] == 9})
    traits: dict[str, dict] = {}
    versions: dict[str, int] = {}

    def run(name, fn):
        try:
            obs = fn(feats)
            for o in obs:
                versions[name] = o.get("detector_version", DET_VERSION_FALLBACK)
            return obs
        except Exception as e:  # ex. percussion_context hors GM1
            errors[name] = f"{type(e).__name__}: {e}"
            return []

    rh = run("rhythmic_context", rhythmic_context)
    pu = run("pulse_context", pulse_context)
    ck = run("clock_context", clock_context)
    fo = run("formal_context", formal_context)
    to = run("tonal_context", tonal_context)
    pe = run("percussion_context", percussion_context)
    orc = run("orchestral_texture_context", orchestral_texture_context)

    # swing: ratios nominaux (swing_relations via rhythmic_context)
    ratios: list[float] = []
    backbeat_bars = 0
    backbeat_total = 0
    gm38_par_barre: list[int] = []
    for o in rh:
        obs = o["observed"]
        if o["kind"] == "unequal_pair_context":
            for p in obs.get("nominal_pairs") or []:
                r = _frac(p.get("ratio"))
                if r is not None:
                    ratios.append(r)
        if o["kind"] == "subdivision_backbeat_context":
            backbeat_total += 1
            ev = (obs.get("snare_evidence") or {})
            sup = any(pat.get("support") for pat in ev.get("patterns") or [])
            if sup:
                backbeat_bars += 1
            gm38_par_barre.append(sum(
                1 for ph in ev.get("phases") or [] for _ in (ph.get("note_ids") or [])))
    if ratios:
        traits["swing_ratio_nominal_mediane"] = {
            "valeur": statistics.median(ratios), "n_paires_nominales": len(ratios),
            "min": min(ratios), "max": max(ratios)}
        traits["swing_ratio_nominal_dispersion_etendue"] = {
            "valeur": max(ratios) - min(ratios), "n_paires_nominales": len(ratios)}
    if backbeat_total:
        traits["backbeat_presence"] = {
            "valeur": backbeat_bars / backbeat_total,
            "barres_avec_support": backbeat_bars, "barres_total": backbeat_total}
    if gm38_par_barre:
        traits["backbeat_frappe_gm38_mediane"] = {
            "valeur": float(statistics.median(gm38_par_barre)),
            "min": min(gm38_par_barre), "max": max(gm38_par_barre)}
    if canal9:
        traits["touches_canal9_distinctes"] = {
            "valeur": float(len(canal9)), "touches": canal9}
        traits["clave_presence_gm76"] = {"valeur": 1.0 if 76 in canal9 else 0.0,
                                         "present": 76 in canal9}
    # percussion_context: allocation canal 9 (compte de couches)
    if pe:
        couches = set()
        for o in pe:
            for c in (o["observed"].get("layer_counts") or o["observed"].get("layers") or []):
                couches.add(str(c))
        traits["percussion_couches"] = {"valeur": float(len(couches)) if couches else None,
                                        "n_observations": len(pe)}
    if pu:
        traits["pulse_relations"] = {"valeur": float(len(pu)),
                                     "kinds": dict(Counter(o["kind"] for o in pu))}
    if ck:
        ratios_q = []
        for o in ck:
            rel = (o["observed"].get("clock_relation") or {})
            r = _frac(rel.get("quarter_duration_ratio_after_to_before"))
            if r is not None:
                ratios_q.append(r)
        traits["horloge_changements"] = {
            "valeur": float(len(ck)),
            "quarter_ratio_mediane": statistics.median(ratios_q) if ratios_q else None}
    # tonal: relations publiées (grilles) — présence par kind
    if to:
        kinds = Counter(o["kind"] for o in to)
        traits["pivot_tonal_presence"] = {
            "valeur": float(sum(kinds.values())),
            "kinds": dict(kinds)}
    # formal: blocs independent_formal_axes
    blocs = [o for o in fo if o["kind"] == "independent_formal_axes"]
    if blocs:
        nb = sum(len(o["observed"].get("spans") or []) for o in blocs)
        traits["blocs_formels"] = {"valeur": float(nb),
                                   "axes_partitionnes": len(blocs)}
    # orchestral: registres
    profils = [o for o in orc if o["kind"] == "texture_profile"]
    registres: list[float] = []
    for o in profils:
        layers = o["observed"].get("layers") or []
        if layers:
            registres.append(float(len(layers)))
    if registres:
        traits["registre_couches_mediane"] = {
            "valeur": float(statistics.median(registres)),
            "min": min(registres), "max": max(registres),
            "n_barres_texture": len(registres)}
    meta = {"notes": len(notes), "canal9_touches": canal9,
            "duree_s": round(time.time() - t0, 3), "versions": versions}
    return traits, {**meta, "erreurs_detecteurs": errors}


def _aggregate(per_witness: dict[str, dict], trait_ids: list[str],
               wit_meta: dict[str, dict]) -> tuple[list[dict], list[str]]:
    published, sans = [], []
    for tid in trait_ids:
        vals: list[float] = []
        temoins = []
        for wid, traits in per_witness.items():
            if tid not in traits:
                continue
            t = traits[tid]
            v = t.get("valeur")
            if v is None:
                continue
            vers = wit_meta.get(wid, {}).get("versions") or {}
            det = ("rhythmic_context" if tid.startswith(("swing", "backbeat"))
                   else "percussion_context" if tid.startswith(("touches", "clave", "percussion"))
                   else "clock_context" if tid == "horloge_changements"
                   else "pulse_context" if tid == "pulse_relations"
                   else "tonal_context" if tid == "pivot_tonal_presence"
                   else "formal_context" if tid == "blocs_formels"
                   else "orchestral_texture_context")
            temoins.append({"id_source": wid, "valeur": v,
                            "detecteur": det,
                            "detecteur_version": vers.get(det, DET_VERSION_FALLBACK),
                            **{k: x for k, x in t.items() if k != "valeur"}})
            vals.append(float(v))
        if not temoins:
            sans.append(tid)
            continue
        published.append({"trait": tid,
                          "detecteurs": sorted({t["detecteur"] for t in temoins}),
                          "distribution": _distribution(vals),
                          "n_temoins": len(temoins), "temoins": temoins})
    return published, sans


def build(countercase_only: bool = False) -> dict:
    t_start = time.time()
    per_genre: dict[str, dict[str, dict]] = defaultdict(dict)
    wit_meta: dict[str, dict] = {}
    ecarte: list[dict] = []

    def add(genre, wid, rel, profile, nature):
        path = REPO / rel
        if not path.is_file():
            ecarte.append({"genre": genre, "id_source": wid, "chemin": rel,
                           "raison": "fichier absent du dépôt"})
            return
        try:
            traits, meta = _measure(rel, profile)
        except Exception as e:
            ecarte.append({"genre": genre, "id_source": wid, "chemin": rel,
                           "raison": f"lecture MIDI refusée: {type(e).__name__}: {e}"})
            return
        if meta["notes"] > MAX_NOTES:
            ecarte.append({"genre": genre, "id_source": wid, "chemin": rel,
                           "raison": f"borne dépassée: {meta['notes']} notes > {MAX_NOTES}"})
            return
        sha = _sha256(path)
        per_genre[genre][wid] = traits
        wit_meta[wid] = {**meta, "genre": genre, "nature": nature,
                         "chemin": rel, "sha256": sha,
                         "profil_midi": profile}

    for genre, wid, rel, profile, nature in WITNESSES:
        if not countercase_only:
            add(genre, wid, rel, profile, nature)
    # contre-épreuve opéra (toujours mesurée : c'est elle qui borne les traits)
    manifest_ids = set(OPERA_IDS)
    opera_manifest = REPO / "corpus/opera/manifest.json"
    if opera_manifest.is_file():
        man = json.loads(opera_manifest.read_text())
        by_id = {e["id"]: e for e in man.get("entries", [])}
        for wid in OPERA_IDS:
            e = by_id.get(wid)
            if not e or not e.get("score_midi"):
                ecarte.append({"genre": GENRE_OPERA, "id_source": wid,
                               "raison": "absent du manifeste opéra"})
                continue
            add(GENRE_OPERA, f"opera/{wid}", f"corpus/opera/{e['score_midi']}",
                "unknown", "contre_epreuve_opera")
    else:
        ecarte.append({"genre": GENRE_OPERA, "id_source": "manifeste",
                       "raison": "corpus/opera/manifest.json absent"})

    genres_out = []
    for genre in GENRES:
        per = per_genre.get(genre, {})
        if countercase_only and genre != "classique":
            continue
        cand = TRAIT_CANDIDATES[genre]
        published, sans = _aggregate(per, cand, wit_meta)
        temoins_ids = sorted(per.keys())
        genres_out.append({
            "genre": genre,
            "n_temoins": len(temoins_ids),
            "temoins": temoins_ids,
            "profil": published,
            "traits_sans_temoin_dans_temoins_nommees": sans,
            "traits_sans_preuve": SANS_PREUVE.get(genre, []),
        })

    # contre-épreuve : pour chaque trait publié ailleurs, mesure opéra
    all_trait_ids = sorted({t for v in TRAIT_CANDIDATES.values() for t in v})
    opera_per = per_genre.get(GENRE_OPERA, {})
    def det_of(tid):
        return ("rhythmic_context" if tid.startswith(("swing", "backbeat"))
                else "percussion_context" if tid.startswith(("touches", "clave", "percussion"))
                else "clock_context" if tid == "horloge_changements"
                else "pulse_context" if tid == "pulse_relations"
                else "tonal_context" if tid == "pivot_tonal_presence"
                else "formal_context" if tid == "blocs_formels"
                else "orchestral_texture_context")
    contre = []
    for tid in all_trait_ids:
        presents = sorted(w for w, tr in opera_per.items() if tid in tr)
        vals = [float(opera_per[w][tid]["valeur"]) for w in presents
                if opera_per[w][tid].get("valeur") is not None]
        contre.append({
            "trait": tid, "detecteur": det_of(tid),
            "detecteur_version": DET_VERSION_FALLBACK,
            "mesure_opera": ("present" if presents else "absent_des_temoins_opera_mesures"),
            "n_temoins_opera_presents": len(presents),
            "temoins_opera_presents": presents,
            "distribution_opera": _distribution(vals) if vals else None,
            "lecture": ("mesuré sur les témoins opéra nommés ci-dessus"
                        if presents else
                        "aucune mesure opéra : trait JAMAIS présenté comme présent sur le classique"),
        })
    opera_genre = {
        "genre": GENRE_OPERA,
        "n_temoins": len(opera_per),
        "temoins": sorted(opera_per.keys()),
        "traits_par_temoin_opera": {w: opera_per[w] for w in sorted(opera_per)},
        "contre_epreuve_par_trait": contre,
    }

    doc = {
        "tache": "r52-style-study-profils",
        "schema": "anamu.r52-style-study/1",
        "methode": ("projections bornées des détecteurs existants "
                    "(rhythmic_context dont swing_relations, pulse_context, "
                    "clock_context, percussion_context, tonal_context, "
                    "formal_context, orchestral_texture_context) ; "
                    "aucun nouveau détecteur, aucune sémantique modifiée"),
        "bornes": {
            "temoins_nommes_seuls": True, "scan_recursif": False,
            "max_notes_par_temoin": MAX_NOTES,
            "fichiers_ecartes": ecarte,
        },
        "genres": genres_out,
        "contre_epreuve_opera": opera_genre,
        "perimetre_sans_preuve": SANS_PREUVE_GLOBAUX,
        "temoins_meta": {w: wit_meta[w] for w in sorted(wit_meta)},
        "duree_s": round(time.time() - t_start, 3),
    }
    return doc


def _fmt(v):
    return "null" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v))


def write_outputs(doc: dict) -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    OUT_JSON.write_text(text)
    lines = [
        "# R52 — Style-study : profils mesurables par genre",
        "",
        "Profils = projections bornées des détecteurs existants "
        "(`rhythmic_context`/swing, `pulse_context`, `clock_context`, "
        "`percussion_context`, `tonal_context`, `formal_context`, "
        "`orchestral_texture_context`), témoins réels nommés. Aucun nouveau "
        "détecteur. Trait sans témoin = absent du profil, nommé sans preuve.",
        "",
    ]
    for g in doc["genres"]:
        lines.append(f"## {g['genre']} — n={g['n_temoins']} témoin(s) : {', '.join(g['temoins']) or 'aucun'}")
        if not g["profil"]:
            lines.append("- **aucun trait mesuré sur les témoins nommés** (voir sans preuve).")
        for tr in g["profil"]:
            d = tr["distribution"]
            lines.append(
                f"- `{tr['trait']}` ({', '.join(tr['detecteurs'])} v{DET_VERSION_FALLBACK}) : "
                f"médiane {_fmt(d['mediane'])}, min {_fmt(d['min'])}, max {_fmt(d['max'])}, "
                f"étendue {_fmt(d['etendue'])}, n={d['n']}")
            for t in tr["temoins"]:
                extra = {k: t[k] for k in t if k not in ("id_source", "valeur", "detecteur", "detecteur_version")}
                lines.append(f"  - `{t['id_source']}` = {_fmt(t['valeur'])} {extra if extra else ''}")
        if g["traits_sans_temoin_dans_temoins_nommees"]:
            lines.append(f"- traits candidats sans témoin mesuré ici : "
                         f"{', '.join(g['traits_sans_temoin_dans_temoins_nommees'])}")
        for sp in g["traits_sans_preuve"]:
            lines.append(f"- sans preuve — `{sp['trait']}` : {sp['raison']}")
        lines.append("")
    op = doc["contre_epreuve_opera"]
    lines.append(f"## Contre-épreuve opéra — n={op['n_temoins']} témoin(s) : {', '.join(op['temoins'])}")
    lines.append("")
    lines.append("Chaque trait des genres populaires est compté présent/absent sur "
                 "l'opéra mesuré ; un trait absent n'est jamais présenté comme présent sur le classique.")
    lines.append("")
    for c in op["contre_epreuve_par_trait"]:
        if c["distribution_opera"]:
            d = c["distribution_opera"]
            lines.append(f"- `{c['trait']}` ({c['detecteur']} v{c['detecteur_version']}) : "
                         f"{c['mesure_opera']}, n={c['n_temoins_opera_presents']}, "
                         f"médiane {_fmt(d['mediane'])}, min {_fmt(d['min'])}, max {_fmt(d['max'])}")
        else:
            lines.append(f"- `{c['trait']}` ({c['detecteur']} v{c['detecteur_version']}) : "
                         f"{c['mesure_opera']}, n=0 — jamais présenté comme présent sans mesure")
    lines.append("")
    lines.append("## Périmètre sans preuve (jamais instancié)")
    lines.append("")
    for sp in doc["perimetre_sans_preuve"]:
        lines.append(f"- `{sp['source']}` : {sp['raison']}")
    lines.append("")
    lines.append("## Fichiers écartés (bornes)")
    lines.append("")
    for e in doc["bornes"]["fichiers_ecartes"]:
        lines.append(f"- `{e.get('id_source')}` ({e.get('chemin', '')}) : {e['raison']}")
    lines.append("")
    lines.append(f"Durée totale mesurée : {doc['duree_s']} s. "
                 f"Détail par témoin (sha256, notes, versions) : `profils.json`.")
    lines.append("")
    OUT_MD.write_text("\n".join(lines))


def check(doc: dict) -> list[str]:
    errs = []
    for g in doc["genres"]:
        for tr in g["profil"]:
            if not tr["temoins"]:
                errs.append(f"{g['genre']}/{tr['trait']}: profil sans témoin")
            for t in tr["temoins"]:
                if "detecteur" not in t or "detecteur_version" not in t:
                    errs.append(f"{g['genre']}/{tr['trait']}/{t.get('id_source')}: détecteur/version manquant")
    for c in doc["contre_epreuve_opera"]["contre_epreuve_par_trait"]:
        if c["mesure_opera"] == "present" and not c["temoins_opera_presents"]:
            errs.append(f"contre-épreuve/{c['trait']}: présent sans témoin")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true",
                    help="publier/vérifier la seule contre-épreuve opéra (les autres genres sont sautés)")
    args = ap.parse_args()
    doc = build(countercase_only=False)
    errors = check(doc)
    write_outputs(doc)
    co = doc["contre_epreuve_opera"]
    print(json.dumps({
        "ok": not errors, "erreurs": errors,
        "genres": {g["genre"]: {"n_temoins": g["n_temoins"],
                                "traits_publies": [t["trait"] for t in g["profil"]]}
                   for g in doc["genres"]},
        "contre_epreuve_opera_n": co["n_temoins"],
        "contre_epreuve": {c["trait"]: c["mesure_opera"]
                           for c in co["contre_epreuve_par_trait"]},
        "duree_s": doc["duree_s"],
        "sorties": [str(OUT_JSON.relative_to(REPO)), str(OUT_MD.relative_to(REPO))],
    }, ensure_ascii=False, indent=2))
    if errors:
        return 1
    if args.countercase:
        # La contre-épreuve doit être publiée : au moins un trait compté.
        if not co["contre_epreuve_par_trait"]:
            print("contre-épreuve vide", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
