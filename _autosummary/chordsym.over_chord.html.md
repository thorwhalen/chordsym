# chordsym.over_chord

What a note is over a chord: its role (`3`, `b7`, `#11`) and whether it fits.

[`note_over_chord()`](#chordsym.over_chord.note_over_chord) names a note as the chord’s own tone or as an upper structure, and
classes it by the chord-scale rules, version [`RULES_VERSION`](#chordsym.over_chord.RULES_VERSION):

- `chord_tone`: one of the chord’s tones; its root always is, stated or not;
- `avoid`: a half step above a chord tone (`11` over major, `b13` over minor, `b9`
  over anything but a dominant), or the third over a sus4 chord;
- `tension`: an upper structure that is available. The altered ones (`b9 #9 #11 b13`)
  are over a dominant (`3` or `4`, with `b7`), as are the Lydian `#11` over a major
  chord and `b13` over a half-diminished one; a seventh over a chord without one is too;
- `outside`: any other altered note, and a `b7` over a chord with a major seventh
  (over one with a 13 too, it is a half step above that: `avoid`).

The chord is given as semitones above its root, so any chord will do, not only the
qualities [`chordsym.quality_info()`](chordsym.html.md#chordsym.quality_info) lists. Whether an `outside` note is a blue note is a
question about the key, not the chord.

```pycon
>>> note_over_chord(5, root=0, chord=(0, 4, 7))  # F over C: the avoid 11
('11', 'avoid')
>>> note_over_chord(6, root=0, chord=(0, 4, 7))  # F# over C: the Lydian #11
('#11', 'tension')
>>> note_over_chord(69, root=65, chord=(0, 4, 7))  # A4 over F: pitches and pitch classes both work
('3', 'chord_tone')
```

From a chord symbol, the root is `parse_chord(s)[0]` and the tones are `chord_tones(s)`:

```pycon
>>> from chordsym import chord_tones, parse_chord
>>> root = parse_chord("G7")[0]
>>> note_over_chord(8, root=root, chord=[t - root for t in chord_tones("G7")])  # Ab over G7
('b9', 'tension')
```

### Module Attributes

| [`RULES_VERSION`](#chordsym.over_chord.RULES_VERSION)   | The version of the classification rules; it changes when a role or a class does.   |
|------------------------------------------------------------------|------------------------------------------------------------------------------------|

### Functions

| [`chord_tone_name`](#chordsym.over_chord.chord_tone_name)(interval, chord)        | The name, within `chord`, of its tone `interval` semitones above its root.   |
|------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`note_over_chord`](#chordsym.over_chord.note_over_chord)(pitch, \*, root, chord) | `(role, class)` of `pitch` over a chord: see the module's rules.             |

### chordsym.over_chord.RULES_VERSION *= 2*

The version of the classification rules; it changes when a role or a class does.

### chordsym.over_chord.chord_tone_name(interval, chord)

The name, within `chord`, of its tone `interval` semitones above its root.

```pycon
>>> [chord_tone_name(i, (0, 4, 7, 10, 3)) for i in (0, 4, 7, 10, 3)]
['R', '3', '5', 'b7', '#9']
>>> chord_tone_name(9, (0, 3, 6, 9)), chord_tone_name(5, (0, 5, 7)), chord_tone_name(11, (0, 4, 7, 11))
('bb7', '4', '7')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.over_chord.note_over_chord(pitch, `*`, root, chord)

`(role, class)` of `pitch` over a chord: see the module’s rules.

`pitch` and `root` are pitch classes or MIDI notes (only their difference counts);
`chord` is the chord’s tones as semitones above its root, `(0, 4, 7, 10)` for a
dominant seventh. `class` is `chord_tone`, `tension`, `avoid` or `outside`.
All are whole numbers (a float raises TypeError).

```pycon
>>> note_over_chord(65, root=60, chord=(0, 4, 7)), note_over_chord(70, root=60, chord=(0, 3, 6, 9))
(('11', 'avoid'), ('b7', 'avoid'))
>>> note_over_chord(64, root=60, chord=(0, 5, 7)), note_over_chord(61, root=60, chord=(0, 5, 7, 10))
(('3', 'avoid'), ('b9', 'tension'))
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
