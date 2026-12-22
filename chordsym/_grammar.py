"""The chord-symbol grammar and tables, shared by the Python package and its TypeScript twin.

This module is the single source of truth for every regular expression and lookup table
chordsym uses. ``chordsym._codegen`` writes it to ``ts/src/grammar.generated.ts``, so the
TypeScript package reads the same patterns and tables; a test fails when the committed
TypeScript file is stale.

Every pattern here must mean the same thing in Python's ``re`` and in a JavaScript
``RegExp`` with the ``u`` flag. Hence:

- no ``\\d``, ``\\w``, ``\\s``, ``\\b`` (or their negations): Python's are Unicode-aware,
  JavaScript's are not (``\\d``) or differ at the edges (``\\s``); use ``[0-9]`` and
  :data:`WS` instead;
- ``.`` only with the DOTALL flag (``s`` in JavaScript), listed in :data:`PATTERNS`;
- whole-string matches are written by the caller (``fullmatch`` / ``^(?:...)$``), never
  with ``$`` inside a pattern.

``tests/test_grammar.py`` enforces the first rule; ``fixtures/cases.json`` checks the rest
by running the same cases on both sides.

>>> sorted(PATTERNS)[:3]
['added_fourth', 'added_thirteenth', 'altered']
"""

import re

#: Whitespace, as a character-class body: exactly the characters Python's ``str.isspace``
#: accepts (what ``str.strip()`` removes), written out so a JavaScript ``RegExp`` (whose
#: ``\s`` lacks ``\x1c``-``\x1f`` and ``\x85`` and adds ``\ufeff``) matches the same set.
WS = (
    "\\t\\n\\x0b\\x0c\\r\\x1c\\x1d\\x1e\\x1f \\x85\\xa0\\u1680"
    "\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000"
)

