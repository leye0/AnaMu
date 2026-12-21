"""Table GM unique instrument_key -> programme General MIDI (chantier 46).

Decision d'execution (r46) : nouveau module partage ``anamu/midi_programs``
plutot que ``anamu.application.instrumentation`` — la correspondance
programme GM est un fait de rendu/export MIDI reutilisable par l'adaptateur
``integration.adaptateurs`` (export type 1 par parties declarees) et par le
rendu sonore futur (Timidity/SoundFont GM), sans dependre du contrat de
repartition instrumentale. Aucune autre table ne doit etre creee ailleurs.

Source de verite unique, jamais deduite : un programme GM n'est jamais
infere d'un canal source, d'un nom de piste ou d'une graphie. Il vient soit
d'une declaration explicite de la partie (champ programme), soit de cette
table via la cle instrumentale declaree par l'appelant
(``instrument_key`` : vocabulaire d'Intent
``anamu.composition_intent.INSTRUMENTS`` et cles documentaires Brooks
``anamu_analysis.instrument_transposition.DOCUMENTED_WRITTEN_REGISTERS``).

Programmes zero-based General MIDI (0-127). Les cles percussion
(``percussion``, ``timpani``, ``drums``) n'ont **aucun** programme
melodique : elles sont allouees au **canal 9** (zero-based) de
l'exportateur, sans ``program_change`` melodique. Leurs touches
d'evenement sont des cles nominales GM de percussion (``GM_PERCUSSION_KEYS``
ci-dessous) : jamais inferees — chaque touche ecrite vient d'une
declaration (patron publique ou evenement porte par la partie), et toute
touche hors GM1 declare est perdue/refusee nommement par l'appelant de
l'export, jamais convertie silencieusement. Le canal 9 n'est jamais
alloue a une partie melodique.
"""

from __future__ import annotations

#: canaux melodiques GM (le canal 9, zero-based, est la percussion).
MAX_MELODIC_PARTS = 15
PERCUSSION_CHANNEL = 9

#: cles instrumentales sans programme melodique GM alloue dans ce module.
PERCUSSION_KEYS: frozenset[str] = frozenset({"percussion", "timpani", "drums"})

#: instrument_key (Intent + cles documentaires Brooks) -> programme GM.
GM_PROGRAMS: dict[str, int] = {
    # --- cles documentaires Brooks (DOCUMENTED_WRITTEN_REGISTERS) ---
    "violin": 40,            # Violin
    "viola": 41,             # Viola
    "violoncello": 42,       # Cello
    "double_bass": 43,       # Contrabass
    "piccolo": 72,           # Piccolo
    "flute": 73,             # Flute
    "alto_flute": 74,        # Alto Flute
    "oboe": 68,              # Oboe
    "english_horn": 69,      # English Horn
    "clarinet_except_bass": 71,  # Clarinet
    "bass_clarinet": 71,     # Bass Clarinet
    "bassoon": 70,           # Bassoon
    "contrabassoon": 70,     # Contra Bassoon
    "saxophone": 66,         # Alto Saxophone
    "horn": 60,              # French Horn
    "trumpet_except_bass": 56,   # Trumpet
    "tenor_trombone": 57,    # Trombone
    "bass_trombone": 57,     # Trombone
    "tuba": 58,              # Tuba
    "harp": 46,              # Orchestral Harp
    # --- vocabulaire d'Intent (composition_intent.INSTRUMENTS) ---
    "piano": 0,              # Acoustic Grand Piano
    "cello": 42,             # Cello
    "choir": 52,             # Choir Aahs
    "clarinet": 71,          # Clarinet
    "trombone": 57,          # Trombone
    "trumpet": 56,           # Trumpet
    "voice_soprano": 52,     # Choir Aahs
    "voice_alto": 52,        # Choir Aahs
    "voice_tenor": 52,       # Choir Aahs
    "voice_bass": 52,        # Choir Aahs
    "guitar": 24,            # Acoustic Guitar (nylon)
    "organ": 19,             # Church Organ
}


def normalize_instrument_key(instrument_key: object) -> str:
    """Cle normalisee (minuscules, espaces rognés) ; chaine vide si illisible."""
    if not isinstance(instrument_key, str):
        return ""
    return instrument_key.strip().lower()


def gm_program_for(instrument_key: object) -> int | None:
    """Programme GM zero-based pour une cle instrumentale declaree.

    Retourne ``None`` pour une cle percussion ou inconnue : aucun
    programme par defaut n'est jamais retourne.
    """
    key = normalize_instrument_key(instrument_key)
    if not key or key in PERCUSSION_KEYS:
        return None
    return GM_PROGRAMS.get(key)


