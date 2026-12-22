"""chordsym: chord symbols without dependencies — parse, pitch classes, keys, transposition.

>>> from chordsym import parse_chord, transpose_chord, estimate_key
>>> parse_chord("Am7"), transpose_chord("Am7", 2), estimate_key(["Am", "Dm", "E7"])
((9, 'minor'), 'Bm7', Key(tonic=9, minor=True))
>>> parse_chord("Fsmin", dialect="chordonomicon"), parse_chord("C:maj7", dialect="harte")
((6, 'minor'), (0, 'major'))
"""

from chordsym.keys import (
    KEY_PROFILES,
    Key,
    chord_function,
    estimate_key,
    key_from_histogram,
    key_scores,
)
from chordsym.dialects import DIALECTS, Dialect
from chordsym.over_chord import note_over_chord
from chordsym.parse import chord_tones, is_chord_token, parse_chord, slash_bass
from chordsym.quality import QUALITY_IDS, chord_quality, quality_info
from chordsym.roman import realise
from chordsym.transpose import (
    key_name,
    respell,
    transpose_chord,
    transposition_table,
    uses_flats,
)

__all__ = [
    "DIALECTS",
    "Dialect",
    "KEY_PROFILES",
    "Key",
    "QUALITY_IDS",
    "chord_function",
    "chord_quality",
    "chord_tones",
    "estimate_key",
    "is_chord_token",
    "key_from_histogram",
    "key_name",
    "key_scores",
    "note_over_chord",
    "parse_chord",
    "quality_info",
    "realise",
    "respell",
    "slash_bass",
    "transpose_chord",
    "transposition_table",
    "uses_flats",
]
