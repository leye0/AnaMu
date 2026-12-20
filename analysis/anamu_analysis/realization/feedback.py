"""Retour analytique sur un rendu : mesures reliées aux paramètres, variante explicite.

Relie le rendu borné du chantier 6 (``render_document_wav``) à l'analyse
audio existante (``anamu_analysis.audio_relations.analyze_audio``) sans
réimplémenter de mesure : les fenêtres, niveaux, spectres et harmoniques
sont ceux d'``analyze_audio``, et la comparaison appariée des deux fichiers
est celle d'``audio_comparison.paired_signal_relation`` (via
``analyze_audio(..., reference_path=...)``).

Une « variante explicite » est un second rendu du même document avec un jeu
de paramètres de rendu modifié de façon déclarée (par exemple la forme
d'onde). La modification est contrôlée : elle est énoncée dans le retour
(``parametres_modifies``) et chaque mesure est rattachée au rendu qui l'a
produite — empreinte SHA-256 du fichier WAV, paramètres de rendu complets
et horloge déclarée du document pour la variante de base comme pour la
variante modifiée.

Aucune qualité perceptive ni fidélité instrumentale n'est déduite des
seules mesures : le retour conserve ``limits`` d'``analyze_audio`` et du
rendu, et sa ``lecture`` ne décrit que des différences effectivement
mesurées (rapports de niveau, de puissance par bande, niveaux harmoniques
relatifs) et les identifie comme des nombres, jamais comme des qualités
d'écoute.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping, Sequence

DEFAULT_BANDS_HZ: tuple[tuple[float, float], ...] = (
    (0, 250),
    (250, 500),
    (500, 1000),
    (1000, 2000),
    (2000, 4000),
    (4000, 8000),
)

FEEDBACK_LIMITATIONS: tuple[str, ...] = (
    "les mesures decrivent le signal decode du fichier WAV produit par ce rendu borne ; elles ne transferent aucune qualite d'ecoute, aucune sonie, aucun masquage ni aucune fusion a une prise reelle",
    "oscillateur unique par note : aucun instrument reel n'est identifie et aucune fidelite instrumentale generale n'est deduite des mesures",
    "la comparaison appariee exige des fenêtres explicites de même duree dans les deux rendus ; aucun recelage, aucune normalisation ni aucun alignement automatique n'est applique",
    "les fenêtres sont en secondes du fichier decode ; elles ne designent pas implicitement l'horloge du document ni un instant d'attaque percu",
)


def _render_identity(path: Path, rapport: Mapping[str, Any]) -> dict[str, Any]:
    """Identité vérifiable d'un rendu : fichier, paramètres, provenance."""
    data = Path(path).read_bytes()
    return {
        "fichier": str(path),
        "audio_sha256": hashlib.sha256(data).hexdigest(),
        "octets": len(data),
        "document_id": rapport.get("document_id", ""),
        "horloge_document": rapport.get("horloge_document", ""),
        "tempo_source": rapport.get("tempo_source", ""),
        "tempo_applique": rapport.get("tempo_applique", []),
        "parametres": dict(rapport.get("parametres") or {}),
        "entrees": rapport.get("entrees"),
        "rendus": rapport.get("rendus"),
        "refuses": list(rapport.get("refuses") or ()),
        "pic": rapport.get("pic"),
        "duree_secondes": rapport.get("duree_secondes"),
        "sample_rate": rapport.get("sample_rate"),
        "canaux": rapport.get("canaux"),
    }


def _window_spec(window: Mapping[str, Any]) -> dict[str, Any]:
    """Fenêtre ``analyze_audio`` : id + secondes + bandes, et pics harmoniques ciblés."""
    item: dict[str, Any] = {
        "id": window["id"],
        "seconds": list(window["seconds"]),
        "bands_hz": [list(b) for b in window.get("bands_hz", DEFAULT_BANDS_HZ)],
    }
    if window.get("fundamental_hz") is not None:
        item["fundamental_hz"] = window["fundamental_hz"]
        item["search_hz"] = window.get("search_hz", 10)
        item["harmonics"] = window.get("harmonics", 10)
        item["nfft"] = window.get("nfft")
    return item


