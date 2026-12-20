"""Confrontation du noyau de lecture aux references historiques — chantier 01.

Rejoue **uniquement** le noyau existant (`lire`, `lire_avec_alternatives`,
`analyze_sequence`, `four_voice_layout`) sur des extraits transcrits et
compare la lecture obtenue aux **constats attendus**, tels qu'ecrits dans
les sources declarees. Les genres de disposition quatre voix, de doublures
par role et de tessiture SATB declaree sont rejoues par `four_voice_layout`
sur les memes extraits transcrits, sans nouvel extrait invente. Les genres
de conduite par roles et de paralleles identite vs glouton sont rejoues par
`role_voice_leading` sur les sequences des memes extraits ; a defaut de
repere de source enonçant l'attendu, l'observe est expose sans attendu
fabrique et un parallele glouton-seul n'est jamais promu parallele reel.

Regles :

- chaque extrait transcrit porte sa **provenance** (chemin source du depot +
  repere dans le document) et ses constats attendus ;
- une source inaccessible est declaree **UNKNOWN**, sans extrait substitue ni
  lecture fabriquee ;
- chaque constat recoit un etat **accord**, **ecart** ou **indetermine**
  accompagne de la lecture observee du noyau ;
- une **ambiguite** du noyau (candidats multiples ex aequo) reste exposee
  comme **indetermine**, jamais tranchee silencieusement pour faire
  coincider l'attendu ;
- aucun I/O a l'execution : les extraits sont transcrits ici avec source et
  repere. Aucune regle musicale nouvelle n'est introduite.

Le rapport est serialisable (`to_dict`) et rendable en texte (`render`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from .four_voice import ROLE_RANGES, FourVoiceLayout, four_voice_layout
from .models import Sonority
from .reading import Lecture, lire, lire_avec_alternatives
from .sequence import SequenceAnalysis, analyze_sequence
from .voice_leading import RoleLeading, role_voice_leading

# --------------------------------------------------------------------------- #
# Vocabulaire de confrontation
# --------------------------------------------------------------------------- #

SOURCE_TRANSCRITE = "transcrite"
SOURCE_UNKNOWN = "UNKNOWN"

ETAT_ACCORD = "accord"
ETAT_ECART = "ecart"
ETAT_INDETERMINE = "indetermine"

GENRE_COQUILLE = "coquille_quinte_omise"
GENRE_SANS_FONDAMENTALE = "sans_fondamentale"
GENRE_BASSE = "basse_observee"
GENRE_FONDAMENTALE = "fondamentale_qualite"
GENRE_CHAINE = "chaine_renversements"
GENRE_MOUVEMENT = "mouvement_basse"
GENRE_DISPOSITION = "disposition_quatre_voix"
GENRE_DOUBLURES = "doublures_par_role"
GENRE_TESSITURE = "tessiture_satb_declaree"
GENRE_CONDUITE = "conduite_par_roles"
GENRE_PARALLELES = "paralleles_identite_vs_glouton"

#: attendu absent : le genre expose l'observe sans fabriquer d'attendu
ATTENDU_ABSENT = "absent_oserve_sans_attendu"

_TOLERANCE = 1e-9
_FIFTH_INTERVALS = frozenset({6, 7, 8})


def _figure_label(figure: str) -> str:
    """Figure normalisee : '' devient 'fondamentale'."""
    return figure if figure else "fondamentale"


# --------------------------------------------------------------------------- #
# Constats attendus et extraits transcrits
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ConstatAttendu:
    """Constat ecrit dans la source, avant tout repli du noyau."""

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
class Extrait:
    """Extrait musical transcrit, avec provenance declaree."""

    id: str
    titre: str
    source_path: str
    source_locator: str
    source_status: str
    keys: tuple[tuple[int, ...], ...] | None
    transcription_note: str
    constats: tuple[ConstatAttendu, ...]

    @property
    def transcrit(self) -> bool:
        return self.source_status == SOURCE_TRANSCRITE and self.keys is not None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "titre": self.titre,
            "source_path": self.source_path,
            "source_locator": self.source_locator,
            "source_status": self.source_status,
            "keys": [list(k) for k in self.keys] if self.keys is not None else None,
            "transcription_note": self.transcription_note,
            "constats": [c.to_dict() for c in self.constats],
        }


def _jsonable(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


# --------------------------------------------------------------------------- #
# Table des extraits — transcriptions verifiees, rien d'invente
# --------------------------------------------------------------------------- #

EXTRAITS: tuple[Extrait, ...] = (
    Extrait(
        id="jazz-g13-grille",
        titre="Voicing G13, coquille a quinte omise, basse sol observee",
        source_path="analysis/examples/jazz-voicings-execution.md",
        source_locator=(
            "§ Résultats et contre-exemples — « AR-201/grille : aux ticks 1920 "
            "et 9600, les clés actives [43, 53, 59, 64] soutiennent G7 avec "
            "treizième, quinte omise »"
        ),
        source_status=SOURCE_TRANSCRITE,
        keys=((43, 53, 59, 64),),
        transcription_note=(
            "Clés actives transcrites littéralement depuis le rapport H01 ; "
            "corroboration docs/courses/berklee/AR-201.md § « Comparateur MIDI "
            "— même grille, autres rôles » : couche tenue fa3–si3–mi4 "
            "(53, 59, 64) = septième mineure, tierce, treizième, « le sol de "
            "la basse les situe » (43). Quinte ré (50) non observée."
        ),
        constats=(
            ConstatAttendu(
                id="g13-coquille-quinte-omise",
                genre=GENRE_COQUILLE,
                attendu=True,
                description=(
                    "G7 avec treizième, quinte omise : la coquille "
                    "(fondamentale sol, tierce si, septième fa) est présente "
                    "et la quinte ré n'est pas dans la sonorité."
                ),
            ),
            ConstatAttendu(
                id="g13-basse-observee",
                genre=GENRE_BASSE,
                attendu=7,
                description="Basse observée = touche 43 (sol, classe 7).",
            ),
            ConstatAttendu(
                id="g13-fondamentale",
                genre=GENRE_FONDAMENTALE,
                attendu=(7, "dom7"),
                description="Lecture de référence du rapport : G7 (fondamentale sol, qualité dom7).",
            ),
            ConstatAttendu(
                id="g13-disposition-quatre-voix",
                genre=GENRE_DISPOSITION,
                attendu=(
                    "quatre_voix",
                    (
                        ("basse", 43, "fondamentale"),
                        ("tenor", 53, "septieme"),
                        ("alto", 59, "tierce"),
                        ("soprano", 64, "extension"),
                    ),
                    (),
                    (),
                ),
                description=(
                    "Source analysis/examples/jazz-voicings-execution.md "
                    "§ Résultats et contre-exemples : clés actives "
                    "[43, 53, 59, 64] ; avec l'attribution basse-tenor-alto-"
                    "soprano du grave vers l'aigu (analysis/anamu/sonority/"
                    "four_voice.py, ROLE_ORDER), basse 43 fondamentale "
                    "(sol de la basse, cf. docs/courses/berklee/AR-201.md), "
                    "tenor 53 septième, alto 59 tierce, soprano 64 extension "
                    "(treizième), sans rôle manquant ni touche excédentaire."
                ),
            ),
            ConstatAttendu(
                id="g13-doublures-par-role",
                genre=GENRE_DOUBLURES,
                attendu=(),
                description=(
                    "Source analysis/examples/jazz-voicings-execution.md "
                    "§ Résultats et contre-exemples ([43, 53, 59, 64]) et "
                    "docs/courses/berklee/AR-201.md § Comparateur MIDI "
                    "(sol 43, couche fa3-si3-mi4 = 53, 59, 64) : quatre "
                    "classes distinctes sol, fa, si, mi ; aucun membre "
                    "porté par deux rôles."
                ),
            ),
            ConstatAttendu(
                id="g13-tessiture-satb-declaree",
                genre=GENRE_TESSITURE,
                attendu=(
                    ("basse", True),
                    ("tenor", True),
                    ("alto", True),
                    ("soprano", True),
                ),
                description=(
                    "Touches transcrites [43, 53, 59, 64] (source "
                    "analysis/examples/jazz-voicings-execution.md "
                    "§ Résultats et contre-exemples) confrontées par rôle "
                    "basse/tenor/alto/soprano aux bornes SATB déclarées de "
                    "analysis/anamu/harmony/voices.py : basse (40, 57), "
                    "tenor (48, 62), alto (55, 69), soprano (60, 79) ; "
                    "chaque touche est dans la borne déclarée de son rôle."
                ),
            ),
        ),
    ),
    Extrait(
        id="jazz-c-sans-quinte",
        titre="Arrivée do–mi sans quinte (coquille, quinte omise)",
        source_path="docs/courses/berklee/HR-211.md",
        source_locator=(
            "§ Atelier sonore — « Substituer la dominante, conserver deux "
            "notes-guides » : « La même arrivée C3–E3–C4–E4, sans quinte » "
            "(fin de la variante A, mesure 8 ; variante B, mesure 17)"
        ),
        source_status=SOURCE_TRANSCRITE,
        keys=((48, 52, 60, 64),),
        transcription_note=(
            "Arrivée transcrite telle qu'écrite dans la source (C3, E3, C4, "
            "E4). La quinte sol (55/67) n'est pas dans la sonorité ; le "
            "contexte harmonique de la source nomme l'arrivée « C »."
        ),
        constats=(
            ConstatAttendu(
                id="c-coquille-quinte-omise",
                genre=GENRE_COQUILLE,
                attendu=True,
                description=(
                    "Arrivée « C sans quinte » : coquille fondamentale–tierce "
                    "présente, quinte absente de la sonorité."
                ),
            ),
            ConstatAttendu(
                id="c-basse-observee",
                genre=GENRE_BASSE,
                attendu=0,
                description="Basse observée = touche 48 (do, classe 0).",
            ),
            ConstatAttendu(
                id="c-fondamentale",
                genre=GENRE_FONDAMENTALE,
                attendu=(0, "maj"),
                description=(
                    "La source nomme l'arrivée « C » (do majeur sans quinte). "
                    "Le contenu do–mi seul n'exclut pas une lecture augmentée."
                ),
            ),
            ConstatAttendu(
                id="c-disposition-quatre-voix",
                genre=GENRE_DISPOSITION,
                attendu=(
                    "quatre_voix",
                    (
                        ("basse", 48, "fondamentale"),
                        ("tenor", 52, "tierce"),
                        ("alto", 60, "fondamentale"),
                        ("soprano", 64, "tierce"),
                    ),
                    (),
                    (),
                ),
                description=(
                    "Source docs/courses/berklee/HR-211.md § Atelier sonore : "
                    "« La même arrivée C3–E3–C4–E4, sans quinte » ; quatre "
                    "touches transcrites 48, 52, 60, 64 attribuées "
                    "basse-tenor-alto-soprano du grave vers l'aigu "
                    "(analysis/anamu/sonority/four_voice.py, ROLE_ORDER) : "
                    "basse 48 fondamentale, tenor 52 tierce, alto 60 "
                    "fondamentale, soprano 64 tierce (arrivée « C » de la "
                    "source), sans rôle manquant ni touche excédentaire."
                ),
            ),
            ConstatAttendu(
                id="c-doublures-par-role",
                genre=GENRE_DOUBLURES,
                attendu=(
                    ("fondamentale", 0, ("basse", "alto")),
                    ("tierce", 4, ("tenor", "soprano")),
                ),
                description=(
                    "Source docs/courses/berklee/HR-211.md § Atelier sonore : "
                    "C3–E3–C4–E4 — do porté par basse (48) et alto (60), mi "
                    "porté par tenor (52) et soprano (64), dans "
                    "l'attribution du grave vers l'aigu du four_voice.py : "
                    "doublure fondamentale (classe 0, basse et alto) et "
                    "doublure tierce (classe 4, tenor et soprano)."
                ),
            ),
            ConstatAttendu(
                id="c-tessiture-satb-declaree",
                genre=GENRE_TESSITURE,
                attendu=(
                    ("basse", True),
                    ("tenor", True),
                    ("alto", True),
                    ("soprano", True),
                ),
                description=(
                    "Touches transcrites [48, 52, 60, 64] (source "
                    "docs/courses/berklee/HR-211.md § Atelier sonore, "
                    "arrivée C3–E3–C4–E4) confrontées par rôle "
                    "basse/tenor/alto/soprano aux bornes SATB déclarées de "
                    "analysis/anamu/harmony/voices.py : basse (40, 57), "
                    "tenor (48, 62), alto (55, 69), soprano (60, 79) ; "
                    "chaque touche est dans la borne déclarée de son rôle."
                ),
            ),
        ),
    ),
    Extrait(
        id="jazz-couche-guides-rootless",
        titre="Couche d'accord sans fondamentale (notes-guides de G13)",
        source_path="docs/courses/berklee/AR-201.md",
        source_locator=(
            "§ Comparateur MIDI — même grille, autres rôles : « Sur G13 "
            "(m. 2 et 6), la couche tenue fa3–si3–mi4 représente la septième "
            "mineure, la tierce et la treizième. Le sol de la basse les situe. »"
        ),
        source_status=SOURCE_TRANSCRITE,
        keys=((53, 59, 64),),
        transcription_note=(
            "Couche tenue isolée : fa3–si3–mi4 (53, 59, 64) = septième, "
            "tierce, treizième. La fondamentale sol est portée par la basse "
            "indépendante et n'est pas dans la couche d'accord. Corroboration "
            "analysis/examples/jazz-voicings-execution.md (classes-guides 5 "
            "et 11) et docs/courses/berklee/HR-211.md (« Les notes-guides 59 "
            "et 65 restent aux mêmes registres »)."
        ),
        constats=(
            ConstatAttendu(
                id="guides-sans-fondamentale",
                genre=GENRE_SANS_FONDAMENTALE,
                attendu=True,
                description=(
                    "Accord sans fondamentale : la couche fa3–si3–mi4 ne "
                    "contient pas la fondamentale sol (43), portée par la basse."
                ),
            ),
            ConstatAttendu(
                id="guides-fondamentale",
                genre=GENRE_FONDAMENTALE,
                attendu=(7, "dom7"),
                description=(
                    "La source situe la couche sur G13 (fondamentale sol, "
                    "qualité dom7) ; le triton fa–si est partagé avec d'autres "
                    "lectures, la couche seule ne fixe pas la fondamentale."
                ),
            ),
            ConstatAttendu(
                id="guides-disposition-voix-manquante",
                genre=GENRE_DISPOSITION,
                attendu=(
                    "voix_manquantes",
                    (
                        ("basse", 53, "septieme"),
                        ("tenor", 59, "tierce"),
                        ("alto", 64, "extension"),
                    ),
                    ("soprano",),
                    (),
                ),
                description=(
                    "Source docs/courses/berklee/AR-201.md § Comparateur MIDI : "
                    "« la couche tenue fa3–si3–mi4 représente la septième "
                    "mineure, la tierce et la treizième » (53, 59, 64) ; trois "
                    "touches de la couche enregistrée attribuées "
                    "basse-tenor-alto du grave vers l'aigu "
                    "(analysis/anamu/sonority/four_voice.py, ROLE_ORDER) : "
                    "basse 53 septième, tenor 59 tierce, alto 64 extension "
                    "(treizième), rôle soprano manquant nommé, aucune touche "
                    "excédentaire. La basse sol indépendante citée par la "
                    "source n'est pas une touche de cette couche."
                ),
            ),
            ConstatAttendu(
                id="guides-doublures-par-role",
                genre=GENRE_DOUBLURES,
                attendu=(),
                description=(
                    "Source docs/courses/berklee/AR-201.md § Comparateur MIDI : "
                    "fa3 (53), si3 (59), mi4 (64), trois classes distinctes "
                    "dans la couche transcrite ; aucun membre porté par deux "
                    "rôles, quelle que soit la lecture ex aequo."
                ),
            ),
            ConstatAttendu(
                id="guides-tessiture-satb-declaree",
                genre=GENRE_TESSITURE,
                attendu=(
                    ("basse", True),
                    ("tenor", True),
                    ("alto", True),
                ),
                description=(
                    "Touches transcrites de la couche [53, 59, 64] (source "
                    "docs/courses/berklee/AR-201.md § Comparateur MIDI) "
                    "confrontées par rôle présent basse/tenor/alto aux "
                    "bornes SATB déclarées de analysis/anamu/harmony/"
                    "voices.py : basse (40, 57), tenor (48, 62), alto "
                    "(55, 69) ; le rôle soprano, absent de la couche "
                    "(rôle manquant), n'est pas évalué."
                ),
            ),
        ),
    ),
    Extrait(
        id="bach-bwv846-m1-4",
        titre="Bach, prélude BWV 846, m. 1–4 : chaîne de renversements et basse",
        source_path="docs/courses/berklee/CM-211.md",
        source_locator=(
            "§ Cas vérifié sur partition — Bach, prélude BWV 846, m. 1–4 "
            "(13 novembre 2026), tableau « Basse et collection par mesure » "
            "et lecture I – ii⁴₂ – V⁶₅ – I"
        ),
        source_status=SOURCE_TRANSCRITE,
        keys=(
            (48, 52, 55),
            (48, 50, 53, 57),
            (47, 50, 53, 55),
            (48, 52, 55),
        ),
        transcription_note=(
            "Basse et collections transcrites du tableau : m.1 do / do–mi–sol ; "
            "m.2 do / ré–fa–la–do ; m.3 si / sol–si–ré–fa ; m.4 do / do–mi–sol. "
            "La source ne donne pas les octaves : les classes sont placées "
            "dans un registre neutre (basse do3 = 48, si2 = 47) afin de "
            "conserver les basses déclarées. Cette convention de registre est "
            "un choix de transcription, pas une observation de la partition."
        ),
        constats=(
            ConstatAttendu(
                id="bwv846-chaine-renversements",
                genre=GENRE_CHAINE,
                attendu=("fondamentale", "4/2", "6/5", "fondamentale"),
                description=(
                    "Chaîne de renversements lue dans la source : I "
                    "(fondamentale), ii⁴₂ (4/2), V⁶₅ (6/5), I (fondamentale)."
                ),
            ),
            ConstatAttendu(
                id="bwv846-mouvement-basse",
                genre=GENRE_MOUVEMENT,
                attendu=(0, 0, 11, 0),
                description=(
                    "Mouvement de basse observé dans la source : do, do, si, do "
                    "(classes 0, 0, 11, 0)."
                ),
            ),
            ConstatAttendu(
                id="bwv846-conduite-par-roles",
                genre=GENRE_CONDUITE,
                attendu=(
                    (0, 1, "basse", 48, 48, 0),
                    (2, 3, "basse", 47, 48, 1),
                ),
                description=(
                    "Source docs/courses/berklee/CM-211.md § Cas vérifié sur "
                    "partition : m.2 « basse maintenue » (do 48 -> do 48 entre "
                    "m.1 et m.2) et « à m.3–4, la réduction fait entendre ou "
                    "lire si → do au grave » (basse 47 -> 48 entre m.3 et "
                    "m.4) ; les roles sont attribues basse-tenor-alto-"
                    "soprano du grave vers l'aigu (analysis/anamu/sonority/"
                    "four_voice.py, ROLE_ORDER). Seuls les mouvements par "
                    "role enonces par la source sont attendus ; la soprano "
                    "absente aux pas 1 (m.1, 3 touches) et 4 (m.4, 3 touches) "
                    "est exposee manquante, sans move fabrique. La forme "
                    "textuelle CM-211 § Q3 (« relever notes communes, "
                    "mouvements contraire/oblique/parallèle ») ne fournit pas "
                    "de liste fermee de mouvements attendus pour m.1-4 : tous "
                    "les moves, tons communs par role, roles manquants et "
                    "touches excedentaires observes sont exposes en plus de "
                    "ces deux mouvements attendus."
                ),
            ),
            ConstatAttendu(
                id="bwv846-paralleles-identite-vs-glouton",
                genre=GENRE_PARALLELES,
                attendu=ATTENDU_ABSENT,
                description=(
                    "Aucun repere dans docs/courses/berklee/CM-211.md "
                    "n'enonce de parallele de quintes/octaves attendu pour "
                    "BWV 846 m.1-4 (ni presence, ni absence) : le genre "
                    "expose les evenements de paralleles observes "
                    "(identite vs glouton-seul, par transition) sans "
                    "fabriquer d'attendu ; un parallele glouton-seul n'est "
                    "jamais promu parallele reel d'identite."
                ),
            ),
        ),
    ),
    Extrait(
        id="bach-corpus-indisponible",
        titre="Extrait Bach dans corpus/ — source sans matière correspondante",
        source_path="corpus/",
        source_locator=(
            "Recherche d'un extrait Bach (chaîne de renversements et "
            "mouvement de basse) dans corpus/ sur origin/main"
        ),
        source_status=SOURCE_UNKNOWN,
        keys=None,
        transcription_note=(
            "UNKNOWN : corpus/ sur origin/main contient l'opéra Haendel "
            "(corpus/opera) et le corpus pop, sans extrait Bach ni partition "
            "ni transcription correspondante. Aucun extrait substitué, aucune "
            "hauteur fabriquée. L'extrait Bach utile est ailleurs "
            "(bach-bwv846-m1-4, source docs/courses/berklee/CM-211.md) et "
            "n'est pas substitué à cette entrée."
        ),
        constats=(
            ConstatAttendu(
                id="corpus-chaine-renversements",
                genre=GENRE_CHAINE,
                attendu=("fondamentale", "4/2", "6/5", "fondamentale"),
                description=(
                    "Constat déclaré pour comparaison : chaîne de renversements. "
                    "Sans extrait transcrit, le noyau n'est pas rejoué."
                ),
            ),
            ConstatAttendu(
                id="corpus-mouvement-basse",
                genre=GENRE_MOUVEMENT,
                attendu=(0, 0, 11, 0),
                description=(
                    "Constat déclaré pour comparaison : mouvement de basse. "
                    "Sans extrait transcrit, le noyau n'est pas rejoué."
                ),
            ),
        ),
    ),
)


# --------------------------------------------------------------------------- #
# Etats observes et rapport
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class EtatConstat:
    """Etat d'un constat attendu apres repli du noyau."""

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
class RapportExtrait:
    """Confrontation d'un extrait : lectures du noyau + etats des constats."""

    extrait_id: str
    titre: str
    source_path: str
    source_locator: str
    source_status: str
    transcription_note: str
    lectures_observees: tuple[dict[str, object], ...]
    candidats_exposes: tuple[dict[str, object], ...]
    sequence_observee: dict[str, object] | None
    etats: tuple[EtatConstat, ...]
    conduite_observee: tuple[dict[str, object], ...] = ()
    parallels_observe: tuple[dict[str, object], ...] = ()

    @property
    def ambigue(self) -> bool:
        return bool(self.candidats_exposes) or any(
            e.etat == ETAT_INDETERMINE for e in self.etats
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "extrait_id": self.extrait_id,
            "titre": self.titre,
            "source_path": self.source_path,
            "source_locator": self.source_locator,
            "source_status": self.source_status,
            "transcription_note": self.transcription_note,
            "lectures_observees": [dict(item) for item in self.lectures_observees],
            "candidats_exposes": [dict(item) for item in self.candidats_exposes],
            "sequence_observee": (
                dict(self.sequence_observee) if self.sequence_observee is not None else None
            ),
            "conduite_observee": [dict(item) for item in self.conduite_observee],
            "parallels_observe": [dict(item) for item in self.parallels_observe],
            "etats": [e.to_dict() for e in self.etats],
        }

    def render(self) -> str:
        lines = [
            f"## Extrait {self.extrait_id} — {self.titre}",
            f"  source: {self.source_path}",
            f"  repere: {self.source_locator}",
            f"  statut source: {self.source_status}",
        ]
        if self.transcription_note:
            lines.append(f"  transcription: {self.transcription_note}")
        if self.lectures_observees:
            lines.append("  lectures observees du noyau:")
            for item in self.lectures_observees:
                lines.append(
                    "    - root={root} {quality} figure={figure_label} kind={kind}"
                    " rootless={rootless} bass={bass_pc}".format(**item)
                )
        if self.candidats_exposes:
            lines.append("  candidats multiples exposes (jamais tranches):")
            for item in self.candidats_exposes:
                lines.append(
                    "    - root={root} {quality} figure={figure_label} score={score}".format(**item)
                )
        if self.sequence_observee is not None:
            lines.append("  sequence observee (analyze_sequence):")
            seq = self.sequence_observee
            lines.append(f"    figures: {seq['figure_pattern']}")
            lines.append(f"    basses: {seq['bass_pcs']}")
            lines.append(f"    mouvement de basse: {seq['bass_motion']}")
            lines.append(f"    pas ambigus: {seq['steps_ambigus']}")
        if self.conduite_observee:
            lines.append("  conduite par roles observee (role_voice_leading):")
            for item in self.conduite_observee:
                moves = ", ".join(
                    f"{m['role']} {m['from_key']}->{m['to_key']} ({m['interval']:+d})"
                    for m in item["moves"]  # type: ignore[union-attr]
                )
                lines.append(
                    f"    - {item['from_index']}->{item['to_index']} : {moves or '(aucun role apparie)'}"
                )
                lines.append(
                    "      tons communs par role:"
                    f" {item['common_tone_roles']} (touches {item['common_tones']})"
                    f" manquants depart={item['missing_from_roles']}"
                    f" arrivee={item['missing_to_roles']}"
                    f" excedentaires depart={item['extra_from_keys']}"
                    f" arrivee={item['extra_to_keys']}"
                )
        if self.parallels_observe:
            lines.append("  paralleles observes (identite vs glouton-seul):")
            for item in self.parallels_observe:
                lines.append(
                    "    - "
                    f"{item['from_index']}->{item['to_index']} "
                    f"identite={item['parallels']} glouton-seul={item['greedy_only_parallels']}"
                )
        lines.append("  constats:")
        for etat in self.etats:
            lines.append(etat.line())
        return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class RapportConfrontation:
    """Rapport de confrontation, serialisable et rendable en texte."""

    extraits: tuple[RapportExtrait, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "extraits": [e.to_dict() for e in self.extraits],
            "compteurs": {
                "extraits": len(self.extraits),
                "constats": sum(len(e.etats) for e in self.extraits),
                "accord": sum(
                    1 for e in self.extraits for c in e.etats if c.etat == ETAT_ACCORD
                ),
                "ecart": sum(
                    1 for e in self.extraits for c in e.etats if c.etat == ETAT_ECART
                ),
                "indetermine": sum(
                    1 for e in self.extraits for c in e.etats if c.etat == ETAT_INDETERMINE
                ),
                "sources_unknown": sum(
                    1 for e in self.extraits if e.source_status == SOURCE_UNKNOWN
                ),
            },
        }

    def render(self) -> str:
        lines = [
            "# Confrontation du noyau de lecture aux references historiques",
            "",
        ]
        for extrait in self.extraits:
            lines.append(extrait.render())
            lines.append("")
        data = self.to_dict()["compteurs"]
        assert isinstance(data, dict)
        lines.append("## Compteurs")
        for key, value in sorted(data.items()):
            lines.append(f"  {key}: {value}")
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Repli du noyau et comparaison
# --------------------------------------------------------------------------- #


