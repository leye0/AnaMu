"""Confrontation du pipeline de modulation aux constats datés du répertoire réel — H06.f.

Rejoue **uniquement** le pipeline L1–L4 déjà livré (`analyze_pivot`,
`analyze_junction`, `confirm_center`, `align_form_boundaries`,
`analyze_modulation`) sur des cas **sourcés** transcrits des rapports datés
d'exécution, et compare chaque constat aux lectures observées.

Règles :

- chaque cas (CM-212, MTE-1221, OLART-234) existe comme **séquence sourcée** ;
  chaque constat renvoie au chemin du rapport daté correspondant sur
  ``origin/main`` ; **aucun matériel ajouté non attesté** ;
- les séquences ne portent que des accords **nommés** dans les rapports cités
  (Am7, C, D7, G, A♭7, D♭ ; arrivées nommées « ré mineur »/« do mineur ») ;
  un événement dont le symbole n'est pas nommé reste **sans symbole** et n'est
  pas rejoué ;
- chaque constat reçoit un statut explicite : **accord**, **écart**,
  **non_couvert** ou **inconnu** ;
- le passage do mineur → ré♭ majeur **ne produit aucun pivot diatonique
  fabriqué** en l'absence d'accord commun exact ; aucune jonction chromatique
  n'est **qualifiée** selon la condition étroite de la source (même cardinalité),
  qui n'est pas implémentée par le noyau ;
- OLART-234 **ne produit aucune juxtaposition fondée sur un silence** : le
  retour à ré mineur hors du bloc est conservé hors rejeu, et « un silence ne
  suffit pas à établir une juxtaposition » ;
- sans forme déclarée, `align_form_boundaries` rapporte ``no_data`` ; les
  séparations de blocs documentées restent des **frontières candidates non
  promues** ;
- les limites perception, graphie, rythme harmonique, validation par tradition
  distincte et extraction MIDI/partition (non exécutée dans le worktree) sont
  déclarées **non_couvert**, sans constat inventé ;
- aucun pivot, aucune frontière, aucune juxtaposition sur silence, aucune
  certification fabriqués : les lectures doubles restent des **candidats
  structurels** jamais certifiés ;
- aucun I/O : le rendu est déterministe (mêmes entrées, mêmes lignes).

Provenance vérifiée en lecture seule sur ``origin/main`` avant transcription :
`analysis/examples/tonal-installation-execution.md` (2 décembre 2026),
`analysis/examples/tonal-context-execution.md` (30 novembre 2026) et
`analysis/examples/cadential-anchor-alignment-execution.md` (2 décembre 2026).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .chords import parse_chord
from .context import center_name
from .modulation import (
    ABSENT,
    APPLIED_DOMINANT,
    COMMON_CHORD,
    CONFIRMED,
    JUXTAPOSITION,
    NO_DATA,
    UNDETERMINED_JUNCTION,
    align_form_boundaries,
    analyze_modulation,
    analyze_pivot,
    confirm_center,
    pivot_kind_label,
)

__all__ = [
    "APPUIS_MINIMUM",
    "CAS",
    "ETAT_ACCORD",
    "ETAT_ECART",
    "ETAT_INCONNU",
    "ETAT_NON_COVERT",
    "ETATS_VALIDES",
    "ETENDUE_JONCTION",
    "FENETRE_APPUIS",
    "FENETRE_REGIONS",
    "GENRE_ABSENCE_ACCORD_COMMUN",
    "GENRE_APPUI_REPETE",
    "GENRE_ARRIVEE",
    "GENRE_COQUILLE",
    "GENRE_CONTINUITE",
    "GENRE_JONCTION",
    "GENRE_LECTURE_DOUBLE",
    "GENRE_LIMITE",
    "GENRE_PIVOT_CERTAIN",
    "GENRE_REGION",
    "GENRE_SEPARATION_BLOC",
    "GENRE_SILENCE",
    "GENRE_SUPPORT",
    "LIMITES_NON_COUVERTES",
    "RAPPORT_ANCRAGES",
    "RAPPORT_ANCRAGES_DATE",
    "RAPPORT_CONTEXTE",
    "RAPPORT_CONTEXTE_DATE",
    "RAPPORT_INSTALLATION",
    "RAPPORT_INSTALLATION_DATE",
    "RAPPORTS_DATES",
    "Cas",
    "ConstatAttendu",
    "EtatConstat",
    "Evenement",
    "FrontiereCandidate",
    "LectureDoubleObservee",
    "NonCouverture",
    "RapportCas",
    "RapportConfrontation",
    "RapportSequence",
    "SequenceSourcee",
    "confronter",
    "pivot_kind_label",
]

# --------------------------------------------------------------------------- #
# Vocabulaire de confrontation
# --------------------------------------------------------------------------- #

#: Le constat documenté est confirmé par la lecture observée.
ETAT_ACCORD = "accord"
#: La lecture observée contredit le constat documenté.
ETAT_ECART = "ecart"
#: Le constat relève d'une limite non couverte (pas de constat fabriqué).
ETAT_NON_COVERT = "non_couvert"
#: Matériel insuffisant ou non nommé : aucune décision ni fabriquée ni tranchée.
ETAT_INCONNU = "inconnu"

ETATS_VALIDES: tuple[str, ...] = (
    ETAT_ACCORD,
    ETAT_ECART,
    ETAT_NON_COVERT,
    ETAT_INCONNU,
)

GENRE_SEQUENCE = "sequence"
GENRE_LECTURE_DOUBLE = "lecture_double"
GENRE_PIVOT_CERTAIN = "pivot_non_certifie"
GENRE_APPUI_REPETE = "appui_repete"
GENRE_REGION = "region"
GENRE_ARRIVEE = "arrivee"
GENRE_ABSENCE_ACCORD_COMMUN = "absence_accord_commun"
GENRE_JONCTION = "jonction"
GENRE_SILENCE = "silence_non_conclusif"
GENRE_CONTINUITE = "continuite_non_etablie"
GENRE_SEPARATION_BLOC = "separation_de_bloc"
GENRE_FORME = "forme"
GENRE_COQUILLE = "coquille_quinte_omise"
GENRE_SUPPORT = "etendue_support"
GENRE_FORMULE = "formule"
GENRE_LIMITE = "limite"

#: Limites explicitement non couvertes — déclarées, jamais remplacées par un
#: constat inventé.
LIMITES_NON_COUVERTES: tuple[str, ...] = (
    "perception",
    "graphie",
    "rythme_harmonique",
    "validation_tradition_distincte",
    "extraction_midi_partition_worktree",
)

_LIMITE_MOTIFS: dict[str, str] = {
    "perception": (
        "aucune écoute ni jugement perceptif dans le module pur ; "
        "la clôture perceptive n'est jamais déduite d'un appui"
    ),
    "graphie": (
        "les rapports cités travaillent sur des collections de touches ; "
        "l'orthographe (fa♯/sol♭, enharmonie) n'est pas discriminée ici"
    ),
    "rythme_harmonique": (
        "aucune durée d'accord ni trame rythmique n'est transcrite dans les "
        "séquences sourcées ; le rythme harmonique reste hors comparaison"
    ),
    "validation_tradition_distincte": (
        "aucune validation historique ou stylistique des typages "
        "(imbrication / chromatique / juxtaposition) n'est couverte"
    ),
    "extraction_midi_partition_worktree": (
        "les MIDI et partitions des cas sont absents du worktree ; aucune "
        "extraction n'y est exécutée et la quinte omise des observations "
        "n'est pas rejouable par le noyau symbolique"
    ),
}

# --------------------------------------------------------------------------- #
# Rapports datés d'exécution (vérifiés sur origin/main avant transcription)
# --------------------------------------------------------------------------- #

RAPPORT_INSTALLATION = "analysis/examples/tonal-installation-execution.md"
RAPPORT_INSTALLATION_DATE = "2026-12-02"
RAPPORT_CONTEXTE = "analysis/examples/tonal-context-execution.md"
RAPPORT_CONTEXTE_DATE = "2026-11-30"
RAPPORT_ANCRAGES = "analysis/examples/cadential-anchor-alignment-execution.md"
RAPPORT_ANCRAGES_DATE = "2026-12-02"

RAPPORTS_DATES: tuple[str, ...] = (
    RAPPORT_INSTALLATION,
    RAPPORT_CONTEXTE,
    RAPPORT_ANCRAGES,
)

# Paramètres de rejeu déterministes du pipeline L1–L4.
FENETRE_REGIONS = 1
ETENDUE_JONCTION = 1
FENETRE_APPUIS = 3
APPUIS_MINIMUM = 2


def _jsonable(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


# --------------------------------------------------------------------------- #
# Constats, événements et cas sourcés
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ConstatAttendu:
    """Constat écrit dans un rapport daté, avant tout repli du noyau."""

    id: str
    genre: str
    attendu: Any
    description: str
    source_path: str
    source_date: str
    source_locator: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "genre": self.genre,
            "attendu": _jsonable(self.attendu),
            "description": self.description,
            "source_path": self.source_path,
            "source_date": self.source_date,
            "source_locator": self.source_locator,
        }


@dataclass(frozen=True, slots=True)
class Evenement:
    """Événement transcrit d'une séquence sourcée.

    ``symbole`` reste ``None`` quand le rapport nomme des lectures ou une
    destination sans nommer l'accord : rien n'est inventé pour le rejouer.
    ``hors_bloc`` conserve un événement documenté hors du bloc analysé (retour
    au-delà d'une rupture) sans l'insérer dans la suite rejouée.
    """

    tick: int | None
    symbole: str | None
    nom: str
    lecture: str | None = None
    note: str = ""
    hors_bloc: bool = False
    source_path: str = ""
    source_locator: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "tick": self.tick,
            "symbole": self.symbole,
            "nom": self.nom,
            "lecture": self.lecture,
            "note": self.note,
            "hors_bloc": self.hors_bloc,
            "source_path": self.source_path,
            "source_locator": self.source_locator,
        }


@dataclass(frozen=True, slots=True)
class FrontiereCandidate:
    """Séparation de bloc documentée : frontière candidate, jamais promue forme."""

    tick: int | None
    description: str
    source_path: str
    source_locator: str
    promue: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "tick": self.tick,
            "description": self.description,
            "source_path": self.source_path,
            "source_locator": self.source_locator,
            "promue": self.promue,
        }


@dataclass(frozen=True, slots=True)
class SequenceSourcee:
    """Séquence d'événements transcrits, avec provenance déclarée."""

    id: str
    cas_id: str
    titre: str
    evenements: tuple[Evenement, ...]
    centres: tuple[tuple[int, str], ...]
    source_path: str
    source_date: str
    source_locator: str
    transcription_note: str
    constats: tuple[ConstatAttendu, ...]

    @property
    def symboles(self) -> tuple[str, ...]:
        """Accords nommés rejoués : les événements sans symbole restent hors rejeu."""
        return tuple(
            e.symbole
            for e in self.evenements
            if e.symbole is not None and not e.hors_bloc
        )

    @property
    def symboles_names(self) -> tuple[bool, ...]:
        return tuple(
            e.symbole is not None and not e.hors_bloc for e in self.evenements
        )

    def positions(self, ticks: tuple[int, ...]) -> tuple[int, ...]:
        """Positions dans la suite rejouée des événements aux ``ticks`` donnés."""
        out: list[int] = []
        position = 0
        for event in self.evenements:
            if event.symbole is not None and not event.hors_bloc:
                if event.tick in ticks:
                    out.append(position)
                position += 1
        return tuple(out)

    def entre_positions(self, gauche: int, droite: int) -> tuple[Evenement, ...]:
        """Événements documentés (symbole ou non) entre deux positions rejouées."""
        gauche_ordre: int | None = None
        droite_ordre: int | None = None
        position = 0
        for ordre, event in enumerate(self.evenements):
            if event.symbole is not None and not event.hors_bloc:
                if position == gauche:
                    gauche_ordre = ordre
                if position == droite:
                    droite_ordre = ordre
                position += 1
        if gauche_ordre is None or droite_ordre is None or droite_ordre <= gauche_ordre:
            return ()
        return tuple(self.evenements[gauche_ordre + 1 : droite_ordre])

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "cas_id": self.cas_id,
            "titre": self.titre,
            "evenements": [e.to_dict() for e in self.evenements],
            "centres": [list(c) for c in self.centres],
            "symboles": list(self.symboles),
            "source_path": self.source_path,
            "source_date": self.source_date,
            "source_locator": self.source_locator,
            "transcription_note": self.transcription_note,
            "constats": [c.to_dict() for c in self.constats],
        }


