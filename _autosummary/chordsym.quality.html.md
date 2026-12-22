# chordsym.quality

The detailed quality of a chord: one of 17 (`maj7`, `min7`, `hdim7`, `sus4`, …).

[`chordsym.parse_chord()`](chordsym.html.md#chordsym.parse_chord) stays coarse (major, minor, diminished, open).
[`chord_quality()`](#chordsym.quality.chord_quality) names the quality at the level a lead sheet does, and
[`quality_info()`](#chordsym.quality.quality_info) gives that quality’s table row (intervals, roles, symbol): the
`QUALITIES` table in `chordsym._grammar`, which the TypeScript twin reads too.

```pycon
>>> chord_quality("Am7"), chord_quality("Bm7b5"), chord_quality("G13"), chord_quality("Csus4")
('min7', 'hdim7', '7', 'sus4')
>>> quality_info("hdim7")["intervals"], quality_info("hdim7")["symbol"]
([0, 3, 6, 10], 'm7b5')
```

### Module Attributes

| [`QUALITY_IDS`](#chordsym.quality.QUALITY_IDS)   | The 17 quality ids, in table order.   |
|----------------------------------------------------------------|---------------------------------------|

### Functions

| [`chord_quality`](#chordsym.quality.chord_quality)(symbol, \*[, dialect])   | The detailed quality id of `symbol` (one of [`QUALITY_IDS`](#chordsym.quality.QUALITY_IDS)), or None for a non-chord.   |
|-----------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| [`quality_info`](#chordsym.quality.quality_info)(quality)                  | The table row of `quality`: `intervals`, `roles`, `short`, `symbol`, `minorish`, `mark`.                                              |

### chordsym.quality.QUALITY_IDS *= ('maj', 'min', 'dim', 'aug', '5', 'maj7', '7', 'min7', 'hdim7', 'dim7', 'minmaj7', 'augmaj7', 'sus2', 'sus4', 'maj6', 'min6', 'add9')*

The 17 quality ids, in table order.

### chordsym.quality.chord_quality(symbol, `*`, dialect='default')

The detailed quality id of `symbol` (one of [`QUALITY_IDS`](#chordsym.quality.QUALITY_IDS)), or None for a non-chord.

Read from the chord’s tones: extensions and alterations fold onto the nearest quality,
so `C9` and `C13` are `7`, `Cmaj9` is `maj7`, `C7b5` is `7`, `Cm9` is
`min7`, `Cm6/9` is `min6`, `C6/9` is `maj6`, `C7sus4` is `sus4`, `Cm(add9)`
is `min`. An augmented seventh (`C+7`) is `aug`, since the table has no
`aug7`. A minor chord with a flat fifth (`C-7b5`) is `hdim7`, or `dim` without a
seventh. A bass note is ignored, as in [`chordsym.parse_chord()`](chordsym.html.md#chordsym.parse_chord).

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

### chordsym.quality.quality_info(quality)

The table row of `quality`: `intervals`, `roles`, `short`, `symbol`, `minorish`, `mark`.

`symbol` is the lead-sheet suffix a display prints; two of them (`mMaj7`,
`augMaj7`) are not spellings [`chordsym.parse_chord()`](chordsym.html.md#chordsym.parse_chord) reads (it reads `mmaj7`,
`augmaj7`), so do not feed it back.

Raises ValueError for a name that is not one of the 17 qualities ([`QUALITY_IDS`](#chordsym.quality.QUALITY_IDS)).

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