#: name -> (pattern source, flags). Flags: ``"s"`` means DOTALL.
PATTERNS: dict[str, tuple[str, str]] = {
    # Is this token a chord symbol? (used with a whole-string match)
    "chord": (
        r"[*.]{0,3}\(?"  # leading marks: *D, ...Dm6
        r"[A-G][#b]?"  # root
        # quality; o7 = °7; Δ or ∆ = maj7, mΔ7 or -Δ7 = minor-major seventh
        r"(?:[Mm]aj|min|dim|aug|sus|add|[m\-]?[Δ∆]|ma(?=[0-9])|mi(?=[0-9])|m|M|\+|°|º|ø|o(?=7))?"
        r"[0-9]{0,2}[M+\-]?"  # extension: 7, 9, 13; Brazilian 7M, 7+, 5-
        r"(?:sus[0-9]{0,2}|(?<=7)alt|(?:maj|M|add|dim|aug|no|m|b|#|\+|-)[0-9]{1,2}[+\-]?)*"  # b5, add9, 7alt
        r"(?:/(?:[#b]?[0-9]{1,2}[+\-#b]?|sus[0-9]{0,2}))*"  # stacked: 7/9, 5-/7, 7/sus4
        r"(?:(?:maj|add|dim|aug|no|m|b|#|\+|-)[0-9]{1,2}[+\-]?)*"  # alterations after one: 6/9b5
        r"(?:\([^()" + WS + r"]{1,10}\))*"  # parenthesised alterations: (#9), 7(4)(9)
        r"(?:/[A-G][#b]?)?"  # bass
        r"\)?\*?",
        "",
    ),
    # Lead marks, root letter, accidental, the rest (used with a whole-string match).
    "root": (r"[*.(" + WS + r"]*([A-G])([#b]?)(.*)", "s"),
    # A diminished quality, at the start of what follows the root.
    "diminished": (r"(?:dim|°|º|ø|o7|m(?:in|i)?7?\(?[b\-]5)", ""),
    # A major quality, at the start of what follows the root (``maj``, ``Maj``, ``M``, and
    # ``ma`` only before a digit: ``Cma7``, not ``Cmadd9``).
    "major_prefix": (r"(?:[Mm]aj|ma(?=[0-9])|M)", ""),
    # A power chord's 5 (not 5 of 13 or 55), at the start of what follows the root.
    "power": (r"5(?![0-9])", ""),
    # A note name: letter and optional accidental, at the start of a string.
    "note": (r"([A-G])([#b]?)", ""),
    # Seventh and extension markers, searched anywhere in what follows the root.
    # (A bare ``Δ`` or ``∆`` is a major seventh on its own: ``CΔ`` = ``Cmaj7``.)
    # Brazilian ``7M`` and ``7+`` (not ``7+5``) are major sevenths too.
    "major_seventh": (
        r"(?:[Mm]aj|ma|M)(?:7|9|11|13)|[Δ∆]|(?:7|9|11|13)M|7\+(?![0-9])",
        "",
    ),
    "seventh": (r"(?<!add)(7|9|11|13)", ""),
    "sixth": (r"(?<![0-9])6", ""),
    # A ninth: 9, add2, a bare 2 (``C2``), and the 11 and 13 stacked on it (not when added).
    "ninth": (r"9|add2|^2(?![0-9])|(?<![0-9(])(?<![0-9][+\-])(?<!add)1[13]", ""),
    # A stacked 11 (``C11``, ``Cm11``) and 13 (``C13``): not added (``add11``, ``(11)``).
    "eleventh": (r"(?<![0-9(])(?<![0-9][+\-])(?<!add)11", ""),
    "thirteenth": (r"(?<![0-9(])(?<![0-9][+\-])(?<!add)13", ""),
    # An added fourth (``add4``, ``add11``, ``(4)``) and an added thirteenth.
    "added_fourth": (r"add(?:4|11)(?![0-9])|\((?:4|11)\)", ""),
    "added_thirteenth": (r"add13(?![0-9])|\(13\)", ""),
    # Suspended second (``sus2``, ``sus24``) and fourth (``sus4``, ``sus24``, bare ``sus``).
    "suspended_second": (r"sus(?:2|24)", ""),
    "suspended_fourth": (r"sus(?:4|24)|sus(?![0-9])", ""),
    # A chord with its third left out (``C7no3``).
    "no_third": (r"no3(?![0-9])", ""),
    # An altered dominant (``C7alt``): flat fifth, flat and sharp ninth, sharp fifth.
    "altered_dominant": (r"alt", ""),
    # An altered fifth (b5, #5, and Brazilian 7+5, m7-5): it replaces the fifth rather than
    # adding a tone. Group: the sign (``b`` and ``-`` lower it, ``#`` and ``+`` raise it).
    "altered_fifth": (r"((?<=[0-9])[+\-]|[b#])5(?![0-9])", ""),
    # An altered extension (b9, #9, #11, b13), with an ``add`` before it when added.
    "altered": (r"(?:add)?([b#]|(?<=[0-9])[+\-])(9|11|13)", ""),
    # Root, suffix, and a final /bass with what trails it (used with a whole-string match).
    # The bass is only a final ``/note`` (``D/F#``); a slash inside the extension
    # (``C6/9``, ``Bm5-/7``) belongs to the chord's suffix.
    "transposable": (
        r"([*.(" + WS + r"]*)([A-G][#b]?)(.*?)(?:/([A-G][#b]?)([^/A-Za-z0-9#]*))?",
        "s",
    ),
    # A key name (used with a whole-string match): "G", "Bb", "F#m". Groups: letter,
    # accidental, minor mark.
    "key_name": (r"([A-G])([#b]?)(m?)", ""),
    # A Roman-numeral chord (used with a whole-string match): accidental, numeral (case is
    # major or minor), a mark (diminished, half-diminished, augmented, suspended), an
    # extension, a suspension after it (``V7sus4``), and an inversion (``/3``, ignored; ``V/V`` is not
    # one).
    # Groups: accidental, numeral, mark, extension, trailing suspension.
    "roman": (
        r"([b#\u266d\u266f]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)"
        r"(\u00b0|o|\u00f8|\+|sus[24]?)?"
        r"(maj7|M7|[\u0394\u2206]7?|7|6|9|add9|11|13)?(sus[24]?)?(?:/[0-9]+)?",
        "",
    ),
    # A Harte label (used with a whole-string match): lead, root letter, accidental, then
    # ``:shorthand`` with an optional ``(interval list)``, then an optional ``/degree``
    # bass, then trailing whitespace. Groups: lead, letter, accidental, shorthand, list,
    # bass, trail.
    "harte": (
        r"([" + WS + r"]*)([A-G])([#b]?)"
        r"(?::([^(/" + WS + r"]*)(?:\(([^()]*)\))?)?"
        r"(?:/([#b]{0,2}[0-9]{1,2}))?([" + WS + r"]*)",
        "",
    ),
}

