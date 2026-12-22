# chordsym

chordsym: chord symbols without dependencies — parse, pitch classes, keys, transposition.

```pycon
>>> from chordsym import parse_chord, transpose_chord, estimate_key
>>> parse_chord("Am7"), transpose_chord("Am7", 2), estimate_key(["Am", "Dm", "E7"])
((9, 'minor'), 'Bm7', Key(tonic=9, minor=True))
>>> parse_chord("Fsmin", dialect="chordonomicon"), parse_chord("C:maj7", dialect="harte")
((6, 'minor'), (0, 'major'))
```

### Functions

| [`chord_function`](#chordsym.chord_function)(symbol, key, \*[, dialect])         | `"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.        |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| [`chord_quality`](#chordsym.chord_quality)(symbol, \*[, dialect])               | The detailed quality id of `symbol` (one of `QUALITY_IDS`), or None for a non-chord.     |
| [`chord_tones`](#chordsym.chord_tones)(symbol, \*[, dialect, bass_first])     | The chord's pitch classes, bass first (the root, or the bass of a slash chord).          |
| [`estimate_key`](#chordsym.estimate_key)(symbols, \*[, dialect])               | The key that best explains a song's chords, in order; None if there are no chords.       |
| [`is_chord_token`](#chordsym.is_chord_token)(token, \*[, dialect])               | True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`).                |
| [`key_from_histogram`](#chordsym.key_from_histogram)(histogram, \*[, profile])       | `(key, confidence)` of the best key for a pitch-class histogram; None if it is empty.    |
| [`key_name`](#chordsym.key_name)(key, \*[, flats])                         | `"G"`, `"Bb"`, `"F#m"`: the key spelled as its tonic chord.                              |
| [`key_scores`](#chordsym.key_scores)(histogram, \*[, profile])               | All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first.    |
| [`note_over_chord`](#chordsym.note_over_chord)(pitch, \*, root, chord)            | `(role, class)` of `pitch` over a chord: see the module's rules.                         |
| [`parse_chord`](#chordsym.parse_chord)(symbol, \*[, dialect])                 | `(root pitch class, quality)`, or None for what is not a chord.                          |
| [`quality_info`](#chordsym.quality_info)(quality)                              | The table row of `quality`: `intervals`, `roles`, `short`, `symbol`, `minorish`, `mark`. |
| [`realise`](#chordsym.realise)(token, key, \*[, minor_reference])         | The chord symbol of Roman numeral `token` in `key`; None if `token` is not a numeral.    |
| [`respell`](#chordsym.respell)(symbol, \*, flats)                         | `symbol` with the same pitches, its root and bass spelled with flats or sharps.          |
| [`slash_bass`](#chordsym.slash_bass)(symbol, \*[, dialect])                  | The bass pitch class of a slash chord, or None (not a chord, or no bass).                |
| [`transpose_chord`](#chordsym.transpose_chord)(symbol, semitones, \*[, flats])    | `symbol` moved by `semitones`: root and bass move, the rest is kept as written.          |
| [`transposition_table`](#chordsym.transposition_table)(symbols, semitones, \*[, ...]) | The chords of a song moved by `semitones`, spelled for the new key.                      |
| [`uses_flats`](#chordsym.uses_flats)(key)                                    | Whether chords in `key` are spelled with flats (Bb, Eb) rather than sharps.              |

### Classes

| [`Key`](#chordsym.Key)(tonic[, minor])   | A key: its tonic as a pitch class (C = 0, C# = 1, .   |
|------------------------------------------------------------------------|-------------------------------------------------------|

### *class* chordsym.Key(tonic, minor=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A key: its tonic as a pitch class (C = 0, C# = 1, … B = 11), major or minor.

### chordsym.chord_function(symbol, key, `*`, dialect='default')

`"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.

`dialect` names how `symbol` is spelled, as in [`chordsym.parse_chord()`](#chordsym.parse_chord).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.chord_quality(symbol, `*`, dialect='default')

The detailed quality id of `symbol` (one of `QUALITY_IDS`), or None for a non-chord.

Read from the chord’s tones: extensions and alterations fold onto the nearest quality,
so `C9` and `C13` are `7`, `Cmaj9` is `maj7`, `C7b5` is `7`, `Cm9` is
`min7`, `Cm6/9` is `min6`, `C6/9` is `maj6`, `C7sus4` is `sus4`, `Cm(add9)`
is `min`. An augmented seventh (`C+7`) is `aug`, since the table has no
`aug7`. A minor chord with a flat fifth (`C-7b5`) is `hdim7`, or `dim` without a
seventh. A bass note is ignored, as in [`chordsym.parse_chord()`](#chordsym.parse_chord).

```pycon
>>> [chord_quality(c) for c in ("C", "Cm", "C°", "C+", "C5", "CΔ7", "C7", "Cm7", "Cø", "Co7")]
['maj', 'min', 'dim', 'aug', '5', 'maj7', '7', 'min7', 'hdim7', 'dim7']
>>> [chord_quality(c) for c in ("CmΔ7", "Caugmaj7", "Csus2", "Csus4", "C6", "Cm6", "Cadd9", "Bridge")]
['minmaj7', 'augmaj7', 'sus2', 'sus4', 'maj6', 'min6', 'add9', None]
>>> chord_quality("C:hdim7", dialect="harte"), chord_quality("A/C#")
('hdim7', 'maj')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.chord_tones(symbol, `*`, dialect='default', bass_first=True)

The chord’s pitch classes, bass first (the root, or the bass of a slash chord).

With `bass_first=False` the tones keep the chord’s own root-position order and the
bass is not moved (read it with [`slash_bass()`](#chordsym.slash_bass)).

Triads by quality (`m`, `dim`, `aug`/`+`, `sus2`, `sus4`, `5`), then
sevenths (`7`, `maj7`/`Δ`/`∆`, `dim7`/`o7`, `m7b5`), sixths and added ninths.
`None` for what [`chordsym.parse_chord()`](#chordsym.parse_chord) does not read as a chord (in
`dialect`).

```pycon
>>> chord_tones("Co7"), chord_tones("CΔ"), chord_tones("C-Δ7")
((0, 3, 6, 9), (0, 4, 7, 11), (0, 3, 7, 11))
>>> chord_tones("A:min7", dialect="harte"), chord_tones("C:maj/3", dialect="harte")
((9, 0, 4, 7), (4, 0, 7))
>>> chord_tones("C6/9"), chord_tones("C69")
((0, 4, 7, 9, 2), (0, 4, 7, 9, 2))
>>> chord_tones("C/G"), chord_tones("C/G", bass_first=False)
((7, 0, 4), (0, 4, 7))
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`int`](https://docs.python.org/3/builtins/functions.html#int), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.estimate_key(symbols, `*`, dialect='default')

The key that best explains a song’s chords, in order; None if there are no chords.

Each chord scores for a key when it belongs to it, and more when it is its
tonic; a song that starts or ends on a key’s tonic chord scores extra for
that key. Ties go to the major key, and to the lower tonic. `dialect` names
how `symbols` are spelled, as in [`chordsym.parse_chord()`](#chordsym.parse_chord).

```pycon
>>> estimate_key(["Cs", "Fs", "Gs", "Cs"], dialect="chordonomicon")
Key(tonic=1, minor=False)
```

* **Return type:**
  [`Key`](chordsym.keys.html.md#chordsym.keys.Key) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.is_chord_token(token, `*`, dialect='default')

True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`).

`dialect` is how `token` is spelled: a name in `chordsym.DIALECTS` or a
function into the default spelling (see [`chordsym.dialects`](chordsym.dialects.html.md#module-chordsym.dialects)).

```pycon
>>> is_chord_token("Bb7(4)(9)"), is_chord_token("A7/sus4"), is_chord_token("Bridge")
(True, True, False)
>>> is_chord_token("Gno3d"), is_chord_token("Gno3d", dialect="chordonomicon")
(False, True)
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### chordsym.key_from_histogram(histogram, `*`, profile='krumhansl_kessler')

`(key, confidence)` of the best key for a pitch-class histogram; None if it is empty.

Arguments as in [`key_scores()`](#chordsym.key_scores). The confidence is the best key’s correlation, scaled
down when its lead over the runner-up is under 0.2: near 1 for a clear, well-fitting key,
near 0 for a near-tie, often between a major key and its relative minor. It ranks results
and is not a probability.

```pycon
>>> key_from_histogram([0] * 12) is None
True
>>> key_from_histogram([1] * 12)  # every pitch class alike: no key stands out
(Key(tonic=0, minor=False), 0.0)
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](chordsym.keys.html.md#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.key_name(key, `*`, flats=None)

`"G"`, `"Bb"`, `"F#m"`: the key spelled as its tonic chord.

```pycon
>>> key_name(Key(10)), key_name(Key(6, minor=True)), key_name(Key(6, minor=True), flats=True)
('Bb', 'F#m', 'Gbm')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.key_scores(histogram, `*`, profile='krumhansl_kessler')

All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first.

`histogram` is how much each pitch class sounds, C first: 12 counts or total durations
(a list, not a mapping from pitch class to count).
`profile` is a name in `KEY_PROFILES`, or your own `{"major": 12 weights,
"minor": 12 weights}`, tonic first. Ties go to the lower tonic, then to the major key.

```pycon
>>> [key for key, _ in key_scores([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])[:2]]
[Key(tonic=0, minor=False), Key(tonic=9, minor=True)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](chordsym.keys.html.md#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### chordsym.note_over_chord(pitch, `*`, root, chord)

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

### chordsym.parse_chord(symbol, `*`, dialect='default')

`(root pitch class, quality)`, or None for what is not a chord.

The quality is `"major"`, `"minor"`, `"diminished"`, or `"open"` (a
suspended or power chord, which has no third). A bass note is ignored. What
the chart parser would not read as a chord ([`is_chord_token()`](#chordsym.is_chord_token)) is not one.
`dialect` is how `symbol` is spelled: a name in `chordsym.DIALECTS` (the
default reads chart spellings, `"chordonomicon"` and `"harte"` those corpora’s)
or a function into the default spelling (see [`chordsym.dialects`](chordsym.dialects.html.md#module-chordsym.dialects)).

Results are remembered (up to `PARSE_CACHE_SIZE`), keyed on the symbol and
the dialect’s function, so a dialect must be pure; results are immutable tuples, so
sharing them is safe.

```pycon
>>> parse_chord("F#m7"), parse_chord("Bbmaj7/D"), parse_chord("A7sus4"), parse_chord("Bm7b5")
((6, 'minor'), (10, 'major'), (9, 'open'), (11, 'diminished'))
>>> parse_chord("C-7"), parse_chord("Bridge"), parse_chord("Co7"), parse_chord("CΔ7")
((0, 'minor'), None, (0, 'diminished'), (0, 'major'))
>>> parse_chord("CmΔ7"), parse_chord("C∆")
((0, 'minor'), (0, 'major'))
>>> parse_chord("A/Cs", dialect="chordonomicon"), parse_chord("N", dialect="harte")
((9, 'major'), None)
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`int`](https://docs.python.org/3/builtins/functions.html#int), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.quality_info(quality)

The table row of `quality`: `intervals`, `roles`, `short`, `symbol`, `minorish`, `mark`.

`symbol` is the lead-sheet suffix a display prints; two of them (`mMaj7`,
`augMaj7`) are not spellings [`chordsym.parse_chord()`](#chordsym.parse_chord) reads (it reads `mmaj7`,
`augmaj7`), so do not feed it back.

Raises ValueError for a name that is not one of the 17 qualities (`QUALITY_IDS`).

```pycon
>>> quality_info("sus4")
{'intervals': [0, 5, 7], 'roles': ['1', '4', '5'], 'short': 'sus4', 'symbol': 'sus4', 'minorish': False, 'mark': 'sus4'}
>>> quality_info("nope")
Traceback (most recent call last):
...
ValueError: Unknown chord quality 'nope'; one of ('maj', 'min', 'dim', 'aug', '5', 'maj7', '7', 'min7', 'hdim7', 'dim7', 'minmaj7', 'augmaj7', 'sus2', 'sus4', 'maj6', 'min6', 'add9')
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### chordsym.realise(token, key, `*`, minor_reference='parallel')

The chord symbol of Roman numeral `token` in `key`; None if `token` is not a numeral.

`key` is a [`Key`](#chordsym.Key) or a key name (`"G"`, `"Bb"`, `"F#m"`). `minor_reference`
only changes how a *minor* key reads (see the module docstring). A ValueError for a
key that is not one or an unknown `minor_reference`.

```pycon
>>> realise("I", "D"), realise("bVII", "D"), realise("ii°", "C"), realise("V7sus4", "C")
('D', 'C', 'Ddim', 'G7sus4')
>>> realise("vii°", "Dm"), realise("I", "F#"), realise("V/V", "C")
('C#dim', 'F#', None)
>>> realise("i", "Am"), realise("bVII", "Gm"), realise("bVII", "Gm", minor_reference="relative")
('Am', 'F', 'E')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.respell(symbol, `*`, flats)

`symbol` with the same pitches, its root and bass spelled with flats or sharps.

```pycon
>>> respell("D#", flats=True), respell("A#m7/G#", flats=True), respell("Bbm7", flats=False)
('Eb', 'Bbm7/Ab', 'A#m7')
>>> respell("Am", flats=True), respell("N.C.", flats=True)
('Am', 'N.C.')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.slash_bass(symbol, `*`, dialect='default')

The bass pitch class of a slash chord, or None (not a chord, or no bass).

```pycon
>>> slash_bass("C/G"), slash_bass("C"), slash_bass("C6/9"), slash_bass("C6/9/E")
(7, None, None, 4)
>>> slash_bass("A:min7/b3", dialect="harte")
0
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.transpose_chord(symbol, semitones, `*`, flats=None)

`symbol` moved by `semitones`: root and bass move, the rest is kept as written.

`flats` spells moved notes with flats (choose it from the target key with
[`uses_flats()`](#chordsym.uses_flats)); `None` (the default) spells with sharps, and leaves the symbol
as written when `semitones` is a whole number of octaves. A given `flats` is
honoured at 0 and 12 too, so it respells (see [`respell()`](#chordsym.respell)). What is not a chord
comes back unchanged. There is no
`dialect`: the output keeps the input’s spelling, so only the default spelling
is read (a Chordonomicon `Cs` or a Harte `C:maj7` comes back unchanged).

```pycon
>>> transpose_chord("G", 2), transpose_chord("F#m7", 1), transpose_chord("C/E", 3, flats=True)
('A', 'Gm7', 'Eb/G')
>>> transpose_chord("Bbmaj7", -1, flats=True), transpose_chord("N.C.", 4), transpose_chord("Am", 0)
('Amaj7', 'N.C.', 'Am')
>>> transpose_chord("D#", 0, flats=True), transpose_chord("Bbm7", 12, flats=False)
('Eb', 'A#m7')
>>> [transpose_chord(c, 2) for c in ("D7/9", "Bm5-/7", "C6/9", "C(4/9)", "(Em7)", "Am7/G)")]
['E7/9', 'C#m5-/7', 'D6/9', 'D(4/9)', '(F#m7)', 'Bm7/A)']
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.transposition_table(symbols, semitones, `*`, key=None, dialect='default')

The chords of a song moved by `semitones`, spelled for the new key.

`symbols` are the song’s chords in order (they give the key when `key` is
not given). Returns `{"semitones", "key", "chords"}`: the new key’s name
(`""` when there are no chords) and `{original: transposed}` over the
distinct chords, in order of first appearance. `dialect` (as in
[`chordsym.parse_chord()`](#chordsym.parse_chord)) is how `symbols` are spelled for the key estimate;
each chord is moved by [`transpose_chord()`](#chordsym.transpose_chord), which reads the default spelling only.

```pycon
>>> transposition_table(["G", "D", "Em", "C", "G"], 3)
{'semitones': 3, 'key': 'Bb', 'chords': {'G': 'Bb', 'D': 'F', 'Em': 'Gm', 'C': 'Eb'}}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### chordsym.uses_flats(key)

Whether chords in `key` are spelled with flats (Bb, Eb) rather than sharps.

```pycon
>>> uses_flats(Key(5)), uses_flats(Key(7)), uses_flats(Key(2, minor=True)), uses_flats(None)
(True, False, True, False)
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### Modules

| [`dialects`](chordsym.dialects.html.md#module-chordsym.dialects)     | Dialects: how a chord symbol is spelled, as a function into the default spelling.            |
|----------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| [`keys`](chordsym.keys.html.md#module-chordsym.keys)             | What a chord does in a key, and which key it is: from a song's chords, or from its notes.    |
| [`over_chord`](chordsym.over_chord.html.md#module-chordsym.over_chord) | What a note is over a chord: its role (`3`, `b7`, `#11`) and whether it fits.                |
| [`parse`](chordsym.parse.html.md#module-chordsym.parse)           | Read a chord symbol: is it one, what is its root and quality, which pitch classes it sounds. |
| [`quality`](chordsym.quality.html.md#module-chordsym.quality)       | The detailed quality of a chord: one of 17 (`maj7`, `min7`, `hdim7`, `sus4`, ...).           |
| [`roman`](chordsym.roman.html.md#module-chordsym.roman)           | Realise a Roman numeral as a chord symbol in a key: `realise("vi", "G") == "Em"`.            |
| [`transpose`](chordsym.transpose.html.md#module-chordsym.transpose)   | Move chord symbols by semitones, spelled for the target key.                                 |
