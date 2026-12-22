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

| [`realise`](#chordsym.roman.realise)(token, key, \*[, minor_reference])   | The chord symbol of Roman numeral `token` in `key`; None if `token` is not a numeral.   |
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
