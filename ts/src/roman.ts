/**
 * Realise a Roman numeral as a chord symbol in a key: `realise("vi", "G") === "Em"`.
 * TypeScript twin of chordsym/roman.py (the patterns and tables are generated from
 * chordsym/_grammar.py).
 */
import {
  ACCIDENTALS,
  FLAT_NAMES,
  PATTERNS,
  PITCH_CLASSES,
  ROMAN_EXTENSIONS,
  ROMAN_MINOR_REFERENCES,
  ROMAN_SCALES,
  SHARP_NAMES,
} from "./grammar.generated.js";
import { checkKey, makeKey, type Key } from "./keys.js";
import { isChordToken, mod, strip, whole } from "./parse.js";
import { usesFlats } from "./transpose.js";

const ROMAN_RE = whole("roman");
const KEY_NAME_RE = whole("key_name");
const NUMERAL_DEGREE: Record<string, number> = { i: 0, ii: 1, iii: 2, iv: 3, v: 4, vi: 5, vii: 6 };
const ACCIDENTAL: Record<string, number> = { b: -1, "♭": -1, "#": 1, "♯": 1, "": 0 };

/** A Key and its tonic's name: as given for a key name, spelled by `usesFlats` for a Key. */
function asKey(key: Key | string): [Key, string] {
  if (typeof key !== "string") {
    const checked = checkKey(key);
    return [checked, (usesFlats(checked) ? FLAT_NAMES : SHARP_NAMES)[checked.tonic]!];
  }
  const match = KEY_NAME_RE.exec(strip(key).replace("\u266d", "b").replace("\u266f", "#"));
  if (match === null) {
    throw new RangeError(
      `chordsym: not a key: ${JSON.stringify(key)} (expected a Key or a name like 'G', 'Bb', 'F#m')`,
    );
  }
  const [, letter = "", accidental = "", minor = ""] = match;
  const tonic = mod((PITCH_CLASSES as Record<string, number>)[letter]! + (ACCIDENTALS as Record<string, number>)[accidental]!, 12);
  return [makeKey(tonic, minor === "m"), letter + accidental];
}

const LETTERS = "CDEFGAB";
/** Spellings a natural-letter key avoids (it writes E, not Fb). */
const AWKWARD = ["Fb", "Cb", "E#", "B#"];

/** The root `index` letters above the tonic's, spelled on that letter (Python `_spell_root`). */
function spellRoot(tonicName: string, index: number, pitchClass: number, flats: boolean): string {
  const letter = LETTERS[(LETTERS.indexOf(tonicName[0]!) + index) % 7]!;
  const offset = mod(pitchClass - (PITCH_CLASSES as Record<string, number>)[letter]! + 6, 12) - 6;
  if (offset >= -1 && offset <= 1) {
    const name = letter + (offset === -1 ? "b" : offset === 1 ? "#" : "");
    if (tonicName.length > 1 || !AWKWARD.includes(name)) return name;
  }
  return (flats ? FLAT_NAMES : SHARP_NAMES)[pitchClass]!;
}

/** The chord-symbol suffix of a numeral's case, mark and extension; null if there is none. */
function suffixOf(lower: boolean, mark: string, extension: string): string | null {
  const ext = (ROMAN_EXTENSIONS as Record<string, string>)[extension]!;
  if (mark === "°" || mark === "o") return ext === "" ? "dim" : ext === "7" ? "dim7" : null;
  if (mark === "ø") return ext === "" || ext === "7" ? "m7b5" : null;
  if (mark === "+") return "aug" + ext;
  if (mark.startsWith("sus")) return ext + (mark === "sus" ? "sus4" : mark);
  return (lower ? "m" : "") + ext;
}

/**
 * The chord symbol of Roman numeral `token` in `key` (a Key or a name like "G", "Bb", "F#m"),
 * or null if `token` is not a numeral. Numerals are chromatic (read on the major scale in
 * every key); `options.minorReference: "relative"` reads a minor key on its natural-minor
 * scale (`i III iv VI VII`) instead of the default `"parallel"`. Throws RangeError for a key
 * that is not one or an unknown `minorReference`.
 */
export function realise(
  token: string,
  key: Key | string,
  options: { minorReference?: string } = {},
): string | null {
  const minorReference = options.minorReference ?? "parallel";
  if (!(ROMAN_MINOR_REFERENCES as readonly string[]).includes(minorReference)) {
    throw new RangeError(
      `chordsym: minorReference must be one of ${ROMAN_MINOR_REFERENCES.join(", ")}, not ${JSON.stringify(minorReference)}`,
    );
  }
  const [resolved, tonicName] = asKey(key);
  const match = ROMAN_RE.exec(strip(token));
  if (match === null) return null;
  const [, accidental = "", numeral = "", mark = "", extension = "", tail = ""] = match;
  if (mark && tail) return null; // one suspension at most
  const scale = ROMAN_SCALES[resolved.minor && minorReference === "relative" ? "natural_minor" : "major"];
  const index = NUMERAL_DEGREE[numeral.toLowerCase()]!;
  const degree = scale[index]! + ACCIDENTAL[accidental]!;
  const suffix = suffixOf(numeral === numeral.toLowerCase(), mark || tail, extension);
  if (suffix === null) return null;
  const flats = usesFlats(resolved) || ACCIDENTAL[accidental]! < 0;
  const symbol = spellRoot(tonicName, index, mod(resolved.tonic + degree, 12), flats) + suffix;
  return isChordToken(symbol) ? symbol : null;
}
