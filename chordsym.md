> built 2026-12-22 03:18 UTC from 977920d (main) · chordsym 0.0.12. Details: build_info.json

# index.html.md

# chordsym

Chord symbols without dependencies (standard library only): is this token a chord, which root and quality, which pitch classes, which key does a song’s chord list suggest, and how do the chords read moved by N semitones.

```python
>>> from chordsym import parse_chord, chord_tones, chord_quality, quality_info, transpose_chord, realise, respell, transposition_table, estimate_key
>>> parse_chord("F#m7"), chord_tones("Cmaj7")
((6, 'minor'), (0, 4, 7, 11))
>>> transpose_chord("C/E", 3, flats=True)
'Eb/G'
>>> chord_quality("Bm7b5"), quality_info("hdim7")["intervals"]  # 17 detailed qualities; parse_chord stays coarse
('hdim7', [0, 3, 6, 10])
>>> realise("vi", "G"), realise("bVII", "D")  # a Roman numeral as a chord symbol in a key
('Em', 'C')
>>> respell("D#m7", flats=True)  # same pitches, other spelling (also transpose_chord(..., 0, flats=True))
'Ebm7'
>>> transposition_table(["G", "D", "Em", "C"], 3)["chords"]
{'G': 'Bb', 'D': 'F', 'Em': 'Gm', 'C': 'Eb'}
```

Notes, too: what a note is over a chord, and which key a set of notes is in.

```python
>>> from chordsym import key_from_histogram, note_over_chord
>>> note_over_chord(5, root=0, chord=(0, 4, 7)), note_over_chord(1, root=0, chord=(0, 4, 7, 10))  # F over C, Db over C7
(('11', 'avoid'), ('b9', 'tension'))
>>> key, confidence = key_from_histogram([2, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])  # how much each pitch class sounds, C first
>>> key
Key(tonic=0, minor=False)
```

`note_over_chord` returns the note’s role (`R 3 5 b7 9 #11 b13` …) and its class by the chord-scale rules: `chord_tone`, `tension`, `avoid` or `outside`. The rules are in `chordsym.over_chord`, which also exports their `RULES_VERSION`: store it with the labels, since it changes when a rule does. `key_from_histogram` is Krumhansl and Schmuckler’s key finding, with three published profiles (`KEY_PROFILES`) or your own; its confidence ranks results and is not a probability. `key_scores` returns all 24 keys. For a song’s chords rather than its notes, use `estimate_key`.

It reads the spellings found in scraped chord charts (`C6/9`, `Bm5-/7`, Brazilian `7M`, `E7(#9)`, `D/F#`, `Co7`, `CΔ7`, `C∆`, `CmΔ7`), not only textbook ones. Pitch classes are ints 0-11 (C = 0).

`chord_tones(s)` puts the bass first; `chord_tones(s, bass_first=False)` keeps the chord’s own root-position order and `slash_bass(s)` reads the bass separately (`None` without one). `6/9` and `69` are the six-nine chord (`(0, 4, 7, 9, 2)` for C), not a slash chord.

Other spellings are read through a `dialect=` keyword (on `parse_chord`, `chord_tones`, `is_chord_token`, `chord_function`, `estimate_key`, and `transposition_table` for its key estimate), which rewrites a symbol into the default spelling first. A dialect is a name in `chordsym.DIALECTS` or any pure function `str -> str` (results are cached per function); `chordsym.dialects.register_dialect(name, func)` adds a name. `transpose_chord` takes no dialect, since its output keeps the input’s spelling: it moves default spellings only.

- `"default"`: the chart spellings above.
- `"chordonomicon"`: the Chordonomicon corpus, sharps written `s` (`Cs`, `Fsmin`, `A/Cs`) and power chords `no3d` (`Gno3d` is `G5`).
- `"harte"`: Harte’s `root:shorthand` (`C:maj7`, `A:min`, `B:hdim7`), added degrees in parentheses (`C:maj(9)` is `Cadd9`), a degree bass (`C:maj/3` has E in the bass), and the common interval lists `(1,3,5)`, `(1,b3,5)`, `(1,3,5,b7)`, `(1,b3,5,b7)`, `(1,5)`. Any other interval list, an omitted degree (`*3`), `N` (no chord) and `X` are not read as chords.

```python
>>> parse_chord("Fsmin", dialect="chordonomicon"), chord_tones("B:hdim7", dialect="harte")
((6, 'minor'), (11, 2, 5, 9))
```

## In the browser: the TypeScript twin

The same functions ship to npm as `chordsym` (in `ts/`), with camelCase names and keyword arguments as an options object:

```ts
import { parseChord, transposeChord, estimateKey } from "chordsym";

parseChord("Am7");                         // [9, "minor"]
transposeChord("C/E", 3, { flats: true }); // "Eb/G"
estimateKey(["Am", "Dm", "E7"]);           // { tonic: 9, minor: true }
```

The two are kept identical by construction, not by care:

