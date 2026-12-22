/**
 * What a chord does in a key, and which key it is: from a song's chords, or from its notes.
 * TypeScript twin of chordsym/keys.py.
 */
import { KEY_CLEAR_MARGIN, KEY_PROFILES as PROFILES, KEY_WEIGHTS, MAJOR_KEY, MINOR_KEY } from "./grammar.generated.js";
import { resolveDialect, type DialectOptions } from "./dialects.js";
import { mod, parseChord, type Quality } from "./parse.js";

/** A key: its tonic as a pitch class (C = 0, ... B = 11), major or minor. */
export interface Key {
  readonly tonic: number;
  readonly minor: boolean;
}

/** Throws like Python's `Key(...)`: TypeError for a non-integer tonic, RangeError outside 0-11. */
export function checkKey(key: Key): Key {
  if (typeof key.tonic !== "number" || !Number.isInteger(key.tonic)) {
    throw new TypeError(`chordsym: Key tonic must be an integer pitch class, not ${key.tonic}`);
  }
  if (key.tonic < 0 || key.tonic > 11) {
    throw new RangeError(`chordsym: Key tonic must be 0-11 (C = 0), not ${key.tonic}`);
  }
  return key;
}

export function makeKey(tonic: number, minor = false): Key {
  return checkKey({ tonic, minor });
}

/** Python's `Key.__eq__`: same tonic and mode. */
export function keyEquals(a: Key | null | undefined, b: Key | null | undefined): boolean {
  if (a == null || b == null) return a == b;
  return a.tonic === b.tonic && a.minor === b.minor;
}

const MAJOR: Readonly<Record<number, readonly string[]>> = MAJOR_KEY;
const MINOR: Readonly<Record<number, readonly string[]>> = MINOR_KEY;
const WEIGHTS: Readonly<Record<string, number>> = KEY_WEIGHTS;

export type ChordFunction = "tonic" | "diatonic" | "outside";

function weight(name: string): number {
  return WEIGHTS[name] ?? 0;
}

function functionIn(parsed: [number, Quality], key: Key): ChordFunction {
  const [root, quality] = parsed;
  const degree = mod(root - key.tonic, 12);
  const qualities = (key.minor ? MINOR : MAJOR)[degree];
  if (qualities === undefined || (quality !== "open" && !qualities.includes(quality))) {
    return "outside";
  }
  return degree === 0 ? "tonic" : "diatonic";
}

/** "tonic", "diatonic" or "outside" in `key`; null if `symbol` is not a chord. */
export function chordFunction(
  symbol: string,
  key: Key,
  options: DialectOptions = {},
): ChordFunction | null {
  checkKey(key);
  const parsed = parseChord(symbol, options);
  return parsed === null ? null : functionIn(parsed, key);
}

/**
 * The key that best explains a song's chords, in order; null if there are no chords.
 * Ties go to the major key, and to the lower tonic. `options.dialect` names how `symbols` are
 * spelled, as in `parseChord`.
 */
export function estimateKey(symbols: Iterable<string>, options: DialectOptions = {}): Key | null {
  const dialect = resolveDialect(options.dialect); // an unknown dialect throws, even with no symbols
  const chords: [number, Quality][] = [];
  for (const symbol of symbols) {
    const parsed = parseChord(symbol, { dialect });
    if (parsed !== null) chords.push(parsed);
  }
  if (chords.length === 0) return null;
  const ends = [chords[0]!, chords[chords.length - 1]!];
  let best: Key | null = null;
  let bestScore = -Infinity;
  for (let tonic = 0; tonic < 12; tonic++) {
    for (const minor of [false, true]) {
      const key = makeKey(tonic, minor);
      let score = 0;
      for (const parsed of chords) score += weight(functionIn(parsed, key));
      for (const parsed of ends) if (functionIn(parsed, key) === "tonic") score += weight("ends");
      if (score > bestScore) {
        best = key;
        bestScore = score;
      }
    }
  }
  return best;
}

/** How well each pitch class fits a key, tonic first: 12 weights for a major key, 12 for a minor one. */
export interface KeyProfile {
  readonly major: readonly number[];
  readonly minor: readonly number[];
}

export type KeyProfileName = keyof typeof PROFILES;

/** The key profiles by name (Krumhansl-Kessler, Temperley, Albrecht-Shanahan). */
export const KEY_PROFILES: Readonly<Record<KeyProfileName, KeyProfile>> = PROFILES;

export interface KeyProfileOptions {
  /** A name in `KEY_PROFILES` (default `"krumhansl_kessler"`), or your own profile. */
  profile?: KeyProfileName | KeyProfile;
}

/**
 * `values` checked (12 finite numbers, none negative), scaled so the largest is 1: only their
 * proportions matter to a correlation, and at that scale its squares can neither overflow nor vanish.
 */
