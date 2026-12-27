import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { gunzipSync } from "node:zlib";
import { decodeData, resolveOverlaps } from "../dist/index.js";
import { codePointIndex, isLower, round, shift } from "../dist/py.js";
import { loadLocal } from "../node.mjs";

const linter = await loadLocal();
const find = (text, rule) => linter.lint(text).issues.filter((i) => i.rule_id === rule);

test("offset: emoji làm lệch UTF-16 so với ký tự Unicode", () => {
  const cases = [
    ["The goverment acts.", 4, 4],
    ["😀 The goverment acts.", 6, 7],
    ["👩‍👩‍👧 The goverment acts.", 10, 13],
    ["🇻🇳🇻🇳 goverment", 5, 9],
    ["𝒳 e\u0301 goverment", 5, 6],
    ["政府 — “goverment”", 6, 6],
  ];
  for (const [text, cp, u16] of cases) {
    const [i] = find(text, "lex.spelling");
    assert.deepEqual([i.start_char, i.start_utf16], [cp, u16], text);
    assert.equal(text.slice(i.start_utf16, i.end_utf16), "goverment");
    assert.equal([...text].slice(i.start_char, i.end_char).join(""), "goverment");
  }
});

test("offset: mọi cảnh báo cắt đúng chuỗi và không đè nhau", () => {
  const text = "😀 It’s “cheap”,but i choosed it.\r\n\r\n👩‍👩‍👧 Prices rised to 20 millions , i think… 𝓰𝓸 The goverment’s kids.";
  let end = 0;
  const { issues } = linter.lint(text);
  assert.ok(issues.length >= 6);
  for (const i of issues) {
    assert.equal(text.slice(i.start_utf16, i.end_utf16), i.matched_text);
    if (i.start_char === i.end_char) continue;
    assert.ok(i.start_utf16 >= end);
    end = i.end_utf16;
  }
});

test("sửa một chạm theo UTF-16 giữ nguyên emoji", () => {
  let text = "😀 The goverment choosed 20 millions 😀.";
  for (const i of linter.lint(text).issues.filter((x) => x.auto_fix).reverse()) {
    text = text.slice(0, i.start_utf16) + i.suggestion + text.slice(i.end_utf16);
  }
  assert.equal(text, "😀 The government chose 20 million 😀.");
});

test("chính tả mơ hồ chỉ đưa danh sách", () => {
  const [i] = find("Prices are rasing in many towns.", "lex.spelling");
  assert.equal(i.suggestion, null);
  assert.equal(i.auto_fix, false);
  assert.ok(i.suggestions.includes("raising") && i.suggestions.length <= 5);
});

test("làm tròn giống Python", () => {
  for (const [x, d, want] of [[0.25, 1, 0.2], [0.35, 1, 0.3], [12.75, 1, 12.8], [2.5, 0, 2], [2 / 3, 3, 0.667], [-0.25, 1, -0.2], [20.05, 1, 20.1], [0.0625, 3, 0.062]]) {
    assert.equal(round(x, d), want, `${x}`);
  }
});

test("hàm chuỗi", () => {
  assert.equal(shift("a😀b", 4, -2), 1);
  assert.equal(shift("a😀b", 0, 2), 3);
  assert.deepEqual([0, 1, 3, 4].map(codePointIndex("a😀b")), [0, 1, 2, 3]);
  assert.ok(isLower("naïve") && !isLower("Naïve") && !isLower("123"));
});

test("va chạm: nặng hơn, có gợi ý, ngắn hơn, đứng trước", () => {
  const mk = (rule_id, start_char, end_char, severity = "error", suggestion = "x") => ({ rule_id, start_char, end_char, severity, suggestion });
  const keep = (...xs) => resolveOverlaps(xs).map((x) => x.rule_id).sort().join("");
  assert.equal(keep(mk("a", 0, 5, "warn"), mk("b", 3, 9)), "b");
  assert.equal(keep(mk("a", 0, 5, "error", null), mk("b", 3, 30)), "b");
  assert.equal(keep(mk("a", 0, 30), mk("b", 3, 9)), "b");
  assert.equal(keep(mk("a", 0, 5), mk("b", 4, 9)), "a");
  assert.equal(keep(mk("a", 0, 5), mk("b", 5, 9)), "ab");
});

test("dữ liệu đọc được cả khi server đã tự giải nén", async () => {
  const zipped = readFileSync(new URL("../assets/linter-data.json.gz", import.meta.url));
  const a = await decodeData(new Uint8Array(zipped));
  const b = await decodeData(new Uint8Array(gunzipSync(zipped)));
  assert.deepEqual(a, b);
  assert.equal(linter.ruleIds.length, 66);
});

test("đầu vào sai và đầu vào rỗng", () => {
  assert.throws(() => linter.lint(null), TypeError);
  assert.throws(() => linter.lint("x", "TASK_3"), RangeError);
  assert.equal(linter.lint("").diagnostics.word_count, 0);
});

test("v0.1.2: chính tả không bị wordfreq hay tiền tố che lấp", () => {
  for (const [wrong, right] of [
    ["recieve", "receive"],
    ["definately", "definitely"],
    ["seperate", "separate"],
    ["occured", "occurred"],
    ["untill", "until"],
    ["thier", "their"],
    ["recomend", "recommend"],
    ["unneccessary", "unnecessary"],
  ]) {
    const [i] = find(`Students should check ${wrong} carefully.`, "lex.spelling");
    assert.ok(i, wrong);
    assert.equal(i.suggestion, right);
    assert.equal(i.auto_fix, true);
  }
  for (const ok of ["aluminum", "specialty", "fulfill", "jewelry", "naïve", "résumé", "repost", "microplastics"]) {
    assert.deepEqual(find(`The article mentions ${ok} several times.`, "lex.spelling"), [], ok);
  }
  assert.deepEqual(find("Tourists visited spain and germany last winter.", "lex.spelling"), []);
});

