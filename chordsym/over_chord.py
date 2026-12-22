"""What a note is over a chord: its role (``3``, ``b7``, ``#11``) and whether it fits.

:func:`note_over_chord` names a note as the chord's own tone or as an upper structure, and
classes it by the chord-scale rules, version :data:`RULES_VERSION`:

- ``chord_tone``: one of the chord's tones; its root always is, stated or not;
- ``avoid``: a half step above a chord tone (``11`` over major, ``b13`` over minor, ``b9``
  over anything but a dominant), or the third over a sus4 chord;
- ``tension``: an upper structure that is available. The altered ones (``b9 #9 #11 b13``)
  are over a dominant (``3`` or ``4``, with ``b7``), as are the Lydian ``#11`` over a major
  chord and ``b13`` over a half-diminished one; a seventh over a chord without one is too;
- ``outside``: any other altered note, and a ``b7`` over a chord with a major seventh
  (over one with a 13 too, it is a half step above that: ``avoid``).

The chord is given as semitones above its root, so any chord will do, not only the
qualities :func:`chordsym.quality_info` lists. Whether an ``outside`` note is a blue note is a
question about the key, not the chord.

>>> note_over_chord(5, root=0, chord=(0, 4, 7))  # F over C: the avoid 11
('11', 'avoid')
>>> note_over_chord(6, root=0, chord=(0, 4, 7))  # F# over C: the Lydian #11
('#11', 'tension')
>>> note_over_chord(69, root=65, chord=(0, 4, 7))  # A4 over F: pitches and pitch classes both work
('3', 'chord_tone')

From a chord symbol, the root is ``parse_chord(s)[0]`` and the tones are ``chord_tones(s)``:

>>> from chordsym import chord_tones, parse_chord
>>> root = parse_chord("G7")[0]
>>> note_over_chord(8, root=root, chord=[t - root for t in chord_tones("G7")])  # Ab over G7
('b9', 'tension')
"""

from __future__ import annotations

from collections.abc import Iterable
from operator import index

from chordsym import _grammar

#: The version of the classification rules; it changes when a role or a class does.
RULES_VERSION = _grammar.NOTE_RULES_VERSION


def _whole(n: int) -> int:
    """``n`` as an int; TypeError when it is not a whole number (or is a bool)."""
    if isinstance(n, bool):
        raise TypeError(f"Pitches and chord tones are whole numbers, not {n!r}")
    return index(n)


def chord_tone_name(interval: int, chord: Iterable[int]) -> str:
    """The name, within ``chord``, of its tone ``interval`` semitones above its root.

    >>> [chord_tone_name(i, (0, 4, 7, 10, 3)) for i in (0, 4, 7, 10, 3)]
    ['R', '3', '5', 'b7', '#9']
    >>> chord_tone_name(9, (0, 3, 6, 9)), chord_tone_name(5, (0, 5, 7)), chord_tone_name(11, (0, 4, 7, 11))
    ('bb7', '4', '7')
    """
    tones = {_whole(c) % 12 for c in chord}
    has_third = bool(tones & {3, 4})
    seventh = bool(tones & {10, 11})
    return {
        0: "R",
        1: "b9",
        2: "9" if has_third or (5 in tones and seventh) else "2",
        3: "#9" if 4 in tones else "b3",
        4: "3",
        5: "11" if has_third else "4",
        6: "#11" if 7 in tones else "b5",
        7: "5",
        8: "b13" if 7 in tones else "#5",
        9: "bb7" if {3, 6} <= tones and not seventh else "13" if seventh else "6",
        10: "b7",
        11: "7",
    }[_whole(interval) % 12]


def note_over_chord(pitch: int, *, root: int, chord: Iterable[int]) -> tuple[str, str]:
    """``(role, class)`` of ``pitch`` over a chord: see the module's rules.

    ``pitch`` and ``root`` are pitch classes or MIDI notes (only their difference counts);
    ``chord`` is the chord's tones as semitones above its root, ``(0, 4, 7, 10)`` for a
    dominant seventh. ``class`` is ``chord_tone``, ``tension``, ``avoid`` or ``outside``.
    All are whole numbers (a float raises TypeError).

    >>> note_over_chord(65, root=60, chord=(0, 4, 7)), note_over_chord(70, root=60, chord=(0, 3, 6, 9))
    (('11', 'avoid'), ('b7', 'avoid'))
    >>> note_over_chord(64, root=60, chord=(0, 5, 7)), note_over_chord(61, root=60, chord=(0, 5, 7, 10))
    (('3', 'avoid'), ('b9', 'tension'))
    """
    tones = {0, *(_whole(c) % 12 for c in chord)}
    interval = (_whole(pitch) - _whole(root)) % 12
    if interval in tones:
        return chord_tone_name(interval, tones), "chord_tone"
    # A minor third is a b3 over a chord without a major third (sus, power), else a #9.
    role = "b3" if interval == 3 and 4 not in tones else _grammar.UPPER_NAMES[interval]
    altered = role in _grammar.ALTERED_TENSIONS
    sus4 = 5 in tones and not tones & {3, 4}
    dominant = 10 in tones and (4 in tones or sus4)
    if interval == 4 and sus4:
        return role, "avoid"  # the third against a suspended fourth
    if (interval - 1) % 12 in tones and not (dominant and altered):
        return role, "avoid"  # a half step above a chord tone
    if interval == 10 and 11 in tones:
        return role, "outside"  # a b7 against a stated major seventh
    if altered and not dominant:
        lydian = role == "#11" and 4 in tones
        locrian = role == "b13" and {3, 6} <= tones
        return role, "tension" if lydian or locrian else "outside"
    return role, "tension"
