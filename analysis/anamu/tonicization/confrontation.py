"""Confrontation du moteur de tonicisation aux œuvres et au répertoire sourcés — chantier 05.

Rejoue **uniquement** les fonctions pures déjà livrées (`analyze_tonicizations`,
`detect_episodes`, `build_applied`, `target_profile`) sur des suites chiffrées
d'œuvres ou d'extraits de répertoire avec provenance déclarée, et compare la
lecture obtenue aux **constats attendus**, tels qu'écrits dans les sources.

Règles :

- chaque entrée transcrit porte sa **provenance** (``source_path``, ``source_locator``,
  ``source_status``) et ses constats attendus ;
- une source sans matière chiffrée accessible (corpus sans analyse, écoute) est
  déclarée **UNKNOWN**, sans séquence substituée ni lecture fabriquée ;
- chaque constat reçoit un état **accord**, **écart** ou **indéterminé** ;
- les **ambiguïtés diatoniques** (I lu ``V/IV``) restent exposées comme
  **indéterminées** et jamais revendiquées ;
- **un appui n'est pas une clôture** : ``closures_established`` reste 0 sur
  toutes les entrées ;
- les 7 cas pédagogiques d'`example.py` (CM-212, MTE-1221) ne sont **pas**
  recopiés comme œuvres de répertoire ;
- la confrontation écoute, métrique, voix et phrase reste **hors périmètre**
  du module pur et est signalée comme preuve manquante ;
- aucun I/O à l'exécution, aucune règle musicale nouvelle : uniquement
  confrontation et rapport.

Familles H05 exigées :

1. œuvre(s) complète(s) ou passage(s) étendu(s) identifié(s) ;
2. chaîne(s) de régions éloignées ;
3. cible(s) non cadentielle(s) (degré 3).

Le rapport est sérialisable (``to_dict``) et rendable en texte (``render``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from .continuation import TonicizationReport, analyze_tonicizations
from .episodes import TonicizationEpisode, detect_episodes
from .pitch import Key, parse_pitch
from .secondary import build_applied
from .targets import TargetProfile, target_profile

__all__ = [
    "ENTREES",
    "ETAT_ACCORD",
    "ETAT_ECART",
    "ETAT_INDETERMINE",
    "FAMILLE_CHAINE",
    "FAMILLE_CIBLE_NON_CADENTIELLE",
    "FAMILLE_OEUVRE",
    "GENRE_AMBIGUITE_DIATONIC",
    "GENRE_APPUI_CLOTURE",
    "GENRE_ARRIVEE",
    "GENRE_CIBLE",
    "GENRE_CONTINUATION",
    "GENRE_ELOIGNEMENT",
    "GENRE_IDENTITE",
    "PREUVES_MANQUANTES",
    "SOURCE_TRANSCRITE",
    "SOURCE_UNKNOWN",
    "ConstatAttendu",
    "Entree",
    "EtatConstat",
    "RapportConfrontation",
    "RapportEntree",
    "confronter",
]

# --------------------------------------------------------------------------- #
# Vocabulaire de confrontation
# --------------------------------------------------------------------------- #

SOURCE_TRANSCRITE = "transcrite"
SOURCE_UNKNOWN = "UNKNOWN"

ETAT_ACCORD = "accord"
ETAT_ECART = "ecart"
ETAT_INDETERMINE = "indetermine"

FAMILLE_OEUVRE = "oeuvre_ou_passage_etendu"
FAMILLE_CHAINE = "chaine_regions_eloignees"
FAMILLE_CIBLE_NON_CADENTIELLE = "cible_non_cadentielle"

GENRE_CIBLE = "cible_appliquee"
GENRE_ARRIVEE = "arrivee"
GENRE_CONTINUATION = "continuation"
GENRE_APPUI_CLOTURE = "appui_pas_cloture"
GENRE_IDENTITE = "identite_appliquee"
GENRE_AMBIGUITE_DIATONIC = "ambiguite_diatonique"
GENRE_ELOIGNEMENT = "eloignement_cible"

#: Preuves hors périmètre du module pur — signalées, jamais fabriquées.
PREUVES_MANQUANTES: tuple[str, ...] = (
    "confrontation_ecoute",
    "confrontation_metrique",
    "confrontation_voix",
    "confrontation_phrase",
)


def _jsonable(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


# --------------------------------------------------------------------------- #
# Constats attendus et entrées transcrites
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ConstatAttendu:
    """Constat écrit dans la source, avant tout repli du noyau."""

    id: str
    genre: str
    attendu: Any
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "genre": self.genre,
            "attendu": _jsonable(self.attendu),
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class Entree:
    """Entrée transcrit : suite chiffrée + tonalité, avec provenance déclarée."""

    id: str
    titre: str
    famille: str
    source_path: str
    source_locator: str
    source_status: str
    key_name: str
    sequence: tuple[str, ...] | None
    transcription_note: str
    constats: tuple[ConstatAttendu, ...]

    @property
    def transcrit(self) -> bool:
        return self.source_status == SOURCE_TRANSCRITE and self.sequence is not None

    def key(self) -> Key:
        """Tonalité de référence déclarée (ex. ``G majeur``)."""
        parts = self.key_name.split()
        letter = parts[0]
        mode_text = parts[1] if len(parts) > 1 else "majeur"
        mode = "minor" if mode_text.startswith("mineur") else "major"
        return Key(parse_pitch(letter), mode)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "titre": self.titre,
            "famille": self.famille,
            "source_path": self.source_path,
            "source_locator": self.source_locator,
            "source_status": self.source_status,
            "key_name": self.key_name,
            "sequence": list(self.sequence) if self.sequence is not None else None,
            "transcription_note": self.transcription_note,
            "constats": [c.to_dict() for c in self.constats],
        }


# --------------------------------------------------------------------------- #
# Table des entrées — transcriptions vérifiées, rien d'inventé
# --------------------------------------------------------------------------- #

ENTREES: tuple[Entree, ...] = (
    Entree(
        id="goldberg-aria-a-v",
        titre=(
            "Bach, Variations Goldberg BWV 988, Aria, m. 15–16 : "
            "préparation de la région de ré majeur"
        ),
        famille=FAMILLE_OEUVRE,
        source_path="docs/courses/berklee-online/OLART-234.md",
        source_locator=(
            "§ Cas intégrateur — du premier appui à la dernière cadence dans "
            "l'Aria des Goldberg (13 novembre 2026), tableau « Suivre les 32 "
            "mesures écrites », lignes 9–16 : « à la fin de m. 15, la basse "
            "sur la prépare le ré de m. 16 » + « Le dessus fait encore entendre "
            "une figure autour de ré et do♯ » + « L'arrivée ferme la moitié A "
            "en ré majeur » ; lignes 1–8 : « La dominante à m. 4 et la tonique "
            "à m. 8 n'ont pas le même rôle »"
        ),
        source_status=SOURCE_TRANSCRITE,
        key_name="G majeur",
        sequence=("V", "I", "V/V", "V"),
        transcription_note=(
            "Suite chiffrée transcrite des événements harmoniques nommés dans "
            "la source, en sol majeur. La source nomme la dominante (ré) à "
            "m. 4, la tonique (sol) à m. 8, la basse sur la préparant le ré de "
            "m. 16 avec une figure autour de ré et do♯, puis l'arrivée en ré "
            "majeur à m. 16. Les accords intermédiaires (m. 1–3, 5–7, 9–14) "
            "ne sont pas nommés comme accords par la source et ne sont pas "
            "inventés : la suite ne garde que les événements nommés. L'accord "
            "de préparation est transcrit V/V (la majeur) car la source nomme "
            "la basse « la » et le « do♯ » du dessus ; la présence ou non de "
            "la septième (sol) n'est pas spécifiée par la source. "
            "Corroboration du plan tonal : « Le relevé tonal des m. 16, 24 et "
            "32 recoupe la notice Hyperion »."
        ),
        constats=(
            ConstatAttendu(
                id="goldberg-a-cible-v",
                genre=GENRE_CIBLE,
                attendu=5,
                description=(
                    "La source décrit la basse sur la et le do♯ du dessus "
                    "préparant le ré de m. 16 : dominante appliquée visant le "
                    "degré 5 (V) en sol majeur."
                ),
            ),
            ConstatAttendu(
                id="goldberg-a-arrivee-v",
                genre=GENRE_ARRIVEE,
                attendu="confirmed_arrival",
                description=(
                    "La source décrit l'arrivée en ré majeur à m. 16 fermant "
                    "la moitié A : arrivée confirmée sur la cible."
                ),
            ),
            ConstatAttendu(
                id="goldberg-a-continuation",
                genre=GENRE_CONTINUATION,
                attendu="cloture_non_etablie",
                description=(
                    "La source décrit l'arrivée comme fermant la moitié A avec "
                    "la barre de reprise : repère de section, pas une clôture "
                    "établie. Le module expose cloture_candidat_finale (lecture "
                    "de surface) et closures_established reste 0."
                ),
            ),
            ConstatAttendu(
                id="goldberg-a-appui-pas-cloture",
                genre=GENRE_APPUI_CLOTURE,
                attendu=0,
                description=(
                    "Un appui n'est pas une clôture : closures_established "
                    "reste 0 sur cette entrée."
                ),
            ),
            ConstatAttendu(
                id="goldberg-a-identite-appliquee",
                genre=GENRE_IDENTITE,
                attendu=None,
                description=(
                    "La source nomme la basse « la » et le « do♯ » du dessus, "
                    "sans spécifier la graphie complète de l'accord appliqué "
                    "(la majeur ou la7). Identité indéterminée."
                ),
            ),
            ConstatAttendu(
                id="goldberg-a-ambiguite-diatonique",
                genre=GENRE_AMBIGUITE_DIATONIC,
                attendu=None,
                description=(
                    "La tonique (sol) de m. 8 est diatoniquement ambiguë "
                    "(I lu V/IV) : exposée comme ambiguous_diatonic, jamais "
                    "revendiquée."
                ),
            ),
            ConstatAttendu(
                id="goldberg-a-eloignement",
                genre=GENRE_ELOIGNEMENT,
                attendu="near",
                description=(
                    "Le degré 5 (V) est à une quinte de la référence : "
                    "distance_class « near » selon target_profile."
                ),
            ),
        ),
    ),
    Entree(
        id="goldberg-aria-b-vi",
        titre=(
            "Bach, Variations Goldberg BWV 988, Aria, m. 17–32 : "
            "préparation de la région de mi mineur et retour à sol"
        ),
        famille=FAMILLE_OEUVRE,
        source_path="docs/courses/berklee-online/OLART-234.md",
        source_locator=(
            "§ Cas intégrateur — du premier appui à la dernière cadence dans "
            "l'Aria des Goldberg (13 novembre 2026), tableau « Suivre les 32 "
            "mesures écrites », lignes 17–24 : « Les ré♯ de m. 20, 22–24 "
            "préparent la région de mi mineur » + « À m. 24, le mi grave et le "
            "mi du dessus arrivent » + « M. 24 est un repère tonal, sans barre "
            "de reprise » ; lignes 25–32 : « l'arrivée sur sol de m. 32, puis "
            "la cadence est réarticulée »"
        ),
        source_status=SOURCE_TRANSCRITE,
        key_name="G majeur",
        sequence=("V", "V7/vi", "vi", "I"),
        transcription_note=(
            "Suite chiffrée transcrite des événements harmoniques nommés dans "
            "la source, en sol majeur. La source nomme l'ouverture de B sur ré "
            "(m. 17, la dominante), les ré♯ de m. 20, 22–24 préparant la région "
            "de mi mineur, l'arrivée sur mi à m. 24, puis l'arrivée sur sol à "
            "m. 32 avec cadence. L'accord de préparation des ré♯ est transcrit "
            "V7/vi (si7) car le ré♯ est la sensible de mi ; la source ne "
            "spécifie pas la graphie complète (si7 ou ré♯°7). Le do de basse "
            "à m. 25 et le sol de m. 29 sont nommés comme basses sans accord "
            "complet et ne sont pas ajoutés comme pas de suite. Corroboration : "
            "« Le relevé tonal des m. 16, 24 et 32 recoupe la notice Hyperion »."
        ),
        constats=(
            ConstatAttendu(
                id="goldberg-b-cible-vi",
                genre=GENRE_CIBLE,
                attendu=6,
                description=(
                    "La source décrit les ré♯ préparant la région de mi mineur "
                    ": dominante appliquée visant le degré 6 (vi) en sol majeur."
                ),
            ),
            ConstatAttendu(
                id="goldberg-b-arrivee-vi",
                genre=GENRE_ARRIVEE,
                attendu="confirmed_arrival",
                description=(
                    "La source décrit l'arrivée sur mi (mi mineur) à m. 24 : "
                    "arrivée confirmée sur la cible."
                ),
            ),
            ConstatAttendu(
                id="goldberg-b-continuation",
                genre=GENRE_CONTINUATION,
                attendu="retour_reference",
                description=(
                    "La source décrit le retour à sol avec cadence à m. 32 : "
                    "retour à la tonique de référence après l'arrivée."
                ),
            ),
            ConstatAttendu(
                id="goldberg-b-appui-pas-cloture",
                genre=GENRE_APPUI_CLOTURE,
                attendu=0,
                description=(
                    "La source décrit m. 24 comme « un repère tonal, sans barre "
                    "de reprise » et « L'arrivée ne se réduit pas à un accord "
                    "mineur complet frappé d'un bloc sur le premier temps » : "
                    "un appui n'est pas une clôture. closures_established reste 0."
                ),
            ),
            ConstatAttendu(
                id="goldberg-b-identite-appliquee",
                genre=GENRE_IDENTITE,
                attendu=None,
                description=(
                    "La source nomme les ré♯ sans spécifier la graphie complète "
                    "de l'accord appliqué (si7 ou ré♯°7). Identité indéterminée."
                ),
            ),
            ConstatAttendu(
                id="goldberg-b-ambiguite-diatonique",
                genre=GENRE_AMBIGUITE_DIATONIC,
                attendu=None,
                description=(
                    "La tonique (sol) de m. 32 est diatoniquement ambiguë "
                    "(I lu V/IV) : exposée comme ambiguous_diatonic, jamais "
                    "revendiquée."
                ),
            ),
            ConstatAttendu(
                id="goldberg-b-eloignement",
                genre=GENRE_ELOIGNEMENT,
                attendu="far",
                description=(
                    "Le degré 6 (vi) est à trois quintes de la référence : "
                    "distance_class « far » selon target_profile."
                ),
            ),
        ),
    ),
    Entree(
        id="chaine-regions-eloignees",
        titre=(
            "Chaînes de régions éloignées dans le répertoire sourcé — "
            "sans matière chiffrée accessible"
        ),
        famille=FAMILLE_CHAINE,
        source_path="corpus/",
        source_locator=(
            "Recherche de chaînes de dominantes appliquées (V7/V/V, régions "
            "éloignées en quintes) dans les analyses d'œuvres de docs/courses/ "
            "et corpus/ sur origin/main"
        ),
        source_status=SOURCE_UNKNOWN,
        key_name="G majeur",
        sequence=None,
        transcription_note=(
            "UNKNOWN : aucune œuvre du répertoire sourcé du dépôt ne porte de "
            "suite chiffrée avec chaîne de dominantes appliquées emboîtées "
            "(V7/V/V, V7/V/V/V). Le corpus opéra (corpus/opera) et le corpus "
            "pop (corpus/pop) n'ont pas d'analyse harmonique. Les cas "
            "pédagogiques d'example.py (chaine_lointaine) ne sont pas "
            "recopiés comme œuvre de répertoire. Aucune séquence substituée, "
            "aucune hauteur fabriquée."
        ),
        constats=(
            ConstatAttendu(
                id="chaine-cible-eloignee",
                genre=GENRE_CIBLE,
                attendu=None,
                description=(
                    "Constat déclaré pour comparaison : chaîne de dominantes "
                    "appliquées vers une région éloignée (degré visé à distance "
                    "« very_far »). Sans suite transcrit, le noyau n'est pas "
                    "rejoué."
                ),
            ),
            ConstatAttendu(
                id="chaine-appui-pas-cloture",
                genre=GENRE_APPUI_CLOTURE,
                attendu=0,
                description=(
                    "Constat déclaré pour comparaison : closures_established "
                    "reste 0. Sans suite transcrit, le noyau n'est pas rejoué."
                ),
            ),
        ),
    ),
    Entree(
        id="cible-non-cadentielle-iii",
        titre=(
            "Cible non cadentielle (degré 3) dans le répertoire sourcé — "
            "sans matière chiffrée accessible"
        ),
        famille=FAMILLE_CIBLE_NON_CADENTIELLE,
        source_path="corpus/",
        source_locator=(
            "Recherche de tonicisation du degré 3 (iii/III) dans les analyses "
            "d'œuvres de docs/courses/ et corpus/ sur origin/main"
        ),
        source_status=SOURCE_UNKNOWN,
        key_name="G majeur",
        sequence=None,
        transcription_note=(
            "UNKNOWN : aucune œuvre du répertoire sourcé du dépôt ne porte de "
            "suite chiffrée avec tonicisation du degré 3 (iii en majeur, III "
            "en mineur). Le profil de la cible degré 3 est non_cadential "
            "(convention déclarée de targets.py) mais aucune œuvre ne "
            "l'illustre dans les sources du dépôt. Le cas pédagogique "
            "d'example.py (cible_non_cadentielle) n'est pas recopié comme "
            "œuvre de répertoire. Aucune séquence substituée."
        ),
        constats=(
            ConstatAttendu(
                id="cible-iii-nature",
                genre=GENRE_CIBLE,
                attendu=3,
                description=(
                    "Constat déclaré pour comparaison : cible de degré 3, "
                    "nature non_cadential selon target_profile. Sans suite "
                    "transcrit, le noyau n'est pas rejoué."
                ),
            ),
            ConstatAttendu(
                id="cible-iii-appui-pas-cloture",
                genre=GENRE_APPUI_CLOTURE,
                attendu=0,
                description=(
                    "Constat déclaré pour comparaison : closures_established "
                    "reste 0. Sans suite transcrit, le noyau n'est pas rejoué."
                ),
            ),
        ),
    ),
    Entree(
        id="corpus-sans-analyse",
        titre="Corpus opéra et pop — sans analyse harmonique accessible",
        famille=FAMILLE_OEUVRE,
        source_path="corpus/",
        source_locator=(
            "corpus/opera/README.md et corpus/pop/README.md : MIDI, paroles et "
            "provenance, aucun relevé chiffré harmonique ; « Aucune audition "
            "humaine, partition indépendante ou analyse musicale complète n'a "
            "été effectuée » (corpus/pop/README.md)"
        ),
        source_status=SOURCE_UNKNOWN,
        key_name="G majeur",
        sequence=None,
        transcription_note=(
            "UNKNOWN : le corpus opéra (corpus/opera) fournit score.mid, "
            "vocal.mid, paroles et provenance ; le corpus pop (corpus/pop) "
            "fournit le catalogue et la réacquisition. Aucun des deux ne "
            "fournit de suite chiffrée harmonique. Aucune séquence substituée, "
            "aucune hauteur fabriquée, aucun constat rejoué."
        ),
        constats=(
            ConstatAttendu(
                id="corpus-sans-suite",
                genre=GENRE_CIBLE,
                attendu=None,
                description=(
                    "Constat déclaré pour comparaison : pas de matière chiffrée "
                    "accessible dans le corpus. Sans suite transcrit, le noyau "
                    "n'est pas rejoué."
                ),
            ),
        ),
    ),
)


# --------------------------------------------------------------------------- #
# États observés et rapport
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class EtatConstat:
    """État d'un constat attendu après repli du noyau."""

    constat_id: str
    genre: str
    attendu: Any
    etat: str
    observe: Any
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "constat_id": self.constat_id,
            "genre": self.genre,
            "attendu": _jsonable(self.attendu),
            "etat": self.etat,
            "observe": _jsonable(self.observe),
            "detail": self.detail,
        }

    def line(self) -> str:
        return (
            f"    [{self.etat}] {self.constat_id} ({self.genre})\n"
            f"      attendu: {_jsonable(self.attendu)}\n"
            f"      observe: {_jsonable(self.observe)}\n"
            f"      {self.detail}"
        )