def _paired_spec(windows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Appariement explicite entre les deux rendus, fenêtre par fenêtre.

    Les durées des rendus peuvent différer (par exemple après un
    ``tempo_bpm_override``) : seule la variante de base est la référence
    appariée. Une fenêtre appariée exige la même durée dans les deux
    fichiers ; le cardinal est requis par ``compare_audio_inputs`` et
    vérifié ici avant tout appel.
    """
    rows = []
    for w in windows:
        start, end = w["seconds"]
        rows.append(
            {
                "id": w["id"],
                "candidate_seconds": [start, end],
                "reference_seconds": [start, end],
                "bands_hz": [list(b) for b in w.get("bands_hz", DEFAULT_BANDS_HZ)],
            }
        )
    return rows


def analyse_rendu(
    chemin_base: str | Path,
    rapport_base: Mapping[str, Any],
    *,
    fenetres: Sequence[Mapping[str, Any]],
    chemin_variante: str | Path | None = None,
    rapport_variante: Mapping[str, Any] | None = None,
    parametres_modifies: Sequence[str] = (),
    description_variante: str = "",
) -> dict[str, Any]:
    """Mesure un rendu (et sa variante explicite) et relie chaque mesure à ses paramètres.

    ``fenetres`` : séquence de fenêtres déclarées ``{id, seconds, bands_hz?,
    fundamental_hz?, search_hz?, harmonics?, nfft?}`` en secondes du fichier
    décodé. Si ``chemin_variante`` est fourni, la même fenêtre est mesurée
    dans la variante et appariée à la base ; les ``parametres_modifies``
    doivent nommer exactement les paramètres de rendu qui diffèrent entre
    les deux rapports — le retour refuse une variante dont les paramètres
    diffèrent sans être déclarés, et refuse une déclaration qui ne
    correspond à aucune différence réelle.
    """
    from anamu_analysis.audio_relations import analyze_audio

    if not fenetres:
        raise ValueError("au moins une fenêtre déclarée est requise")
    ids = [str(w.get("id", "")) for w in fenetres]
    if len(set(ids)) != len(ids) or any(not i for i in ids):
        raise ValueError("identifiants de fenêtre dupliqués ou vides")

    base = _render_identity(Path(chemin_base), rapport_base)
    window_items = [_window_spec(w) for w in fenetres]
    spec: dict[str, Any] = {"windows": window_items}
    has_variant = chemin_variante is not None
    if has_variant and rapport_variante is None:
        raise ValueError("rapport_variante requis avec chemin_variante")

    base_analysis = analyze_audio(Path(chemin_base), spec)
    result: dict[str, Any] = {
        "base": base,
        "fenetres_declarees": [
            {
                "id": w["id"],
                "seconds": list(w["seconds"]),
                "fundamental_hz": w.get("fundamental_hz"),
            }
            for w in fenetres
        ],
        "mesures_base": base_analysis,
        "variante": None,
        "comparaison": None,
        "limits": list(FEEDBACK_LIMITATIONS) + list(base_analysis.get("limits") or ()),
    }

    if has_variant:
        variant = _render_identity(Path(chemin_variante), rapport_variante)
        declared = {str(p) for p in parametres_modifies}
        actual = {
            k
            for k in set(base["parametres"]) | set(variant["parametres"])
            if base["parametres"].get(k) != variant["parametres"].get(k)
        }
        if declared != actual:
            raise ValueError(
                "différence de paramètres non déclarée ou déclarée à tort: "
                f"déclarés={sorted(declared)} réels={sorted(actual)}"
            )
        result["variante"] = {
            **variant,
            "description": description_variante,
            "parametres_modifies": sorted(declared),
        }
        result["mesures_variante"] = analyze_audio(
            Path(chemin_variante), {"windows": window_items}
        )
        # Appariement : la base est la référence, la variante la candidate.
        paired = analyze_audio(
            Path(chemin_variante),
            {"paired_windows": _paired_spec(fenetres)},
            reference_path=Path(chemin_base),
        )
        result["comparaison"] = {
            "fenetres": paired.get("paired_windows") or [],
            "reference_audio_sha256": (paired.get("reference_audio") or {}).get("sha256"),
            "candidate_audio_sha256": (paired.get("audio") or {}).get("sha256"),
        }
    return result


def lecture_mesures(retour: Mapping[str, Any]) -> dict[str, Any]:
    """Différences effectivement mesurées, sans verdict d'écoute.

    Ne produit que des rapports de niveau / de puissance par bande et des
    différences de niveaux harmoniques relatifs déjà présents dans les
    mesures d'``analyze_audio``. Aucune qualité perceptive, aucun seuil
    d'audibilité, aucune identité instrumentale n'est affirmée.
    """
    rows: list[dict[str, Any]] = []
    comparison = retour.get("comparaison") or {}
    for row in comparison.get("fenetres") or []:
        entry: dict[str, Any] = {
            "fenetre": row.get("id"),
            "candidate_to_reference_rms_db": row.get("candidate_to_reference_rms_db"),
            "residual_to_reference_rms_db": row.get("residual_to_reference_rms_db"),
            "uncentered_cosine": row.get("uncentered_cosine"),
            "normalized_spectral_overlap": row.get("normalized_spectral_overlap"),
            "bandes": [
                {
                    "band_hz": b.get("band_hz"),
                    "candidate_to_reference_power_db": b.get(
                        "candidate_to_reference_power_db"
                    ),
                    "residual_to_reference_power_db": b.get(
                        "residual_to_reference_power_db"
                    ),
                }
                for b in row.get("bands") or ()
            ],
        }
        rows.append(entry)
    return {
        "base_sha256": (retour.get("base") or {}).get("audio_sha256"),
        "variante_sha256": ((retour.get("variante") or {}).get("audio_sha256")),
        "parametres_modifies": ((retour.get("variante") or {}).get("parametres_modifies")),
        "fenetres": rows,
        "lecture": (
            "différences de niveau, de puissance par bande et de recouvrement "
            "spectral entre les deux fichiers décodés, aux fenêtres déclarées ; "
            "aucune qualité d'écoute ni fidélité instrumentale n'en est déduite"
        ),
        "limites": list(retour.get("limits") or ()),
    }