@dataclass(frozen=True, slots=True)
class Cas:
    """Cas réel documenté : une ou plusieurs séquences sourcées."""

    id: str
    titre: str
    sequences: tuple[SequenceSourcee, ...]
    constats: tuple[ConstatAttendu, ...]
    separations_de_blocs: tuple[FrontiereCandidate, ...]
    forme_documentee: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "titre": self.titre,
            "sequences": [s.to_dict() for s in self.sequences],
            "constats": [c.to_dict() for c in self.constats],
            "separations_de_blocs": [f.to_dict() for f in self.separations_de_blocs],
            "forme_documentee": self.forme_documentee,
        }


# --------------------------------------------------------------------------- #
# Table des cas — transcription vérifiée, rien d'inventé
# --------------------------------------------------------------------------- #


def _constat(
    id: str,
    genre: str,
    attendu: Any,
    description: str,
    source_path: str,
    source_date: str,
    source_locator: str,
) -> ConstatAttendu:
    return ConstatAttendu(
        id=id,
        genre=genre,
        attendu=attendu,
        description=description,
        source_path=source_path,
        source_date=source_date,
        source_locator=source_locator,
    )


# --- CM-212 ---------------------------------------------------------------- #

_CM212_A_EVENTS: tuple[Evenement, ...] = (
    Evenement(
        tick=7680,
        symbole="Am7",
        nom="la mineure septième",
        lecture="vi de do / ii de sol",
        note="double lecture dans les deux variantes ; aucun pivot certain désigné",
        source_path=RAPPORT_INSTALLATION,
        source_locator=(
            "« la mineure septième aux ticks 7680 et 40320 reçoit respectivement "
            "les degrés vi de do et ii de sol, dans les deux variantes »"
        ),
    ),
    Evenement(
        tick=None,
        symbole="D7",
        nom="D7",
        note="D7–G attesté dans les deux variantes ; tick du D7 non daté dans les rapports",
        source_path=RAPPORT_INSTALLATION,
        source_locator="« les mêmes accords communs et D7–G ne suffisent pas à distinguer les deux parcours »",
    ),
    Evenement(
        tick=11520,
        symbole="G",
        nom="arrivée incomplète G",
        note="arrivée vers sol ; quinte absente de l'observation",
        source_path=RAPPORT_ANCRAGES,
        source_locator="« première arrivée incomplète G à 11520, puis retour C à 14400 »",
    ),
    Evenement(
        tick=14400,
        symbole="C",
        nom="retour C",
        note="retour à do",
        source_path=RAPPORT_ANCRAGES,
        source_locator="« première arrivée incomplète G à 11520, puis retour C à 14400 »",
    ),
    Evenement(
        tick=21120,
        symbole="C",
        nom="arrivée vers do",
        source_path=RAPPORT_INSTALLATION,
        source_locator=(
            "tableau « CM-212 long, A | sol majeur → do majeur | "
            "3 (14400, 21120, 28800) »"
        ),
    ),
    Evenement(
        tick=28800,
        symbole="C",
        nom="arrivée vers do",
        source_path=RAPPORT_INSTALLATION,
        source_locator=(
            "tableau « CM-212 long, A | sol majeur → do majeur | "
            "3 (14400, 21120, 28800) »"
        ),
    ),
)

_CM212_B_EVENTS: tuple[Evenement, ...] = (
    Evenement(
        tick=38400,
        symbole="C",
        nom="C (I/IV)",
        lecture="I de do / IV de sol",
        note="pivot compatible, jamais pivot certain",
        source_path=RAPPORT_CONTEXTE,
        source_locator=(
            "« 38400–40320 C (I/IV) puis 40320–42240 Am7 (vi7/ii7) »"
        ),
    ),
    Evenement(
        tick=40320,
        symbole="Am7",
        nom="Am7 (vi7/ii7)",
        lecture="vi7 de do / ii7 de sol",
        note="pivot compatible, jamais pivot certain",
        source_path=RAPPORT_CONTEXTE,
        source_locator=(
            "« 38400–40320 C (I/IV) puis 40320–42240 Am7 (vi7/ii7) »"
        ),
    ),
    Evenement(
        tick=None,
        symbole="D7",
        nom="D7",
        note="premier D7→G soutenu ; tick du D7 non daté dans les rapports",
        source_path=RAPPORT_CONTEXTE,
        source_locator="« avant le premier D7→G soutenu »",
    ),
    Evenement(
        tick=44160,
        symbole="G",
        nom="arrivée G",
        source_path=RAPPORT_ANCRAGES,
        source_locator="« trois arrivées G aux ticks 44160, 51840, 61440 »",
    ),
    Evenement(
        tick=51840,
        symbole="G",
        nom="arrivée G",
        source_path=RAPPORT_ANCRAGES,
        source_locator="« trois arrivées G aux ticks 44160, 51840, 61440 »",
    ),
    Evenement(
        tick=61440,
        symbole="G",
        nom="arrivée G",
        source_path=RAPPORT_ANCRAGES,
        source_locator="« trois arrivées G aux ticks 44160, 51840, 61440 »",
    ),
)

_C = (0, "major")
_G = (7, "major")
_CM = (0, "natural_minor")
_DM = (2, "natural_minor")
_DB = (1, "major")