def _lecture_dict(lecture: Lecture) -> dict[str, object]:
    return {
        "root": lecture.root,
        "quality": lecture.quality.value,
        "figure": lecture.figure,
        "figure_label": _figure_label(lecture.figure),
        "kind": lecture.completeness.kind,
        "rootless": lecture.rootless,
        "bass_pc": lecture.bass_pc,
        "missing_core": list(lecture.completeness.missing_core),
        "score": round(lecture.fundamental.score, 4),
    }


def _candidat_dict(lecture: Lecture) -> dict[str, object]:
    return {
        "root": lecture.root,
        "quality": lecture.quality.value,
        "figure": lecture.figure,
        "figure_label": _figure_label(lecture.figure),
        "kind": lecture.completeness.kind,
        "rootless": lecture.rootless,
        "score": round(lecture.fundamental.score, 4),
    }


def _tied_best(lectures: tuple[Lecture, ...]) -> tuple[Lecture, ...]:
    """Candidats ex aequo a la meilleure lecture — l'ambiguite n'est pas tranchee."""
    if not lectures:
        return ()
    best = lectures[0].fundamental.score
    return tuple(
        lecture for lecture in lectures if abs(lecture.fundamental.score - best) < _TOLERANCE
    )


def _constat_coquille(constat: ConstatAttendu, tied: tuple[Lecture, ...]) -> EtatConstat:
    flags = tuple(
        lecture.completeness.is_shell
        and any(i in _FIFTH_INTERVALS for i in lecture.completeness.missing_core)
        for lecture in tied
    )
    observe = {
        "kinds": [lecture.completeness.kind for lecture in tied],
        "missing_core": [list(lecture.completeness.missing_core) for lecture in tied],
        "tous_coquille_quinte_omise": all(flags) if flags else False,
    }
    if not flags:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun candidat ex aequo rejoue",
        )
    if all(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            "tous les candidats ex aequo donnent une coquille avec quinte omise",
        )
    if any(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe,
            "candidats ex aequo divergents sur la coquille a quinte omise — "
            "jamais tranche silencieusement",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe, "aucun candidat ex aequo ne donne une coquille a quinte omise",
    )


