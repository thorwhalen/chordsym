/**
 * Read a chord symbol: is it one, what is its root and quality, which pitch classes it sounds.
 * TypeScript twin of chordsym/parse.py; both read the same grammar and pass fixtures/cases.json.
 * A pitch class is an integer 0-11 (C = 0, C# = 1, ... B = 11).
 */
import { resolveDialect, type DialectOptions } from "./dialects.js";
import { ACCIDENTALS, PATTERNS, PITCH_CLASSES, WHITESPACE } from "./grammar.generated.js";

/** "open" is a suspended or power chord: no third. */
export type Quality = "major" | "minor" | "diminished" | "open";

export type PatternName = keyof typeof PATTERNS;

/** Python `re.fullmatch` */
export function whole(name: PatternName): RegExp {
  const [src, flags] = PATTERNS[name];
  return new RegExp(`^(?:${src})$`, "u" + flags);
}

/** Python `re.match`: anchored at the start only (sticky; reset lastIndex before use). */
function atStart(name: PatternName): RegExp {
  const [src, flags] = PATTERNS[name];
  return new RegExp(src, "uy" + flags);
}

/** Python `re.search` */
function anywhere(name: PatternName): RegExp {
  const [src, flags] = PATTERNS[name];
  return new RegExp(src, "u" + flags);
}

function matchesAtStart(re: RegExp, text: string): boolean {
  re.lastIndex = 0;
  return re.test(text);
}

const CHORD_RE = whole("chord");
const ROOT_RE = whole("root");
const DIMINISHED_RE = atStart("diminished");
const MAJOR_PREFIX_RE = atStart("major_prefix");
const POWER_RE = atStart("power");
const NOTE_AT_START_RE = atStart("note");
const NOTE_RE = anywhere("note");
const MAJOR_SEVENTH_RE = anywhere("major_seventh");
const SEVENTH_RE = anywhere("seventh");
const SIXTH_RE = anywhere("sixth");
const ALTERED_FIFTH_RE = anywhere("altered_fifth");
const NINTH_RE = anywhere("ninth");
const ELEVENTH_RE = anywhere("eleventh");
const THIRTEENTH_RE = anywhere("thirteenth");
const ADDED_FOURTH_RE = anywhere("added_fourth");
const ADDED_THIRTEENTH_RE = anywhere("added_thirteenth");
const SUSPENDED_SECOND_RE = anywhere("suspended_second");
const SUSPENDED_FOURTH_RE = anywhere("suspended_fourth");
const NO_THIRD_RE = anywhere("no_third");
const ALTERED_DOMINANT_RE = anywhere("altered_dominant");
const ALTERED_PATTERN = new RegExp(PATTERNS.altered[0], "gu");
/** Semitones above the root of each altered extension. */
const ALTERED_SEMITONES: Record<string, number> = {
  b9: 1,
  "#9": 3,
  "#11": 6,
  b13: 8,
  "-9": 1, // Brazilian 7-9, 7+9, 7+11, 7-13
  "+9": 3,
  "+11": 6,
  "-13": 8,
};
const SPACES: ReadonlySet<number> = new Set(WHITESPACE);

/**
 * Python `str.strip()`: removes exactly the characters `str.isspace` accepts (all in the
 * BMP), in linear time (a `^\s+|\s+$` regex is quadratic on long runs of spaces).
 */
export function strip(text: string): string {
  let start = 0;
  let end = text.length;
  while (start < end && SPACES.has(text.charCodeAt(start))) start++;
  while (end > start && SPACES.has(text.charCodeAt(end - 1))) end--;
  return text.slice(start, end);
}

/** Python's `%`: the result has the divisor's sign, so pitch classes stay in 0-11. */
export function mod(n: number, m: number): number {
  return ((n % m) + m) % m;
}

export function pitchClass(letter: string, accidental: string): number {
  const natural = (PITCH_CLASSES as Record<string, number>)[letter];
  const offset = (ACCIDENTALS as Record<string, number>)[accidental];
  if (natural === undefined || offset === undefined) {
    throw new RangeError(`chordsym: not a note name: ${letter}${accidental}`);
  }
  return mod(natural + offset, 12);
}

/** True if `token` reads as a chord symbol (`G`, `F#m7b5`, `E7(#9)`, `C/G`). */
export function isChordToken(token: string, options: DialectOptions = {}): boolean {
  return CHORD_RE.test(resolveDialect(options.dialect)(token));
}

/**
 * `[root pitch class, quality]`, or null for what is not a chord. A bass note is ignored.
 * `options.dialect` is how `symbol` is spelled: a name in `DIALECTS` or a `Dialect` function.
 */
export function parseChord(symbol: string, options: DialectOptions = {}): [number, Quality] | null {
  symbol = strip(resolveDialect(options.dialect)(symbol));
  const match = ROOT_RE.exec(symbol);
  if (match === null || !CHORD_RE.test(symbol)) return null;
  const [, letter = "", accidental = "", rest = ""] = match;
  const root = pitchClass(letter, accidental);
  let quality: Quality;
  if (matchesAtStart(MAJOR_PREFIX_RE, rest)) quality = "major";
  else if (matchesAtStart(DIMINISHED_RE, rest)) quality = "diminished";
  else if (rest.startsWith("min") || rest.startsWith("m") || rest.startsWith("-"))
    quality = "minor"; // "C-7" is jazz for Cm7
  else if (rest.includes("sus") || matchesAtStart(POWER_RE, rest) || NO_THIRD_RE.test(rest))
    quality = "open";
  else quality = "major";
  return [root, quality];
}

