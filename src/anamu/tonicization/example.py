"""Parcours de démonstration contrasté — H05.

Sept cas déterministes couvrant les décisions du sujet : tonicisation avec
retour (MTE-1221, CM-212 A), installation candidate (CM-212 B), déception,
cible non cadentielle, chaîne éloignée et faux positif diatonique jamais
revendiqué. Aucune musique n'est générée : les suites sont chiffrées.
"""

from __future__ import annotations

from .continuation import TonicizationReport, analyze_tonicizations
from .episodes import find_candidates
from .pitch import Key, parse_pitch
from .targets import available_targets

__all__ = ["CASES", "render", "walkthrough"]

_C = Key(parse_pitch("C"), "major")

#: Cas nommés : suite chiffrée + intention pédagogique.
CASES: dict[str, tuple[str, ...]] = {
    "mte1221_retour": ("I", "VI7", "ii", "V7", "I"),  # A7->Dm puis retour a do
    "cm212_a_retour": ("V7/V", "V", "V7", "I"),  # D7->G, retour a do
    "cm212_b_installation": ("V7/V", "V", "V7/V", "V", "V7/V", "V"),  # 3 appuis
    "deception": ("V7/V", "vi", "ii", "V7", "I"),  # arrivee manquee
    "cible_non_cadentielle": ("I", "V7/iii", "iii", "V7/iii", "iii", "vi"),
    "chaine_lointaine": ("V7/V/V", "V7/V", "V", "V7", "I"),
    "faux_positif_diatonique": ("I", "IV", "I"),  # V/IV jamais revendique
}


def walkthrough() -> dict[str, TonicizationReport]:
    """Analyse des sept cas (rapports examinables)."""
    return {name: analyze_tonicizations(_C, list(seq)) for name, seq in CASES.items()}


def render() -> str:
    """Rapport texte des sept cas, avec les profils de cibles."""
    out: list[str] = ["# Tonicisation — parcours contrasté (do majeur)", ""]
    out.append("## Cibles locales")
    for profile in available_targets(_C):
        out.append(
            f"- degré {profile.degree} ({profile.label}) : {profile.nature.value}, "
            f"{profile.fifths} quinte(s), {profile.distance_class}"
        )
    for name, seq in CASES.items():
        report = analyze_tonicizations(_C, list(seq))
        out.append("")
        out.append(f"## {name}")
        out.append(f"Suite : {' '.join(seq)}")
        for line in report.lines():
            out.append(f"  {line}")
        summary = report.summary()
        out.append(
            f"  résumé : {summary['episodes']} épisode(s), {summary['appuis']} appui(s), "
            f"clôtures établies = {summary['closures_established']}"
        )
        if name == "faux_positif_diatonique":
            n = len(find_candidates(_C, list(seq), include_ambiguous=True))
            out.append(f"  ambigus exposés (jamais revendiqués) = {n}")
    return "\n".join(out)