def _constat_sans_fondamentale(
    constat: ConstatAttendu, tied: tuple[Lecture, ...]
) -> EtatConstat:
    flags = tuple(lecture.rootless for lecture in tied)
    observe = {
        "rootless_flags": list(flags),
        "tous_sans_fondamentale": all(flags) if flags else False,
    }
    if not flags:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun candidat ex aequo rejoue",
        )
    if all(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            "tous les candidats ex aequo declarent la fondamentale absente",
        )
    if any(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe,
            "candidats ex aequo divergents sur l'accord sans fondamentale — "
            "jamais tranche silencieusement",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe, "aucun candidat ex aequo ne declare la fondamentale absente",
    )


def _constat_basse(
    constat: ConstatAttendu, sonority: Sonority, lecture: Lecture
) -> EtatConstat:
    observe = {
        "bass_pc": lecture.bass_pc,
        "bass_key": sonority.bass,
    }
    if lecture.bass_pc == constat.attendu:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe, "basse enregistree egale a la basse attendue",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe, "basse enregistree differente de la basse attendue",
    )


def _constat_fondamentale(
    constat: ConstatAttendu, tied: tuple[Lecture, ...]
) -> EtatConstat:
    attendu_root, attendu_quality = constat.attendu
    attendu_root = int(attendu_root) % 12
    attendu_quality = str(attendu_quality)
    matching = tuple(
        lecture
        for lecture in tied
        if lecture.root == attendu_root and lecture.quality.value == attendu_quality
    )
    observe = {
        "candidats": [_candidat_dict(lecture) for lecture in tied],
        "attendu_parmi_ex_aequo": bool(matching),
        "nb_ex_aequo": len(tied),
    }
    if len(tied) == 1:
        if matching:
            return EtatConstat(
                constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
                observe, "candidat unique du noyau egal a la fondamentale attendue",
            )
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ECART,
            observe,
            "candidat unique du noyau different de la fondamentale attendue",
        )
    if len(tied) > 1:
        detail = (
            f"{len(tied)} candidats ex aequo exposes, la fondamentale attendue "
            + ("en fait partie" if matching else "n'en fait pas partie")
            + " — ambiguite jamais tranchee silencieusement pour faire coincider l'attendu"
        )
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, detail,
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
        observe, "aucun candidat rejoue",
    )