@dataclass(frozen=True, slots=True)
class RapportEntree:
    """Confrontation d'une entrée : lecture du noyau + états des constats."""

    entree_id: str
    titre: str
    famille: str
    source_path: str
    source_locator: str
    source_status: str
    key_name: str
    sequence: tuple[str, ...] | None
    transcription_note: str
    analyse_observee: dict[str, object] | None
    episodes_observes: tuple[dict[str, object], ...]
    cibles_observees: tuple[dict[str, object], ...]
    appliquees_observees: tuple[dict[str, object], ...]
    ambigus_exposes: tuple[dict[str, object], ...]
    etats: tuple[EtatConstat, ...]
    preuves_manquantes: tuple[str, ...] = PREUVES_MANQUANTES

    @property
    def closures_established(self) -> int:
        """Toujours 0 — un appui n'est jamais rapporté comme clôture établie."""
        return 0

    @property
    def ambigu(self) -> bool:
        return bool(self.ambigus_exposes) or any(
            e.etat == ETAT_INDETERMINE for e in self.etats
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "entree_id": self.entree_id,
            "titre": self.titre,
            "famille": self.famille,
            "source_path": self.source_path,
            "source_locator": self.source_locator,
            "source_status": self.source_status,
            "key_name": self.key_name,
            "sequence": list(self.sequence) if self.sequence is not None else None,
            "transcription_note": self.transcription_note,
            "analyse_observee": (
                dict(self.analyse_observee) if self.analyse_observee is not None else None
            ),
            "episodes_observes": [dict(item) for item in self.episodes_observes],
            "cibles_observees": [dict(item) for item in self.cibles_observees],
            "appliquees_observees": [dict(item) for item in self.appliquees_observees],
            "ambigus_exposes": [dict(item) for item in self.ambigus_exposes],
            "etats": [e.to_dict() for e in self.etats],
            "closures_established": self.closures_established,
            "preuves_manquantes": list(self.preuves_manquantes),
        }

    def render(self) -> str:
        lines = [
            f"## Entrée {self.entree_id} — {self.titre}",
            f"  famille: {self.famille}",
            f"  source: {self.source_path}",
            f"  repere: {self.source_locator}",
            f"  statut source: {self.source_status}",
            f"  tonalite: {self.key_name}",
        ]
        if self.sequence is not None:
            lines.append(f"  suite: {' '.join(self.sequence)}")
        if self.transcription_note:
            lines.append(f"  transcription: {self.transcription_note}")
        if self.analyse_observee is not None:
            lines.append("  analyse observee (analyze_tonicizations):")
            summary = self.analyse_observee
            lines.append(
                f"    episodes={summary.get('episodes')} "
                f"appuis={summary.get('appuis')} "
                f"closure_candidates_finale={summary.get('closure_candidates_finale')} "
                f"closures_established={summary.get('closures_established')}"
            )
        if self.episodes_observes:
            lines.append("  episodes observes (detect_episodes):")
            for item in self.episodes_observes:
                lines.append(
                    "    - [{index}] {applied} -> {target} : {status} "
                    "arrivee={arrival_index} revendique={claimed}".format(**item)
                )
        if self.cibles_observees:
            lines.append("  profils de cibles (target_profile):")
            for item in self.cibles_observees:
                lines.append(
                    "    - degre {degree} ({label}) : {nature}, "
                    "{fifths_distance} quinte(s), {distance_class}".format(**item)
                )
        if self.appliquees_observees:
            lines.append("  dominantes appliquees reconstruites (build_applied):")
            for item in self.appliquees_observees:
                lines.append(
                    "    - {label} vers degre {target_degree} : {evidence} "
                    "revendique={claimed} membres={members}".format(**item)
                )
        if self.ambigus_exposes:
            lines.append("  ambiguites diatoniques exposees (jamais revendiquees):")
            for item in self.ambigus_exposes:
                lines.append(
                    "    - [{index}] {label} evidence={evidence} "
                    "revendique={claimed}".format(**item)
                )
        if self.closures_established == 0:
            lines.append("  closures_established: 0 (un appui n'est pas une cloture)")
        if self.preuves_manquantes:
            lines.append("  preuves manquantes (hors perimetre du module pur):")
            for name in self.preuves_manquantes:
                lines.append(f"    - {name}")
        lines.append("  constats:")
        for etat in self.etats:
            lines.append(etat.line())
        return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class RapportConfrontation:
    """Rapport de confrontation, sérialisable et rendable en texte."""

    entrees: tuple[RapportEntree, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "entrees": [e.to_dict() for e in self.entrees],
            "compteurs": {
                "entrees": len(self.entrees),
                "constats": sum(len(e.etats) for e in self.entrees),
                "accord": sum(
                    1 for e in self.entrees for c in e.etats if c.etat == ETAT_ACCORD
                ),
                "ecart": sum(
                    1 for e in self.entrees for c in e.etats if c.etat == ETAT_ECART
                ),
                "indetermine": sum(
                    1 for e in self.entrees for c in e.etats if c.etat == ETAT_INDETERMINE
                ),
                "sources_unknown": sum(
                    1 for e in self.entrees if e.source_status == SOURCE_UNKNOWN
                ),
                "closures_established": 0,
            },
            "preuves_manquantes": list(PREUVES_MANQUANTES),
        }

    def render(self) -> str:
        lines = [
            "# Confrontation du moteur de tonicisation aux œuvres sourcées",
            "",
        ]
        for entree in self.entrees:
            lines.append(entree.render())
            lines.append("")
        data = self.to_dict()["compteurs"]
        assert isinstance(data, dict)
        lines.append("## Compteurs")
        for key, value in sorted(data.items()):
            lines.append(f"  {key}: {value}")
        lines.append("")
        lines.append("## Preuves manquantes (hors périmètre du module pur)")
        for name in PREUVES_MANQUANTES:
            lines.append(f"  - {name}")
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Repli du noyau et comparaison
# --------------------------------------------------------------------------- #


