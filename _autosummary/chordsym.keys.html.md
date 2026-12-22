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
([`KEY_PROFILES`](#chordsym.keys.KEY_PROFILES)).

```pycon
>>> key_from_histogram([2, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])  # a C major scale, C twice
(Key(tonic=0, minor=False), 0.6536...)
```

### Module Attributes

| [`KEY_PROFILES`](#chordsym.keys.KEY_PROFILES)   | 12 weights for a major key and 12 for a minor one, tonic first.   |
|-----------------------------------------------------------------|-------------------------------------------------------------------|

### Functions

| [`chord_function`](#chordsym.keys.chord_function)(symbol, key, \*[, dialect])   | `"tonic"`, `"diatonic"` or `"outside"` in `key`; None if `symbol` is not a chord.     |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`estimate_key`](#chordsym.keys.estimate_key)(symbols, \*[, dialect])         | The key that best explains a song's chords, in order; None if there are no chords.    |
| [`key_from_histogram`](#chordsym.keys.key_from_histogram)(histogram, \*[, profile]) | `(key, confidence)` of the best key for a pitch-class histogram; None if it is empty. |
| [`key_scores`](#chordsym.keys.key_scores)(histogram, \*[, profile])         | All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first. |

### Classes

| [`Key`](#chordsym.keys.Key)(tonic[, minor])   | A key: its tonic as a pitch class (C = 0, C# = 1, .   |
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

`dialect` names how `symbol` is spelled, as in [`chordsym.parse_chord()`](chordsym.html.md#chordsym.parse_chord).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.keys.estimate_key(symbols, `*`, dialect='default')

The key that best explains a song’s chords, in order; None if there are no chords.

Each chord scores for a key when it belongs to it, and more when it is its
tonic; a song that starts or ends on a key’s tonic chord scores extra for
that key. Ties go to the major key, and to the lower tonic. `dialect` names
how `symbols` are spelled, as in [`chordsym.parse_chord()`](chordsym.html.md#chordsym.parse_chord).

```pycon
>>> estimate_key(["Cs", "Fs", "Gs", "Cs"], dialect="chordonomicon")
Key(tonic=1, minor=False)
```

* **Return type:**
  [`Key`](#chordsym.keys.Key) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.keys.key_from_histogram(histogram, `*`, profile='krumhansl_kessler')

`(key, confidence)` of the best key for a pitch-class histogram; None if it is empty.

Arguments as in [`key_scores()`](#chordsym.keys.key_scores). The confidence is the best key’s correlation, scaled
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
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### chordsym.keys.key_scores(histogram, `*`, profile='krumhansl_kessler')

All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first.

`histogram` is how much each pitch class sounds, C first: 12 counts or total durations
(a list, not a mapping from pitch class to count).
`profile` is a name in [`KEY_PROFILES`](#chordsym.keys.KEY_PROFILES), or your own `{"major": 12 weights,
"minor": 12 weights}`, tonic first. Ties go to the lower tonic, then to the major key.

```pycon
>>> [key for key, _ in key_scores([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])[:2]]
[Key(tonic=0, minor=False), Key(tonic=9, minor=True)]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Key`](#chordsym.keys.Key), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]