#: Dialect name -> the rewrites that turn its spelling into the default one, applied in
#: order as ``(pattern, replacement)``: every match of the pattern is replaced by the
#: replacement as literal text (no group references, which Python and JavaScript write
#: differently). Harte is read by structure instead (``PATTERNS["harte"]`` and the
#: ``HARTE_*`` tables), since its bass is a degree that depends on the root.
#:
#: - ``default``: the chart spellings :func:`chordsym.parse_chord` reads; no rewrite.
#: - ``chordonomicon``: the Chordonomicon corpus writes ``#`` as ``s`` (``Cs``,
#:   ``Fsmin``, ``A/Cs``, ``Emajs9``) and a power chord as ``no3d`` (``Gno3d``).
DIALECT_REWRITES: dict[str, list[tuple[str, str]]] = {
    "default": [],
    "chordonomicon": [
        (r"(?<=[A-G])s(?!us)", "#"),  # a sharp after a root or bass letter, not sus
        (r"(?<!u)s(?=[0-9])", "#"),  # a sharp before a number (majs9), not sus4
        (r"(?:(?<=[A-G])|(?<=[A-G][#b]))no3d", "5"),  # Gno3d is G5
        (r"no3d", "no3"),  # C7no3d is C7 without its third
        (
            r"(?:(?<=[A-G])|(?<=[A-G][#b]))hdim7",
            "m7b5",
        ),  # Chdim7 is the half-diminished
    ],
}

#: Harte (2005) shorthands and their default spellings (``C:hdim7`` reads as ``Cm7b5``).
HARTE_SHORTHANDS = {
    "maj": "",
    "min": "m",
    "dim": "dim",
    "aug": "aug",
    "maj7": "maj7",
    "min7": "m7",
    "7": "7",
    "dim7": "dim7",
    "hdim7": "m7b5",
    "minmaj7": "mmaj7",
    "maj6": "6",
    "min6": "m6",
    "9": "9",
    "maj9": "maj9",
    "min9": "m9",
    "11": "11",
    "min11": "m11",
    "13": "13",
    "maj13": "maj13",
    "min13": "m13",
    "sus2": "sus2",
    "sus4": "sus4",
    "5": "5",
}

#: Harte interval lists without a shorthand (``C:(1,b3,5)``) that have a default spelling;
#: any other list is not read.
HARTE_INTERVAL_SETS = {
    "1,3,5": "",
    "1,b3,5": "m",
    "1,3,5,b7": "7",
    "1,b3,5,b7": "m7",
    "1,5": "5",
    "1,3,#5": "aug",
    "1,b3,b5": "dim",
    "1,3,#5,b7": "aug7",
    "1,2,5": "sus2",
    "1,4,5": "sus4",
    "1,3,5,7": "maj7",
    "1,b3,b5,b7": "m7b5",
    "1,b3,b5,bb7": "dim7",
}