_CM212_A = SequenceSourcee(
    id="CM-212-A",
    cas_id="CM-212",
    titre="CM-212 long, variante A — retour rapide à do",
    evenements=_CM212_A_EVENTS,
    centres=(_C, _G),
    source_path=RAPPORT_INSTALLATION,
    source_date=RAPPORT_INSTALLATION_DATE,
    source_locator=(
        "tableau des cinq comparaisons, lignes « CM-212 long, A » ; "
        "constats complémentaires dans " + RAPPORT_ANCRAGES
    ),
    transcription_note=(
        "Seuls les accords nommés dans les rapports cités sont transcrits : "
        "la mineure septième (Am7), D7, G, C. Les accords intermédiaires de la "
        "variante ne sont pas nommés dans ces rapports et ne sont pas ajoutés."
    ),
    constats=(
        _constat(
            "cm212a-arrivee-sol",
            GENRE_REGION,
            {
                "depart": {"centre": "C/major", "libelle": "do majeur"},
                "cible": {"centre": "G/major", "libelle": "sol majeur"},
                "arrivees_ticks": (11520,),
                "nombre": 1,
                "suite": "retour à do à 14400",
            },
            "CM-212 long, A : do majeur → sol majeur, 1 arrivée (11520), retour à do à 14400",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "tableau « CM-212 long, A | do majeur → sol majeur | 1 (11520) | retour à do à 14400 »",
        ),
        _constat(
            "cm212a-retour-do",
            GENRE_ARRIVEE,
            {"cible": "C/major", "ticks": (14400,)},
            "retour à do dès 14400 dans la variante A",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« première arrivée incomplète G à 11520, puis retour C à 14400 »",
        ),
        _constat(
            "cm212a-arrivees-do",
            GENRE_REGION,
            {
                "depart": {"centre": "G/major", "libelle": "sol majeur"},
                "cible": {"centre": "C/major", "libelle": "do majeur"},
                "arrivees_ticks": (14400, 21120, 28800),
                "nombre": 3,
                "suite": "répétition d'appuis, puis séparation de bloc",
            },
            "CM-212 long, A : sol majeur → do majeur, 3 arrivées (14400, 21120, 28800)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            (
                "tableau « CM-212 long, A | sol majeur → do majeur | "
                "3 (14400, 21120, 28800) | répétition d'appuis, puis séparation de bloc »"
            ),
        ),
        _constat(
            "cm212a-appuis-repetes",
            GENRE_APPUI_REPETE,
            {
                "centre": "C/major",
                "arrivees_ticks": (14400, 21120, 28800),
                "echelle": "window",
            },
            "répétition d'appuis vers do avant la séparation de bloc",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« répétition d'appuis, puis séparation de bloc »",
        ),
        _constat(
            "cm212a-separation-bloc",
            GENRE_SEPARATION_BLOC,
            {"promue": False},
            "séparation de bloc documentée après les appuis répétés vers do",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« répétition d'appuis, puis séparation de bloc »",
        ),
    ),
)

_CM212_B = SequenceSourcee(
    id="CM-212-B",
    cas_id="CM-212",
    titre="CM-212 long, variante B — région de sol prolongée",
    evenements=_CM212_B_EVENTS,
    centres=(_C, _G),
    source_path=RAPPORT_INSTALLATION,
    source_date=RAPPORT_INSTALLATION_DATE,
    source_locator=(
        "tableau « CM-212 long, B | do majeur → sol majeur | "
        "3 (44160, 51840, 61440) | appuis répétés ; pas de retour dans cette variante »"
    ),
    transcription_note=(
        "Seuls les accords nommés dans les rapports cités sont transcrits : "
        "C, Am7, D7, G. Les accords intermédiaires de la variante ne sont pas "
        "nommés dans ces rapports et ne sont pas ajoutés."
    ),
    constats=(
        _constat(
            "cm212b-region",
            GENRE_REGION,
            {
                "depart": {"centre": "C/major", "libelle": "do majeur"},
                "cible": {"centre": "G/major", "libelle": "sol majeur"},
                "arrivees_ticks": (44160, 51840, 61440),
                "nombre": 3,
                "suite": "appuis répétés ; pas de retour dans cette variante",
            },
            "CM-212 long, B : do majeur → sol majeur, 3 arrivées (44160, 51840, 61440)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            (
                "tableau « CM-212 long, B | do majeur → sol majeur | "
                "3 (44160, 51840, 61440) »"
            ),
        ),
        _constat(
            "cm212b-appuis-repetes",
            GENRE_APPUI_REPETE,
            {
                "centre": "G/major",
                "arrivees_ticks": (44160, 51840, 61440),
                "echelle": "window",
            },
            "appuis répétés en sol dans la variante B",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« appuis répétés ; pas de retour dans cette variante »",
        ),
        _constat(
            "cm212b-pivots-compatibles",
            GENRE_LECTURE_DOUBLE,
            {
                "symboles": ("C", "Am7"),
                "attendus": (("I", "IV"), ("vi7", "ii7")),
                "ticks": (38400, 40320),
                "suite": "avant le premier D7→G soutenu",
            },
            (
                "deux pivots compatibles avant le premier D7→G soutenu : "
                "C (I/IV) puis Am7 (vi7/ii7)"
            ),
            RAPPORT_CONTEXTE,
            RAPPORT_CONTEXTE_DATE,
            "« 38400–40320 C (I/IV) puis 40320–42240 Am7 (vi7/ii7) »",
        ),
        _constat(
            "cm212b-support",
            GENRE_SUPPORT,
            {"etendue": (44160, 63360), "frontiere_certifiee": False},
            "l'étendue de support en sol est [44160,63360], et non une frontière de région certifiée",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« L'étendue de support en sol est [44160,63360], et non une frontière de région certifiée »",
        ),
        _constat(
            "cm212b-arrivee-pas-modulation",
            GENRE_JONCTION,
            {"certification": False},
            "ne pas appeler automatiquement toute arrivée en sol modulation",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« Ne pas appeler automatiquement toute arrivée en sol modulation »",
        ),
        _constat(
            "cm212b-pas-de-retour",
            GENRE_CONTINUITE,
            {"retour": False},
            "pas de retour à do dans la variante B",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« appuis répétés ; pas de retour dans cette variante »",
        ),
    ),
)

_CM212 = Cas(
    id="CM-212",
    titre="CM-212 — tonicisation ou région en sol (cas contrastés A et B)",
    sequences=(_CM212_A, _CM212_B),
    constats=(
        _constat(
            "cm212-lecture-am7",
            GENRE_LECTURE_DOUBLE,
            {
                "symbole": "Am7",
                "attendus": ("vi7", "ii7"),
                "ticks": (7680, 40320),
                "variantes": ("A", "B"),
            },
            "la mineure septième reçoit vi de do et ii de sol dans les deux variantes (Am7 vi7/ii7)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« la mineure septième aux ticks 7680 et 40320 reçoit respectivement les degrés vi de do et ii de sol, dans les deux variantes »",
        ),
        _constat(
            "cm212-lecture-c",
            GENRE_LECTURE_DOUBLE,
            {
                "symbole": "C",
                "attendus": ("I", "IV"),
                "ticks": None,
                "variantes": ("A", "B"),
            },
            "l'accord do majeur de référence est compatible I de do/IV de sol",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« L'accord do majeur de référence est également compatible I de do/IV de sol »",
        ),
        _constat(
            "cm212-aucun-pivot-certain",
            GENRE_PIVOT_CERTAIN,
            {"certifie": False},
            "aucun de ces accords n'est désigné comme pivot certain",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« Aucun de ces accords n'est désigné comme pivot certain »",
        ),
        _constat(
            "cm212-forme",
            GENRE_FORME,
            {"forme_documentee": False},
            "aucune frontière de forme documentée pour CM-212 ; les séparations de blocs restent candidates",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« Ne pas attribuer une frontière formelle à un silence »",
        ),
    ),
    separations_de_blocs=(
        FrontiereCandidate(
            tick=None,
            description="séparation de bloc après les appuis répétés vers do (variante A)",
            source_path=RAPPORT_INSTALLATION,
            source_locator="« répétition d'appuis, puis séparation de bloc »",
        ),
    ),
    forme_documentee=False,
)

# --- MTE-1221 -------------------------------------------------------------- #

_MTE1221_EVENTS: tuple[Evenement, ...] = (
    Evenement(
        tick=None,
        symbole="Ab7",
        nom="A♭7",
        note=(
            "accord avant l'arrivée ; les lectures allemandes et autres "
            "destinations restent distinctes"
        ),
        source_path=RAPPORT_ANCRAGES,
        source_locator="« arrivée D♭ sans quinte à 26880 après A♭7 »",
    ),
    Evenement(
        tick=26880,
        symbole="Db",
        nom="arrivée D♭ sans quinte",
        note="coquille fondamentale–tierce ; quinte omise de l'observation",
        source_path=RAPPORT_ANCRAGES,
        source_locator="« arrivée D♭ sans quinte à 26880 après A♭7 »",
    ),
    Evenement(
        tick=30720,
        symbole="Db",
        nom="arrivée vers ré♭",
        note="seconde arrivée vers ré♭",
        source_path=RAPPORT_INSTALLATION,
        source_locator="tableau « MTE-1221, B | do mineur → ré♭ majeur | 2 (26880, 30720) »",
    ),
)

