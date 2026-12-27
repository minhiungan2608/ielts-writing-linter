/** Kiểm chính tả: cùng thuật toán, cùng từ điển và tần suất với linter/spelling.py. */
import { round } from "./py.ts";
import type { LinterData } from "./types.ts";

const LETTERS = [..."abcdefghijklmnopqrstuvwxyz"];
const VOWELS = new Set("aeiouy");
const ENDINGS = ["ing", "ed", "ly", "ies", "es", "s", "er", "est", "tion", "al", "ity"];
const CHEAP = new Set<string>();
for (const p of ["cs", "ck", "sz", "gj", "vw", "fv", "td", "mn"]) CHEAP.add(p).add(p[1]! + p[0]!);
for (const row of ["qwertyuiop", "asdfghjkl", "zxcvbnm"]) {
  for (let i = 0; i < row.length - 1; i++) CHEAP.add(row[i]! + row[i + 1]!).add(row[i + 1]! + row[i]!);
}

const gap = (s: string[], i: number): number =>
  (i && s[i] === s[i - 1]) || (i + 1 < s.length && s[i] === s[i + 1]) ? 0.4 : VOWELS.has(s[i]!) ? 0.7 : 0.9;
const swap = (a: string, b: string): number => (VOWELS.has(a) && VOWELS.has(b) ? 0.6 : CHEAP.has(a + b) ? 0.7 : 1);
const ending = (w: string): string => ENDINGS.find((e) => w.endsWith(e)) ?? "";
const mask = (w: string[]): number => w.reduce((m, c) => m | (1 << (c.codePointAt(0)! & 31)), 0);
const stripAccents = (w: string): string => w.normalize("NFD").replace(/\p{Mn}/gu, "");

function bits(n: number): number {
  let k = 0;
  for (n >>>= 0; n; n = (n & (n - 1)) >>> 0) k++;
  return k;
}

/** Damerau–Levenshtein có trọng số; vượt limit thì trả 99. */
export function editCost(w: string[], c: string[], limit = 2): number {
  let prev2: number[] = [];
  let prev = [0];
  for (let j = 1; j <= c.length; j++) prev.push(prev[j - 1]! + gap(c, j - 1));
  for (let i = 1; i <= w.length; i++) {
    const cur = [prev[0]! + gap(w, i - 1)];
    for (let j = 1; j <= c.length; j++) {
      const x = w[i - 1]!;
      const y = c[j - 1]!;
      let best = prev[j - 1]! + (x === y ? 0 : swap(x, y));
      best = Math.min(best, prev[j]! + gap(w, i - 1), cur[j - 1]! + gap(c, j - 1));
      if (i > 1 && j > 1 && x !== y && x === c[j - 2] && w[i - 2] === y) best = Math.min(best, prev2[j - 2]! + 0.6);
      cur.push(best);
    }
    if (Math.min(...cur) > limit) return 99;
    prev2 = prev;
    prev = cur;
  }
  return prev[prev.length - 1]!;
}

function edits1(w: string[]): Set<string> {
  const out = new Set<string>();
  for (let i = 0; i <= w.length; i++) {
    const a = w.slice(0, i).join("");
    const rest = w.slice(i).join("");
    for (const c of LETTERS) out.add(a + c + rest);
    if (i === w.length) break;
    const b1 = w.slice(i + 1).join("");
    out.add(a + b1);
    for (const c of LETTERS) out.add(a + c + b1);
    if (i + 1 < w.length) out.add(a + w[i + 1]! + w[i]! + w.slice(i + 2).join(""));
  }
  return out;
}

export class Speller {
  readonly irregular: Map<string, [string, string, string]>;
  /** Mọi từ trong từ điển SCOWL (en_GB + en_US) -> zipf, hoặc 0 khi quá hiếm để làm ứng viên. */
  private words = new Map<string, number>();
  private proper: Set<string>;
  private terms: Set<string>;
  private known: Map<string, string>;
  /** "độ dài + chữ đầu" -> ứng viên. Dựng sẵn khi khởi tạo để lần gõ đầu không khựng. */
  private vocab = new Map<string, [string, number][]>();
  private prefixed: RegExp;
  private prefixStemZipf: number;
  private blocked: RegExp;
  private variants: [RegExp, string][];
  private our: RegExp;
  private doubleL: RegExp;
  private margin: number;
  private validCache = new Map<string, boolean>();
  private wrongCache = new Map<string, boolean>();
  private rankCache = new Map<string, [string, number][]>();