#: A seventh added in parentheses, by shorthand: ``C:min(b7)`` is ``Cm7``, ``C:sus4(b7)``
#: is ``C7sus4``, ``C:dim(b7)`` is ``Cm7b5``. A seventh added to any other shorthand is
#: not read. (Looked up only: a JavaScript object reorders integer-like keys.)
HARTE_SEVENTHS = {
    "maj": {"b7": "7", "7": "maj7"},
    "min": {"b7": "m7", "7": "mmaj7"},
    "dim": {"bb7": "dim7", "b7": "m7b5"},
    "aug": {"b7": "aug7", "7": "augmaj7"},
    "sus4": {"b7": "7sus4", "7": "sus4maj7"},
    "sus2": {"b7": "7sus2", "7": "sus2maj7"},
}

#: Other degrees added in parentheses after a shorthand (``C:maj(9)`` is ``Cadd9``), as
#: default suffix pieces appended in this order (pairs, not a mapping, because the order
#: matters and a JavaScript object would put integer-like keys first). A list with any
#: other item (an omission such as ``*3``) is not read.
HARTE_ADDED = (
    ("2", "add2"),
    ("4", "add4"),
    ("6", "add6"),
    ("9", "add9"),
    ("11", "add11"),
    ("13", "add13"),
    ("b5", "(b5)"),
    ("#5", "(#5)"),
    ("b9", "(b9)"),
    ("#9", "(#9)"),
    ("#11", "(#11)"),
    ("b13", "(b13)"),
)

#: A Harte bass degree -> semitones above the root (``C:maj/3`` has an E in the bass).
HARTE_DEGREES = {
    "1": 0,
    "b2": 1,
    "2": 2,
    "#2": 3,
    "b3": 3,
    "3": 4,
    "4": 5,
    "#4": 6,
    "b5": 6,
    "5": 7,
    "#5": 8,
    "b6": 8,
    "6": 9,
    "bb7": 9,
    "b7": 10,
    "7": 11,
    "b9": 1,
    "9": 2,
    "#9": 3,
    "11": 5,
    "#11": 6,
    "b13": 8,
    "13": 9,
}