/** "6/9" is the six-nine chord, not a slash chord: read it as "69" (Python `_SIX_NINE_SLASH_RE`). */
const SIX_NINE_SLASH_RE = /(?<=[^/\d])6\/9(?!\d)/u;
const SIX_NINE_RE = /(?<!\d)(?:69|6\(9\))(?!\d)/u;
/** `(head, bass text)`: Python `_split_bass`. */
function splitBass(symbol: string): [string, string] {
  const text = strip(symbol).replace(SIX_NINE_SLASH_RE, "69");
  const slash = text.indexOf("/");
  return slash < 0 ? [text, ""] : [text.slice(0, slash), text.slice(slash + 1)];
}

function note(text: string): number | null {
  const re = NOTE_AT_START_RE;
  re.lastIndex = 0;
  const m = re.exec(strip(text));
  return m === null ? null : pitchClass(m[1] ?? "", m[2] ?? "");
}

/**
 * The chord's pitch classes, bass first (the root, or the bass of a slash chord).
 * `options.dialect` names how `symbol` is spelled, as in `parseChord`. With
 * `bassFirst: false` the tones keep the chord's own root-position order and the bass is
 * not moved (read it with `slashBass`).
 */
export function chordTones(
  symbol: string,
  options: DialectOptions & { bassFirst?: boolean } = {},
): number[] | null {
  symbol = resolveDialect(options.dialect)(symbol);
  const parsed = parseChord(symbol);
  if (parsed === null) return null;
  const [root, quality] = parsed;
  const [head, bassText] = splitBass(symbol);
  let rest = head.replace(NOTE_RE, "");
  const third = quality === "minor" || quality === "diminished" ? 3 : 4;
  let fifth = quality === "diminished" ? 6 : 7;
  if (rest.includes("aug") || rest.startsWith("+")) fifth = 8;
  let intervals = [0, third, fifth];
  if (quality === "open") {
    // suspended, power or third left out: no third
    if (matchesAtStart(POWER_RE, rest) || (NO_THIRD_RE.test(rest) && !rest.includes("sus")))
      intervals = [0, 7];
    else {
      // sus2, sus4, sus24 (both), bare sus (a fourth)
      const second = SUSPENDED_SECOND_RE.test(rest);
      const fourth = SUSPENDED_FOURTH_RE.test(rest) || !second;
      intervals = [0, ...(second ? [2] : []), ...(fourth ? [5] : []), 7];
    }
  } else if (NO_THIRD_RE.test(rest)) {
    intervals.splice(1, 1); // Cm7no3: the third is left out
  }
  // Altered extensions are their own tone: not the natural 9/11/13 they contain, and an
  // added one implies no seventh.
  const altered = [...rest.matchAll(ALTERED_PATTERN)].map((m) => ALTERED_SEMITONES[`${m[1]}${m[2]}`]);
  rest = rest.replace(ALTERED_PATTERN, "");
  const alteredFifth = ALTERED_FIFTH_RE.exec(rest); // b5 / #5 replace the fifth
  if (alteredFifth && quality !== "open" && fifth === 7) intervals[2] = alteredFifth[1] === "b" || alteredFifth[1] === "-" ? 6 : 8;
  const sixNine = SIX_NINE_RE.test(rest); // a sixth and a ninth, no seventh
  if (sixNine) intervals.push(9, 2);
  else if (rest.includes("dim7") || rest === "°7" || rest === "o7") intervals.push(9);
  else if (MAJOR_SEVENTH_RE.test(rest)) intervals.push(11);
  else if (SEVENTH_RE.test(rest)) intervals.push(10);
  if (SIXTH_RE.test(rest) && !sixNine) intervals.push(9);
  if (NINTH_RE.test(rest) && !intervals.includes(2) && !altered.some((i) => i === 1 || i === 3))
    intervals.push(2);
  if (THIRTEENTH_RE.test(rest)) intervals.push(9); // the stacked 13 leaves the 11 out, as voiced
  else if (ELEVENTH_RE.test(rest)) intervals.push(5);
  if (ADDED_FOURTH_RE.test(rest)) intervals.push(5);
  if (ADDED_THIRTEENTH_RE.test(rest)) intervals.push(9);
  if (ALTERED_DOMINANT_RE.test(rest)) {
    // 7alt: b5 in place of the fifth, b9, #9, #5
    if (quality !== "open" && intervals[2] === 7) intervals[2] = 6;
    intervals.push(1, 3, 8);
  }
  intervals.push(...altered.filter((i) => i !== undefined));
  let tones = [...new Set(intervals.map((i) => mod(root + i, 12)))];
  const bass = bassText ? note(bassText) : null;
  if (bass !== null && options.bassFirst !== false) tones = [bass, ...tones.filter((t) => t !== bass)];
  return tones;
}

/** The bass pitch class of a slash chord, or null (not a chord, or no bass). */
export function slashBass(symbol: string, options: DialectOptions = {}): number | null {
  symbol = resolveDialect(options.dialect)(symbol);
  if (parseChord(symbol) === null) return null;
  const [, bassText] = splitBass(symbol);
  return bassText ? note(bassText) : null;
}