- **One grammar.** Every regular expression and table lives in `chordsym/_grammar.py`, written in the subset of regex syntax that means the same in Python and JavaScript (no `\d`, `\s`, `\w`, `\b`). `python -m chordsym._codegen` writes it to `ts/src/grammar.generated.ts`, and a test fails if that file is stale.
- **One set of golden cases.** `fixtures/cases.json` holds about 5,000 calls with their expected results, errors included (`ValueError` in Python is `RangeError` in TypeScript). pytest and vitest both run every one and compare them as JSON text, so order matters. To add a case, append it and run `python -m chordsym._fixtures`, which records the Python results; review the diff, since a changed expectation is a behaviour change on both sides.
- **A wide net before releases.** `python scripts/twin_differential.py` (after `cd ts && npm run build`) runs about 75,000 generated chord spellings, 3,000 songs, every chord under every note and 2,000 histograms through both and reports any difference.

Where the languages differ, the TypeScript side says so in its types: `transpositionTable(...).chords` is a `Map` (a plain object would reorder integer-like keys), and a `Key` is a plain `{ tonic, minor }` object checked by every function that takes one (`keyEquals` compares two).

- **CI runs a slice of that net.** `python scripts/twin_differential.py --sample-into-fixtures 500` refreshes 2,500 seeded corpus cases inside `fixtures/cases.json` (tagged `"source": "corpus"`), next to the hand-written ones.

Traps the port had to handle, worth knowing before writing any Python/TypeScript twin:

- `%` keeps the sign of the dividend in JS (`-1 % 12 === -1`), of the divisor in Python: use a `mod` helper.
- A JS object reorders integer-like keys (`"2"`, `"10"` come first) and treats `"__proto__"` specially: an ordered mapping is a `Map`.
- The same holds for a shared table: a Python dict generated as a JS object loses its order if a key is integer-like, so a table whose order matters is a list of pairs (`HARTE_ADDED`), and a test fails if TypeScript iterates a table with integer-like keys. Look keys up with an own-property check (`Object.hasOwn`), or `"constructor"` is found.
- `re.match` anchors at the start only; in JS that is a sticky (`y`) regex whose `lastIndex` must be reset. `re.fullmatch` is `^(?:…)$`.
- Python’s `\d`, `\s` and `\w` are Unicode-aware and JS’s are not, or differ at the edges; `str.strip()` and `String.trim()` remove different characters.
- `^\s+|\s+$` is quadratic in JS on long runs of spaces; trim with an index loop.
- Python 3.12’s `sum()` compensates float rounding and JS’s left-to-right addition does not, so ties can break differently: sum in an explicit loop.
- Test runners that compare with order-blind equality (`dict ==`, `toStrictEqual`) cannot catch an ordering bug: compare JSON text.

Versions: one number for both. Each PyPI release writes its version into `ts/package.json` (wads’ `[tool.wads.ci.version].sync`), so `chordsym@X.Y.Z` on npm and PyPI are the same behaviour; publish the npm package from a commit that changes only `ts/` (wads refuses an npm publish from a push that also releases the Python package).