test("v0.1.2: lex.reach-to mở rộng và giữ an toàn", () => {
  for (const [text, fix] of [
    ["The campaign is reaching to millions of workers.", "reaching"],
    ["Spending reached to billions of dollars.", "reached"],
    ["Sales reached to more than 40%.", "reached"],
    ["The share reached to a record rate of 65%.", "reached"],
    ["Unemployment reached to high levels.", "reached"],
    ["Production reached to an all-time high of 90 units.", "reached"],
  ]) {
    const [i] = find(text, "lex.reach-to");
    assert.ok(i, text);
    assert.equal(i.suggestion, fix);
    assert.equal(i.auto_fix, true);
  }
  for (const safe of [
    "Charities reach out to millions of workers every year.",
    "She reached to the top shelf for a jar.",
    "He reached to a high branch in the garden.",
    "Staff can be reached at the main number.",
    "The output that factories reached at their height exceeded forecasts.",
  ]) {
    assert.deepEqual(find(safe, "lex.reach-to"), [], safe);
  }
});

test("v0.1.2: lex.irregular-past giải thích đúng bộ 3 cột", () => {
  for (const [text, fix, forms] of [
    ["They maked a clear plan.", "made", "make, made, made"],
    ["Prices rised quickly.", "rose", "rise, rose, risen"],
    ["Prices have rised quickly.", "risen", "rise, rose, risen"],
    ["She choosed the cheaper route.", "chose", "choose, chose, chosen"],
    ["He cutted the paper carefully.", "cut", "cut, cut, cut"],
    ["They swimmed across the lake.", "swam", "swim, swam, swum"],
  ]) {
    const [i] = find(text, "lex.irregular-past");
    assert.ok(i, text);
    assert.equal(i.suggestion, fix);
    assert.equal(i.explanation_vi, `Động từ này bất quy tắc, không thêm -ed: ${forms}.`);
  }
});

test("v0.2.0: rule Việt–Anh mới và bảo vệ âm tính trên trình duyệt", () => {
  for (const [rule, text, fix] of [
    ["syn.double-conj", "Although buses are cheap, but commuters still drive.", "Although buses are cheap,"],
    ["syn.because-so", "Because fuel grew costly, so commuters took trains.", "Because fuel grew costly,"],
    ["lex.opinion-prep", "In my point of view, cycling lanes help commuters.", "From my point of view"],
    ["lex.explain-person", "Tutors should explain me how the chart works.", "explain to me"],
    ["lex.cope-up", "Teenagers struggle to cope up with exam pressure.", "cope with"],
    ["lex.lack-of-verb", "The district lacks of reliable railway links.", "lacks"],
    ["lex.comprise-of", "The course comprises of four core modules.", "comprises"],
    ["lex.do-mistake", "Beginners often do a mistake on chart units.", "make a mistake"],
    ["lex.marry-with", "Young adults get married with partners later.", "get married to"],
    ["lex.be-agree", "I am strongly agree with clean transit.", "strongly agree"],
    ["lex.modal-able", "Graduates will able to join remote teams.", "will be able to"],
    ["lex.uncountable-s", "Readers need reliable informations and equipments.", "information"],
    ["syn.indefinite-sva", "Everyone are responsible for household waste.", "Everyone is"],
    ["syn.there-have-has", "There have many reasons to expand parks.", null],
  ]) {
    const [i] = find(text, rule);
    assert.ok(i, `${rule}: ${text}`);
    if (fix !== null) assert.equal(i.suggestion, fix);
  }
  for (const safe of [
    "She is married with two children.",
    "There have been steady gains in solar power.",
    "Does everyone have a library card?",
    "Working there has a clear benefit.",
    "Teachers explained her decision clearly.",
  ]) {
    const nonDiag = linter.lint(safe).issues.filter((i) => i.end_utf16 > i.start_utf16);
    assert.deepEqual(nonDiag, [], safe);
  }
});

test("v0.2.0: diagnostics repeated_words (UTF-16 sau emoji), long_sentences và wall_of_text", () => {
  const longSent = `${"urban ".repeat(42).trim()}.`;
  const text = `😀 Important plans matter because important roads serve important towns with important budgets. ${longSent}`;
  const { diagnostics: d, issues } = linter.lint(text, "TASK_1");
  const imp = d.repeated_words.find((r) => r.word === "important");
  assert.ok(imp && imp.count === 4);
  for (const [a, b] of imp.spans_utf16) assert.equal(text.slice(a, b).toLowerCase(), "important");
  for (const [a, b] of imp.spans) assert.equal([...text].slice(a, b).join("").toLowerCase(), "important");
  assert.equal(d.long_sentences.length, 1);
  const ls = d.long_sentences[0];
  assert.equal(ls.word_count, 42);
  assert.equal(text.slice(ls.start_utf16, ls.end_utf16), longSent);
  const wallText = "Public transit lowers urban emissions. ".repeat(32).trim();
  const wRes = linter.lint(wallText, "TASK_2");
  assert.equal(wRes.diagnostics.wall_of_text, true);
  assert.ok(wRes.issues.some((i) => i.rule_id === "diag.wall-of-text" && i.severity === "info"));
});