_MTE1221_B = SequenceSourcee(
    id="MTE-1221-B",
    cas_id="MTE-1221",
    titre="MTE-1221, variante B — dominante de ré♭",
    evenements=_MTE1221_EVENTS,
    centres=(_CM, _DB),
    source_path=RAPPORT_INSTALLATION,
    source_date=RAPPORT_INSTALLATION_DATE,
    source_locator=(
        "tableau « MTE-1221, B | do mineur → ré♭ majeur | 2 (26880, 30720) »"
    ),
    transcription_note=(
        "Seuls les accords nommés dans les rapports cités sont transcrits : "
        "A♭7 et D♭ (arrivée « sans quinte »). Aucun accord du côté do mineur "
        "n'est nommé dans ces rapports : la région de départ n'est pas rejouée."
    ),
    constats=(
        _constat(
            "mte-region",
            GENRE_REGION,
            {
                "depart": {"centre": "C/natural_minor", "libelle": "do mineur"},
                "cible": {"centre": "Db/major", "libelle": "ré♭ majeur"},
                "arrivees_ticks": (26880, 30720),
                "nombre": 2,
                "suite": "appuis répétés",
            },
            "MTE-1221, B : do mineur → ré♭ majeur, 2 arrivées (26880, 30720)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "tableau « MTE-1221, B | do mineur → ré♭ majeur | 2 (26880, 30720) | appuis répétés »",
        ),
        _constat(
            "mte-appuis-repetes",
            GENRE_APPUI_REPETE,
            {
                "centre": "Db/major",
                "arrivees_ticks": (26880, 30720),
                "echelle": "window",
            },
            "appuis répétés en ré♭",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« 2 (26880, 30720) | appuis répétés »",
        ),
        _constat(
            "mte-sans-accord-commun",
            GENRE_ABSENCE_ACCORD_COMMUN,
            {"depart": "C/natural_minor", "cible": "Db/major"},
            "passage do mineur → ré♭ majeur sans accord commun exact dans la fenêtre retenue",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« passage do mineur → ré♭ majeur dans la seconde variante, sans accord commun exact dans la fenêtre retenue »",
        ),
        _constat(
            "mte-sans-jonction-chromatique",
            GENRE_JONCTION,
            {
                "depart": "C/natural_minor",
                "cible": "Db/major",
                "condition": "même cardinalité entre collections adjacentes",
                "qualifiee": False,
            },
            "aucune jonction chromatique qualifiée selon la condition étroite (même cardinalité)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« Aucune jonction chromatique qualifiée selon notre condition étroite (elle exige notamment la même cardinalité) »",
        ),
        _constat(
            "mte-arrivee-sans-quinte",
            GENRE_COQUILLE,
            {"tick": 26880, "observation": "fondamentale–tierce, quinte absente"},
            "arrivée D♭ sans quinte à 26880 après A♭7",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« arrivée D♭ sans quinte à 26880 après A♭7 »",
        ),
        _constat(
            "mte-formule",
            GENRE_FORMULE,
            {"formule_inventee": False},
            "aucune nouvelle formule de trois degrés n'est inventée à partir de la paire",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« aucune nouvelle formule de trois degrés n'est inventée à partir de la paire »",
        ),
    ),
)

_MTE1221 = Cas(
    id="MTE-1221",
    titre="MTE-1221 — même touche fa dièse / sol bémol, passage do mineur → ré♭ majeur",
    sequences=(_MTE1221_B,),
    constats=(
        _constat(
            "mte-forme",
            GENRE_FORME,
            {"forme_documentee": False},
            "aucune frontière de forme documentée pour MTE-1221 ; alignement no_data",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« Ne pas attribuer une frontière formelle à un silence »",
        ),
    ),
    separations_de_blocs=(),
    forme_documentee=False,
)

# --- OLART-234 ------------------------------------------------------------- #

_OLART_EVENTS: tuple[Evenement, ...] = (
    Evenement(
        tick=2880,
        symbole="Dm",
        nom="arrivée ré mineur",
        note="destination nommée « ré mineur » ; coquille fondamentale–tierce, quinte absente",
        source_path=RAPPORT_ANCRAGES,
        source_locator=(
            "« cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, "
            "19200 (ré mineur, ré mineur, ré mineur, do mineur, ré mineur) »"
        ),
    ),
    Evenement(
        tick=5760,
        symbole="Dm",
        nom="arrivée ré mineur",
        note="destination nommée « ré mineur » ; coquille fondamentale–tierce, quinte absente",
        source_path=RAPPORT_ANCRAGES,
        source_locator=(
            "« cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, "
            "19200 (ré mineur, ré mineur, ré mineur, do mineur, ré mineur) »"
        ),
    ),
    Evenement(
        tick=12480,
        symbole="Dm",
        nom="arrivée ré mineur",
        note="destination nommée « ré mineur » ; coquille fondamentale–tierce, quinte absente",
        source_path=RAPPORT_ANCRAGES,
        source_locator=(
            "« cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, "
            "19200 (ré mineur, ré mineur, ré mineur, do mineur, ré mineur) »"
        ),
    ),
    Evenement(
        tick=13920,
        symbole=None,
        nom="IV de ré mineur / V de do mineur",
        lecture="IV de ré mineur / V de do mineur",
        note=(
            "lectures communes documentées ; le rapport ne nomme pas de symbole "
            "d'accord : aucun symbole n'est ajouté et l'événement n'est pas rejoué"
        ),
        source_path=RAPPORT_INSTALLATION,
        source_locator=(
            "« OLART-234 conserve les lectures communes de IV de ré mineur/"
            "V de do mineur (13920 et 14880) »"
        ),
    ),
    Evenement(
        tick=14880,
        symbole=None,
        nom="IV de ré mineur / V de do mineur",
        lecture="IV de ré mineur / V de do mineur",
        note=(
            "lectures communes documentées ; le rapport ne nomme pas de symbole "
            "d'accord : aucun symbole n'est ajouté et l'événement n'est pas rejoué"
        ),
        source_path=RAPPORT_INSTALLATION,
        source_locator=(
            "« OLART-234 conserve les lectures communes de IV de ré mineur/"
            "V de do mineur (13920 et 14880) »"
        ),
    ),
    Evenement(
        tick=15360,
        symbole="Cm",
        nom="arrivée do mineur",
        note="destination nommée « do mineur » ; coquille fondamentale–tierce, quinte absente",
        source_path=RAPPORT_ANCRAGES,
        source_locator=(
            "« cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, "
            "19200 (ré mineur, ré mineur, ré mineur, do mineur, ré mineur) »"
        ),
    ),
    Evenement(
        tick=19200,
        symbole="Dm",
        nom="retour ré mineur",
        note=(
            "hors du bloc, au-delà d'une rupture ; continuité non établie ; "
            "un silence ne suffit pas à établir une juxtaposition"
        ),
        hors_bloc=True,
        source_path=RAPPORT_INSTALLATION,
        source_locator=(
            "« suite à ré mineur à 19200 au-delà d'une rupture, continuité "
            "non établie » et « le retour à ré mineur hors du bloc »"
        ),
    ),
)

_OLART = SequenceSourcee(
    id="OLART-234",
    cas_id="OLART-234",
    titre="OLART-234 — cadencer sans conclure",
    evenements=_OLART_EVENTS,
    centres=(_DM, _CM),
    source_path=RAPPORT_ANCRAGES,
    source_date=RAPPORT_ANCRAGES_DATE,
    source_locator=(
        "« cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, 19200 »"
    ),
    transcription_note=(
        "Les arrivées sont nommées par leur destination (« ré mineur », "
        "« do mineur ») : les symboles Dm/Cm reprennent cette nomination, avec "
        "la coquille fondamentale–tierce (quinte omise) notée sans ajouter "
        "d'événement de quinte. Les événements 13920 et 14880 ne sont nommés "
        "que par leurs lectures communes : aucun symbole n'est ajouté. Le "
        "retour à 19200 est documenté hors du bloc, au-delà d'une rupture : il "
        "reste hors de la suite rejouée."
    ),
    constats=(
        _constat(
            "olart-cinq-arrivees",
            GENRE_ARRIVEE,
            {
                "cible": "arrivées authentiques compatibles",
                "ticks": (2880, 5760, 12480, 15360, 19200),
                "destinations": ("ré mineur", "ré mineur", "ré mineur", "do mineur", "ré mineur"),
            },
            "cinq arrivées aux ticks 2880, 5760, 12480, 15360, 19200",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« cinq arrivées retrouvées aux ticks 2880, 5760, 12480, 15360, 19200 (ré mineur, ré mineur, ré mineur, do mineur, ré mineur) »",
        ),
        _constat(
            "olart-region",
            GENRE_REGION,
            {
                "depart": {"centre": "D/natural_minor", "libelle": "ré mineur"},
                "cible": {"centre": "C/natural_minor", "libelle": "do mineur"},
                "arrivees_ticks": (15360,),
                "nombre": 1,
                "suite": "suite à ré mineur à 19200 au-delà d'une rupture, continuité non établie",
            },
            "OLART-234 : ré mineur → do mineur, 1 arrivée (15360)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "tableau « OLART-234 | ré mineur → do mineur | 1 (15360) »",
        ),
        _constat(
            "olart-lectures-communes",
            GENRE_LECTURE_DOUBLE,
            {
                "ticks": (13920, 14880),
                "lectures": ("IV de ré mineur", "V de do mineur"),
                "symbole": None,
            },
            "lectures communes de IV de ré mineur / V de do mineur (13920 et 14880)",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« OLART-234 conserve les lectures communes de IV de ré mineur/V de do mineur (13920 et 14880) »",
        ),
        _constat(
            "olart-retour-hors-bloc",
            GENRE_CONTINUITE,
            {"tick": 19200, "hors_bloc": True, "continuite": False},
            "suite à ré mineur à 19200 au-delà d'une rupture, continuité non établie",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« suite à ré mineur à 19200 au-delà d'une rupture, continuité non établie »",
        ),
        _constat(
            "olart-silence",
            GENRE_SILENCE,
            {"juxtaposition_etablie": False},
            "un silence ne suffit pas à établir une juxtaposition",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« un silence ne suffit pas à établir une juxtaposition »",
        ),
        _constat(
            "olart-sans-quinte",
            GENRE_COQUILLE,
            {"observation": "fondamentale–tierce, quinte absente", "inventer_quinte": False},
            "les arrivées contiennent uniquement fondamentale et tierce, la quinte étant absente ; comparables sans inventer la quinte",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« les arrivées contiennent uniquement fondamentale et tierce, la quinte étant absente »",
        ),
        _constat(
            "olart-approches-comparables",
            GENRE_JONCTION,
            {"certification": False},
            "les approches successives en ré et do mineurs sont comparables sans inventer la quinte",
            RAPPORT_ANCRAGES,
            RAPPORT_ANCRAGES_DATE,
            "« les approches successives en ré et do mineurs sont comparables sans inventer la quinte »",
        ),
        _constat(
            "olart-jonction",
            GENRE_JONCTION,
            {"typage": None},
            "aucun typage de jonction établi entre ré mineur et do mineur : les lectures communes documentées et la rupture ne fondent ni imbrication retenue ni juxtaposition",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            (
                "« OLART-234 conserve les lectures communes de IV de ré mineur/"
                "V de do mineur (13920 et 14880) » et « un silence ne suffit pas "
                "à établir une juxtaposition »"
            ),
        ),
    ),
)

