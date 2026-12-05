"""The detailed quality of a chord: one of 17 (``maj7``, ``min7``, ``hdim7``, ``sus4``, ...).

:func:`chordsym.parse_chord` stays coarse (major, minor, diminished, open).
:func:`chord_quality` names the quality at the level a lead sheet does, and
:func:`quality_info` gives that quality's table row (intervals, roles, symbol): the
``QUALITIES`` table in ``chordsym._grammar``, which the TypeScript twin reads too.

>>> chord_quality("Am7"), chord_quality("Bm7b5"), chord_quality("G13"), chord_quality("Csus4")
('min7', 'hdim7', '7', 'sus4')
>>> quality_info("hdim7")["intervals"], quality_info("hdim7")["symbol"]
([0, 3, 6, 10], 'm7b5')
"""

from __future__ import annotations

from chordsym import _grammar
from chordsym.dialects import Dialect, resolve_dialect
from chordsym.parse import chord_tones, parse_chord

_ROOT_RE = _grammar.compile_pattern("root")


def _json(value):
    """A table value in its public form: tuples as lists (what both twins return)."""
    if isinstance(value, (tuple, list)):
        return [_json(v) for v in value]
    return value


def quality_info(quality: str) -> dict:
    """The table row of ``quality``: ``intervals``, ``roles``, ``short``, ``symbol``, ``minorish``, ``mark``.

    ``symbol`` is the lead-sheet suffix a display prints; two of them (``mMaj7``,
    ``augMaj7``) are not spellings :func:`chordsym.parse_chord` reads (it reads ``mmaj7``,
    ``augmaj7``), so do not feed it back.

    Raises ValueError for a name that is not one of the 17 qualities (:data:`QUALITY_IDS`).

    >>> quality_info("sus4")
    {'intervals': [0, 5, 7], 'roles': ['1', '4', '5'], 'short': 'sus4', 'symbol': 'sus4', 'minorish': False, 'mark': 'sus4'}
    >>> quality_info("nope")
    Traceback (most recent call last):
    ...
    ValueError: Unknown chord quality 'nope'; one of ('maj', 'min', 'dim', 'aug', '5', 'maj7', '7', 'min7', 'hdim7', 'dim7', 'minmaj7', 'augmaj7', 'sus2', 'sus4', 'maj6', 'min6', 'add9')
    """
    row = _grammar.QUALITIES.get(quality) if isinstance(quality, str) else None
    if row is None:
        raise ValueError(f"Unknown chord quality {quality!r}; one of {QUALITY_IDS}")
    return {key: _json(value) for key, value in row.items()}


#: The 17 quality ids, in table order.
QUALITY_IDS = _grammar.QUALITY_IDS


def chord_quality(symbol: str, *, dialect: str | Dialect = "default") -> str | None:
    """The detailed quality id of ``symbol`` (one of :data:`QUALITY_IDS`), or None for a non-chord.

    Read from the chord's tones: extensions and alterations fold onto the nearest quality,
    so ``C9`` and ``C13`` are ``7``, ``Cmaj9`` is ``maj7``, ``C7b5`` is ``7``, ``Cm9`` is
    ``min7``, ``Cm6/9`` is ``min6``, ``C6/9`` is ``maj6``, ``C7sus4`` is ``sus4``, ``Cm(add9)``
    is ``min``. An augmented seventh (``C+7``) is ``aug``, since the table has no
    ``aug7``. A minor chord with a flat fifth (``C-7b5``) is ``hdim7``, or ``dim`` without a
    seventh. A bass note is ignored, as in :func:`chordsym.parse_chord`.

    >>> [chord_quality(c) for c in ("C", "Cm", "C°", "C+", "C5", "CΔ7", "C7", "Cm7", "Cø", "Co7")]
    ['maj', 'min', 'dim', 'aug', '5', 'maj7', '7', 'min7', 'hdim7', 'dim7']
    >>> [chord_quality(c) for c in ("CmΔ7", "Caugmaj7", "Csus2", "Csus4", "C6", "Cm6", "Cadd9", "Bridge")]
    ['minmaj7', 'augmaj7', 'sus2', 'sus4', 'maj6', 'min6', 'add9', None]
    >>> chord_quality("C:hdim7", dialect="harte"), chord_quality("A/C#")
    ('hdim7', 'maj')
    """
    parsed = parse_chord(symbol, dialect=dialect)
    tones = chord_tones(symbol, dialect=dialect, bass_first=False)
    if parsed is None or tones is None:
        return None
    root, coarse = parsed
    degrees = {(tone - root) % 12 for tone in tones}
    match = _ROOT_RE.fullmatch(resolve_dialect(dialect)(symbol).strip())
    rest = match.group(3) if match else ""
    if coarse == "open":
        if 5 in degrees:
            return "sus4"
        return "sus2" if 2 in degrees else "5"
    if coarse == "diminished":
        if 9 in degrees:
            return "dim7"
        return "hdim7" if 10 in degrees or "ø" in rest else "dim"
    if coarse == "minor":
        if 6 in degrees and 7 not in degrees:  # Cm7b5 spelled C-7b5: a diminished fifth
            return "hdim7" if 10 in degrees else "dim"
        if 11 in degrees:
            return "minmaj7"
        if 10 in degrees:
            return "min7"
        return "min6" if 9 in degrees else "min"
    if 8 in degrees and 7 not in degrees and 6 not in degrees:  # not 7alt
        return "augmaj7" if 11 in degrees else "aug"
    if 11 in degrees:
        return "maj7"
    if 10 in degrees:
        return "7"
    if 9 in degrees:
        return "maj6"
    return "add9" if 2 in degrees else "maj"