Seeded from songleaf (thorwhalen/songleaf#31). Planned: a Nashville/Roman dialect; pychord and music21 as test oracles only.


# api.html.md

# API reference

| [`chordsym`](_autosummary/chordsym.html.md#module-chordsym)   | chordsym: chord symbols without dependencies — parse, pitch classes, keys, transposition.   |
|-----------------------------------------------------------------------------|---------------------------------------------------------------------------------------------|


# _autosummary/chordsym.html.md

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

| [`chord_function`](_autosummary/chordsym.html.md#chordsym.chord_function)(symbol, key, \*[, dialect])         | `"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.        |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| [`chord_quality`](_autosummary/chordsym.html.md#chordsym.chord_quality)(symbol, \*[, dialect])               | The detailed quality id of `symbol` (one of `QUALITY_IDS`), or None for a non-chord.     |
| [`chord_tones`](_autosummary/chordsym.html.md#chordsym.chord_tones)(symbol, \*[, dialect, bass_first])     | The chord's pitch classes, bass first (the root, or the bass of a slash chord).          |
| [`estimate_key`](_autosummary/chordsym.html.md#chordsym.estimate_key)(symbols, \*[, dialect])               | The key that best explains a song's chords, in order; None if there are no chords.       |
| [`is_chord_token`](_autosummary/chordsym.html.md#chordsym.is_chord_token)(token, \*[, dialect])               | True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`).                |
| [`key_from_histogram`](_autosummary/chordsym.html.md#chordsym.key_from_histogram)(histogram, \*[, profile])       | `(key, confidence)` of the best key for a pitch-class histogram; None if it is empty.    |
| [`key_name`](_autosummary/chordsym.html.md#chordsym.key_name)(key, \*[, flats])                         | `"G"`, `"Bb"`, `"F#m"`: the key spelled as its tonic chord.                              |
| [`key_scores`](_autosummary/chordsym.html.md#chordsym.key_scores)(histogram, \*[, profile])               | All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first.    |
| [`note_over_chord`](_autosummary/chordsym.html.md#chordsym.note_over_chord)(pitch, \*, root, chord)            | `(role, class)` of `pitch` over a chord: see the module's rules.                         |
| [`parse_chord`](_autosummary/chordsym.html.md#chordsym.parse_chord)(symbol, \*[, dialect])                 | `(root pitch class, quality)`, or None for what is not a chord.                          |
| [`quality_info`](_autosummary/chordsym.html.md#chordsym.quality_info)(quality)                              | The table row of `quality`: `intervals`, `roles`, `short`, `symbol`, `minorish`, `mark`. |
| [`realise`](_autosummary/chordsym.html.md#chordsym.realise)(token, key, \*[, minor_reference])         | The chord symbol of Roman numeral `token` in `key`; None if `token` is not a numeral.    |
| [`respell`](_autosummary/chordsym.html.md#chordsym.respell)(symbol, \*, flats)                         | `symbol` with the same pitches, its root and bass spelled with flats or sharps.          |
| [`slash_bass`](_autosummary/chordsym.html.md#chordsym.slash_bass)(symbol, \*[, dialect])                  | The bass pitch class of a slash chord, or None (not a chord, or no bass).                |
| [`transpose_chord`](_autosummary/chordsym.html.md#chordsym.transpose_chord)(symbol, semitones, \*[, flats])    | `symbol` moved by `semitones`: root and bass move, the rest is kept as written.          |
| [`transposition_table`](_autosummary/chordsym.html.md#chordsym.transposition_table)(symbols, semitones, \*[, ...]) | The chords of a song moved by `semitones`, spelled for the new key.                      |
| [`uses_flats`](_autosummary/chordsym.html.md#chordsym.uses_flats)(key)                                    | Whether chords in `key` are spelled with flats (Bb, Eb) rather than sharps.              |

### Classes

| [`Key`](_autosummary/chordsym.html.md#chordsym.Key)(tonic[, minor])   | A key: its tonic as a pitch class (C = 0, C# = 1, .   |
|------------------------------------------------------------------------|-------------------------------------------------------|

### *class* chordsym.Key(tonic, minor=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A key: its tonic as a pitch class (C = 0, C# = 1, … B = 11), major or minor.

### chordsym.chord_function(symbol, key, `*`, dialect='default')

`"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.

`dialect` names how `symbol` is spelled, as in [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.chord_quality(symbol, `*`, dialect='default')

The detailed quality id of `symbol` (one of `QUALITY_IDS`), or None for a non-chord.

Read from the chord’s tones: extensions and alterations fold onto the nearest quality,
so `C9` and `C13` are `7`, `Cmaj9` is `maj7`, `C7b5` is `7`, `Cm9` is
`min7`, `Cm6/9` is `min6`, `C6/9` is `maj6`, `C7sus4` is `sus4`, `Cm(add9)`
is `min`. An augmented seventh (`C+7`) is `aug`, since the table has no
`aug7`. A minor chord with a flat fifth (`C-7b5`) is `hdim7`, or `dim` without a
seventh. A bass note is ignored, as in [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord).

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
bass is not moved (read it with [`slash_bass()`](_autosummary/chordsym.html.md#chordsym.slash_bass)).

Triads by quality (`m`, `dim`, `aug`/`+`, `sus2`, `sus4`, `5`), then
sevenths (`7`, `maj7`/`Δ`/`∆`, `dim7`/`o7`, `m7b5`), sixths and added ninths.
`None` for what [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord) does not read as a chord (in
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
how `symbols` are spelled, as in [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord).

```pycon
>>> estimate_key(["Cs", "Fs", "Gs", "Cs"], dialect="chordonomicon")
Key(tonic=1, minor=False)
```

* **Return type:**
  [`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.is_chord_token(token, `*`, dialect='default')

True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`).

`dialect` is how `token` is spelled: a name in `chordsym.DIALECTS` or a
function into the default spelling (see [`chordsym.dialects`](_autosummary/chordsym.dialects.html.md#module-chordsym.dialects)).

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

Arguments as in [`key_scores()`](_autosummary/chordsym.html.md#chordsym.key_scores). The confidence is the best key’s correlation, scaled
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
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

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
the chart parser would not read as a chord ([`is_chord_token()`](_autosummary/chordsym.html.md#chordsym.is_chord_token)) is not one.
`dialect` is how `symbol` is spelled: a name in `chordsym.DIALECTS` (the
default reads chart spellings, `"chordonomicon"` and `"harte"` those corpora’s)
or a function into the default spelling (see [`chordsym.dialects`](_autosummary/chordsym.dialects.html.md#module-chordsym.dialects)).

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
`augMaj7`) are not spellings [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord) reads (it reads `mmaj7`,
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

`key` is a [`Key`](_autosummary/chordsym.html.md#chordsym.Key) or a key name (`"G"`, `"Bb"`, `"F#m"`). `minor_reference`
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
[`uses_flats()`](_autosummary/chordsym.html.md#chordsym.uses_flats)); `None` (the default) spells with sharps, and leaves the symbol
as written when `semitones` is a whole number of octaves. A given `flats` is
honoured at 0 and 12 too, so it respells (see [`respell()`](_autosummary/chordsym.html.md#chordsym.respell)). What is not a chord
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
[`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord)) is how `symbols` are spelled for the key estimate;
each chord is moved by [`transpose_chord()`](_autosummary/chordsym.html.md#chordsym.transpose_chord), which reads the default spelling only.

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

| [`dialects`](_autosummary/chordsym.dialects.html.md#module-chordsym.dialects)     | Dialects: how a chord symbol is spelled, as a function into the default spelling.            |
|----------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| [`keys`](_autosummary/chordsym.keys.html.md#module-chordsym.keys)             | What a chord does in a key, and which key it is: from a song's chords, or from its notes.    |
| [`over_chord`](_autosummary/chordsym.over_chord.html.md#module-chordsym.over_chord) | What a note is over a chord: its role (`3`, `b7`, `#11`) and whether it fits.                |
| [`parse`](_autosummary/chordsym.parse.html.md#module-chordsym.parse)           | Read a chord symbol: is it one, what is its root and quality, which pitch classes it sounds. |
| [`quality`](_autosummary/chordsym.quality.html.md#module-chordsym.quality)       | The detailed quality of a chord: one of 17 (`maj7`, `min7`, `hdim7`, `sus4`, ...).           |
| [`roman`](_autosummary/chordsym.roman.html.md#module-chordsym.roman)           | Realise a Roman numeral as a chord symbol in a key: `realise("vi", "G") == "Em"`.            |
| [`transpose`](_autosummary/chordsym.transpose.html.md#module-chordsym.transpose)   | Move chord symbols by semitones, spelled for the target key.                                 |


# _autosummary/chordsym.dialects.html.md

# chordsym.dialects

Dialects: how a chord symbol is spelled, as a function into the default spelling.

A dialect is a pure function `str -> str` that rewrites a symbol from its own spelling
into the one [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord) reads by default. Every function that reads
chord symbols takes `dialect=`: a registered name or the function itself.

```pycon
>>> resolve_dialect("chordonomicon")("Fsmin7/Cs"), resolve_dialect("harte")("Bb:min7/b7")
('F#min7/C#', 'Bbm7/Ab')
>>> list(DIALECTS)
['default', 'chordonomicon', 'harte']
```

Built-in names are read-only; [`register_dialect()`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.register_dialect) adds others. `parse_chord`
remembers results keyed on the dialect’s function, so a dialect must be pure (same input,
same output).

### Module Attributes

| [`Dialect`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.Dialect)   | rewrites a chord symbol from its own spelling into the default one.                                                               |
|------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| [`DIALECTS`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.DIALECTS)  | Dialect name -> its function (read-only; add a dialect with [`register_dialect()`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.register_dialect)). |

### Functions

| [`harte`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.harte)(symbol)                     | A Harte label (`C:maj7`, `A:min(9)`, `C:(1,b3,5)`, `C:maj/3`) in the default spelling; `""` (not a chord) for a Harte label it cannot read, the symbol unchanged when it is not a Harte label (`N`, `D/F#`).   |
|------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`register_dialect`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.register_dialect)(name, normalise) | Make `normalise` (a pure `str -> str`) readable as `dialect=name`; returns it.                                                                                                                                 |
| [`resolve_dialect`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.resolve_dialect)(dialect)          | The function for `dialect`: a registered name, or a function passed as is.                                                                                                                                     |
| [`unregister_dialect`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.unregister_dialect)(name)          | Forget a dialect added with [`register_dialect()`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.register_dialect) (built-ins stay).                                                                                              |

### chordsym.dialects.DIALECTS *= mappingproxy({'default': <function \_rewriter.<locals>.rewrite>, 'chordonomicon': <function \_rewriter.<locals>.rewrite>, 'harte': <function harte>})*

Dialect name -> its function (read-only; add a dialect with [`register_dialect()`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.register_dialect)).

### chordsym.dialects.Dialect

rewrites a chord symbol from its own spelling into the default one.

* **Type:**
  A dialect

alias of [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### chordsym.dialects.harte(symbol)

A Harte label (`C:maj7`, `A:min(9)`, `C:(1,b3,5)`, `C:maj/3`) in the default
spelling; `""` (not a chord) for a Harte label it cannot read, the symbol unchanged
when it is not a Harte label (`N`, `D/F#`).

```pycon
>>> [harte(s) for s in ("C:maj/b7", "A:min(9)", "C:sus4(b7)", "C:(1,b3,5,b7)", "C:(3,5)", "N")]
['C/Bb', 'Amadd9', 'C7sus4', 'Cm7', '', 'N']
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.dialects.register_dialect(name, normalise)

Make `normalise` (a pure `str -> str`) readable as `dialect=name`; returns it.

```pycon
>>> _ = register_dialect("lower", str.capitalize)
>>> from chordsym import parse_chord
>>> parse_chord("am", dialect="lower")
(9, 'minor')
>>> unregister_dialect("lower")
```

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### chordsym.dialects.resolve_dialect(dialect)

The function for `dialect`: a registered name, or a function passed as is.

Raises ValueError for an unknown name (listing the known ones), TypeError for
anything else, including an unhashable function (results are cached per function).

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### chordsym.dialects.unregister_dialect(name)

Forget a dialect added with [`register_dialect()`](_autosummary/chordsym.dialects.html.md#chordsym.dialects.register_dialect) (built-ins stay).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/chordsym.keys.html.md

# chordsym.keys

What a chord does in a key, and which key it is: from a song’s chords, or from its notes.

```pycon
>>> key = estimate_key(["G", "D", "Em", "C", "G", "D", "G"])
>>> key
Key(tonic=7, minor=False)
>>> [chord_function(symbol, key) for symbol in ["G", "Em", "C", "Bb", "N.C."]]
['tonic', 'diatonic', 'diatonic', 'outside', None]
>>> estimate_key(["Am", "Dm", "E7", "Am"])
Key(tonic=9, minor=True)
```

From notes, the key is found by Krumhansl and Schmuckler’s method: correlate how much each
pitch class sounds with a profile of how well it fits each of the 24 keys
([`KEY_PROFILES`](_autosummary/chordsym.keys.html.md#chordsym.keys.KEY_PROFILES)).

```pycon
>>> key_from_histogram([2, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])  # a C major scale, C twice
(Key(tonic=0, minor=False), 0.6536...)
```

### Module Attributes

| [`KEY_PROFILES`](_autosummary/chordsym.keys.html.md#chordsym.keys.KEY_PROFILES)   | 12 weights for a major key and 12 for a minor one, tonic first.   |
|-----------------------------------------------------------------|-------------------------------------------------------------------|

### Functions

| [`chord_function`](_autosummary/chordsym.keys.html.md#chordsym.keys.chord_function)(symbol, key, \*[, dialect])   | `"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.     |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`estimate_key`](_autosummary/chordsym.keys.html.md#chordsym.keys.estimate_key)(symbols, \*[, dialect])         | The key that best explains a song's chords, in order; None if there are no chords.    |
| [`key_from_histogram`](_autosummary/chordsym.keys.html.md#chordsym.keys.key_from_histogram)(histogram, \*[, profile]) | `(key, confidence)` of the best key for a pitch-class histogram; None if it is empty. |
| [`key_scores`](_autosummary/chordsym.keys.html.md#chordsym.keys.key_scores)(histogram, \*[, profile])         | All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first. |

### Classes

| [`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key)(tonic[, minor])   | A key: its tonic as a pitch class (C = 0, C# = 1, .   |
|------------------------------------------------------------------------|-------------------------------------------------------|

### chordsym.keys.KEY_PROFILES *= {'albrecht_shanahan': {'major': (0.238, 0.006, 0.111, 0.006, 0.137, 0.094, 0.016, 0.214, 0.009, 0.08, 0.008, 0.081), 'minor': (0.22, 0.006, 0.104, 0.123, 0.019, 0.103, 0.012, 0.214, 0.062, 0.022, 0.061, 0.052)}, 'krumhansl_kessler': {'major': (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88), 'minor': (6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)}, 'temperley': {'major': (5.0, 2.0, 3.5, 2.0, 4.5, 4.0, 2.0, 4.5, 2.0, 3.5, 1.5, 4.0), 'minor': (5.0, 2.0, 3.5, 4.5, 2.0, 4.0, 2.0, 4.5, 3.5, 2.0, 1.5, 4.0)}}*

12 weights for a major key and 12 for a minor one, tonic first.

* **Type:**
  The key profiles by name

### *class* chordsym.keys.Key(tonic, minor=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A key: its tonic as a pitch class (C = 0, C# = 1, … B = 11), major or minor.

### chordsym.keys.chord_function(symbol, key, `*`, dialect='default')

`"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.

`dialect` names how `symbol` is spelled, as in [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.keys.estimate_key(symbols, `*`, dialect='default')

The key that best explains a song’s chords, in order; None if there are no chords.

Each chord scores for a key when it belongs to it, and more when it is its
tonic; a song that starts or ends on a key’s tonic chord scores extra for
that key. Ties go to the major key, and to the lower tonic. `dialect` names
how `symbols` are spelled, as in [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord).

```pycon
>>> estimate_key(["Cs", "Fs", "Gs", "Cs"], dialect="chordonomicon")
Key(tonic=1, minor=False)
```

* **Return type:**
  [`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.keys.key_from_histogram(histogram, `*`, profile='krumhansl_kessler')

`(key, confidence)` of the best key for a pitch-class histogram; None if it is empty.

Arguments as in [`key_scores()`](_autosummary/chordsym.keys.html.md#chordsym.keys.key_scores). The confidence is the best key’s correlation, scaled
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
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.keys.key_scores(histogram, `*`, profile='krumhansl_kessler')

All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first.

`histogram` is how much each pitch class sounds, C first: 12 counts or total durations
(a list, not a mapping from pitch class to count).
`profile` is a name in [`KEY_PROFILES`](_autosummary/chordsym.keys.html.md#chordsym.keys.KEY_PROFILES), or your own `{"major": 12 weights,
"minor": 12 weights}`, tonic first. Ties go to the lower tonic, then to the major key.

```pycon
>>> [key for key, _ in key_scores([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])[:2]]
[Key(tonic=0, minor=False), Key(tonic=9, minor=True)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](_autosummary/chordsym.keys.html.md#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]


# _autosummary/chordsym.over_chord.html.md

# chordsym.over_chord

What a note is over a chord: its role (`3`, `b7`, `#11`) and whether it fits.

[`note_over_chord()`](_autosummary/chordsym.over_chord.html.md#chordsym.over_chord.note_over_chord) names a note as the chord’s own tone or as an upper structure, and
classes it by the chord-scale rules, version [`RULES_VERSION`](_autosummary/chordsym.over_chord.html.md#chordsym.over_chord.RULES_VERSION):

- `chord_tone`: one of the chord’s tones; its root always is, stated or not;
- `avoid`: a half step above a chord tone (`11` over major, `b13` over minor, `b9`
  over anything but a dominant), or the third over a sus4 chord;
- `tension`: an upper structure that is available. The altered ones (`b9 #9 #11 b13`)
  are over a dominant (`3` or `4`, with `b7`), as are the Lydian `#11` over a major
  chord and `b13` over a half-diminished one; a seventh over a chord without one is too;
- `outside`: any other altered note, and a `b7` over a chord with a major seventh
  (over one with a 13 too, it is a half step above that: `avoid`).

The chord is given as semitones above its root, so any chord will do, not only the
qualities [`chordsym.quality_info()`](_autosummary/chordsym.html.md#chordsym.quality_info) lists. Whether an `outside` note is a blue note is a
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

| [`RULES_VERSION`](_autosummary/chordsym.over_chord.html.md#chordsym.over_chord.RULES_VERSION)   | The version of the classification rules; it changes when a role or a class does.   |
|------------------------------------------------------------------|------------------------------------------------------------------------------------|

### Functions

| [`chord_tone_name`](_autosummary/chordsym.over_chord.html.md#chordsym.over_chord.chord_tone_name)(interval, chord)        | The name, within `chord`, of its tone `interval` semitones above its root.   |
|------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`note_over_chord`](_autosummary/chordsym.over_chord.html.md#chordsym.over_chord.note_over_chord)(pitch, \*, root, chord) | `(role, class)` of `pitch` over a chord: see the module's rules.             |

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


# _autosummary/chordsym.parse.html.md

# chordsym.parse

Read a chord symbol: is it one, what is its root and quality, which pitch classes it sounds.

Pure standard library. A pitch class is an int 0-11 (C = 0, C# = 1, … B = 11).

```pycon
>>> is_chord_token("F#m7b5"), is_chord_token("Bridge")
(True, False)
>>> parse_chord("Bbmaj7/D")
(10, 'major')
>>> chord_tones("Cmaj7"), chord_tones("Am/G"), chord_tones("F#m7b5")
((0, 4, 7, 11), (7, 9, 0, 4), (6, 9, 0, 4))
```

Other spellings are read through a `dialect` (see [`chordsym.dialects`](_autosummary/chordsym.dialects.html.md#module-chordsym.dialects)):

```pycon
>>> parse_chord("Csmin", dialect="chordonomicon"), parse_chord("B:hdim7", dialect="harte")
((1, 'minor'), (11, 'diminished'))
```

### Module Attributes

| [`PARSE_CACHE_SIZE`](_autosummary/chordsym.parse.html.md#chordsym.parse.PARSE_CACHE_SIZE)   | How many distinct `(symbol, dialect)` results [`parse_chord()`](_autosummary/chordsym.parse.html.md#chordsym.parse.parse_chord) remembers.   |
|---------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`chord_tones`](_autosummary/chordsym.parse.html.md#chordsym.parse.chord_tones)(symbol, \*[, dialect, bass_first])   | The chord's pitch classes, bass first (the root, or the bass of a slash chord).   |
|---------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`is_chord_token`](_autosummary/chordsym.parse.html.md#chordsym.parse.is_chord_token)(token, \*[, dialect])             | True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`).         |
| [`parse_chord`](_autosummary/chordsym.parse.html.md#chordsym.parse.parse_chord)(symbol, \*[, dialect])               | `(root pitch class, quality)`, or None for what is not a chord.                   |
| [`slash_bass`](_autosummary/chordsym.parse.html.md#chordsym.parse.slash_bass)(symbol, \*[, dialect])                | The bass pitch class of a slash chord, or None (not a chord, or no bass).         |

### chordsym.parse.PARSE_CACHE_SIZE *= 8192*

How many distinct `(symbol, dialect)` results [`parse_chord()`](_autosummary/chordsym.parse.html.md#chordsym.parse.parse_chord) remembers.

### chordsym.parse.chord_tones(symbol, `*`, dialect='default', bass_first=True)

The chord’s pitch classes, bass first (the root, or the bass of a slash chord).

With `bass_first=False` the tones keep the chord’s own root-position order and the
bass is not moved (read it with [`slash_bass()`](_autosummary/chordsym.parse.html.md#chordsym.parse.slash_bass)).

Triads by quality (`m`, `dim`, `aug`/`+`, `sus2`, `sus4`, `5`), then
sevenths (`7`, `maj7`/`Δ`/`∆`, `dim7`/`o7`, `m7b5`), sixths and added ninths.
`None` for what [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord) does not read as a chord (in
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

### chordsym.parse.is_chord_token(token, `*`, dialect='default')

True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`).

`dialect` is how `token` is spelled: a name in `chordsym.DIALECTS` or a
function into the default spelling (see [`chordsym.dialects`](_autosummary/chordsym.dialects.html.md#module-chordsym.dialects)).

```pycon
>>> is_chord_token("Bb7(4)(9)"), is_chord_token("A7/sus4"), is_chord_token("Bridge")
(True, True, False)
>>> is_chord_token("Gno3d"), is_chord_token("Gno3d", dialect="chordonomicon")
(False, True)
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### chordsym.parse.parse_chord(symbol, `*`, dialect='default')

`(root pitch class, quality)`, or None for what is not a chord.

The quality is `"major"`, `"minor"`, `"diminished"`, or `"open"` (a
suspended or power chord, which has no third). A bass note is ignored. What
the chart parser would not read as a chord ([`is_chord_token()`](_autosummary/chordsym.parse.html.md#chordsym.parse.is_chord_token)) is not one.
`dialect` is how `symbol` is spelled: a name in `chordsym.DIALECTS` (the
default reads chart spellings, `"chordonomicon"` and `"harte"` those corpora’s)
or a function into the default spelling (see [`chordsym.dialects`](_autosummary/chordsym.dialects.html.md#module-chordsym.dialects)).

Results are remembered (up to [`PARSE_CACHE_SIZE`](_autosummary/chordsym.parse.html.md#chordsym.parse.PARSE_CACHE_SIZE)), keyed on the symbol and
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

### chordsym.parse.slash_bass(symbol, `*`, dialect='default')

The bass pitch class of a slash chord, or None (not a chord, or no bass).

```pycon
>>> slash_bass("C/G"), slash_bass("C"), slash_bass("C6/9"), slash_bass("C6/9/E")
(7, None, None, 4)
>>> slash_bass("A:min7/b3", dialect="harte")
0
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int) | [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/chordsym.quality.html.md

# chordsym.quality

The detailed quality of a chord: one of 17 (`maj7`, `min7`, `hdim7`, `sus4`, …).

[`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord) stays coarse (major, minor, diminished, open).
[`chord_quality()`](_autosummary/chordsym.quality.html.md#chordsym.quality.chord_quality) names the quality at the level a lead sheet does, and
[`quality_info()`](_autosummary/chordsym.quality.html.md#chordsym.quality.quality_info) gives that quality’s table row (intervals, roles, symbol): the
`QUALITIES` table in `chordsym._grammar`, which the TypeScript twin reads too.

```pycon
>>> chord_quality("Am7"), chord_quality("Bm7b5"), chord_quality("G13"), chord_quality("Csus4")
('min7', 'hdim7', '7', 'sus4')
>>> quality_info("hdim7")["intervals"], quality_info("hdim7")["symbol"]
([0, 3, 6, 10], 'm7b5')
```

### Module Attributes

| [`QUALITY_IDS`](_autosummary/chordsym.quality.html.md#chordsym.quality.QUALITY_IDS)   | The 17 quality ids, in table order.   |
|----------------------------------------------------------------|---------------------------------------|

### Functions

| [`chord_quality`](_autosummary/chordsym.quality.html.md#chordsym.quality.chord_quality)(symbol, \*[, dialect])   | The detailed quality id of `symbol` (one of [`QUALITY_IDS`](_autosummary/chordsym.quality.html.md#chordsym.quality.QUALITY_IDS)), or None for a non-chord.   |
|-----------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| [`quality_info`](_autosummary/chordsym.quality.html.md#chordsym.quality.quality_info)(quality)                  | The table row of `quality`: `intervals`, `roles`, `short`, `symbol`, `minorish`, `mark`.                                              |

### chordsym.quality.QUALITY_IDS *= ('maj', 'min', 'dim', 'aug', '5', 'maj7', '7', 'min7', 'hdim7', 'dim7', 'minmaj7', 'augmaj7', 'sus2', 'sus4', 'maj6', 'min6', 'add9')*

The 17 quality ids, in table order.

### chordsym.quality.chord_quality(symbol, `*`, dialect='default')

The detailed quality id of `symbol` (one of [`QUALITY_IDS`](_autosummary/chordsym.quality.html.md#chordsym.quality.QUALITY_IDS)), or None for a non-chord.

Read from the chord’s tones: extensions and alterations fold onto the nearest quality,
so `C9` and `C13` are `7`, `Cmaj9` is `maj7`, `C7b5` is `7`, `Cm9` is
`min7`, `Cm6/9` is `min6`, `C6/9` is `maj6`, `C7sus4` is `sus4`, `Cm(add9)`
is `min`. An augmented seventh (`C+7`) is `aug`, since the table has no
`aug7`. A minor chord with a flat fifth (`C-7b5`) is `hdim7`, or `dim` without a
seventh. A bass note is ignored, as in [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord).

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
`augMaj7`) are not spellings [`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord) reads (it reads `mmaj7`,
`augmaj7`), so do not feed it back.

Raises ValueError for a name that is not one of the 17 qualities ([`QUALITY_IDS`](_autosummary/chordsym.quality.html.md#chordsym.quality.QUALITY_IDS)).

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


# _autosummary/chordsym.roman.html.md

# chordsym.roman

Realise a Roman numeral as a chord symbol in a key: `realise("vi", "G") == "Em"`.

Numerals are chromatic: the degree is read on the major scale in every key and an accidental
marks a borrowed chord (`bVII`, `bIII`). A minor key has two readings, chosen by
`minor_reference`: `"parallel"` (the default) keeps the major scale (`i bIII iv bVI
bVII`), `"relative"` reads the minor key on its own natural-minor scale (`i III iv VI VII`).
Case is major or minor; `°`/`o` diminished, `ø` half-diminished, `+` augmented,
`sus2`/`sus4` suspended; then the extension (`7`, `maj7`, `6`, `9`, `add9`, `11`,
`13`). An inversion (`/3`) is ignored. Roots are spelled on the numeral’s letter
(`vii°` in D minor is `C#dim`, `bII` in C is `Db`), from the key name as given.

```pycon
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
```

### Functions

| [`realise`](_autosummary/chordsym.roman.html.md#chordsym.roman.realise)(token, key, \*[, minor_reference])   | The chord symbol of Roman numeral `token` in `key`; None if `token` is not a numeral.   |
|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|

### chordsym.roman.realise(token, key, `*`, minor_reference='parallel')

The chord symbol of Roman numeral `token` in `key`; None if `token` is not a numeral.

`key` is a `Key` or a key name (`"G"`, `"Bb"`, `"F#m"`). `minor_reference`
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


# _autosummary/chordsym.transpose.html.md

# chordsym.transpose

Move chord symbols by semitones, spelled for the target key.

```pycon
>>> transpose_chord("F#m7", 1), transpose_chord("C/E", 3, flats=True)
('Gm7', 'Eb/G')
>>> transposition_table(["G", "D", "Em", "C", "G"], 3)
{'semitones': 3, 'key': 'Bb', 'chords': {'G': 'Bb', 'D': 'F', 'Em': 'Gm', 'C': 'Eb'}}
```

### Functions

| [`key_name`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.key_name)(key, \*[, flats])                         | `"G"`, `"Bb"`, `"F#m"`: the key spelled as its tonic chord.                     |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`respell`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.respell)(symbol, \*, flats)                         | `symbol` with the same pitches, its root and bass spelled with flats or sharps. |
| [`transpose_chord`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.transpose_chord)(symbol, semitones, \*[, flats])    | `symbol` moved by `semitones`: root and bass move, the rest is kept as written. |
| [`transposition_table`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.transposition_table)(symbols, semitones, \*[, ...]) | The chords of a song moved by `semitones`, spelled for the new key.             |
| [`uses_flats`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.uses_flats)(key)                                    | Whether chords in `key` are spelled with flats (Bb, Eb) rather than sharps.     |

### chordsym.transpose.key_name(key, `*`, flats=None)

`"G"`, `"Bb"`, `"F#m"`: the key spelled as its tonic chord.

```pycon
>>> key_name(Key(10)), key_name(Key(6, minor=True)), key_name(Key(6, minor=True), flats=True)
('Bb', 'F#m', 'Gbm')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.transpose.respell(symbol, `*`, flats)

`symbol` with the same pitches, its root and bass spelled with flats or sharps.

```pycon
>>> respell("D#", flats=True), respell("A#m7/G#", flats=True), respell("Bbm7", flats=False)
('Eb', 'Bbm7/Ab', 'A#m7')
>>> respell("Am", flats=True), respell("N.C.", flats=True)
('Am', 'N.C.')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### chordsym.transpose.transpose_chord(symbol, semitones, `*`, flats=None)

`symbol` moved by `semitones`: root and bass move, the rest is kept as written.

`flats` spells moved notes with flats (choose it from the target key with
[`uses_flats()`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.uses_flats)); `None` (the default) spells with sharps, and leaves the symbol
as written when `semitones` is a whole number of octaves. A given `flats` is
honoured at 0 and 12 too, so it respells (see [`respell()`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.respell)). What is not a chord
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

### chordsym.transpose.transposition_table(symbols, semitones, `*`, key=None, dialect='default')

The chords of a song moved by `semitones`, spelled for the new key.

`symbols` are the song’s chords in order (they give the key when `key` is
not given). Returns `{"semitones", "key", "chords"}`: the new key’s name
(`""` when there are no chords) and `{original: transposed}` over the
distinct chords, in order of first appearance. `dialect` (as in
[`chordsym.parse_chord()`](_autosummary/chordsym.html.md#chordsym.parse_chord)) is how `symbols` are spelled for the key estimate;
each chord is moved by [`transpose_chord()`](_autosummary/chordsym.transpose.html.md#chordsym.transpose.transpose_chord), which reads the default spelling only.

```pycon
>>> transposition_table(["G", "D", "Em", "C", "G"], 3)
{'semitones': 3, 'key': 'Bb', 'chords': {'G': 'Bb', 'D': 'F', 'Em': 'Gm', 'C': 'Eb'}}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### chordsym.transpose.uses_flats(key)

Whether chords in `key` are spelled with flats (Bb, Eb) rather than sharps.

```pycon
>>> uses_flats(Key(5)), uses_flats(Key(7)), uses_flats(Key(2, minor=True)), uses_flats(None)
(True, False, True, False)
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-22 03:18 UTC** from commit 977920d on branch main, for **chordsym 0.0.12** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 977920ddeeebbcedefb4ec22478611cd7150b1d6 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/chordsym   |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/chordsym                                                           |
| Run          | 50961672294                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 977920ddeeebbcedefb4ec22478611cd7150b1d6 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #00697e                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.0.12, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/chordsym && cd chordsym
git checkout 977920ddeeebbcedefb4ec22478611cd7150b1d6
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