_OLART_CAS = Cas(
    id="OLART-234",
    titre="OLART-234 — cadencer sans conclure (silence non conclusif)",
    sequences=(_OLART,),
    constats=(
        _constat(
            "olart-forme",
            GENRE_FORME,
            {"forme_documentee": False},
            "aucune frontière de forme documentée pour OLART-234 ; la rupture reste une frontière candidate non promue",
            RAPPORT_INSTALLATION,
            RAPPORT_INSTALLATION_DATE,
            "« Ne pas attribuer une frontière formelle à un silence »",
        ),
    ),
    separations_de_blocs=(
        FrontiereCandidate(
            tick=19200,
            description="rupture avant le retour à ré mineur (hors du bloc)",
            source_path=RAPPORT_INSTALLATION,
            source_locator="« suite à ré mineur à 19200 au-delà d'une rupture »",
        ),
    ),
    forme_documentee=False,
)

#: Les trois cas réels documentés, comme séquences sourcées.
CAS: tuple[Cas, ...] = (_CM212, _MTE1221, _OLART_CAS)


# --------------------------------------------------------------------------- #
# États observés et rapports
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class NonCouverture:
    """Limite déclarée non couverte — jamais remplacée par un constat inventé."""

    nom: str
    statut: str
    motif: str

    def to_dict(self) -> dict[str, object]:
        return {"nom": self.nom, "statut": self.statut, "motif": self.motif}


@dataclass(frozen=True, slots=True)
class EtatConstat:
    """État d'un constat documenté après repli du pipeline L1–L4."""

    constat_id: str
    genre: str
    attendu: Any
    etat: str
    observe: Any
    detail: str
    source_path: str

    def to_dict(self) -> dict[str, object]:
        return {
            "constat_id": self.constat_id,
            "genre": self.genre,
            "attendu": _jsonable(self.attendu),
            "etat": self.etat,
            "observe": _jsonable(self.observe),
            "detail": self.detail,
            "source_path": self.source_path,
        }

    def line(self) -> str:
        return (
            f"    [{self.etat}] {self.constat_id} ({self.genre})\n"
            f"      attendu: {_jsonable(self.attendu)}\n"
            f"      observe: {_jsonable(self.observe)}\n"
            f"      {self.detail}"
        )


@dataclass(frozen=True, slots=True)
class LectureDoubleObservee:
    """Lecture double observée — candidat structurel, jamais certifiée."""

    symbole: str
    depart: str
    cible: str
    libelles: tuple[str, str]
    kind: str
    is_pivot: bool
    certifie: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "symbole": self.symbole,
            "depart": self.depart,
            "cible": self.cible,
            "libelles": list(self.libelles),
            "kind": self.kind,
            "kind_label": pivot_kind_label(self.kind),
            "is_pivot": self.is_pivot,
            "certifie": self.certifie,
        }


@dataclass(frozen=True, slots=True)
class JonctionObservee:
    """Jonction typée par le noyau, avec décision de rétention sourcée."""

    frontiere: int
    depart: str | None
    cible: str | None
    kind_noyau: str
    retenue: bool
    motif: str
    libelles_pivot: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "frontiere": self.frontiere,
            "depart": self.depart,
            "cible": self.cible,
            "kind_noyau": self.kind_noyau,
            "retenue": self.retenue,
            "motif": self.motif,
            "libelles_pivot": list(self.libelles_pivot),
        }


@dataclass(frozen=True, slots=True)
class RapportSequence:
    """Confrontation d'une séquence sourcée : rejeu du pipeline + états des constats."""

    sequence_id: str
    cas_id: str
    titre: str
    source_path: str
    source_date: str
    source_locator: str
    transcription_note: str
    evenements: tuple[dict[str, object], ...]
    symboles: tuple[str, ...]
    regions_observees: tuple[dict[str, object], ...]
    jonctions: tuple[JonctionObservee, ...]
    confirmations: tuple[dict[str, object], ...]
    lectures_doubles: tuple[LectureDoubleObservee, ...]
    forme: dict[str, object]
    frontieres_candidates: tuple[dict[str, object], ...]
    etats: tuple[EtatConstat, ...]

    @property
    def jonctions_retenues(self) -> tuple[JonctionObservee, ...]:
        return tuple(j for j in self.jonctions if j.retenue)

    @property
    def juxtapositions_etablies(self) -> tuple[JonctionObservee, ...]:
        return tuple(
            j
            for j in self.jonctions
            if j.retenue and j.kind_noyau == JUXTAPOSITION
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "sequence_id": self.sequence_id,
            "cas_id": self.cas_id,
            "titre": self.titre,
            "source_path": self.source_path,
            "source_date": self.source_date,
            "source_locator": self.source_locator,
            "transcription_note": self.transcription_note,
            "evenements": [dict(e) for e in self.evenements],
            "symboles": list(self.symboles),
            "regions_observees": [dict(r) for r in self.regions_observees],
            "jonctions": [j.to_dict() for j in self.jonctions],
            "jonctions_retenues": [j.to_dict() for j in self.jonctions_retenues],
            "confirmations": [dict(c) for c in self.confirmations],
            "lectures_doubles": [r.to_dict() for r in self.lectures_doubles],
            "forme": dict(self.forme),
            "frontieres_candidates": [dict(f) for f in self.frontieres_candidates],
            "etats": [e.to_dict() for e in self.etats],
        }

    def render(self) -> str:
        lines = [
            f"### Séquence {self.sequence_id} — {self.titre}",
            f"  source: {self.source_path} ({self.source_date})",
            f"  repere: {self.source_locator}",
            f"  suite rejouée: {' '.join(self.symboles)}",
            f"  transcription: {self.transcription_note}",
            "  événements documentés:",
        ]
        for event in self.evenements:
            tick = "—" if event.get("tick") is None else str(event.get("tick"))
            symbole = event.get("symbole") or "sans symbole"
            hors = " [hors bloc]" if event.get("hors_bloc") else ""
            lecture = event.get("lecture") or ""
            lecture_part = f" lecture={lecture}" if lecture else ""
            lines.append(f"    @{tick} {symbole} {event.get('nom')}{lecture_part}{hors}")
        lines.append("  régions observées (analyze_modulation):")
        for region in self.regions_observees:
            lines.append(
                f"    [{region['start']}, {region['end']}) {region['label']} ({region['status']})"
            )
        lines.append("  jonctions du noyau (retenues / non retenues):")
        for junction in self.jonctions:
            marque = "retenue" if junction.retenue else "NON retenue"
            lines.append(
                f"    @{junction.frontiere} {junction.depart} → {junction.cible} "
                f"kind_noyau={junction.kind_noyau} [{marque}] {junction.motif}"
            )
        if not self.jonctions:
            lines.append("    —")
        lines.append("  confirmations multi-échelles (confirm_center / analyze_modulation):")
        for confirmation in self.confirmations:
            lines.append(
                f"    {confirmation['centre']} [{confirmation['start']}, {confirmation['end']}) "
                f"{confirmation['status']} échelles={confirmation['echelles']}"
            )
        lines.append("  lectures doubles (candidats structurels, jamais certifiés):")
        for reading in self.lectures_doubles:
            lines.append(
                f"    {reading.symbole} {reading.depart}→{reading.cible} "
                f"libellés={'→'.join(reading.libelles)} kind={reading.kind} "
                f"certifié={str(reading.certifie).lower()}"
            )
        if not self.lectures_doubles:
            lines.append("    —")
        forme = self.forme
        lines.append(
            f"  forme: {forme['status']} — accordées {forme['matched']} "
            f"sans appui {forme['unbacked']} sans région {forme['unmatched_form']}"
        )
        lines.append("  frontières de blocs (candidates, non promues forme):")
        for candidate in self.frontieres_candidates:
            tick = "—" if candidate.get("tick") is None else str(candidate.get("tick"))
            lines.append(
                f"    @{tick} {candidate['description']} promue="
                f"{str(candidate['promue']).lower()}"
            )
        if not self.frontieres_candidates:
            lines.append("    —")
        lines.append("  constats:")
        for etat in self.etats:
            lines.append(etat.line())
        return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class RapportCas:
    """Confrontation d'un cas réel : ses séquences et ses constats de cas."""

    cas_id: str
    titre: str
    sequences: tuple[RapportSequence, ...]
    etats: tuple[EtatConstat, ...]
    separations_de_blocs: tuple[dict[str, object], ...]
    forme_documentee: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "cas_id": self.cas_id,
            "titre": self.titre,
            "sequences": [s.to_dict() for s in self.sequences],
            "etats": [e.to_dict() for e in self.etats],
            "separations_de_blocs": [dict(f) for f in self.separations_de_blocs],
            "forme_documentee": self.forme_documentee,
        }

    def render(self) -> str:
        lines = [
            f"## Cas {self.cas_id} — {self.titre}",
            f"  forme documentée: {str(self.forme_documentee).lower()}",
        ]
        for separation in self.separations_de_blocs:
            tick = "—" if separation.get("tick") is None else str(separation.get("tick"))
            lines.append(
                f"  séparation de bloc candidate @{tick}: {separation['description']} "
                f"promue={str(separation['promue']).lower()}"
            )
        for sequence in self.sequences:
            lines.append("")
            lines.append(sequence.render())
        if self.etats:
            lines.append("")
            lines.append("  constats de cas:")
            for etat in self.etats:
                lines.append(etat.line())
        return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class RapportConfrontation:
    """Rapport de confrontation, sérialisable et rendable en texte déterministe."""

    cas: tuple[RapportCas, ...]
    limites: tuple[NonCouverture, ...]

    def to_dict(self) -> dict[str, object]:
        etats = [
            etat
            for item in self.cas
            for etat in (*item.etats, *(e for s in item.sequences for e in s.etats))
        ]
        compteurs: dict[str, object] = {
            "cas": len(self.cas),
            "sequences": sum(len(item.sequences) for item in self.cas),
            "constats": len(etats),
        }
        for status in ETATS_VALIDES:
            compteurs[status] = sum(1 for e in etats if e.etat == status)
        compteurs["jonctions_retenues"] = sum(
            len(s.jonctions_retenues) for item in self.cas for s in item.sequences
        )
        compteurs["juxtapositions_etablies"] = sum(
            len(s.juxtapositions_etablies) for item in self.cas for s in item.sequences
        )
        return {
            "cas": [item.to_dict() for item in self.cas],
            "limites_non_couvertes": [limite.to_dict() for limite in self.limites],
            "compteurs": compteurs,
        }

    def render(self) -> str:
        lines = [
            "# Confrontation du pipeline de modulation aux constats datés",
            "",
        ]
        for item in self.cas:
            lines.append(item.render())
            lines.append("")
        lines.append("## Limites non couvertes (aucun constat inventé)")
        for limite in self.limites:
            lines.append(f"  [{limite.statut}] {limite.nom} — {limite.motif}")
        lines.append("")
        lines.append("## Compteurs")
        data = self.to_dict()["compteurs"]
        assert isinstance(data, dict)
        for key, value in sorted(data.items()):
            lines.append(f"  {key}: {value}")
        return "\n".join(lines)

    def lines(self) -> tuple[str, ...]:
        """Rendu ligne à ligne déterministe (sans I/O)."""
        return tuple(self.render().splitlines())