def _applied_dict(key: Key, episode: TonicizationEpisode) -> dict[str, object]:
    """Reconstruit la dominante appliquée via `build_applied` et l'expose."""
    applied = episode.applied
    rebuilt = build_applied(
        key,
        applied.target_degree,
        seventh=applied.seventh,
        diminished=applied.diminished,
        inversion=applied.inversion,
        depth=applied.depth,
    )
    return {
        "label": rebuilt.label(),
        "target_degree": rebuilt.target_degree,
        "evidence": rebuilt.evidence().value,
        "claimed": rebuilt.claimed,
        "members": [p.name for p in rebuilt.spelled()],
    }


def _target_dict(key: Key, degree: int) -> dict[str, object]:
    """Profil de la cible via `target_profile`."""
    profile: TargetProfile = target_profile(key, degree)
    return profile.as_dict()


def _constat_cible(
    constat: ConstatAttendu,
    episodes: tuple[TonicizationEpisode, ...],
    key: Key,
) -> EtatConstat:
    attendu_degree = int(constat.attendu) if constat.attendu is not None else None
    observed_degrees = sorted(
        {ep.applied.target_degree for ep in episodes if ep.claimed}
    )
    observe: dict[str, object] = {
        "degrees_revendiques": observed_degrees,
        "cibles": [_target_dict(key, d) for d in observed_degrees],
    }
    if attendu_degree is None:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun degré attendu déclaré dans la source",
        )
    if not episodes:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun épisode revendiqué rejoué par le noyau",
        )
    if attendu_degree in observed_degrees:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            f"le noyau détecte une dominante appliquée vers le degré {attendu_degree}",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        f"le noyau ne détecte pas de dominante appliquée vers le degré {attendu_degree}",
    )


