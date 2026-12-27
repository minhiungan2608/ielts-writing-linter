/** Hàm gợi ý cho rule regex và các matcher không cần mô hình ngôn ngữ. */
import type { Diagnoser } from "./diagnostics.ts";
import { capitalizeFirst, isAlpha, isLower, matchCase, rstrip, splitWords, strip } from "./py.ts";
import type { Speller } from "./spelling.ts";
import type { Token } from "./tokenizer.ts";
import type { Diagnostics, Hit } from "./types.ts";

// ---------- gợi ý ----------
function expandContraction(s: string): string {
  const core = rstrip(s);
  if (core !== s) return expandContraction(core) + s.slice(core.length);
  const low = s.toLowerCase().replaceAll("’", "'");
  const special: Record<string, string> = { "can't": "cannot", "won't": "will not", "i'm": "I am" };
  let out = special[low];
  if (!out) {
    if (low.endsWith("n't")) out = low.slice(0, -3) + " not";
    else {
      const [head, tail] = low.split("'") as [string, string];
      out = head + ({ re: " are", ve: " have", ll: " will", s: " is", m: " am" } as Record<string, string>)[tail];
      if (head === "i") out = "I" + out.slice(1);
    }
  }
  return matchCase(s, out);
}

export const SUGGEST: Record<string, (s: string) => string | null> = {
  swap_article: (s) => {
    const k = s.indexOf(" ");
    const a = s.slice(0, k);
    return matchCase(a, a.toLowerCase() === "a" ? "an" : "a") + s.slice(k);
  },
  keep_first_word: (s) => splitWords(s)[0]!,
  drop_article_before_determiner: (s) => {
    const [first, second] = splitWords(s) as [string, string];
    return ["a", "an", "the"].includes(second.toLowerCase()) ? null : matchCase(first, second);
  },
  singular: (s) => (s.toLowerCase().endsWith("ies") ? s.slice(0, -3) + "y" : s.slice(0, -1)),
  between_and: (s) => (s.toLowerCase().startsWith("between") ? s.replace(/ (?:to|until|till) /, " and ") : s.replace(" and ", " to ")),
  insert_for: (s) => s.replace(" ", " for "),
  drop_more_most: (s) => matchCase(s, s.replace(/\b(?:more|most) /i, "")),
  than: (s) => s.slice(0, -4) + "than",
  its: (s) => s.replace(/^(it)['’]s/i, "$1s"),
  number_of: (s) => s.replace(/amount/i, (m) => matchCase(m, "number")),
  expand_contraction: expandContraction,
  drop_given: (s) => s.replace(/\b(?:given|provided) /i, ""),
  drop_opinion: (s) => "I" + /\bi( .+)$/i.exec(s)![1],
  strip_leading_space: strip,
  add_space: (s) => s + " ",
  upper: (s) => s.toUpperCase(),
  capitalize: capitalizeFirst,
  decimal_point: (s) => s.replaceAll(",", "."),
  hyphenate_age: (s) => /\p{Nd}+/u.exec(s)![0] + "-year-old ",
  comma_after_linker: (s) => {
    const k = s.lastIndexOf(" ");
    return s.slice(0, k) + "," + s.slice(k);
  },
  drop_trailing_conj: (s) => s.replace(/\s+(?:but|so)$/i, ""),
  drop_redundant_word: (s) =>
    / (?:again|back|together)$/i.test(s)
      ? s.replace(/ (?:again|back|together)$/i, "")
      : matchCase(s, s.replace(/^(?:unexpected|free|mutual) /i, "")),
  double_comp_and: (s) => {
    const w = splitWords(s).at(-1)!;
    return matchCase(s, `${w} and ${w.toLowerCase()}`);
  },
  opinion_prep_fix: (s) => {
    const low = s.toLowerCase();
    const poss = ` ${low} `.includes(" our ") ? "our" : "my";
    const out = low.includes("point of view")
      ? `from ${poss} point of view`
      : low.includes("perspective")
        ? `from ${poss} perspective`
        : low.includes("view")
          ? `in ${poss} view`
          : `in ${poss} opinion`;
    return matchCase(s, out);
  },
  insert_to: (s) => {
    const k = s.indexOf(" ");
    return s.slice(0, k) + " to" + s.slice(k);
  },
  drop_up: (s) => s.replace(/ up /i, " "),
  for_to_in: (s) => s.replace(/ for$/i, " in"),
  do_to_make: (s) => {
    const k = s.indexOf(" ");
    const head = s.slice(0, k);
    const repl = ({ do: "make", does: "makes", did: "made", doing: "making", done: "made" } as Record<string, string>)[head.toLowerCase()]!;
    return matchCase(head, repl) + s.slice(k);
  },
  marry_fix: (s) => {
    const low = s.toLowerCase();
    if (low.startsWith("marry ") || low.startsWith("marries ") || low.startsWith("marrying ")) return s.slice(0, s.indexOf(" "));
    return s.replace(/\bwith\b/i, "to");
  },
  drop_be_agree: (s) => {
    const parts = splitWords(s);
    const be = parts[0]!.toLowerCase();
    const rest = parts.slice(1);
    if (rest.some((w) => w.toLowerCase() === "not")) return null;
    const last = rest.length - 1;
    if (be === "is") rest[last] = rest[last]! + "s";
    else if (be === "was" || be === "were") rest[last] = rest[last]! + "d";
    return matchCase(s, rest.join(" "));
  },
  fix_modal_able: (s) => {
    const first = s.slice(0, s.indexOf(" ")).toLowerCase().replaceAll("’", "'");
    if (first === "can" || first === "could" || first === "cannot" || first === "can't") return s.replace(/ able to$/i, "");
    return s.replace(/ able to$/i, " be able to");
  },
  drop_of: (s) => (s.toLowerCase().endsWith(" time") ? s.replace(/ of /i, " of the ") : s.replace(/ of /i, " ")),
  almost_to_most: (s) => {
    const k = s.indexOf(" ");
    return s.slice(0, k) + " all" + s.slice(k);
  },
  much_to_many: (s) => s.replace(/\bmuch\b/i, "many"),
  end_to: (s) => s.replace(/ (?:on|for|about)$/i, " to"),
  end_on: (s) => s.replace(/ to$/i, " on"),
  fix_adj_prep: (s) => {
    const head = s.slice(0, s.indexOf(" "));
    const prep = ({ addicted: "to", famous: "for", aware: "of", proud: "of", interested: "in" } as Record<string, string>)[head.toLowerCase()]!;
    return `${head} ${prep}`;
  },
  because_to_that: (s) => s.replace(/ because$/i, " that"),
  indefinite_sva_fix: (s) => {
    const k = s.indexOf(" ");
    const head = s.slice(0, k);
    const v = s.slice(k + 1).toLowerCase();
    const fix = ({ are: "is", were: "was", have: "has" } as Record<string, string>)[v]!;
    return `${head} ${fix}`;
  },
  insert_the_most: (s) => s.replace(/ of most$/i, " of the most"),
};

// ---------- matcher ----------
export interface Context {
  text: string;
  tokens: Token[];
  stats: Diagnostics;
  speller: Speller;
  diagnoser: Diagnoser;
}
type Params = Record<string, unknown>;
type Matcher = (c: Context, p: Params) => Hit[];

const BE = new Set(["am", "is", "are", "was", "were", "be", "been", "being"]);
const HAVE_GET = new Set(["have", "has", "had", "having", "'ve", "’ve", "get", "gets", "got", "getting"]);
const NO_PASSIVE = new Set(["falled", "comed", "goed", "arised", "becomed", "sitted", "standed", "sleeped"]);
const NO_PAST = new Set(["to", "did", "do", "does"]);
const NOT = new Set(["not", "n't", "n’t"]);
const BE_FORMS = new Set(["is", "are", "was", "were", "be", "been"]);
const SKIP = new Set(["also", "still", "not", "mainly", "sharply"]);
const INTRANSITIVE = new Set(
  "happened occurred appeared disappeared remained existed belong belonged consist consisted depend happen occur remain become".split(" "),
);
const AFTER_MOVE = new Set(["to", "by", "from", "of", "over", "up"]);

const low = (c: Context, i: number): string => c.tokens[i]?.lower ?? "";
const end = (t: Token): number => t.idx + t.text.length;

function singularVerb(v: string): string {
  if (/[^aeiou]y$/.test(v)) return v.slice(0, -1) + "ies";
  return v + (/(?:s|x|ch|sh|o)$/.test(v) ? "es" : "s");
}

export const MATCHERS: Record<string, Matcher> = {
  spelling(c, p) {
    const out: Hit[] = [];
    for (const t of c.tokens) {
      if (t.text.length < (p.min_len as number) || !isAlpha(t.text) || !isLower(t.text) || [...t.text].length < (p.min_len as number)) continue;
      if (!c.speller.isMisspelled(t.lower, p.cand_zipf as number)) continue;
      const [best, list] = c.speller.suggest(t.lower);
      out.push([t.idx, end(t), best, list]);
    }
    return out;
  },

  /** Không có nhãn từ loại nên chỉ dựa vào trợ động từ đứng trước. */
  irregular_past(c) {
    const out: Hit[] = [];
    for (const t of c.tokens) {
      const forms = c.speller.irregular.get(t.lower);
      if (!forms) continue;
      let i = t.i - 1;
      while (i >= 0 && NOT.has(low(c, i))) i--;
      const before = low(c, i);
      const [base, past, participle] = forms;
      let options = [...new Set([past, participle])];
      let fix: string | null = past;
      if (HAVE_GET.has(before)) fix = participle;
      else if (BE.has(before)) {
        fix = participle;
        if (t.lower === "rised" || t.lower === "rosed") {
          fix = null;
          options = ["raised", "rose"];
        } else if (NO_PASSIVE.has(t.lower)) fix = null;
      } else if (NO_PAST.has(before)) fix = null;
      if (fix) options.sort((a, b) => Number(a !== fix) - Number(b !== fix));
      const why = `Động từ này bất quy tắc, không thêm -ed: ${base}, ${past}, ${participle}.`;
      out.push([t.idx, end(t), fix && matchCase(t.text, fix), options.map((o) => matchCase(t.text, o)), why]);
    }
    return out;
  },

  be_intrans(c) {
    const out: Hit[] = [];
    for (const x of c.tokens.slice(0, -2)) {
      if (!BE_FORMS.has(x.lower)) continue;
      let j = x.i + 1;
      while (SKIP.has(low(c, j))) j++;
      const v = low(c, j);
      const moved = (v === "rose" || v === "fell") && AFTER_MOVE.has(low(c, j + 1)) && low(c, x.i - 1) !== "there";
      if (!INTRANSITIVE.has(v) && !moved) continue;
      const middle = c.tokens.slice(x.i + 1, j).map((t) => t.text);
      const base = { happened: "happen", occurred: "occur", rose: "rise", fell: "fall" }[v] ?? (v.endsWith("ed") ? v.slice(0, -2) : v);
      const past = { become: "became", occur: "occurred", rise: "rose", fall: "fell" }[base] ?? base + "ed";
      const fix = { is: singularVerb(base), are: base, was: past, were: past, be: base }[x.lower];
      out.push([x.idx, end(c.tokens[j]!), fix && !middle.includes("not") ? [...middle, fix].join(" ") : null]);
    }
    return out;
  },

  percent_point(c) {
    const out: Hit[] = [];
    for (const [a, b] of c.diagnoser.sentenceSpans(c.text)) {
      const s = c.text.slice(a, b);
      const ft = c.diagnoser.fromTo.exec(s);
      if (!ft) continue;
      for (const m of s.matchAll(c.diagnoser.byPct)) {
        if (Math.abs(Math.abs(Number(ft[1]) - Number(ft[2])) - Number(m[1])) > 0.55) continue;
        out.push([a + m.index, a + m.index + m[0].length, rstrip(s.slice(m.index, m.indices![2]![0])) + " percentage points"]);
      }
    }
    return out;
  },

  linker_repeat(c, p) {
    const groups = new Map<string, [number, number][]>();
    for (const [w, a, b] of c.diagnoser.sentenceOpeners(c.text)) groups.set(w, [...(groups.get(w) ?? []), [a, b]]);
    return [...groups.values()].filter((g) => g.length >= (p.min as number)).map((g): Hit => [...g[g.length - 1]!, null]);
  },

  linker_density: (c, p) =>
    c.stats.sentence_count >= (p.min_sents as number) && c.stats.opening_linker_ratio >= (p.min_ratio as number) ? [[0, 0, null]] : [],

  length: (c) => (c.stats.below_min_words ? [[0, 0, null]] : []),

  wall_of_text: (c) => (c.stats.wall_of_text ? [[0, 0, null]] : []),
};