def _sequence_dict(
    analysis: SequenceAnalysis, tied_by_step: tuple[tuple[Lecture, ...], ...]
) -> dict[str, object]:
    steps_ambigus = []
    for index, tied in enumerate(tied_by_step):
        figures = {_figure_label(lecture.figure) for lecture in tied}
        if len(tied) > 1 or len(figures) > 1:
            steps_ambigus.append(
                {
                    "index": index,
                    "figures": sorted(figures),
                    "candidats": [_candidat_dict(lecture) for lecture in tied],
                }
            )
    return {
        "figure_pattern": list(analysis.figure_pattern),
        "figure_labels": [_figure_label(f) for f in analysis.figure_pattern],
        "bass_pcs": [step.bass_pc for step in analysis.steps],
        "bass_motion": list(analysis.bass_motion),
        "root_motion": list(analysis.root_motion),
        "completeness_pattern": list(analysis.completeness_pattern),
        "steps_ambigus": steps_ambigus,
    }


def _constat_chaine(
    constat: ConstatAttendu,
    analysis: SequenceAnalysis,
    tied_by_step: tuple[tuple[Lecture, ...], ...],
    seq_observe: dict[str, object],
) -> EtatConstat:
    attendu = tuple(str(_figure_label(str(item))) for item in constat.attendu)
    observe_pattern = tuple(seq_observe["figure_labels"])  # type: ignore[arg-type]
    steps_detail: list[dict[str, object]] = []
    ambiguous_steps: list[int] = []
    mismatched_steps: list[int] = []
    for index, tied in enumerate(tied_by_step):
        figures = sorted({_figure_label(lecture.figure) for lecture in tied})
        expected_figure = attendu[index] if index < len(attendu) else None
        if len(figures) > 1:
            ambiguous_steps.append(index)
            step_state = ETAT_INDETERMINE
        elif expected_figure is not None and figures[0] == expected_figure:
            step_state = ETAT_ACCORD
        else:
            mismatched_steps.append(index)
            step_state = ETAT_ECART
        steps_detail.append(
            {
                "index": index,
                "attendu": expected_figure,
                "figures_ex_aequo": figures,
                "etat": step_state,
            }
        )
    observe = {
        "figure_pattern_observe": list(observe_pattern),
        "pas": steps_detail,
        "pas_ambigus": ambiguous_steps,
        "pas_en_ecart": mismatched_steps,
    }
    if ambiguous_steps:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe,
            (
                f"pas ambigu(s) {ambiguous_steps} : plusieurs figures ex aequo "
                "exposees — la chaîne n'est pas tranchée silencieusement pour "
                "faire coincider l'attendu"
            ),
        )
    if mismatched_steps:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ECART,
            observe,
            f"pas en ecart {mismatched_steps} : figure observee differente de l'attendue",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
        observe,
        "chaîne de renversements observee egale a la chaîne attendue",
    )