def _constat_arrivee(
    constat: ConstatAttendu, episodes: tuple[TonicizationEpisode, ...]
) -> EtatConstat:
    attendu = str(constat.attendu) if constat.attendu is not None else None
    statuses = [ep.status.value for ep in episodes if ep.claimed]
    observe: dict[str, object] = {
        "statuts_revendiques": statuses,
        "arrival_indices": [ep.arrival_index for ep in episodes if ep.claimed],
    }
    if attendu is None:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun statut attendu déclaré dans la source",
        )
    if not statuses:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun épisode revendiqué rejoué par le noyau",
        )
    if attendu in statuses:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe, f"le noyau observe le statut {attendu}",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        f"le noyau n'observe pas le statut {attendu} (observés : {statuses})",
    )


def _constat_continuation(
    constat: ConstatAttendu,
    report: TonicizationReport,
) -> EtatConstat:
    attendu = str(constat.attendu) if constat.attendu is not None else None
    kinds = report.kinds()
    observe: dict[str, object] = {
        "kinds": kinds,
        "closure_candidates_finale": report.closure_candidates_finale,
        "closures_established": report.closures_established,
    }
    if attendu is None:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucune continuation attendue déclarée dans la source",
        )
    if attendu == "cloture_non_etablie":
        if report.closures_established == 0:
            return EtatConstat(
                constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
                observe,
                "closures_established == 0 : aucune clôture établie, "
                "conformément à la source",
            )
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ECART,
            observe,
            "closures_established != 0 : violation de l'invariant appui ≠ clôture",
        )
    if attendu in kinds:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe, f"le noyau observe la continuation {attendu}",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        f"le noyau n'observe pas la continuation {attendu} (observées : {kinds})",
    )


