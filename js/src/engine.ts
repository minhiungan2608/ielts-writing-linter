import { Diagnoser } from "./diagnostics.ts";
import { codePointIndex, collapse, matchCase, regex, shift } from "./py.ts";
import { MATCHERS, SUGGEST, type Context } from "./rules.ts";
import { Speller } from "./spelling.ts";
import { Tokenizer } from "./tokenizer.ts";
import type { Hit, Issue, LinterData, LintResult, RuleSpec, TaskType } from "./types.ts";

const ORDER = { error: 0, warn: 1, info: 2 };
const MAX_SUGGESTIONS = 5;
const cmp = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0);

function compile(spec: RuleSpec): (c: Context) => Hit[] {
  const { type, fn, pattern, exclude, ...params } = spec.matcher;
  if (type !== "regex") {
    const f = MATCHERS[fn!];
    if (!f) throw new Error(`${spec.rule_id}: thiếu matcher ${fn}`);
    return (c) => f(c, params);
  }
  const re = regex(pattern!, "g");
  const skip = exclude ? regex(exclude) : null;
  const fix = spec.suggest?.fn ? SUGGEST[spec.suggest.fn] : null;
  if (spec.suggest?.fn && !fix) throw new Error(`${spec.rule_id}: thiếu hàm gợi ý ${spec.suggest.fn}`);
  const map = spec.suggest?.map ? new Map(Object.entries(spec.suggest.map)) : null;
  return ({ text }) => {
    const out: Hit[] = [];
    for (const m of text.matchAll(re)) {
      const [s] = m;
      const a = m.index;
      const b = a + s.length;
      if (skip?.test(text.slice(shift(text, a, -9), shift(text, b, 12)))) continue;
      const found = map?.get(collapse(s.toLowerCase().replaceAll("’", "'")));
      out.push([a, b, fix ? fix(s) : found ? matchCase(s, found) : null]);
    }
    return out;
  };
}

/** Giữ lần lượt: mức nặng hơn; có gợi ý; span ngắn hơn; đứng trước; rule_id. Giống resolve_overlaps bên Python. */
export function resolveOverlaps<T extends Pick<Issue, "rule_id" | "severity" | "start_char" | "end_char" | "suggestion">>(issues: T[]): T[] {
  const sorted = [...issues].sort(
    (a, b) =>
      ORDER[a.severity] - ORDER[b.severity] ||
      Number(a.suggestion === null) - Number(b.suggestion === null) ||
      a.end_char - a.start_char - (b.end_char - b.start_char) ||
      a.start_char - b.start_char ||
      cmp(a.rule_id, b.rule_id),
  );
  const kept: T[] = [];
  const whole = new Set<string>();
  for (const i of sorted) {
    if (i.start_char === i.end_char) {
      if (whole.has(i.rule_id)) continue;
      whole.add(i.rule_id);
    } else if (kept.some((k) => k.start_char < k.end_char && k.start_char < i.end_char && i.start_char < k.end_char)) continue;
    kept.push(i);
  }
  return kept;
}

export class Linter {
  readonly version: string;
  readonly ruleIds: string[];
  private rules: { spec: RuleSpec; run: (c: Context) => Hit[] }[];
  private speller: Speller;
  private tokenizer: Tokenizer;
  private diagnoser: Diagnoser;

  /** Dựng sẵn mọi bảng tra và chạy nháp, để lần gõ đầu tiên không bị khựng. */
  constructor(data: LinterData) {
    this.version = data.rules_version;
    this.speller = new Speller(data);
    this.tokenizer = new Tokenizer(data.tokenizer);
    this.diagnoser = new Diagnoser(data.diagnostics);
    this.rules = data.rules.map((spec) => ({ spec, run: compile(spec) }));
    this.ruleIds = data.rules.map((r) => r.rule_id);
    // V8 biên dịch regex theo từng dạng chuỗi (Latin-1 và UTF-16) và biên dịch lại khi dùng nhiều, nên chạy đủ cả hai dạng
    const text = "Overall, the goverment rised by 5% , however it is happened (e.g. in well-known towns). It's rasing.\n\n".repeat(3);
    for (let i = 0; i < 3; i++) for (const t of [text, text.replaceAll("'", "’")]) this.lint(t);
  }

  /** [vị trí, chữ] từng token; dùng để đối chiếu với spaCy. */
  tokens(text: string): [number, string][] {
    const cp = codePointIndex(text);
    return this.tokenizer.tokenize(text).map((t) => [cp(t.idx), t.text]);
  }

  lint(text: string, taskType: TaskType = "TASK_2"): LintResult {
    if (typeof text !== "string") throw new TypeError("text phải là chuỗi");
    if (taskType !== "TASK_1" && taskType !== "TASK_2") throw new RangeError("taskType phải là TASK_1 hoặc TASK_2");
    const stats = this.diagnoser.compute(text, taskType);
    const context: Context = { text, tokens: this.tokenizer.tokenize(text), stats, speller: this.speller, diagnoser: this.diagnoser };
    const cp = codePointIndex(text);
    const found: Issue[] = [];
    for (const { spec, run } of this.rules) {
      for (const [a, b, suggestion, list, explanation] of run(context)) {
        found.push({
          rule_id: spec.rule_id,
          tier: spec.tier,
          severity: spec.severity,
          start_char: cp(a),
          end_char: cp(b),
          start_utf16: a,
          end_utf16: b,
          matched_text: text.slice(a, b),
          suggestion,
          suggestions: (list ?? (suggestion === null ? [] : [suggestion])).slice(0, MAX_SUGGESTIONS),
          auto_fix: suggestion !== null && spec.severity === "error",
          explanation_vi: explanation ?? spec.explanation_vi,
        });
      }
    }
    const issues = resolveOverlaps(found).sort((a, b) => a.start_char - b.start_char || a.end_char - b.end_char || cmp(a.rule_id, b.rule_id));
    return { task_type: taskType, rules_version: this.version, issues, diagnostics: stats };
  }
}