def _constat_mouvement(
    constat: ConstatAttendu, analysis: SequenceAnalysis, seq_observe: dict[str, object]
) -> EtatConstat:
    attendu = tuple(int(v) for v in constat.attendu)
    observe_basses = tuple(int(v) for v in seq_observe["bass_pcs"])  # type: ignore[arg-type]
    motion = tuple(int(v) for v in analysis.bass_motion)
    observe = {
        "bass_pcs": list(observe_basses),
        "bass_motion": list(motion),
    }
    if observe_basses == attendu:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            "mouvement de basse observe (classes de basse) egal a l'attendu",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        "mouvement de basse observe different de l'attendu",
    )


def _formes_disposition(layout: FourVoiceLayout) -> tuple[object, ...]:
    return (
        layout.state,
        tuple((v.role, v.key, v.member) for v in layout.voices),
        tuple(layout.missing_roles),
        tuple((k.key, k.member) for k in layout.extra_keys),
    )


def _norme_disposition(attendu: Any) -> tuple[object, ...]:
    state, voices, missing, extra = attendu
    return (
        str(state),
        tuple((str(role), int(key), str(member)) for role, key, member in voices),
        tuple(str(role) for role in missing),
        tuple((int(key), str(member)) for key, member in extra),
    )


def _formes_doublures(layout: FourVoiceLayout) -> tuple[object, ...]:
    return tuple(
        (d.member, d.pitch_class, tuple(d.roles)) for d in layout.doublings
    )


def _norme_doublures(attendu: Any) -> tuple[object, ...]:
    return tuple(
        (str(member), int(pc), tuple(str(role) for role in roles))
        for member, pc, roles in attendu
    )


def _formes_tessiture(layout: FourVoiceLayout) -> tuple[object, ...]:
    return tuple((v.role, v.in_declared_range) for v in layout.voices)


def _norme_tessiture(attendu: Any) -> tuple[object, ...]:
    return tuple((str(role), bool(valeur)) for role, valeur in attendu)


def _etat_formes(
    constat: ConstatAttendu,
    formes: Sequence[tuple[object, ...]],
    attendu_norme: tuple[object, ...],
    observe: dict[str, object],
    accord_detail: str,
    ecart_detail: str,
    divergent_detail: str,
) -> EtatConstat:
    flags = tuple(forme == attendu_norme for forme in formes)
    observe = {
        **observe,
        "attendu_parmi_ex_aequo": any(flags) if flags else False,
        "tous_accord": all(flags) if flags else False,
        "nb_ex_aequo": len(formes),
    }
    if not flags:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, "aucun candidat ex aequo rejoue",
        )
    if all(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe, accord_detail,
        )
    if any(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe, divergent_detail,
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe, ecart_detail,
    )


def _layouts_ex_aequo(
    sonority: Sonority, tied: tuple[Lecture, ...]
) -> tuple[FourVoiceLayout, ...]:
    return tuple(four_voice_layout(sonority, lecture=lecture) for lecture in tied)