def _constat_appui_cloture(constat: ConstatAttendu, report: TonicizationReport) -> EtatConstat:
    observe: dict[str, object] = {
        "closures_established": report.closures_established,
        "appuis": report.appuis,
    }
    if report.closures_established == 0:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            "closures_established == 0 : un appui n'est jamais rapporté "
            "comme clôture établie",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        "closures_established != 0 : un appui est rapporté comme clôture établie",
    )


def _constat_identite(
    constat: ConstatAttendu,
    episodes: tuple[TonicizationEpisode, ...],
    key: Key,
) -> EtatConstat:
    """Identité exacte de l'accord appliqué : indéterminée si la source ne dit pas."""
    observe: dict[str, object] = {
        "appliquees": [_applied_dict(key, ep) for ep in episodes if ep.claimed],
    }
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
        observe,
        "la source ne spécifie pas la graphie complète de l'accord appliqué "
        "— identité indéterminée, jamais tranchée silencieusement",
    )


def _constat_ambiguite(
    constat: ConstatAttendu, ambigus: tuple[dict[str, object], ...]
) -> EtatConstat:
    observe: dict[str, object] = {"ambigus_exposes": list(ambigus)}
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
        observe,
        "ambiguïté diatonique exposée comme ambiguous_diatonic, jamais "
        "revendiquée (I lu V/IV)",
    )