#: The 17 detailed chord qualities (what :func:`chordsym.chord_quality` returns), in no
#: musical order. Each row: ``intervals`` (semitones above the root, ascending, root first),
#: ``roles`` (one lead-sheet role per interval), ``short`` (how a chord name shows it after
#: the root: ``m``, ``°``, ``ø7``), ``symbol`` (the lead-sheet suffix: ``m``, ``dim``,
#: ``m7b5``), ``minorish`` (Roman analysis writes the numeral lowercase) and ``mark`` (the
#: colour after a Roman numeral or Nashville number: ``°``, ``+``, ``7``, ``ø``). Ids follow
#: Harte's shorthands where one exists. The same table as thoremin's harmony layer.
QUALITIES = {
    "maj": {
        "intervals": (0, 4, 7),
        "roles": ("1", "3", "5"),
        "short": "",
        "symbol": "",
        "minorish": False,
        "mark": "",
    },
    "min": {
        "intervals": (0, 3, 7),
        "roles": ("1", "b3", "5"),
        "short": "m",
        "symbol": "m",
        "minorish": True,
        "mark": "",
    },
    "dim": {
        "intervals": (0, 3, 6),
        "roles": ("1", "b3", "b5"),
        "short": "°",
        "symbol": "dim",
        "minorish": True,
        "mark": "°",
    },
    "aug": {
        "intervals": (0, 4, 8),
        "roles": ("1", "3", "#5"),
        "short": "+",
        "symbol": "aug",
        "minorish": False,
        "mark": "+",
    },
    "5": {
        "intervals": (0, 7),
        "roles": ("1", "5"),
        "short": "5",
        "symbol": "5",
        "minorish": False,
        "mark": "5",
    },
    "maj7": {
        "intervals": (0, 4, 7, 11),
        "roles": ("1", "3", "5", "7"),
        "short": "maj7",
        "symbol": "maj7",
        "minorish": False,
        "mark": "maj7",
    },
    "7": {
        "intervals": (0, 4, 7, 10),
        "roles": ("1", "3", "5", "b7"),
        "short": "7",
        "symbol": "7",
        "minorish": False,
        "mark": "7",
    },
    "min7": {
        "intervals": (0, 3, 7, 10),
        "roles": ("1", "b3", "5", "b7"),
        "short": "m7",
        "symbol": "m7",
        "minorish": True,
        "mark": "7",
    },
    "hdim7": {
        "intervals": (0, 3, 6, 10),
        "roles": ("1", "b3", "b5", "b7"),
        "short": "ø7",
        "symbol": "m7b5",
        "minorish": True,
        "mark": "ø",
    },
    "dim7": {
        "intervals": (0, 3, 6, 9),
        "roles": ("1", "b3", "b5", "bb7"),
        "short": "°7",
        "symbol": "dim7",
        "minorish": True,
        "mark": "°7",
    },
    "minmaj7": {
        "intervals": (0, 3, 7, 11),
        "roles": ("1", "b3", "5", "7"),
        "short": "m(maj7)",
        "symbol": "mMaj7",
        "minorish": True,
        "mark": "maj7",
    },
    "augmaj7": {
        "intervals": (0, 4, 8, 11),
        "roles": ("1", "3", "#5", "7"),
        "short": "+maj7",
        "symbol": "augMaj7",
        "minorish": False,
        "mark": "+maj7",
    },
    "sus2": {
        "intervals": (0, 2, 7),
        "roles": ("1", "2", "5"),
        "short": "sus2",
        "symbol": "sus2",
        "minorish": False,
        "mark": "sus2",
    },
    "sus4": {
        "intervals": (0, 5, 7),
        "roles": ("1", "4", "5"),
        "short": "sus4",
        "symbol": "sus4",
        "minorish": False,
        "mark": "sus4",
    },
    "maj6": {
        "intervals": (0, 4, 7, 9),
        "roles": ("1", "3", "5", "6"),
        "short": "6",
        "symbol": "6",
        "minorish": False,
        "mark": "6",
    },
    "min6": {
        "intervals": (0, 3, 7, 9),
        "roles": ("1", "b3", "5", "6"),
        "short": "m6",
        "symbol": "m6",
        "minorish": True,
        "mark": "6",
    },
    "add9": {
        "intervals": (0, 2, 4, 7),
        "roles": ("1", "9", "3", "5"),
        "short": "add9",
        "symbol": "add9",
        "minorish": False,
        "mark": "add9",
    },
}

#: The quality ids in table order (a separate tuple: the ids ``"5"`` and ``"7"`` are
#: integer-like, so a JavaScript object would list them first; the twin reads this).
QUALITY_IDS = tuple(QUALITIES)

#: Roman numerals: the semitones above the tonic of the seven degrees (I to VII), on the
#: major scale and on the natural-minor scale, and the readings of a minor key
#: (``minor_reference``): ``parallel`` reads every key on the major scale (``i bIII iv bVI
#: bVII``), ``relative`` reads a minor key on its natural-minor scale (``i III iv VI VII``).
ROMAN_SCALES = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "natural_minor": (0, 2, 3, 5, 7, 8, 10),
}
ROMAN_MINOR_REFERENCES = ("parallel", "relative")
#: A Roman numeral's extension -> the chord-symbol suffix it spells.
ROMAN_EXTENSIONS = {
    "": "",
    "7": "7",
    "maj7": "maj7",
    "M7": "maj7",
    "\u03947": "maj7",
    "\u0394": "maj7",
    "\u22067": "maj7",
    "\u2206": "maj7",
    "6": "6",
    "9": "9",
    "add9": "add9",
    "11": "11",
    "13": "13",
}


