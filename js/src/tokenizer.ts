/** Bản port tokenizer tiếng Anh của spaCy (tokenizer.pyx): cùng regex, cùng bảng ngoại lệ, cùng thứ tự xử lý. */
import { isSpace, regex } from "./py.ts";
import type { LinterData } from "./types.ts";

export interface Token { i: number; idx: number; text: string; lower: string }

const MAX_CACHE = 20_000;

export class Tokenizer {
  private prefix: RegExp;
  private suffix: RegExp;
  private infix: RegExp;
  private url: RegExp;
  private specials: Map<string, string[]>;
  /** Token đầu -> các ngoại lệ có chứa dấu câu, phải dò lại trên chuỗi token. */
  private phrases = new Map<string, string[][]>();
  private cache = new Map<string, string[]>();

  constructor(data: LinterData["tokenizer"]) {
    this.prefix = regex(data.prefix);
    this.suffix = regex(data.suffix);
    this.infix = regex(data.infix, "g");
    this.url = regex(data.url);
    this.specials = new Map(Object.entries(data.specials));
    for (const key of this.specials.keys()) {
      if (key.includes(" ") || this.affix(this.prefix, key) || this.affix(this.suffix, key) || key.match(this.infix)) {
        const seq = this.affixes(key, false).map((t) => t[1]);
        const first = seq[0];
        if (first === undefined) continue;
        if (!this.phrases.has(first)) this.phrases.set(first, []);
        this.phrases.get(first)!.push(seq);
      }
    }
  }

  tokenize(text: string): Token[] {
    return this.applySpecials(this.affixes(text, true), text).map(([idx, t], i) => ({ i, idx, text: t, lower: t.toLowerCase() }));
  }

  private affix(re: RegExp, s: string): number {
    return re.exec(s)?.[0].length ?? 0;
  }

  /** Tách theo khoảng trắng; một dấu cách đơn sau từ không thành token. */
  private affixes(text: string, special: boolean): [number, string][] {
    const out: [number, string][] = [];
    if (!text) return out;
    const push = (start: number, end: number) => {
      let at = start;
      for (const part of this.span(text.slice(start, end), special)) {
        out.push([at, part]);
        at += part.length;
      }
    };
    let start = 0;
    let inSpace = isSpace(text[0]!);
    for (let i = 0; i < text.length; i++) {
      const c = text[i]!;
      if (isSpace(c) !== inSpace) {
        if (start < i) push(start, i);
        start = c === " " ? i + 1 : i;
        inSpace = !inSpace;
      }
    }
    if (start < text.length) push(start, text.length);
    return out;
  }

  private span(s: string, special: boolean): string[] {
    if (!special) return this.split(s, false);
    let hit = this.specials.get(s) ?? this.cache.get(s);
    if (!hit) {
      hit = this.split(s, true);
      if (this.cache.size >= MAX_CACHE) this.cache.clear();
      this.cache.set(s, hit);
    }
    return hit;
  }

  private split(s: string, special: boolean): string[] {
    const isSpecial = (x: string) => special && x !== "" && this.specials.has(x);
    const before: string[] = [];
    const after: string[] = [];
    let last = -1;
    while (s && s.length !== last && !isSpecial(s)) {
      last = s.length;
      const pre = this.affix(this.prefix, s);
      if (pre && isSpecial(s.slice(pre))) {
        before.push(s.slice(0, pre));
        s = s.slice(pre);
        break;
      }
      const suf = this.affix(this.suffix, s.slice(pre));
      const cut = s.length - suf;
      if (suf && isSpecial(s.slice(0, cut))) {
        after.push(s.slice(cut));
        s = s.slice(0, cut);
        break;
      }
      if (pre) before.push(s.slice(0, pre));
      if (suf) after.push(s.slice(cut));
      s = s.slice(pre, cut);
    }
    return [...before, ...this.middle(s, special), ...after.reverse()];
  }

  private middle(s: string, special: boolean): string[] {
    if (!s) return [];
    const known = special ? this.specials.get(s) : undefined;
    if (known) return known;
    if (this.url.test(s)) return [s];
    const out: string[] = [];
    let start = 0;
    for (const m of s.matchAll(this.infix)) {
      if (m.index === 0) continue;
      if (m.index !== start) out.push(s.slice(start, m.index));
      if (m[0]) out.push(m[0]);
      start = m.index + m[0].length;
    }
    if (start < s.length) out.push(s.slice(start));
    return out;
  }

  /** Ngoại lệ bị dấu câu tách rời (":)", "'cause"): ghép lại, ưu tiên cụm dài rồi cụm đứng trước. */
  private applySpecials(tokens: [number, string][], text: string): [number, string][] {
    const found: [number, number][] = [];
    tokens.forEach(([, t], i) => {
      for (const seq of this.phrases.get(t) ?? []) {
        if (seq.every((x, k) => tokens[i + k]?.[1] === x)) found.push([i, i + seq.length]);
      }
    });
    if (!found.length) return tokens;
    found.sort((a, b) => b[1] - b[0] - (a[1] - a[0]) || a[0] - b[0]);
    const seen = new Set<number>();
    const chosen = new Map<number, number>();
    for (const [a, b] of found) {
      if (!seen.has(a) && !seen.has(b - 1)) chosen.set(a, b);
      for (let k = a; k < b; k++) seen.add(k);
    }
    const out: [number, string][] = [];
    for (let i = 0; i < tokens.length; ) {
      const end = chosen.get(i);
      if (end === undefined) {
        out.push(tokens[i++]!);
        continue;
      }
      const from = tokens[i]![0];
      const [lastAt, lastText] = tokens[end - 1]!;
      const parts = this.specials.get(text.slice(from, lastAt + lastText.length));
      if (parts) {
        let at = from;
        for (const p of parts) {
          out.push([at, p]);
          at += p.length;
        }
      } else out.push(...tokens.slice(i, end));
      i = end;
    }
    return out;
  }
}
