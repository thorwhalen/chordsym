"""Realise a Roman numeral as a chord symbol in a key: ``realise("vi", "G") == "Em"``.

Numerals are chromatic: the degree is read on the major scale in every key and an accidental
marks a borrowed chord (``bVII``, ``bIII``). A minor key has two readings, chosen by
``minor_reference``: ``"parallel"`` (the default) keeps the major scale (``i bIII iv bVI
bVII``), ``"relative"`` reads the minor key on its own natural-minor scale (``i III iv VI VII``).
Case is major or minor; ``°``/``o`` diminished, ``ø`` half-diminished, ``+`` augmented,
``sus2``/``sus4`` suspended; then the extension (``7``, ``maj7``, ``6``, ``9``, ``add9``, ``11``,
``13``). An inversion (``/3``) is ignored. Roots are spelled on the numeral's letter
(``vii°`` in D minor is ``C#dim``, ``bII`` in C is ``Db``), from the key name as given.

>>> [realise(n, "G") for n in "I V vi IV".split()]
['G', 'D', 'Em', 'C']
>>> [realise(n, "Bb") for n in "ii7 V7 Imaj7 viiø7".split()]
['Cm7', 'F7', 'Bbmaj7', 'Am7b5']
>>> [realise(n, "Bm") for n in "V bVI bIII".split()]
['F#', 'G', 'D']
>>> [realise(n, "Am", minor_reference="relative") for n in "i III iv VI VII".split()]
['Am', 'C', 'Dm', 'F', 'G']
>>> realise("Bridge", "C") is None
True
"""

from __future__ import annotations

from chordsym import _grammar
from chordsym.keys import Key
from chordsym.parse import is_chord_token, parse_chord
from chordsym.transpose import uses_flats

_ROMAN_RE = _grammar.compile_pattern("roman")
_KEY_NAME_RE = _grammar.compile_pattern("key_name")
_NUMERAL_DEGREE = {"i": 0, "ii": 1, "iii": 2, "iv": 3, "v": 4, "vi": 5, "vii": 6}
_ACCIDENTAL = {"b": -1, "♭": -1, "#": 1, "♯": 1, "": 0}
_MINOR_REFERENCES = _grammar.ROMAN_MINOR_REFERENCES
#: ``(mark, case)`` rules: the chord quality a numeral's mark spells, before its extension.
_MARK_QUALITY = {"°": "dim", "o": "dim", "+": "aug"}


def _as_key(key: Key | str) -> tuple[Key, str]:
    """``(Key, tonic name)`` of a Key or a key name (``"G"``, ``"Bb"``, ``"F#m"``).

    The tonic keeps the spelling it was given; a Key's is spelled by :func:`uses_flats`.
    A ValueError for anything else.
    """
    if isinstance(key, Key):
        names = _grammar.FLAT_NAMES if uses_flats(key) else _grammar.SHARP_NAMES
        return key, names[key.tonic]
    match = (
        _KEY_NAME_RE.fullmatch(
            key.strip().replace("\u266d", "b").replace("\u266f", "#")
        )
        if isinstance(key, str)
        else None
    )
    if match is None:
        raise ValueError(
            f"Not a key: {key!r} (expected a Key or a name like 'G', 'Bb', 'F#m')"
        )
    letter, accidental, minor = match.groups()
    tonic = (_grammar.PITCH_CLASSES[letter] + _grammar.ACCIDENTALS[accidental]) % 12
    return Key(tonic, minor == "m"), letter + accidental


_LETTERS = "CDEFGAB"
#: Spellings a natural-letter key avoids (it writes ``E``, not ``Fb``).
_AWKWARD = ("Fb", "Cb", "E#", "B#")


def _spell_root(tonic_name: str, index: int, pitch_class: int, *, flats: bool) -> str:
    """The root ``index`` letters above the tonic's, spelled on that letter (``C#`` in D minor).

    Falls back to the key's flat or sharp names for a double accidental, and for ``Fb``, ``Cb``,
    ``E#``, ``B#`` unless the key's own tonic has an accidental.
    """
    letter = _LETTERS[(_LETTERS.index(tonic_name[0]) + index) % 7]
    offset = (pitch_class - _grammar.PITCH_CLASSES[letter] + 6) % 12 - 6
    name = letter + {-1: "b", 0: "", 1: "#"}.get(offset, "?")
    if "?" not in name and (len(tonic_name) > 1 or name not in _AWKWARD):
        return name
    return (_grammar.FLAT_NAMES if flats else _grammar.SHARP_NAMES)[pitch_class]


def realise(
    token: str, key: Key | str, *, minor_reference: str = "parallel"
) -> str | None:
    """The chord symbol of Roman numeral ``token`` in ``key``; None if ``token`` is not a numeral.

    ``key`` is a :class:`Key` or a key name (``"G"``, ``"Bb"``, ``"F#m"``). ``minor_reference``
    only changes how a *minor* key reads (see the module docstring). A ValueError for a
    key that is not one or an unknown ``minor_reference``.

    >>> realise("I", "D"), realise("bVII", "D"), realise("ii°", "C"), realise("V7sus4", "C")
    ('D', 'C', 'Ddim', 'G7sus4')
    >>> realise("vii°", "Dm"), realise("I", "F#"), realise("V/V", "C")
    ('C#dim', 'F#', None)
    >>> realise("i", "Am"), realise("bVII", "Gm"), realise("bVII", "Gm", minor_reference="relative")
    ('Am', 'F', 'E')
    """
    if minor_reference not in _MINOR_REFERENCES:
        raise ValueError(
            f"minor_reference must be one of {_MINOR_REFERENCES}, not {minor_reference!r}"
        )
    key, tonic_name = _as_key(key)
    match = _ROMAN_RE.fullmatch(token.strip())
    if match is None:
        return None
    accidental, numeral, mark, extension, tail = (g or "" for g in match.groups())
    scale = _grammar.ROMAN_SCALES[
        "natural_minor" if key.minor and minor_reference == "relative" else "major"
    ]
    index = _NUMERAL_DEGREE[numeral.lower()]
    degree = scale[index] + _ACCIDENTAL[accidental]
    if mark and tail:  # one suspension at most
        return None
    suffix = _suffix(numeral.islower(), mark or tail, extension)
    if suffix is None:
        return None
    flats = uses_flats(key) or _ACCIDENTAL[accidental] < 0
    root = _spell_root(tonic_name, index, (key.tonic + degree) % 12, flats=flats)
    symbol = root + suffix
    return symbol if is_chord_token(symbol) else None


def _suffix(lower: bool, mark: str, extension: str) -> str | None:
    """The chord-symbol suffix of a numeral's case, mark and extension; None if there is none."""
    ext = _grammar.ROMAN_EXTENSIONS[extension]
    if mark in ("°", "o"):
        return {"": "dim", "7": "dim7"}.get(ext)
    if mark == "ø":
        return "m7b5" if ext in ("", "7") else None
    if mark == "+":
        return "aug" + ext
    if mark.startswith("sus"):
        return ext + (mark if mark != "sus" else "sus4")
    return ("m" if lower else "") + ext