# --------------------------------------------------------------------------- #
# genres de conduite par roles et de paralleles (chantier 19)
# --------------------------------------------------------------------------- #
#
# Replay de `role_voice_leading` sur les sequences des extraits transcrits.
# Aucun attendu n'est fabrique : un attendu vide/declare absent expose
# l'observe ; un attendu non vide ne compare que les mouvements/tons
# communs/paralleles de role qu'il nomme, avec leurs repères de source.
# Un parallele present seulement sous l'appariement glouton
# (`greedy_only_parallels`) n'est jamais promu parallele d'identite
# (`parallels`).


def _conduites_ex_aequo(
    sonorities: Sequence[Sonority],
    tied_by_step: Sequence[tuple[Lecture, ...]],
) -> tuple[tuple[RoleLeading, ...], ...]:
    """Leadings par transition, pour chaque combinaison de candidats ex aequo.

    Le nombre de combinaisons est le produit des tailles ex aequo par pas ;
    l'ambiguite n'est jamais transee silencieusement. Les tailles
    d'ex aequo de ce replay restent bornees (au plus deux par pas sur les
    extraits transcrits) : aucune limite artificielle n'est ajoutee au
    produit.
    """
    if not sonorities or len(sonorities) < 2:
        return ()
    per_step = [
        tuple(
            four_voice_layout(sonority, lecture=lecture)
            for lecture in (tied if tied else (lecture_simple,))
        )
        for sonority, tied, lecture_simple in zip(
            sonorities, tied_by_step, (lire(s) for s in sonorities)
        )
    ]

    def _combos(index: int, acc: list[FourVoiceLayout]) -> list[tuple[FourVoiceLayout, ...]]:
        if index == len(per_step):
            return [tuple(acc)]
        out: list[tuple[FourVoiceLayout, ...]] = []
        for layout in per_step[index]:
            out.extend(_combos(index + 1, acc + [layout]))
        return out

    return tuple(
        tuple(
            role_voice_leading(combo[i], combo[i + 1])
            for i in range(len(combo) - 1)
        )
        for combo in _combos(0, [])
    )


def _formes_conduite(leading: RoleLeading) -> tuple[object, ...]:
    return (
        tuple(
            (m.role, int(m.from_key), int(m.to_key), int(m.interval),
             bool(m.conjoint), bool(m.common_tone))
            for m in leading.moves
        ),
        tuple(int(t) for t in leading.common_tones),
        tuple(str(r) for r in leading.common_tone_roles),
        tuple(str(r) for r in leading.missing_from_roles),
        tuple(str(r) for r in leading.missing_to_roles),
        tuple(int(k) for k in leading.extra_from_keys),
        tuple(int(k) for k in leading.extra_to_keys),
    )


def _norme_conduite(attendu: Any) -> tuple[tuple[int, int, str, int, int], ...]:
    """Mouvements attendus : (from_index, to_index, role, from_key, to_key, interval).

    La forme fermee comporte l'intervalle signe (to - from) ; seuls les
    mouvements nommes par la source sont compares. L'intervalle est
    verifie en plus des touches.
    """
    return tuple(
        (int(a), int(b), str(role), int(depart), int(arrivee), int(interval))
        for a, b, role, depart, arrivee, interval in attendu
    )


def _transitions_dicts(
    conduites: tuple[tuple[RoleLeading, ...], ...],
) -> list[dict[str, object]]:
    """Transitions canoniques (1re combinaison ex aequo) exposees au niveau rapport.

    Les combinaisons ex aequo divergent eventuellement : chaque variante
    reste exposee dans l'observe des constats ; aucune n'est choisie.
    """
    if not conduites:
        return []
    canonical = conduites[0]
    return [
        {
            "from_index": i,
            "to_index": i + 1,
            "moves": [m.to_dict() for m in leading.moves],
            "common_tones": list(leading.common_tones),
            "common_tone_roles": list(leading.common_tone_roles),
            "stepwise_count": leading.stepwise_count,
            "leap_count": leading.leap_count,
            "missing_from_roles": list(leading.missing_from_roles),
            "missing_to_roles": list(leading.missing_to_roles),
            "extra_from_keys": list(leading.extra_from_keys),
            "extra_to_keys": list(leading.extra_to_keys),
            "identity_conflicts": [c.to_dict() for c in leading.identity_conflicts],
            "parallels": [e.to_dict() for e in leading.parallels],
            "greedy_only_parallels": [e.to_dict() for e in leading.greedy_only_parallels],
            "greedy_parallels": [e.to_dict() for e in leading.greedy_parallels],
        }
        for i, leading in enumerate(canonical)
    ]


def _paralleles_transitions_dicts(
    conduites: tuple[tuple[RoleLeading, ...], ...],
) -> list[dict[str, object]]:
    return [
        {
            "from_index": item["from_index"],
            "to_index": item["to_index"],
            "parallels": item["parallels"],
            "greedy_parallels": item["greedy_parallels"],
            "greedy_only_parallels": item["greedy_only_parallels"],
            "parallel_fifths_identite": any(
                e["interval_size"] == 7 for e in item["parallels"]  # type: ignore[union-attr]
            ),
            "parallel_octaves_identite": any(
                e["interval_size"] == 12 for e in item["parallels"]  # type: ignore[union-attr]
            ),
            "parallel_fifths_glouton_seul": any(
                e["interval_size"] == 7 for e in item["greedy_only_parallels"]  # type: ignore[union-attr]
            ),
            "parallel_octaves_glouton_seul": any(
                e["interval_size"] == 12 for e in item["greedy_only_parallels"]  # type: ignore[union-attr]
            ),
        }
        for item in _transitions_dicts(conduites)
    ]


def _norme_paralleles(attendu: Any) -> Any:
    """Forme fermée d'attendus de paralleles nommés par une source.

    Attendu supporte (tous optionnels) :
    - ``{"identite": [(transition, taille, roles, from_keys, to_keys), ...],
      "glouton_seul": [...]}`` : liste fermee d'evenements attendus ;
    - ``{"aucun_identite": True}`` / ``{"aucun_glouton_seul": True}`` :
      assertion d'absence explicite dans la source ;
    - ``(transition, taille, roles, from_keys, to_keys, assignment)`` :
      un evenement attendu unique.
    """
    if attendu == ATTENDU_ABSENT or attendu is None:
        return None
    if isinstance(attendu, dict):
        return {
            "identite": tuple(
                (int(t), int(sz), tuple(str(r) for r in roles),
                 tuple(int(k) for k in fk), tuple(int(k) for k in tk))
                for t, sz, roles, fk, tk in attendu.get("identite", ())
            ),
            "glouton_seul": tuple(
                (int(t), int(sz), tuple(str(r) for r in roles),
                 tuple(int(k) for k in fk), tuple(int(k) for k in tk))
                for t, sz, roles, fk, tk in attendu.get("glouton_seul", ())
            ),
            "aucun_identite": bool(attendu.get("aucun_identite", False)),
            "aucun_glouton_seul": bool(attendu.get("aucun_glouton_seul", False)),
        }
    trans, sz, roles, fk, tk, assignment = attendu
    event = (
        int(trans), int(sz), tuple(str(r) for r in roles),
        tuple(int(k) for k in fk), tuple(int(k) for k in tk),
    )
    return {
        "identite": (event,) if str(assignment) == "identite" else (),
        "glouton_seul": (event,) if str(assignment) == "glouton" else (),
        "aucun_identite": False,
        "aucun_glouton_seul": False,
    }