def is_percussion_key(instrument_key: object) -> bool:
    return normalize_instrument_key(instrument_key) in PERCUSSION_KEYS


#: Touches nominales GM1 (note numbers 35-81) du kit de percussion du
#: canal 9, nom -> numero : declaration unique reutilisee par les patrons
#: de batterie publics et la validation d'export. Jamais inferees depuis
#: une hauteur melodique : un numero hors de cette table n'est pas une
#: touche GM1 declaree dans ce module.
GM_PERCUSSION_KEYS: dict[str, int] = {
    "acoustic_bass_drum": 35,       # Acoustic Bass Drum (GM36 in evidence texts count from 1)
    "bass_drum_1": 36,              # Bass Drum 1 — caisse principale des temoins r50
    "side_stick": 37,               # Side Stick
    "acoustic_snare": 38,           # Acoustic Snare — backbeat GM38 des temoins r50
    "hand_clap": 39,                # Hand Clap
    "electric_snare": 40,           # Electric Snare
    "low_floor_tom": 41,            # Low Floor Tom
    "closed_hi_hat": 42,            # Closed Hi-Hat — charleston ferme
    "high_floor_tom": 43,           # High Floor Tom
    "pedal_hi_hat": 44,             # Pedal Hi-Hat — pedale de charleston
    "low_tom": 45,                  # Low Tom
    "open_hi_hat": 46,              # Open Hi-Hat — charleston ouvert
    "mid_tom": 47,                  # Mid Tom
    "hi_mid_tom": 48,               # Hi-Mid Tom
    "crash_cymbal_1": 49,           # Crash Cymbal 1
    "high_tom": 50,                 # High Tom
    "ride_cymbal_1": 51,           # Ride Cymbal 1 — ride des rapports swing OPERC-160
    "chinese_cymbal": 52,           # Chinese Cymbal
    "ride_bell": 53,                # Ride Bell
    "tambourine": 54,               # Tambourine
    "splash_cymbal": 55,           # Splash Cymbal
    "cowbell": 56,                  # Cowbell
    "crash_cymbal_2": 57,           # Crash Cymbal 2
    "vibraslap": 58,                # Vibraslap
    "ride_cymbal_2": 59,           # Ride Cymbal 2
    "hi_bongo": 60,                 # Hi Bongo
    "low_bongo": 61,                # Low Bongo
    "mute_hi_conga": 62,            # Mute Hi Conga
    "open_hi_conga": 63,            # Open Hi Conga
    "low_conga": 64,                # Low Conga
    "high_timbale": 65,             # High Timbale
    "low_timbale": 66,              # Low Timbale
    "high_agogo": 67,               # High Agogo
    "low_agogo": 68,                # Low Agogo
    "cabasa": 69,                   # Cabasa
    "maracas": 70,                  # Maracas
    "short_whistle": 71,            # Short Whistle
    "long_whistle": 72,             # Long Whistle
    "short_guiro": 73,              # Short Guiro
    "long_guiro": 74,               # Long Guiro
    "clave": 75,                    # Clave
    "hi_wood_block": 76,            # Hi Wood Block
    "low_wood_block": 77,           # Low Wood Block
    "mute_cuica": 78,               # Mute Cuica
    "open_cuica": 79,               # Open Cuica
    "mute_triangle": 80,            # Mute Triangle
    "open_triangle": 81,            # Open Triangle
}

#: Numeros GM1 declares ci-dessus (validation d'export : touche hors GM1
#: declare = perte/refus nomme, jamais conversion).
GM_PERCUSSION_KEY_NUMBERS: frozenset[int] = frozenset(GM_PERCUSSION_KEYS.values())

#: Touche nominale GM1 pour un nom de touche declare ; None si nom inconnu
#: (jamais de numero par defaut inferé).
def gm_percussion_key_number(name: object) -> int | None:
    if not isinstance(name, str):
        return None
    return GM_PERCUSSION_KEYS.get(name.strip().lower())


def is_gm_percussion_key_number(number: object) -> bool:
    return (isinstance(number, int) and not isinstance(number, bool)
            and number in GM_PERCUSSION_KEY_NUMBERS)


__all__ = [
    "GM_PERCUSSION_KEYS",
    "GM_PERCUSSION_KEY_NUMBERS",
    "GM_PROGRAMS",
    "MAX_MELODIC_PARTS",
    "PERCUSSION_CHANNEL",
    "PERCUSSION_KEYS",
    "gm_percussion_key_number",
    "gm_program_for",
    "is_gm_percussion_key_number",
    "is_percussion_key",
    "normalize_instrument_key",
]