def compile_pattern(name: str) -> re.Pattern:
    """The compiled :data:`PATTERNS` entry ``name`` (Python side only; not generated)."""
    source, flags = PATTERNS[name]
    return re.compile(source, re.DOTALL if "s" in flags else 0)


#: Natural-note pitch classes and accidental offsets.
PITCH_CLASSES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
ACCIDENTALS = {"#": 1, "b": -1, "": 0}

#: Note names by pitch class, spelled with sharps or with flats.
SHARP_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
FLAT_NAMES = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")

#: Keys whose signatures use flats, as tonic pitch classes: F Bb Eb Ab Db Gb; d g c f bb eb.
FLAT_MAJOR_TONICS = (5, 10, 3, 8, 1, 6)
FLAT_MINOR_TONICS = (2, 7, 0, 5, 10, 3)

#: Qualities each scale degree (semitones above the tonic) takes in a key.
MAJOR_KEY = {
    0: ("major",),
    2: ("minor",),
    4: ("minor",),
    5: ("major",),
    7: ("major",),
    9: ("minor",),
    11: ("diminished", "minor"),
}
MINOR_KEY = {
    0: ("minor",),
    2: ("diminished", "minor"),
    3: ("major",),
    5: ("minor",),
    7: ("minor", "major"),  # the harmonic-minor V is at home in a minor key
    8: ("major",),
    10: ("major",),
}

#: Key estimation: score of a chord that is the key's tonic, a diatonic chord, and the
#: bonus for a song starting or ending on the tonic chord.
KEY_WEIGHTS = {"tonic": 2.0, "diatonic": 1.0, "outside": 0.0, "ends": 2.0}

#: Key finding by profile: how well each pitch class (semitones above the tonic) fits a
#: major and a minor key. Krumhansl and Kessler's probe-tone ratings (Krumhansl, *Cognitive
#: Foundations of Musical Pitch*, 1990); Temperley's (*The Cognition of Basic Musical
#: Structures*, 2001); Albrecht and Shanahan's (*Music Perception* 31(1), 2013).
KEY_PROFILES = {
    "krumhansl_kessler": {
        "major": (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88),
        "minor": (6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17),
    },
    "temperley": {
        "major": (5.0, 2.0, 3.5, 2.0, 4.5, 4.0, 2.0, 4.5, 2.0, 3.5, 1.5, 4.0),
        "minor": (5.0, 2.0, 3.5, 4.5, 2.0, 4.0, 2.0, 4.5, 3.5, 2.0, 1.5, 4.0),
    },
    "albrecht_shanahan": {
        "major": (0.238, 0.006, 0.111, 0.006, 0.137, 0.094, 0.016, 0.214, 0.009, 0.080, 0.008, 0.081),
        "minor": (0.220, 0.006, 0.104, 0.123, 0.019, 0.103, 0.012, 0.214, 0.062, 0.022, 0.061, 0.052),
    },
}  # fmt: skip

#: The lead of the best key over the runner-up (in correlation) from which it counts as clear.
KEY_CLEAR_MARGIN = 0.2

#: The version of the rules that class a note over a chord (``chordsym.over_chord``): raise it
#: when a note's role or class changes, so labels stored with it can be told apart. Version 1 is
#: leadchart's; version 2 puts a b7 outside a chord that states a major seventh, and names
#: the second of a sus4 chord with a seventh (C9sus4) its 9.
NOTE_RULES_VERSION = 2

#: A note that is not a chord tone, by semitones above the chord's root (0, the root, always is one).
UPPER_NAMES = (
    "R", "b9", "9", "#9", "3", "11", "#11", "5", "b13", "13", "b7", "7",
)  # fmt: skip

#: The upper structures that are altered: at home over a dominant chord only.
ALTERED_TENSIONS = ("b9", "#9", "#11", "b13")
