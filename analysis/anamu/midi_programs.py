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
(``percussion``, ``timpani``) n'ont **aucun** programme melodique : le
canal 9 percussion n'est pas alloue ici, donc toute partie declaree sur
ces cles (ou explicitement sur le canal 9) est refusee et declaree par
l'appelant de l'export, jamais silencieulement convertie en programme
par defaut.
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


__all__ = [
    "GM_PROGRAMS",
    "MAX_MELODIC_PARTS",
    "PERCUSSION_CHANNEL",
    "PERCUSSION_KEYS",
    "gm_program_for",
    "is_percussion_key",
    "normalize_instrument_key",
]
