import { codePointIndex, firstChar, isUpperFirst, lstrip, regex, round, rstrip, splitLines, strip } from "./py.ts";
import type { Diagnostics, LinterData, LongSentence, RepeatedWord, TaskType } from "./types.ts";

export class Diagnoser {
  readonly byPct: RegExp;
  readonly fromTo: RegExp;
  private min: Record<TaskType, number>;
  private word: RegExp;
  private content: RegExp;
  private end: RegExp;
  private abbr: RegExp;
  private openers: RegExp;
  private stopwords: Set<string>;
  private repeatedMin: number;
  private repeatedLimit: number;
  private longSentenceWords: number;
  private wallOfTextWords: number;

  constructor(d: LinterData["diagnostics"]) {
    this.min = d.min_words;
    this.word = regex(d.word, "g");
    this.content = regex(d.content);
    this.end = regex(d.end, "g");
    this.abbr = regex(d.abbr);
    this.openers = regex(d.openers, "d");
    this.byPct = regex(d.by_pct, "gd");
    this.fromTo = regex(d.from_to);
    this.stopwords = new Set(d.stopwords ? d.stopwords.split(" ") : []);
    this.repeatedMin = d.repeated_min;
    this.repeatedLimit = d.repeated_limit;
    this.longSentenceWords = d.long_sentence_words;
    this.wallOfTextWords = d.wall_of_text_words;
  }

  private count(s: string): number {
    return s.match(this.word)?.length ?? 0;
  }

  /** [bắt đầu, kết thúc] từng câu, không vượt qua xuống dòng. */
  sentenceSpans(text: string): [number, number][] {
    const out: [number, number][] = [];
    const add = (a: number, b: number) => {
      const seg = text.slice(a, b);
      if (this.count(seg)) out.push([a + seg.length - lstrip(seg).length, a + rstrip(seg).length]);
    };
    for (const line of text.matchAll(/[^\r\n]+/g)) {
      const s = line[0];
      let start = 0;
      for (const m of s.matchAll(this.end)) {
        const stop = m.index + m[0].length;
        const rest = lstrip(s.slice(stop));
        const a = this.abbr.exec(s.slice(start, stop));
        if (a && rest && !(isUpperFirst(firstChar(rest)) && /^(?:etc|a\.m|p\.m)/.test(a[0]))) continue;
        add(line.index + start, line.index + stop);
        start = stop;
      }
      add(line.index + start, line.index + s.length);
    }
    return out;
  }

  /** [từ nối viết thường, bắt đầu, kết thúc] ở đầu câu. */
  sentenceOpeners(text: string): [string, number, number][] {
    const out: [string, number, number][] = [];
    for (const [a, b] of this.sentenceSpans(text)) {
      const m = this.openers.exec(text.slice(a, b));
      if (m) out.push([m[1]!.toLowerCase(), a + m.indices![1]![0], a + m.indices![1]![1]]);
    }
    return out;
  }

  private repeatedWords(text: string, cp: (i: number) => number): RepeatedWord[] {
    const buckets = new Map<string, [number, number][]>();
    for (const m of text.matchAll(this.word)) {
      const w = m[0].toLowerCase();
      if (this.content.test(w) && !this.stopwords.has(w)) {
        const list = buckets.get(w);
        const span: [number, number] = [m.index, m.index + m[0].length];
        if (list) list.push(span);
        else buckets.set(w, [span]);
      }
    }
    const ranked = [...buckets.entries()]
      .filter(([, sp]) => sp.length >= this.repeatedMin)
      .sort((a, b) => b[1].length - a[1].length || (a[0] < b[0] ? -1 : 1))
      .slice(0, this.repeatedLimit);
    return ranked.map(([word, spans_utf16]) => ({
      word,
      count: spans_utf16.length,
      spans: spans_utf16.map(([a, b]): [number, number] => [cp(a), cp(b)]),
      spans_utf16,
    }));
  }

  private longSentences(text: string, sents: [number, number][], cp: (i: number) => number): LongSentence[] {
    const out: LongSentence[] = [];
    for (const [a, b] of sents) {
      const wc = this.count(text.slice(a, b));
      if (wc > this.longSentenceWords) {
        out.push({ start_char: cp(a), end_char: cp(b), start_utf16: a, end_utf16: b, word_count: wc });
      }
    }
    return out;
  }

  compute(text: string, task: TaskType): Diagnostics {
    const words = this.count(text);
    const sents = this.sentenceSpans(text);
    const nSents = sents.length;
    const open = this.sentenceOpeners(text).length;
    const paras = splitLines(text).filter((p) => strip(p));
    const maxPara = paras.reduce((m, p) => Math.max(m, this.count(p)), 0);
    const minWords = this.min[task];
    const cp = codePointIndex(text);
    return {
      word_count: words,
      min_words: minWords,
      below_min_words: words < minWords,
      paragraph_count: paras.length,
      sentence_count: nSents,
      avg_sentence_length: nSents ? round(words / nSents, 1) : 0,
      opening_linker_count: open,
      opening_linker_ratio: nSents ? round(open / nSents, 3) : 0,
      repeated_words: this.repeatedWords(text, cp),
      long_sentences: this.longSentences(text, sents, cp),
      wall_of_text: maxPara > this.wallOfTextWords || (words >= minWords && paras.length === 1),
    };
  }
}