function twelve(values: Iterable<number>, what: string): number[] {
  const out = [...values];
  if (out.length !== 12 || !out.every((v) => Number.isFinite(v) && v >= 0)) {
    throw new RangeError(`chordsym: ${what} is 12 finite numbers, none negative, not [${out.map(String).join(", ")}]`);
  }
  const largest = Math.max(...out);
  return largest === 0 ? out : out.map((v) => v / largest);
}

function resolveProfile(profile: string | KeyProfile): KeyProfile {
  if (typeof profile !== "string") {
    const missing = (["major", "minor"] as const).filter((mode) => profile[mode] === undefined);
    if (missing.length > 0) {
      throw new RangeError(`chordsym: a key profile has 12 weights for each mode; no ${missing.join(", ")}`);
    }
    return { major: twelve(profile.major, "a key profile"), minor: twelve(profile.minor, "a key profile") };
  }
  if (!Object.hasOwn(KEY_PROFILES, profile)) {
    throw new RangeError(
      `chordsym: unknown key profile ${JSON.stringify(profile)}; one of ${Object.keys(KEY_PROFILES).join(", ")}`,
    );
  }
  return KEY_PROFILES[profile as KeyProfileName];
}

/** A spread this small, in weights whose largest is about 1, is rounding (of float64 durations) and not music. */
const FLAT = 1e-9;

/**
 * Pearson's correlation; 0 when either side is flat, or flat but for float noise.
 * The same operations, in order, as in Python.
 */
function correlation(xs: readonly number[], ys: readonly number[]): number {
  if (Math.max(...xs) - Math.min(...xs) <= FLAT || Math.max(...ys) - Math.min(...ys) <= FLAT) return 0;
  let meanX = 0;
  let meanY = 0;
  for (let i = 0; i < xs.length; i++) {
    meanX += xs[i]!;
    meanY += ys[i]!;
  }
  meanX /= xs.length;
  meanY /= ys.length;
  let xy = 0;
  let xx = 0;
  let yy = 0;
  for (let i = 0; i < xs.length; i++) {
    const dx = xs[i]! - meanX;
    const dy = ys[i]! - meanY;
    xy += dx * dy;
    xx += dx * dx;
    yy += dy * dy;
  }
  const spread = Math.sqrt(xx) * Math.sqrt(yy);
  return spread === 0 ? 0 : xy / spread;
}

/** Two correlations closer than this are the same fit; float noise is far smaller. */
const SAME_FIT = 1e-9;

/** `scores` sorted, those within `SAME_FIT` of the best of their group in the order given. */
function bestFirst(scores: readonly [Key, number][]): [Key, number][] {
  const order = new Map(scores.map((scored, i) => [scored, i]));
  const inOrder = (group: [Key, number][]) => group.sort((a, b) => order.get(a)! - order.get(b)!);
  const out: [Key, number][] = [];
  let group: [Key, number][] = [];
  for (const scored of [...scores].sort((a, b) => b[1] - a[1])) {
    if (group.length > 0 && group[0]![1] - scored[1] > SAME_FIT) {
      out.push(...inOrder(group));
      group = [];
    }
    group.push(scored);
  }
  return [...out, ...inOrder(group)];
}

/**
 * All 24 keys with how well each fits `histogram` (a correlation, -1 to 1), best first.
 * `histogram` is how much each pitch class sounds, C first: 12 counts or total durations.
 * Ties go to the lower tonic, then to the major key.
 */
export function keyScores(histogram: Iterable<number>, options: KeyProfileOptions = {}): [Key, number][] {
  const weights = resolveProfile(options.profile === undefined ? "krumhansl_kessler" : options.profile);
  const hist = twelve(histogram, "a pitch-class histogram");
  const scores: [Key, number][] = [];
  for (let tonic = 0; tonic < 12; tonic++) {
    const fromTonic = [...hist.slice(tonic), ...hist.slice(0, tonic)];
    for (const minor of [false, true]) {
      scores.push([makeKey(tonic, minor), correlation(fromTonic, minor ? weights.minor : weights.major)]);
    }
  }
  return bestFirst(scores);
}

/**
 * `[key, confidence]` of the best key for a pitch-class histogram; null if it is empty.
 * The confidence is the best key's correlation, scaled down when its lead over the runner-up
 * is under 0.2: near 0 for a near-tie. It ranks results and is not a probability.
 *
 * @example
 * keyFromHistogram([2, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])?.[0]; // { tonic: 0, minor: false }
 */
export function keyFromHistogram(
  histogram: Iterable<number>,
  options: KeyProfileOptions = {},
): [Key, number] | null {
  const hist = [...histogram];
  const [[key, best], [, second]] = keyScores(hist, options) as [[Key, number], [Key, number]];
  if (!hist.some((v) => v !== 0)) return null;
  const lead = Math.min(1, Math.max(0, best - second) / KEY_CLEAR_MARGIN);
  return [key, Math.max(best, 0) * lead];
}