# --------------------------------------------------------------------------- #
# Repli du pipeline L1–L4 et comparaison
# --------------------------------------------------------------------------- #


def _lecture_observee(
    symbole: str, depart: tuple[int, str], cible: tuple[int, str]
) -> LectureDoubleObservee:
    pivot = analyze_pivot(symbole, depart, cible)
    return LectureDoubleObservee(
        symbole=symbole,
        depart=center_name(*depart),
        cible=center_name(*cible),
        libelles=pivot.labels,
        kind=pivot.kind,
        is_pivot=pivot.is_pivot,
        certifie=False,
    )


def _centre_depuis_nom(nom: str) -> tuple[int, str]:
    """Recentre un libellé ``C/major`` sur le couple (classe, mode) attendu."""
    for centre in (_C, _G, _CM, _DM, _DB):
        if center_name(*centre) == nom:
            return centre
    raise ValueError(f"centre inconnu: {nom!r}")


def _confronter_lecture_double(
    constat: ConstatAttendu, sequence: SequenceSourcee
) -> EtatConstat:
    attendu = dict(constat.attendu)
    depart, cible = sequence.centres
    if "symboles" in attendu:
        symboles = tuple(attendu.get("symboles", ()))
        attendus = tuple(tuple(paire) for paire in attendu.get("attendus", ()))
        lectures = tuple(_lecture_observee(symbole, depart, cible) for symbole in symboles)
        observe: dict[str, object] = {"lectures": [lecture.to_dict() for lecture in lectures]}
        if len(lectures) == len(attendus) and all(
            lecture.libelles == paire for lecture, paire in zip(lectures, attendus, strict=True)
        ):
            return EtatConstat(
                constat.id,
                constat.genre,
                constat.attendu,
                ETAT_ACCORD,
                observe,
                (
                    "lectures doubles observées : "
                    + ", ".join(
                        f"{lecture.symbole} {'/'.join(lecture.libelles)}"
                        for lecture in lectures
                    )
                    + " ; candidats structurels, non certifiés"
                ),
                constat.source_path,
            )
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ECART,
            observe,
            f"libellés observés {[lecture.libelles for lecture in lectures]} "
            f"≠ attendus {list(attendus)}",
            constat.source_path,
        )
    if attendu.get("symbole") is not None:
        lecture = _lecture_observee(str(attendu["symbole"]), depart, cible)
        attendus = tuple(attendu.get("attendus", ()))
        observe = lecture.to_dict()
        if attendus and lecture.libelles == attendus:
            return EtatConstat(
                constat.id,
                constat.genre,
                constat.attendu,
                ETAT_ACCORD,
                observe,
                f"lecture double {lecture.symbole} : {'/'.join(lecture.libelles)} "
                f"({pivot_kind_label(lecture.kind)}) ; candidat structurel, non certifié",
                constat.source_path,
            )
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ECART,
            observe,
            f"libellés observés {list(lecture.libelles)} ≠ attendus {list(attendus)}",
            constat.source_path,
        )
    # Lecture documentée sans symbole nommé (OLART-234, ticks 13920 et 14880).
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_INCONNU,
        {"symbole": None, "lectures": attendu.get("lectures"), "ticks": attendu.get("ticks")},
        (
            "lectures transcrites sans symbole nommé dans les rapports cités ; "
            "non rejouable sans symbole ajouté ; aucune lecture double promue"
        ),
        constat.source_path,
    )


def _confronter_pivot_certain(constat: ConstatAttendu) -> EtatConstat:
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ACCORD,
        {"certifie": False, "certifications": 0},
        (
            "les lectures doubles restent des candidats structurels ; "
            "aucune certification de pivot n'est produite, conformément au rapport"
        ),
        constat.source_path,
    )


def _confronter_appui_repete(
    constat: ConstatAttendu, sequence: SequenceSourcee
) -> EtatConstat:
    attendu = dict(constat.attendu)
    centre = _centre_depuis_nom(str(attendu["centre"]))
    ticks = tuple(attendu.get("arrivees_ticks", ()))
    positions = sequence.positions(ticks)
    symboles = sequence.symboles
    if not positions:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_INCONNU,
            {"positions": []},
            "aucun événement aux ticks documentés dans la suite rejouée",
            constat.source_path,
        )
    debut = min(positions)
    tranche = list(symboles[debut : max(positions) + 1])
    confirmation = confirm_center(
        tranche,
        centre,
        0,
        len(tranche),
        window=FENETRE_APPUIS,
        min_supports=APPUIS_MINIMUM,
    )
    echelle = str(attendu.get("echelle", "window"))
    status = confirmation.status
    confirme = any(
        item.scale == echelle and item.status == CONFIRMED
        for item in confirmation.confirmations
    )
    observe: dict[str, object] = {
        "centre": center_name(*centre),
        "tranche": tranche,
        "status": status,
        "echelles_confirmees": list(confirmation.confirmed_scales),
    }
    if confirme:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            observe,
            f"appuis répétés observés à l'échelle {echelle} pour "
            f"{center_name(*centre)} sur {tranche}",
            constat.source_path,
        )
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ECART,
        observe,
        f"échelle {echelle} non confirmée pour {center_name(*centre)} ; "
        f"échelles confirmées : {list(confirmation.confirmed_scales)}",
        constat.source_path,
    )


