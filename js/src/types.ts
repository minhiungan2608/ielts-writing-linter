export type Severity = "error" | "warn" | "info";
export type TaskType = "TASK_1" | "TASK_2";

export interface Issue {
  rule_id: string;
  tier: string;
  severity: Severity;
  /** Offset theo ký tự Unicode, giống hệt bản Python. */
  start_char: number;
  end_char: number;
  /** Offset theo UTF-16: dùng cho text.slice(), textarea, DOM Range. */
  start_utf16: number;
  end_utf16: number;
  matched_text: string;
  suggestion: string | null;
  suggestions: string[];
  auto_fix: boolean;
  explanation_vi: string;
}

export interface RepeatedWord {
  word: string;
  count: number;
  /** Offset theo ký tự Unicode, giống hệt bản Python. */
  spans: [number, number][];
  /** Offset theo UTF-16 để tô sáng trực tiếp trong trình duyệt. */
  spans_utf16: [number, number][];
}

export interface LongSentence {
  start_char: number;
  end_char: number;
  start_utf16: number;
  end_utf16: number;
  word_count: number;
}

export interface Diagnostics {
  word_count: number;
  min_words: number;
  below_min_words: boolean;
  paragraph_count: number;
  sentence_count: number;
  avg_sentence_length: number;
  opening_linker_count: number;
  opening_linker_ratio: number;
  repeated_words: RepeatedWord[];
  long_sentences: LongSentence[];
  wall_of_text: boolean;
}

export interface LintResult {
  task_type: TaskType;
  rules_version: string;
  issues: Issue[];
  diagnostics: Diagnostics;
}

export interface Rx { source: string; flags: string }

export interface RuleSpec {
  rule_id: string;
  tier: string;
  severity: Severity;
  explanation_vi: string;
  matcher: { type: string; fn?: string; pattern?: Rx; exclude?: Rx | null; [param: string]: unknown };
  suggest?: { fn?: string; map?: Record<string, string> } | null;
}

export interface LinterData {
  rules_version: string;
  rules: RuleSpec[];
  words: string;
  proper: string;
  spelling: {
    terms: string[];
    known: Record<string, string>;
    irregular: Record<string, [string, string, string]>;
    prefixed: string;
    prefix_stem_zipf: number;
    blocked: string;
    variants: [string, string][];
    us_to_uk: [string, string][];
    our: string;
    double_l: string;
    margin: number;
  };
  diagnostics: {
    min_words: Record<TaskType, number>;
    word: Rx;
    content: Rx;
    end: Rx;
    abbr: Rx;
    openers: Rx;
    by_pct: Rx;
    from_to: Rx;
    stopwords: string;
    repeated_min: number;
    repeated_limit: number;
    long_sentence_words: number;
    wall_of_text_words: number;
  };
  tokenizer: { prefix: Rx; suffix: Rx; infix: Rx; url: Rx; specials: Record<string, string[]> };
}

/** [bắt đầu, kết thúc, gợi ý, ứng viên, giải thích động] theo UTF-16. */
export type Hit = [number, number, string | null, string[]?, string?];