def _evenements_paralleles(
    leading: RoleLeading, transition: int
) -> tuple[tuple[int, int, tuple[str, ...], tuple[int, ...], tuple[int, ...]], ...]:
    return tuple(
        (transition, int(e.interval_size), tuple(e.roles),
         tuple(int(k) for k in e.from_keys), tuple(int(k) for k in e.to_keys))
        for e in leading.parallels
    )


def _evenements_glouton_seul(
    leading: RoleLeading, transition: int
) -> tuple[tuple[int, int, tuple[str, ...], tuple[int, ...], tuple[int, ...]], ...]:
    return tuple(
        (transition, int(e.interval_size), tuple(e.roles),
         tuple(int(k) for k in e.from_keys), tuple(int(k) for k in e.to_keys))
        for e in leading.greedy_only_parallels
    )


def _present_parallele(forme: tuple[object, ...], attendu_event: tuple[object, ...]) -> bool:
    return attendu_event in forme


def _constat_conduite(
    constat: ConstatAttendu,
    sonorities: Sequence[Sonority],
    tied_by_step: Sequence[tuple[Lecture, ...]],
    conduites: tuple[tuple[RoleLeading, ...], ...],
) -> EtatConstat:
    transitions = _transitions_dicts(conduites)
    observe: dict[str, object] = {
        "transitions": transitions,
        "conduites_par_candidat": [
            [_formes_conduite(leading) for leading in combo] for combo in conduites
        ],
        "attendu_present": constat.attendu != ATTENDU_ABSENT,
        "nb_combinaisons_ex_aequo": len(conduites),
    }
    if not conduites:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            {**observe, "lecture_rejouee": False},
            "sequence a moins de deux pas : aucune transition de conduite "
            "par roles a rejouer, aucun move fabrique",
        )
    if constat.attendu == ATTENDU_ABSENT:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            {**observe, "attendu_source": ATTENDU_ABSENT},
            "aucun repere de source n'enonce de mouvement par role attendu : "
            "l'observe (moves par role, tons communs par role, roles "
            "manquants et touches excedentaires exposes) est expose sans "
            "fabriquer d'attendu",
        )
    attendu_norme = _norme_conduite(constat.attendu)
    # chaque combinaison ex aequo propose une lecture complete ; un
    # mouvement attendu est accorde seulement s'il est present dans
    # toutes les lectures ex aequo (l'ambiguite n'est jamais tranchee).
    def _accords(combo: tuple[RoleLeading, ...]) -> bool:
        seen = {
            (i, i + 1, m.role, int(m.from_key), int(m.to_key), int(m.interval))
            for i, leading in enumerate(combo)
            for m in leading.moves
        }
        return all(entree in seen for entree in attendu_norme)

    flags = tuple(_accords(combo) for combo in conduites)
    observe = {
        **observe,
        "mouvements_attendus": [list(e) for e in attendu_norme],
        "accord_par_combinaison_ex_aequo": list(flags),
        "attendu_parmi_ex_aequo": any(flags),
        "tous_accord": all(flags),
    }
    if all(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            "tous les candidats ex aequo donnent les mouvements par role "
            "attendus enonces par la source (transition, role, touches "
            "de depart et d'arrivee) ; tons communs par role, roles "
            "manquants et touches excedentaires exposes sans correspondance "
            "fabriquee",
        )
    if any(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe,
            "candidats ex aequo divergents sur la conduite par roles — "
            "jamais tranche silencieusement pour faire coincider l'attendu",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        "aucun candidat ex aequo ne donne les mouvements par role attendus "
        "enonces par la source",
    )


def _constat_paralleles(
    constat: ConstatAttendu,
    sonorities: Sequence[Sonority],
    tied_by_step: Sequence[tuple[Lecture, ...]],
    conduites: tuple[tuple[RoleLeading, ...], ...],
) -> EtatConstat:
    transitions = _paralleles_transitions_dicts(conduites)
    observe: dict[str, object] = {
        "transitions": transitions,
        "attendu_present": constat.attendu != ATTENDU_ABSENT,
        "nb_combinaisons_ex_aequo": len(conduites),
    }
    if not conduites:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            {**observe, "lecture_rejouee": False},
            "sequence a moins de deux pas : aucun parallele rejoue, aucun "
            "evenement fabrique",
        )
    if constat.attendu == ATTENDU_ABSENT:
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            {**observe, "attendu_source": ATTENDU_ABSENT},
            "aucun repere de source n'enonce de parallele attendu pour cet "
            "extrait : les evenements observes sont exposes tels quels, "
            "glouton-seul distingues des paralleles d'identite, sans "
            "fabriquer d'attendu ni promouvoir un glouton-seul en "
            "parallele reel",
        )
    attendu_norme = _norme_paralleles(constat.attendu)
    assert isinstance(attendu_norme, dict)  # forme fermee, cf. _norme_paralleles

    def _accords(combo: tuple[RoleLeading, ...]) -> bool:
        identite = tuple(
            ev for i, leading in enumerate(combo)
            for ev in _evenements_paralleles(leading, i)
        )
        glouton = tuple(
            ev for i, leading in enumerate(combo)
            for ev in _evenements_glouton_seul(leading, i)
        )
        if attendu_norme["aucun_identite"] and identite:
            return False
        if attendu_norme["aucun_glouton_seul"] and glouton:
            return False
        return all(_present_parallele(identite, ev) for ev in attendu_norme["identite"]) and all(
            _present_parallele(glouton, ev) for ev in attendu_norme["glouton_seul"]
        )

    flags = tuple(_accords(combo) for combo in conduites)
    observe = {
        **observe,
        "paralleles_identite_attendus": [list(e) for e in attendu_norme["identite"]],
        "paralleles_glouton_seul_attendus": [list(e) for e in attendu_norme["glouton_seul"]],
        "accord_par_combinaison_ex_aequo": list(flags),
        "attendu_parmi_ex_aequo": any(flags),
        "tous_accord": all(flags),
    }
    if all(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_ACCORD,
            observe,
            "tous les candidats ex aequo donnent les paralleles de role "
            "attendus enonces par la source (identite et glouton-seul "
            "distingues ; aucun glouton-seul promu parallele reel)",
        )
    if any(flags):
        return EtatConstat(
            constat.id, constat.genre, constat.attendu, ETAT_INDETERMINE,
            observe,
            "candidats ex aequo divergents sur les paralleles — jamais "
            "tranche silencieusement pour faire coincider l'attendu",
        )
    return EtatConstat(
        constat.id, constat.genre, constat.attendu, ETAT_ECART,
        observe,
        "aucun candidat ex aequo ne donne les paralleles de role attendus "
        "enonces par la source",
    )


def _constat_disposition(
    constat: ConstatAttendu, sonority: Sonority, tied: tuple[Lecture, ...]
) -> EtatConstat:
    layouts = _layouts_ex_aequo(sonority, tied)
    formes = tuple(_formes_disposition(layout) for layout in layouts)
    observe: dict[str, object] = {
        "layouts_ex_aequo": [layout.to_dict() for layout in layouts],
        "formes_disposition": [list(forme) for forme in formes],
    }
    return _etat_formes(
        constat,
        formes,
        _norme_disposition(constat.attendu),
        observe,
        "tous les candidats ex aequo donnent la disposition attendue "
        "(etat, voix par role/touche/membre, roles manquants nommes, "
        "touches excedentaires nommees)",
        "aucun candidat ex aequo ne donne la disposition attendue "
        "(etat, voix par role/touche/membre, roles manquants, "
        "touches excedentaires)",
        "candidats ex aequo divergents sur la disposition — jamais "
        "tranche silencieusement pour faire coincider l'attendu",
    )


