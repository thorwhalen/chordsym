# chordsym

Chord symbols without dependencies (standard library only): is this token a chord, which root and quality, which pitch classes, which key does a song's chord list suggest, and how do the chords read moved by N semitones.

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

`note_over_chord` returns the note's role (`R 3 5 b7 9 #11 b13` ...) and its class by the chord-scale rules: `chord_tone`, `tension`, `avoid` or `outside`. The rules are in `chordsym.over_chord`, which also exports their `RULES_VERSION`: store it with the labels, since it changes when a rule does. `key_from_histogram` is Krumhansl and Schmuckler's key finding, with three published profiles (`KEY_PROFILES`) or your own; its confidence ranks results and is not a probability. `key_scores` returns all 24 keys. For a song's chords rather than its notes, use `estimate_key`.

It reads the spellings found in scraped chord charts (`C6/9`, `Bm5-/7`, Brazilian `7M`, `E7(#9)`, `D/F#`, `Co7`, `CΔ7`, `C∆`, `CmΔ7`), not only textbook ones. Pitch classes are ints 0-11 (C = 0).

`chord_tones(s)` puts the bass first; `chord_tones(s, bass_first=False)` keeps the chord's own root-position order and `slash_bass(s)` reads the bass separately (`None` without one). `6/9` and `69` are the six-nine chord (`(0, 4, 7, 9, 2)` for C), not a slash chord.

Other spellings are read through a `dialect=` keyword (on `parse_chord`, `chord_tones`, `is_chord_token`, `chord_function`, `estimate_key`, and `transposition_table` for its key estimate), which rewrites a symbol into the default spelling first. A dialect is a name in `chordsym.DIALECTS` or any pure function `str -> str` (results are cached per function); `chordsym.dialects.register_dialect(name, func)` adds a name. `transpose_chord` takes no dialect, since its output keeps the input's spelling: it moves default spellings only.

- `"default"`: the chart spellings above.
- `"chordonomicon"`: the Chordonomicon corpus, sharps written `s` (`Cs`, `Fsmin`, `A/Cs`) and power chords `no3d` (`Gno3d` is `G5`).
- `"harte"`: Harte's `root:shorthand` (`C:maj7`, `A:min`, `B:hdim7`), added degrees in parentheses (`C:maj(9)` is `Cadd9`), a degree bass (`C:maj/3` has E in the bass), and the common interval lists `(1,3,5)`, `(1,b3,5)`, `(1,3,5,b7)`, `(1,b3,5,b7)`, `(1,5)`. Any other interval list, an omitted degree (`*3`), `N` (no chord) and `X` are not read as chords.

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
- Python's `\d`, `\s` and `\w` are Unicode-aware and JS's are not, or differ at the edges; `str.strip()` and `String.trim()` remove different characters.
- `^\s+|\s+$` is quadratic in JS on long runs of spaces; trim with an index loop.
- Python 3.12's `sum()` compensates float rounding and JS's left-to-right addition does not, so ties can break differently: sum in an explicit loop.
- Test runners that compare with order-blind equality (`dict ==`, `toStrictEqual`) cannot catch an ordering bug: compare JSON text.

Versions: one number for both. Each PyPI release writes its version into `ts/package.json` (wads' `[tool.wads.ci.version].sync`), so `chordsym@X.Y.Z` on npm and PyPI are the same behaviour; publish the npm package from a commit that changes only `ts/` (wads refuses an npm publish from a push that also releases the Python package).

Seeded from songleaf (thorwhalen/songleaf#31). Planned: a Nashville/Roman dialect; pychord and music21 as test oracles only.
