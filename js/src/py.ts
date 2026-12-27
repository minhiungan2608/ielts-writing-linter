/** Các phép chuỗi và làm tròn của Python mà JS làm hơi khác. */
import type { Rx } from "./types.ts";

const SPACES = "\\t-\\r\\x1c-\\x20\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
const SPACE_RE = new RegExp(`^[${SPACES}]$`);
const STRIP_L = new RegExp(`^[${SPACES}]+`);
const STRIP_R = new RegExp(`[${SPACES}]+$`);
const SPACE_RUN = new RegExp(`[${SPACES}]+`, "g");
const LINES = /\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/;

export const isSpace = (c: string): boolean => SPACE_RE.test(c);
export const lstrip = (s: string): string => s.replace(STRIP_L, "");
export const rstrip = (s: string): string => s.replace(STRIP_R, "");
export const strip = (s: string): string => rstrip(lstrip(s));
export const collapse = (s: string): string => s.replace(SPACE_RUN, " ");
export const splitWords = (s: string): string[] => strip(s).split(SPACE_RUN);
export const splitLines = (s: string): string[] => s.split(LINES);
export const isAlpha = (s: string): boolean => /^\p{L}+$/u.test(s);
export const isLower = (s: string): boolean => !/[\p{Uppercase}\p{Lt}]/u.test(s) && /\p{Lowercase}/u.test(s);
export const firstChar = (s: string): string => (s ? String.fromCodePoint(s.codePointAt(0)!) : "");
export const isUpperFirst = (s: string): boolean => /^\p{Uppercase}/u.test(s);

export function capitalizeFirst(s: string): string {
  const c = firstChar(s);
  return c.toUpperCase() + s.slice(c.length);
}

export const matchCase = (src: string, out: string): string => (isUpperFirst(src) ? capitalizeFirst(out) : out);

/** round(x, digits): đúng nửa chừng thì về số chẵn, xét trên giá trị nhị phân chính xác. */
export function round(x: number, digits: number): number {
  const exact = Math.abs(x).toFixed(80);
  const cut = exact.indexOf(".") + 1 + digits;
  let r = Number(Math.abs(x).toFixed(digits));
  const kept = exact.slice(0, cut).replace(/\.$/, "");
  if (/^50*$/.test(exact.slice(cut)) && Number(kept.at(-1)) % 2 === 0) r = Number(kept);
  return x < 0 ? -r : r;
}

export const regex = (r: Rx, extra = ""): RegExp => new RegExp(r.source, r.flags + extra);

/** Lùi/tiến n ký tự Unicode từ vị trí UTF-16 i. */
export function shift(text: string, i: number, n: number): number {
  for (; n < 0 && i > 0; n++) i -= i > 1 && /[\uDC00-\uDFFF]/.test(text[i - 1]!) && /[\uD800-\uDBFF]/.test(text[i - 2]!) ? 2 : 1;
  for (; n > 0 && i < text.length; n--) i += text.codePointAt(i)! > 0xffff ? 2 : 1;
  return i;
}

/** Hàm đổi offset UTF-16 -> ký tự Unicode. */
export function codePointIndex(text: string): (i: number) => number {
  if (!/[\uD800-\uDFFF]/.test(text)) return (i) => i;
  const map = new Uint32Array(text.length + 1);
  let n = 0;
  for (let i = 0; i < text.length; ) {
    const w = text.codePointAt(i)! > 0xffff ? 2 : 1;
    map[i] = n;
    if (w === 2) map[i + 1] = n;
    i += w;
    n++;
  }
  map[text.length] = n;
  return (i) => map[i]!;
}