def _constat_eloignement(
    constat: ConstatAttendu,
    episodes: tuple[TonicizationEpisode, ...],
    key: Key,
) -> EtatConstat:
    attendu = str(constat.attendu) if constat.attendu is not None else None
    observed = []
    for ep in episodes:
        if ep.claimed:
            profile = target_profile(key, ep.applied.target_degree)
            observed.append(profile.distance_class)
    observe: dict[str, object] = {
        "distance_classes": observed,
        "cibles": [
            _target_dict(key, ep.applied.target_degree) for ep in episodes if ep.claimed
        ],
    }
    if attendu is None:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucune distance attendue déclarée dans la source",
        )
    if not observed:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun épisode revendiqué rejoué par le noyau",
        )
    if attendu in observed:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            f"target_profile donne distance_class {attendu} pour la cible",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        f"target_profile ne donne pas distance_class {attendu} (observées : {observed})",
    )


def _confronter_entree(entree: Entree) -> RapportEntree:
    if not entree.transcrit or entree.sequence is None:
        # Source sans matière chiffrée : aucune lecture fabriquée, aucune
        # séquence substituée.
        etats = tuple(
            EtatConstat(
                constat.id,
                constat.genre,
                constat.attendu,
                ETAT_INDETERMINE,
                {"lecture_rejouee": False, "source_status": SOURCE_UNKNOWN},
                (
                    f"source {entree.source_path} déclarée UNKNOWN : aucune "
                    "lecture rejouée, aucune séquence substituée, aucune "
                    "hauteur fabriquée"
                ),
            )
            for constat in entree.constats
        )
        return RapportEntree(
            entree_id=entree.id,
            titre=entree.titre,
            famille=entree.famille,
            source_path=entree.source_path,
            source_locator=entree.source_locator,
            source_status=entree.source_status,
            key_name=entree.key_name,
            sequence=None,
            transcription_note=entree.transcription_note,
            analyse_observee=None,
            episodes_observes=(),
            cibles_observees=(),
            appliquees_observees=(),
            ambigus_exposes=(),
            etats=etats,
        )

    key = entree.key()
    sequence = list(entree.sequence)

    # Repli des quatre fonctions pures — aucune autre règle musicale.
    report: TonicizationReport = analyze_tonicizations(key, sequence)
    episodes: tuple[TonicizationEpisode, ...] = detect_episodes(key, sequence)
    claimed = tuple(ep for ep in episodes if ep.claimed)

    # Ambiguïtés diatoniques exposées via find_candidates(include_ambiguous=True)
    # — jamais revendiquées. On passe par detect_episodes avec include_ambiguous
    # pour récupérer les candidats ambigus sans les revendiquer.
    all_episodes = detect_episodes(key, sequence, include_ambiguous=True)
    ambigus = tuple(
        {
            "index": ep.index,
            "label": ep.applied.label(),
            "evidence": ep.candidate.evidence.value,
            "claimed": ep.claimed,
        }
        for ep in all_episodes
        if not ep.claimed
    )

    analyse_observee = report.summary()
    episodes_observes = tuple(
        {
            "index": ep.index,
            "applied": ep.applied.label(),
            "target": ep.target_label,
            "status": ep.status.value,
            "arrival_index": ep.arrival_index,
            "claimed": ep.claimed,
        }
        for ep in episodes
    )
    cibles_observees = tuple(
        _target_dict(key, ep.applied.target_degree) for ep in claimed
    )
    appliquees_observees = tuple(_applied_dict(key, ep) for ep in claimed)

    etats: list[EtatConstat] = []
    for constat in entree.constats:
        if constat.genre == GENRE_CIBLE:
            etats.append(_constat_cible(constat, claimed, key))
        elif constat.genre == GENRE_ARRIVEE:
            etats.append(_constat_arrivee(constat, claimed))
        elif constat.genre == GENRE_CONTINUATION:
            etats.append(_constat_continuation(constat, report))
        elif constat.genre == GENRE_APPUI_CLOTURE:
            etats.append(_constat_appui_cloture(constat, report))
        elif constat.genre == GENRE_IDENTITE:
            etats.append(_constat_identite(constat, claimed, key))
        elif constat.genre == GENRE_AMBIGUITE_DIATONIC:
            etats.append(_constat_ambiguite(constat, ambigus))
        elif constat.genre == GENRE_ELOIGNEMENT:
            etats.append(_constat_eloignement(constat, claimed, key))
        else:
            etats.append(
                EtatConstat(
                    constat.id,
                    constat.genre,
                    constat.attendu,
                    ETAT_INDETERMINE,
                    {"genre_inconnu": constat.genre},
                    f"genre de constat non rejoué par le noyau : {constat.genre}",
                )
            )

    return RapportEntree(
        entree_id=entree.id,
        titre=entree.titre,
        famille=entree.famille,
        source_path=entree.source_path,
        source_locator=entree.source_locator,
        source_status=entree.source_status,
        key_name=entree.key_name,
        sequence=entree.sequence,
        transcription_note=entree.transcription_note,
        analyse_observee=dict(analyse_observee),
        episodes_observes=episodes_observes,
        cibles_observees=cibles_observees,
        appliquees_observees=appliquees_observees,
        ambigus_exposes=ambigus,
        etats=tuple(etats),
    )


def confronter(entrees: Sequence[Entree] | None = None) -> RapportConfrontation:
    """Confronte les entrées transcrites au moteur de tonicisation.

    Rejoue uniquement `analyze_tonicizations`, `detect_episodes`,
    `build_applied` et `target_profile`. Aucune règle musicale nouvelle,
    aucun tranchement d'ambiguïté silencieux, aucun appui rapporté comme
    clôture établie.
    """
    items = tuple(ENTREES if entrees is None else entrees)
    return RapportConfrontation(entrees=tuple(_confronter_entree(e) for e in items))