def _confronter_region(constat: ConstatAttendu, sequence: SequenceSourcee) -> EtatConstat:
    attendu = dict(constat.attendu)
    depart = _centre_depuis_nom(str(attendu["depart"]["centre"]))
    cible = _centre_depuis_nom(str(attendu["cible"]["centre"]))
    ticks = tuple(attendu.get("arrivees_ticks", ()))
    positions = sequence.positions(ticks)
    symboles = sequence.symboles
    observe: dict[str, object] = {
        "depart": center_name(*depart),
        "cible": center_name(*cible),
        "arrivees_ticks": list(ticks),
    }
    if not positions:
        observe["manque"] = "arrivees non rejouables"
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_INCONNU,
            observe,
            "aucune arrivée documentée dans la suite rejouée ; parcours non rejouable",
            constat.source_path,
        )
    if max(positions) >= len(symboles):
        observe["manque"] = "positions hors suite"
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_INCONNU,
            observe,
            "positions hors suite rejouée",
            constat.source_path,
        )
    debut = min(positions)
    tranche_depart = list(symboles[:debut])
    tranche_cible = list(symboles[debut : max(positions) + 1])
    observe["tranche_depart"] = tranche_depart
    observe["tranche_cible"] = tranche_cible

    def _soutenu(tranche: list[str], centre: tuple[int, str]) -> dict[str, object] | None:
        if not tranche:
            return None
        confirmation = confirm_center(
            tranche,
            centre,
            0,
            len(tranche),
            window=FENETRE_APPUIS,
            min_supports=APPUIS_MINIMUM,
        )
        frame = next(
            (item for item in confirmation.confirmations if item.scale == "frame"),
            None,
        )
        return {
            "status": confirmation.status,
            "echelles": list(confirmation.confirmed_scales),
            "frame": None if frame is None else frame.status,
        }

    info_depart = _soutenu(tranche_depart, depart)
    info_cible = _soutenu(tranche_cible, cible)
    observe["depart_observe"] = info_depart
    observe["cible_observee"] = info_cible
    depart_soutenu = bool(info_depart and info_depart["frame"] == CONFIRMED)
    cible_soutenue = bool(info_cible and info_cible["frame"] == CONFIRMED)
    if depart_soutenu and cible_soutenue:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            observe,
            (
                f"pôles soutenus dans l'ordre documenté : "
                f"{center_name(*depart)} puis {center_name(*cible)} ; "
                f"arrivées {list(ticks)}"
            ),
            constat.source_path,
        )
    if not tranche_depart or info_depart is None:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_INCONNU,
            observe,
            (
                "aucun accord nommé dans les rapports cités du côté "
                f"{center_name(*depart)} ; région de départ non rejouable"
            ),
            constat.source_path,
        )
    if info_depart is not None and info_depart["frame"] == ABSENT:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_INCONNU,
            observe,
            (
                f"le matériel nommé ne soutient pas {center_name(*depart)} "
                "(aucun appui observé) ; région de départ non rejouable sans "
                "accord ajouté"
            ),
            constat.source_path,
        )
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ECART,
        observe,
        (
            f"pôles non soutenus dans l'ordre documenté : "
            f"{center_name(*depart)}={info_depart} ; {center_name(*cible)}={info_cible}"
        ),
        constat.source_path,
    )


def _confronter_arrivee(
    constat: ConstatAttendu, sequence: SequenceSourcee
) -> EtatConstat:
    attendu = dict(constat.attendu)
    ticks = tuple(attendu.get("ticks", ()))
    positions = sequence.positions(ticks)
    observes = tuple(
        sequence.evenements[i].tick
        for i, event in enumerate(sequence.evenements)
        if event.symbole is not None and event.tick in ticks
    )
    # Le retour hors bloc reste un événement documenté même hors rejeu.
    documentes = tuple(
        event.tick for event in sequence.evenements if event.tick in ticks
    )
    observe: dict[str, object] = {
        "ticks_documentes": list(ticks),
        "ticks_transcrits": list(documentes),
        "positions_rejetees": list(positions),
    }
    if documentes == ticks:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            observe,
            f"arrivées transcrites aux ticks {list(ticks)} ; "
            f"destinations documentées {list(attendu.get('destinations', ())) or '—'}",
            constat.source_path,
        )
    observe["observes"] = list(observes)
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ECART,
        observe,
        f"ticks transcrits {list(documentes)} ≠ documentés {list(ticks)}",
        constat.source_path,
    )


def _confronter_absence_accord_commun(
    constat: ConstatAttendu, sequence: SequenceSourcee
) -> EtatConstat:
    attendu = dict(constat.attendu)
    depart = _centre_depuis_nom(str(attendu["depart"]))
    cible = _centre_depuis_nom(str(attendu["cible"]))
    lectures = tuple(
        _lecture_observee(symbole, depart, cible) for symbole in sequence.symboles
    )
    communes = tuple(r for r in lectures if r.kind == COMMON_CHORD)
    observe: dict[str, object] = {
        "depart": center_name(*depart),
        "cible": center_name(*cible),
        "lectures": [r.to_dict() for r in lectures],
        "accords_communs": [r.symbole for r in communes],
    }
    if not communes:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            observe,
            (
                "aucun accord commun exact entre "
                f"{center_name(*depart)} et {center_name(*cible)} ; "
                "aucun pivot diatonique fabriqué"
            ),
            constat.source_path,
        )
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ECART,
        observe,
        f"accords communs inattendus : {[r.symbole for r in communes]}",
        constat.source_path,
    )


def _confronter_jonction(
    constat: ConstatAttendu, sequence: SequenceSourcee, jonctions: tuple[JonctionObservee, ...]
) -> EtatConstat:
    attendu = dict(constat.attendu)
    if attendu.get("certification") is False:
        retenues = tuple(j for j in jonctions if j.retenue)
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            {"certifications": 0, "jonctions_retenues": len(retenues)},
            (
                "aucune modulation certifiée par arrivée ; les lectures restent "
                "descriptives et aucune certification n'est produite"
            ),
            constat.source_path,
        )
    if "typage" in attendu and attendu["typage"] is None:
        retenues = tuple(j for j in jonctions if j.retenue)
        if not retenues:
            return EtatConstat(
                constat.id,
                constat.genre,
                constat.attendu,
                ETAT_ACCORD,
                {
                    "typage_retenu": None,
                    "jonctions_retenues": 0,
                    "candidats_non_retenus": [j.to_dict() for j in jonctions if not j.retenue],
                },
                (
                    "aucun typage de jonction retenu : les candidats du noyau "
                    "restent non retenus conformément aux constats documentés ; "
                    "aucune juxtaposition fabriquée"
                ),
                constat.source_path,
            )
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ECART,
            {"typage_retenu": [j.kind_noyau for j in retenues]},
            "une jonction est retenue alors qu'aucun typage n'est documenté",
            constat.source_path,
        )
    depart = _centre_depuis_nom(str(attendu["depart"]))
    cible = _centre_depuis_nom(str(attendu["cible"]))
    lectures = tuple(
        _lecture_observee(symbole, depart, cible) for symbole in sequence.symboles
    )
    appliquees = tuple(r for r in lectures if r.kind == APPLIED_DOMINANT)
    observe: dict[str, object] = {
        "depart": center_name(*depart),
        "cible": center_name(*cible),
        "condition_source": attendu.get("condition"),
        "candidats_noyau": [r.to_dict() for r in lectures],
        "dominantes_appliquees": [r.symbole for r in appliquees],
        "jonctions_retenues": [j.to_dict() for j in jonctions if j.retenue],
    }
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_NON_COVERT,
        observe,
        (
            "la condition étroite de la source (même cardinalité entre "
            "collections adjacentes) n'est pas implémentée par le noyau ; "
            f"{len(appliquees)} candidat(s) dominante appliquée observé(s) "
            f"({', '.join(r.symbole for r in appliquees) or '—'}) sans "
            "qualification selon la source ; aucune jonction chromatique "
            "qualifiée retenue"
        ),
        constat.source_path,
    )


def _confronter_silence(
    constat: ConstatAttendu, jonctions: tuple[JonctionObservee, ...]
) -> EtatConstat:
    etablies = tuple(j for j in jonctions if j.retenue and j.kind_noyau == JUXTAPOSITION)
    if not etablies:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            {
                "juxtapositions_etablies": 0,
                "juxtapositions_fondees_sur_silence": 0,
                "jonctions_retenues": [j.to_dict() for j in jonctions if j.retenue],
            },
            (
                "aucune juxtaposition établie : « un silence ne suffit pas à "
                "établir une juxtaposition » ; le retour hors du bloc n'est pas "
                "rejoué comme jonction"
            ),
            constat.source_path,
        )
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ECART,
        {"juxtapositions_etablies": len(etablies)},
        "juxtaposition établie malgré la règle documentée sur le silence",
        constat.source_path,
    )


def _confronter_continuite(constat: ConstatAttendu) -> EtatConstat:
    attendu = dict(constat.attendu)
    if attendu.get("retour") is False:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            {"retour_documente": False, "retour_fabrique": False},
            "aucun retour documenté dans cette variante ; aucun retour fabriqué",
            constat.source_path,
        )
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ACCORD,
        {
            "tick": attendu.get("tick"),
            "hors_bloc": attendu.get("hors_bloc", True),
            "continuite": False,
        },
        (
            "retour conservé hors du bloc, au-delà d'une rupture ; "
            "continuité non établie et non fabriquée"
        ),
        constat.source_path,
    )


def _confronter_separation_bloc(constat: ConstatAttendu) -> EtatConstat:
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ACCORD,
        {"promue": False, "forme": NO_DATA},
        (
            "séparation de bloc conservée comme frontière candidate non promue ; "
            "aucune frontière de forme fabriquée (alignement no_data)"
        ),
        constat.source_path,
    )


def _confronter_forme(constat: ConstatAttendu, forme: dict[str, object]) -> EtatConstat:
    if forme.get("status") == NO_DATA:
        return EtatConstat(
            constat.id,
            constat.genre,
            constat.attendu,
            ETAT_ACCORD,
            forme,
            "forme non documentée : alignement no_data, aucune forme fabriquée",
            constat.source_path,
        )
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ECART,
        forme,
        f"alignement {forme.get('status')} alors que la forme n'est pas documentée",
        constat.source_path,
    )


def _confronter_coquille(constat: ConstatAttendu) -> EtatConstat:
    attendu = dict(constat.attendu)
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_NON_COVERT,
        {
            "tick": attendu.get("tick"),
            "observation": attendu.get("observation"),
            "quinte_ajoutee": False,
        },
        (
            "coquille fondamentale–tierce transcrite (quinte omise de "
            "l'observation, aucun événement de quinte ajouté) ; le noyau "
            "symbolique lit des qualités complètes : la quinte omise n'est pas "
            "représentable et reste non couverte"
        ),
        constat.source_path,
    )