  constructor(data: LinterData) {
    const s = data.spelling;
    this.irregular = new Map(Object.entries(s.irregular));
    this.proper = new Set(data.proper ? data.proper.split(" ") : []);
    this.terms = new Set(s.terms);
    this.known = new Map(Object.entries(s.known));
    this.prefixed = new RegExp(s.prefixed, "u");
    this.prefixStemZipf = s.prefix_stem_zipf;
    this.blocked = new RegExp(s.blocked, "u");
    this.variants = [...s.variants, ...s.us_to_uk].map(([p, r]) => [new RegExp(p, "gu"), r]);
    this.our = new RegExp(s.our, "u");
    this.doubleL = new RegExp(s.double_l, "u");
    this.margin = s.margin;
    this.unpack(data.words);
    for (const [w, z] of this.words) {
      if (w.length < 3 || !z || this.blocked.test(w)) continue;
      const key = w.length + w[0]!;
      const list = this.vocab.get(key);
      const item: [string, number] = [w, mask([...w])];
      if (list) list.push(item);
      else this.vocab.set(key, [item]);
    }
  }

  private unpack(packed: string): void {
    let prev = "";
    for (let i = 0; i < packed.length; ) {
      const keep = packed.charCodeAt(i) - 33;
      let j = i + 1;
      for (let c = packed.charCodeAt(j); (c >= 97 && c <= 122) || (c >= 0xc0 && c < 0x400); c = packed.charCodeAt(j)) j++;
      prev = prev.slice(0, keep) + packed.slice(i + 1, j);
      const code = packed.charCodeAt(j);
      const hasZipf = code >= 0x400;
      this.words.set(prev, hasZipf ? (code - 0x400 + 270) / 100 : 0);
      i = hasZipf ? j + 1 : j;
    }
  }

  isValid(w: string): boolean {
    let ok = this.validCache.get(w);
    if (ok === undefined) {
      ok = this.words.has(w) || this.terms.has(w) || this.regional(w).some((v) => this.words.has(v));
      if (!ok && /[^\x00-\x7f]/.test(w)) {
        const plain = stripAccents(w);
        ok = plain !== w && this.words.has(plain);
      }
      this.validCache.set(w, ok);
    }
    return ok;
  }

  private regional(w: string): string[] {
    const out = this.variants.map(([re, r]) => w.replace(re, r));
    const our = this.our.exec(w);
    if (our) out.push(`${our[1]}our${our[2]}`, `${our[1]}or${our[2]}`);
    const l = this.doubleL.exec(w);
    if (l) out.push(`${l[1]}l${l[2]}`, `${l[1]}ll${l[2]}`);
    return out;
  }

  isMisspelled(w: string, candZipf: number): boolean {
    let bad = this.wrongCache.get(w);
    if (bad === undefined) {
      bad = this.judge(w, candZipf);
      this.wrongCache.set(w, bad);
    }
    return bad;
  }

  private judge(w: string, candZipf: number): boolean {
    if (this.words.has(w) || this.isValid(w) || this.irregular.has(w)) return false;
    if (this.known.has(w)) return true;
    if (this.proper.has(w)) return false;
    const pref = this.prefixed.exec(w);
    if (pref) {
      const stem = w.slice(pref[0].length);
      if ([...stem].length >= 4 && (this.words.get(stem) ?? 0) >= this.prefixStemZipf) return false;
    }
    let best = "";
    let top = -1;
    for (const c of edits1([...w])) {
      const z = this.words.get(c);
      if (z !== undefined && z > top) {
        best = c;
        top = z;
      }
    }
    return top >= candZipf && !(w.endsWith("s") && w.slice(0, -1) === best);
  }

  private ranked(w: string): [string, number][] {
    const known = this.known.get(w);
    if (known) return [[known, 99]];
    const cached = this.rankCache.get(w);
    if (cached) return cached;
    const chars = [...w];
    const first = chars[0]!;
    const pool = new Set<string>();
    for (const c of edits1(chars)) if (c.length > 2 && this.words.get(c) && !this.blocked.test(c)) pool.add(c);
    const m = mask(chars);
    for (let n = chars.length - 2; n <= chars.length + 2; n++) {
      for (const [c, k] of this.vocab.get(n + first) ?? []) if (bits(m ^ k) <= 3) pool.add(c);
    }
    const end = ending(w);
    const letters = [...chars].sort().join("");
    const scored: [string, number][] = [];
    for (const c of pool) {
      const cs = [...c];
      let cost = editCost(chars, cs);
      if (cs[0] === first && cs.length === chars.length && [...cs].sort().join("") === letters) cost = Math.min(cost, 1);
      if (cost > 2) continue;
      let score = 0.7 * this.words.get(c)! - 2.6 * cost;
      if (cs[0] !== first) score -= 1.5;
      if (end && ending(c) === end) score += 1;
      scored.push([c, round(score, 3)]);
    }
    scored.sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
    const out = scored.slice(0, 5);
    this.rankCache.set(w, out);
    return out;
  }

  /** [gợi ý chắc chắn hoặc null, danh sách ứng viên xếp hạng]. */
  suggest(w: string): [string | null, string[]] {
    const r = this.ranked(w);
    const clear = r.length === 1 || (r.length > 1 && r[0]![1] - r[1]![1] >= this.margin);
    return [clear ? r[0]![0] : null, r.map((x) => x[0])];
  }
}