def _constat_doublures(
    constat: ConstatAttendu, sonority: Sonority, tied: tuple[Lecture, ...]
) -> EtatConstat:
    layouts = _layouts_ex_aequo(sonority, tied)
    formes = tuple(_formes_doublures(layout) for layout in layouts)
    observe: dict[str, object] = {
        "layouts_ex_aequo": [layout.to_dict() for layout in layouts],
        "doublures_par_candidat": [
            [d.to_dict() for d in layout.doublings] for layout in layouts
        ],
        "formes_doublures": [list(forme) for forme in formes],
    }
    return _etat_formes(
        constat,
        formes,
        _norme_doublures(constat.attendu),
        observe,
        "tous les candidats ex aequo donnent les doublures par role attendues",
        "aucun candidat ex aequo ne donne les doublures par role attendues",
        "candidats ex aequo divergents sur les doublures par role — "
        "jamais tranche silencieusement pour faire coincider l'attendu",
    )


def _constat_tessiture(
    constat: ConstatAttendu, sonority: Sonority, tied: tuple[Lecture, ...]
) -> EtatConstat:
    layouts = _layouts_ex_aequo(sonority, tied)
    formes = tuple(_formes_tessiture(layout) for layout in layouts)
    observe: dict[str, object] = {
        "layouts_ex_aequo": [layout.to_dict() for layout in layouts],
        "in_declared_range_par_role": [
            {v.role: v.in_declared_range for v in layout.voices} for layout in layouts
        ],
        "bornes_satb_declarees": {
            role: list(bornes) for role, bornes in ROLE_RANGES.items()
        },
        "formes_tessiture": [list(forme) for forme in formes],
    }
    return _etat_formes(
        constat,
        formes,
        _norme_tessiture(constat.attendu),
        observe,
        "tous les candidats ex aequo placent chaque role present dans "
        "sa borne SATB declaree, comme attendu",
        "aucun candidat ex aequo ne place chaque role present dans sa "
        "borne SATB declaree comme attendu",
        "candidats ex aequo divergents sur la tessiture SATB declaree — "
        "jamais tranche silencieusement pour faire coincider l'attendu",
    )


def _confronter_extrait(extrait: Extrait) -> RapportExtrait:
    if not extrait.transcrit or extrait.keys is None:
        # Source inaccessible : aucune lecture fabriquee, aucun extrait substitue.
        etats = tuple(
            EtatConstat(
                constat.id,
                constat.genre,
                constat.attendu,
                ETAT_INDETERMINE,
                {"lecture_rejouee": False, "source_status": SOURCE_UNKNOWN},
                (
                    f"source {extrait.source_path} declaree UNKNOWN : aucune "
                    "lecture rejouee, aucun extrait substitué, aucune hauteur "
                    "fabriquée"
                ),
            )
            for constat in extrait.constats
        )
        return RapportExtrait(
            extrait_id=extrait.id,
            titre=extrait.titre,
            source_path=extrait.source_path,
            source_locator=extrait.source_locator,
            source_status=extrait.source_status,
            transcription_note=extrait.transcription_note,
            lectures_observees=(),
            candidats_exposes=(),
            sequence_observee=None,
            etats=etats,
        )

    sonorities = tuple(Sonority.from_keys(keys) for keys in extrait.keys)
    lectures = tuple(lire(sonority) for sonority in sonorities)
    alternatives = tuple(
        lire_avec_alternatives(sonority, limit=12) for sonority in sonorities
    )
    tied_by_step = tuple(_tied_best(alts) for alts in alternatives)
    analysis = analyze_sequence(sonorities)
    seq_observe = _sequence_dict(analysis, tied_by_step)

    lectures_observees = tuple(_lecture_dict(lecture) for lecture in lectures)
    # candidats exposes : uniquement les pas ou le noyau est ex aequo —
    # jamais un seul vainqueur retenu silencieusement
    all_tied = [c for tied in tied_by_step if len(tied) > 1 for c in tied]
    candidats_exposes = tuple(_candidat_dict(lecture) for lecture in all_tied)

    # conduite par roles : rejouee une fois par extrait (jamais par pas seul) ;
    # un extrait a un seul pas expose des transitions vides, aucun move fabrique.
    conduites = _conduites_ex_aequo(sonorities, tied_by_step)

    etats: list[EtatConstat] = []
    for constat in extrait.constats:
        # chaque constat porte sur la sonorite ou la sequence selon son genre ;
        # le premier pas est la reference pour les constats de sonorite simple.
        tied = tied_by_step[0]
        sonority = sonorities[0]
        lecture = lectures[0]
        if constat.genre == GENRE_COQUILLE:
            etats.append(_constat_coquille(constat, tied))
        elif constat.genre == GENRE_SANS_FONDAMENTALE:
            etats.append(_constat_sans_fondamentale(constat, tied))
        elif constat.genre == GENRE_BASSE:
            etats.append(_constat_basse(constat, sonority, lecture))
        elif constat.genre == GENRE_FONDAMENTALE:
            etats.append(_constat_fondamentale(constat, tied))
        elif constat.genre == GENRE_CHAINE:
            etats.append(_constat_chaine(constat, analysis, tied_by_step, seq_observe))
        elif constat.genre == GENRE_MOUVEMENT:
            etats.append(_constat_mouvement(constat, analysis, seq_observe))
        elif constat.genre == GENRE_DISPOSITION:
            etats.append(_constat_disposition(constat, sonority, tied))
        elif constat.genre == GENRE_DOUBLURES:
            etats.append(_constat_doublures(constat, sonority, tied))
        elif constat.genre == GENRE_TESSITURE:
            etats.append(_constat_tessiture(constat, sonority, tied))
        elif constat.genre == GENRE_CONDUITE:
            etats.append(
                _constat_conduite(constat, sonorities, tied_by_step, conduites)
            )
        elif constat.genre == GENRE_PARALLELES:
            etats.append(
                _constat_paralleles(constat, sonorities, tied_by_step, conduites)
            )
        else:
            etats.append(
                EtatConstat(
                    constat.id,
                    constat.genre,
                    constat.attendu,
                    ETAT_INDETERMINE,
                    {"genre_inconnu": constat.genre},
                    f"genre de constat non rejoue par le noyau : {constat.genre}",
                )
            )

    return RapportExtrait(
        extrait_id=extrait.id,
        titre=extrait.titre,
        source_path=extrait.source_path,
        source_locator=extrait.source_locator,
        source_status=extrait.source_status,
        transcription_note=extrait.transcription_note,
        lectures_observees=lectures_observees,
        candidats_exposes=candidats_exposes,
        sequence_observee=seq_observe,
        etats=tuple(etats),
        conduite_observee=tuple(_transitions_dicts(conduites)),
        parallels_observe=tuple(_paralleles_transitions_dicts(conduites)),
    )


def confronter(extraits: Sequence[Extrait] | None = None) -> RapportConfrontation:
    """Confronte les extraits transcrits au noyau de lecture.

    Rejoue uniquement `lire`, `lire_avec_alternatives`, `analyze_sequence`
    et, pour les genres de disposition quatre voix, de doublures par role,
    de tessiture SATB declaree, de conduite par roles et de paralleles
    identite vs glouton, `four_voice_layout`/`role_voice_leading` sur les
    memes extraits transcrits et leurs sequences. Aucune regle musicale
    nouvelle, aucun tranchement d'ambiguite silencieux, aucun attendu
    fabrique sans repere de source.
    """
    items = tuple(EXTRAITS if extraits is None else extraits)
    return RapportConfrontation(extraits=tuple(_confronter_extrait(e) for e in items))