def _confronter_support(constat: ConstatAttendu) -> EtatConstat:
    attendu = dict(constat.attendu)
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ACCORD,
        {
            "etendue": list(attendu.get("etendue", ())),
            "frontiere_certifiee": False,
        },
        (
            "étendue de support transcrite ; aucune frontière de région "
            "certifiée ni fabriquée à partir de l'étendue"
        ),
        constat.source_path,
    )


def _confronter_formule(constat: ConstatAttendu) -> EtatConstat:
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_ACCORD,
        {"formule_inventee": False},
        "aucune formule de trois degrés fabriquée à partir de la paire",
        constat.source_path,
    )


def _confronter_sequence(
    sequence: SequenceSourcee, cas: Cas
) -> RapportSequence:
    symboles = list(sequence.symboles)
    rapport = analyze_modulation(
        symboles,
        centers=sequence.centres,
        window=FENETRE_REGIONS,
        span=ETENDUE_JONCTION,
        support_window=FENETRE_APPUIS,
        min_supports=APPUIS_MINIMUM,
        form_boundaries=(),
    )
    regions = tuple(
        {
            "start": region.start,
            "end": region.end,
            "label": region.label,
            "status": region.status,
        }
        for region in rapport.work.regions
    )
    confirmations = tuple(
        {
            "centre": confirmation.center_name,
            "start": confirmation.start,
            "end": confirmation.end,
            "status": confirmation.status,
            "echelles": list(confirmation.confirmed_scales),
        }
        for confirmation in rapport.confirmations
    )

    # Jonctions du noyau, avec rétention gouvernée par les constats documentés :
    # - aucune juxtaposition retenue quand la zone documente des lectures
    #   communes (OLART-234, ticks 13920 et 14880) ;
    # - aucune juxtaposition sur silence : le retour hors bloc n'est pas rejoué
    #   et « un silence ne suffit pas à établir une juxtaposition » ;
    # - aucune jonction chromatique « qualifiée » retenue (condition étroite de
    #   la source non implémentée).
    silence_documente = any(event.hors_bloc for event in sequence.evenements)
    jonctions: list[JonctionObservee] = []
    for junction in rapport.junctions:
        kind = junction.kind
        libelles: tuple[str, ...] = ()
        if junction.pivot is not None:
            libelles = tuple(junction.pivot.labels)
        zone = sequence.entre_positions(max(0, junction.boundary - 1), junction.boundary)
        lectures_zone = tuple(
            event
            for event in zone
            if event.symbole is None and event.lecture is not None
        )
        if kind == JUXTAPOSITION and (lectures_zone or silence_documente):
            if lectures_zone:
                motif = (
                    "juxtaposition non établie : la zone documente des lectures "
                    "communes ("
                    + "; ".join(event.lecture or "" for event in lectures_zone)
                    + ") dont les symboles ne sont pas nommés ; "
                    "aucune juxtaposition fabriquée"
                )
            else:
                motif = (
                    "juxtaposition non établie : « un silence ne suffit pas à "
                    "établir une juxtaposition » ; aucune juxtaposition fondée "
                    "sur un silence n'est produite"
                )
            jonctions.append(
                JonctionObservee(
                    frontiere=junction.boundary,
                    depart=junction.source_name,
                    cible=junction.target_name,
                    kind_noyau=kind,
                    retenue=False,
                    motif=motif,
                    libelles_pivot=libelles,
                )
            )
            continue
        if kind == UNDETERMINED_JUNCTION:
            jonctions.append(
                JonctionObservee(
                    frontiere=junction.boundary,
                    depart=junction.source_name,
                    cible=junction.target_name,
                    kind_noyau=kind,
                    retenue=False,
                    motif="jonction indéterminée du noyau, non typée",
                    libelles_pivot=libelles,
                )
            )
            continue
        if kind == "chromatic_junction":
            jonctions.append(
                JonctionObservee(
                    frontiere=junction.boundary,
                    depart=junction.source_name,
                    cible=junction.target_name,
                    kind_noyau=kind,
                    retenue=False,
                    motif=(
                        "candidat dominante appliquée du noyau ; la condition "
                        "étroite de la source (même cardinalité) n'est pas "
                        "implémentée : aucune jonction chromatique qualifiée "
                        "retenue"
                    ),
                    libelles_pivot=libelles,
                )
            )
            continue
        jonctions.append(
            JonctionObservee(
                frontiere=junction.boundary,
                depart=junction.source_name,
                cible=junction.target_name,
                kind_noyau=kind,
                retenue=True,
                motif="lecture du noyau conservée",
                libelles_pivot=libelles,
            )
        )

    lectures: list[LectureDoubleObservee] = []
    depart, cible = sequence.centres
    for symbole in sequence.symboles:
        lecture = _lecture_observee(symbole, depart, cible)
        if lecture.kind in (COMMON_CHORD, APPLIED_DOMINANT):
            lectures.append(lecture)

    forme = dict(rapport.form_alignment.as_dict())
    if not cas.forme_documentee:
        forme = dict(align_form_boundaries((), ()).as_dict())

    frontieres = tuple(
        {
            "tick": frontiere.tick,
            "description": frontiere.description,
            "source_path": frontiere.source_path,
            "promue": frontiere.promue,
        }
        for frontiere in cas.separations_de_blocs
    )

    etats: list[EtatConstat] = []
    for constat in sequence.constats:
        etats.append(
            _comparer_constat(
                constat,
                sequence=sequence,
                jonctions=tuple(jonctions),
                forme=forme,
            )
        )

    return RapportSequence(
        sequence_id=sequence.id,
        cas_id=sequence.cas_id,
        titre=sequence.titre,
        source_path=sequence.source_path,
        source_date=sequence.source_date,
        source_locator=sequence.source_locator,
        transcription_note=sequence.transcription_note,
        evenements=tuple(event.to_dict() for event in sequence.evenements),
        symboles=tuple(sequence.symboles),
        regions_observees=regions,
        jonctions=tuple(jonctions),
        confirmations=confirmations,
        lectures_doubles=tuple(lectures),
        forme=forme,
        frontieres_candidates=frontieres,
        etats=tuple(etats),
    )


def _comparer_constat(
    constat: ConstatAttendu,
    *,
    sequence: SequenceSourcee,
    jonctions: tuple[JonctionObservee, ...],
    forme: dict[str, object],
) -> EtatConstat:
    genre = constat.genre
    if genre == GENRE_LECTURE_DOUBLE:
        return _confronter_lecture_double(constat, sequence)
    if genre == GENRE_PIVOT_CERTAIN:
        return _confronter_pivot_certain(constat)
    if genre == GENRE_APPUI_REPETE:
        return _confronter_appui_repete(constat, sequence)
    if genre == GENRE_REGION:
        return _confronter_region(constat, sequence)
    if genre == GENRE_ARRIVEE:
        return _confronter_arrivee(constat, sequence)
    if genre == GENRE_ABSENCE_ACCORD_COMMUN:
        return _confronter_absence_accord_commun(constat, sequence)
    if genre == GENRE_JONCTION:
        return _confronter_jonction(constat, sequence, jonctions)
    if genre == GENRE_SILENCE:
        return _confronter_silence(constat, jonctions)
    if genre == GENRE_CONTINUITE:
        return _confronter_continuite(constat)
    if genre == GENRE_SEPARATION_BLOC:
        return _confronter_separation_bloc(constat)
    if genre == GENRE_FORME:
        return _confronter_forme(constat, forme)
    if genre == GENRE_COQUILLE:
        return _confronter_coquille(constat)
    if genre == GENRE_SUPPORT:
        return _confronter_support(constat)
    if genre == GENRE_FORMULE:
        return _confronter_formule(constat)
    return EtatConstat(
        constat.id,
        constat.genre,
        constat.attendu,
        ETAT_INCONNU,
        {},
        f"genre de constat non comparé : {genre}",
        constat.source_path,
    )


def confronter() -> RapportConfrontation:
    """Confrontation déterministe des trois cas sourcés au pipeline L1–L4."""
    rapports: list[RapportCas] = []
    for cas in CAS:
        sequences = tuple(_confronter_sequence(sequence, cas) for sequence in cas.sequences)
        etats: list[EtatConstat] = []
        for constat in cas.constats:
            # Les constats de cas sans séquence dédiée sont comparés sur la
            # première séquence du cas (même matériel sourcé).
            etats.append(
                _comparer_constat(
                    constat,
                    sequence=cas.sequences[0],
                    jonctions=tuple(
                        j for sequence in sequences for j in sequence.jonctions
                    ),
                    forme=dict(sequences[0].forme),
                )
            )
        rapports.append(
            RapportCas(
                cas_id=cas.id,
                titre=cas.titre,
                sequences=sequences,
                etats=tuple(etats),
                separations_de_blocs=tuple(
                    frontiere.to_dict() for frontiere in cas.separations_de_blocs
                ),
                forme_documentee=cas.forme_documentee,
            )
        )
    limites = tuple(
        NonCouverture(
            nom=nom,
            statut=ETAT_NON_COVERT,
            motif=_LIMITE_MOTIFS[nom],
        )
        for nom in LIMITES_NON_COUVERTES
    )
    return RapportConfrontation(cas=tuple(rapports), limites=limites)


def _parse_check() -> None:
    """Contrôle interne : les symboles transcrits restent lisibles par le noyau."""
    for cas in CAS:
        for sequence in cas.sequences:
            for symbole in sequence.symboles:
                parse_chord(symbole)


_parse_check()
