import { loadLinter } from "../js/dist/index.js";

const $ = (id) => document.getElementById(id);
const [text, mirror, list, stats, jump, sheet, status, fixAll, repeats, repeatHint, longSents] = [
  "text", "mirror", "issues", "stats", "jump", "sheet", "status", "fixall", "repeats", "repeat-hint", "longsents",
].map($);
const levels = [...document.querySelectorAll("[data-level]")];
const tabs = [...document.querySelectorAll("[data-tab]")];
const panels = { issues: $("panel-issues"), style: $("panel-style") };
const asideEl = document.querySelector("aside");
const isMobile = () => window.matchMedia("(max-width: 820px), (max-height: 520px), (pointer: coarse)").matches;

const SAMPLES = {
  TASK_2: `In my point of view, technology is definately important for modern education, and I am strongly agree that schools should recieve more funding for digital tools. Although online lessons are convenient for students, but most of people still believe that classroom learning is more important.

Firstly, many students don't know how to cope up with daily pressure when teachers give them too much informations, and they often do a mistake when they try to finish tasks alone. Even though schools maked important changes recently, digital skills are reaching to millions of workers worldwide, so people must keep learning. Moreover, when governments fail to invest properly in rural schools where families lack reliable internet access and affordable devices, young people in remote towns cannot compete fairly with urban students who enjoy modern laboratories, trained mentors, and abundant study materials throughout the school year.

In conclusion, there have many important reasons why people and students need balanced support; it’s clear that better planning will bring important progress.`,
  TASK_1: `The table chart compares household electricity use across four coastal towns between 2010 to 2020. Overall, total electricity demand rised sharply in every town, reaching to a record high by the final year of the survey.

Specifically, the power grid in Northville comprised of three local sources in 2010, and annual demand stood at 5 millions units before climbing more and more higher over the following decade. By contrast, Westford lacked of heavy industrial plants, so its electricity figure remained modest throughout the period, while Eastbay experienced rapid residential expansion that pushed household electricity consumption steadily upward every winter and summer until municipal planners had to install extra solar capacity and upgrade ageing transformers to keep power supplies stable across all districts.

In summary, electricity demand in all four coastal towns grew substantially over the entire ten-year survey period, and official informations also confirmed that residential electricity remained the fastest-growing public utility in the regional report.`,
};

const STORE = "ielts-linter-demo-v2";
let linter, issues = [], diag = null, active = null, spot = null, tab = "issues", idle, typing = false;

const el = (tag, props = {}, ...children) => {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...children);
  return n;
};
const taskValue = () => document.querySelector("[name=task]:checked").value;
const shown = (i) => levels.find((b) => b.dataset.level === i.severity).ariaPressed === "true";
const whole = (i) => i.start_utf16 === i.end_utf16;
// Đang gõ dở một từ thì chưa vội báo từ đó
const unfinished = (i) => typing && i.end_utf16 === text.selectionStart && text.selectionStart === text.selectionEnd;

function setTab(next) {
  tab = next;
  for (const b of tabs) b.setAttribute("aria-selected", String(b.dataset.tab === tab));
  for (const [k, p] of Object.entries(panels)) p.hidden = k !== tab;
  if (tab === "issues" && spot) {
    spot = null;
    render();
  }
}

function jumpToPanel(targetTab) {
  setTab(targetTab);
  asideEl?.scrollIntoView({ behavior: "smooth", block: "start" });
}

function run() {
  if (!linter) return;
  const t = performance.now();
  const task = taskValue();
  const result = linter.lint(text.value, task);
  const ms = performance.now() - t;
  issues = text.value.trim() ? result.issues : [];
  diag = result.diagnostics;
  active = null;
  if (spot) spot = null;
  render();
  showStats(diag);
  status.textContent = `Kiểm trong ${ms.toFixed(1)} ms, ngay trên máy bạn. Bản này có ${linter.ruleIds.length} rule.`;
  try { localStorage.setItem(STORE, JSON.stringify({ text: text.value, task })); } catch { /* chế độ riêng tư */ }
}

/** Tách đoạn theo mọi mốc đầu/cuối để chồng lớp tô sáng từ lặp / câu dài lên vạch lỗi mà không bao giờ lệch offset. */
function renderMirror(visible) {
  const s = text.value;
  const marks = visible.filter((i) => !whole(i));
  const spots = spot ? spot.spans : [];
  const cuts = new Set([0, s.length]);
  for (const i of marks) { cuts.add(i.start_utf16); cuts.add(i.end_utf16); }
  for (const [a, b] of spots) { cuts.add(a); cuts.add(b); }
  const pts = [...cuts].sort((a, b) => a - b);
  mirror.replaceChildren();
  for (let k = 0; k < pts.length - 1; k++) {
    const a = pts[k], b = pts[k + 1];
    if (a >= b) continue;
    const cls = [];
    const issue = marks.find((i) => i.start_utf16 <= a && b <= i.end_utf16);
    if (issue) cls.push(issue.severity, issue === active ? "on" : "");
    if (spots.some(([sa, sb]) => sa <= a && b <= sb)) cls.push(spot.kind === "word" ? "spot-word" : "spot-sent");
    const name = cls.filter(Boolean).join(" ");
    const seg = s.slice(a, b);
    mirror.append(name ? el("mark", { className: name, textContent: seg }) : seg);
  }
  mirror.append("\n");
}

function renderJumpBar() {
  if (!text.value.trim()) {
    jump.hidden = true;
    jump.replaceChildren();
    return;
  }
  const reps = diag?.repeated_words ?? [];
  const longs = diag?.long_sentences ?? [];
  const hasErr = issues.some((i) => i.severity === "error");
  const hasWarn = issues.some((i) => i.severity === "warn");
  const issueCls = issues.length ? (hasErr ? "has-err" : hasWarn ? "has-warn" : "") : "clean";
  const issueLabel = issues.length ? `${issues.length} cảnh báo ↓` : "✓ 0 cảnh báo";
  const pills = [
    el("button", { type: "button", className: issueCls, textContent: issueLabel, onclick: () => jumpToPanel("issues") }),
  ];
  const styleParts = [];
  if (reps.length) styleParts.push(`${reps.length} từ lặp`);
  if (longs.length) styleParts.push(`${longs.length} câu dài`);
  if (styleParts.length) {
    pills.push(el("button", {
      type: "button",
      className: "has-style",
      textContent: `${styleParts.join(" · ")} ↓`,
      onclick: () => jumpToPanel("style"),
    }));
  }
  jump.replaceChildren(...pills);
  jump.hidden = false;
}

function renderSheet() {
  if (!active || whole(active)) {
    sheet.hidden = true;
    sheet.replaceChildren();
    return;
  }
  sheet.className = `sheet ${active.severity}`;
  const nodes = [
    el("button", {
      type: "button",
      className: "close-card",
      textContent: "✕",
      ariaLabel: "Đóng thẻ cảnh báo",
      onclick: (e) => { e.stopPropagation(); select(null); },
    }),
    el("span", { className: "word", textContent: active.matched_text.trim() || "khoảng trắng" }),
    el("p", { className: "why", textContent: active.explanation_vi }),
  ];
  if (active.suggestions.length) {
    nodes.push(el("div", { className: "fixes" }, ...active.suggestions.map((s) =>
      el("button", {
        type: "button",
        textContent: s.trim() || s,
        ariaLabel: `Thay bằng ${s}`,
        onclick: (e) => { e.stopPropagation(); replace([[active, s]]); },
      }))));
  }
  sheet.replaceChildren(...nodes);
  sheet.hidden = false;
}

function renderStyle() {
  const reps = diag?.repeated_words ?? [];
  const longs = diag?.long_sentences ?? [];
  const styleCount = reps.length + longs.length;
  $("tab-style").querySelector("b").textContent = styleCount;

  repeats.replaceChildren();
  if (!reps.length) {
    repeats.append(el("p", { className: "why", textContent: text.value.trim() ? "Chưa có từ nội dung nào lặp từ 4 lần trở lên." : "Nhập bài viết để xem từ lặp." }));
    repeatHint.hidden = true;
  } else {
    for (const item of reps) {
      const pressed = spot?.kind === "word" && spot.key === item.word;
      repeats.append(el("button", {
        type: "button",
        className: "chip",
        ariaPressed: String(pressed),
        onclick: () => toggleSpot(pressed ? null : { kind: "word", key: item.word, spans: item.spans_utf16, count: item.count }),
      }, item.word, el("b", { textContent: `×${item.count}` })));
    }
    if (spot?.kind === "word") {
      repeatHint.hidden = false;
      repeatHint.textContent = `Đang tô sáng ${spot.count} vị trí của "${spot.key}" trong bài. Bấm lại chip hoặc gõ tiếp để tắt.`;
    } else {
      repeatHint.hidden = false;
      repeatHint.textContent = "Bấm một chip để tô sáng mọi vị trí từ lặp trong bài và cân nhắc đổi cách diễn đạt.";
    }
  }

  longSents.replaceChildren();
  if (!longs.length) {
    longSents.append(el("li", { className: "why", textContent: text.value.trim() ? "Chưa có câu nào vượt quá 40 từ." : "Nhập bài viết để kiểm tra độ dài câu." }));
  } else {
    longs.forEach((item, idx) => {
      const pressed = spot?.kind === "sent" && spot.key === idx;
      const preview = text.value.slice(item.start_utf16, item.end_utf16).replace(/\s+/g, " ").trim();
      longSents.append(el("li", {}, el("button", {
        type: "button",
        ariaPressed: String(pressed),
        onclick: () => toggleSpot(pressed ? null : { kind: "sent", key: idx, spans: [[item.start_utf16, item.end_utf16]] }),
      }, el("b", { textContent: `Câu ${item.word_count} từ — nên tách ý` }), el("span", { textContent: preview }))));
    });
  }
}

function toggleSpot(next) {
  spot = next;
  active = null;
  render();
  if (spot) {
    const cls = spot.kind === "word" ? ".spot-word" : ".spot-sent";
    mirror.querySelector(cls)?.scrollIntoView({ block: "center", behavior: "smooth" });
  }
}

function render() {
  const visible = issues.filter((i) => shown(i) && !unfinished(i));
  renderMirror(visible);
  list.replaceChildren(...visible.map(card));
  $("tab-issues").querySelector("b").textContent = issues.length;
  for (const b of levels) b.querySelector("b").textContent = issues.filter((i) => i.severity === b.dataset.level).length;
  const sure = issues.filter((i) => i.auto_fix).length;
  fixAll.hidden = sure < 2;
  fixAll.textContent = `Sửa ${sure} lỗi có đáp án chắc chắn`;
  if (!visible.length && text.value.trim()) list.append(el("li", { className: "why", textContent: issues.length ? "Các cảnh báo đang bị ẩn bởi bộ lọc." : "Chưa thấy lỗi nào." }));
  renderStyle();
  renderJumpBar();
  renderSheet();
}

function card(i) {
  const li = el("li", { className: `${i.severity}${i === active ? " on" : ""}`, title: i.rule_id });
  li.append(
    el("span", { className: "word", textContent: whole(i) ? "Cả bài" : i.matched_text.trim() || "khoảng trắng" }),
    el("p", { className: "why", textContent: i.explanation_vi }),
  );
  if (i.suggestions.length) {
    li.append(el("div", { className: "fixes" }, ...i.suggestions.map((s) =>
      el("button", { type: "button", textContent: s.trim() || s, ariaLabel: `Thay bằng ${s}`, onclick: (e) => { e.stopPropagation(); replace([[i, s]]); } }))));
  }
  if (!whole(i)) {
    li.dataset.jump = "1";
    li.onclick = () => {
      if (i === active) {
        select(null);
        return;
      }
      if (!isMobile()) {
        text.focus({ preventScroll: true });
        text.setSelectionRange(i.start_utf16, i.end_utf16);
      } else if (document.activeElement === text) {
        text.blur();
      }
      select(i, true);
    };
  }
  return li;
}

function select(i, fromList = false) {
  if (i === active) return;
  active = i;
  const scroll = list.scrollTop;
  render();
  list.scrollTop = scroll;
  if (!i) return;
  if (fromList) mirror.querySelector(".on")?.scrollIntoView({ block: "center", behavior: isMobile() ? "smooth" : "auto" });
  else {  // chỉ cuộn trong danh sách trên desktop, không kéo cả trang khỏi khung viết
    const li = list.querySelector(".on");
    if (!li || !list.clientHeight) return;
    const gap = li.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (gap < 0 || gap + li.offsetHeight > list.clientHeight) list.scrollTop += gap;
  }
}

/** Thay một lần toàn khoảng sửa để Ctrl+Z/Cmd+Z hoàn tác trọn gói; trên mobile không bật bàn phím ảo ngoài ý muốn. */
function replace(pairs) {
  if (!pairs.length) return;
  const keepFocus = !isMobile() || document.activeElement === text;
  text.focus({ preventScroll: true });
  const sorted = [...pairs].sort((a, b) => a[0].start_utf16 - b[0].start_utf16);
  const from = sorted[0][0].start_utf16;
  const to = sorted[sorted.length - 1][0].end_utf16;
  let out = "", pos = from;
  for (const [i, s] of sorted) {
    out += text.value.slice(pos, i.start_utf16) + s;
    pos = i.end_utf16;
  }
  out += text.value.slice(pos, to);
  typing = false;
  clearTimeout(idle);
  text.setSelectionRange(from, to);
  if (!document.execCommand(out ? "insertText" : "delete", false, out)) text.setRangeText(out, from, to, "end");
  if (!keepFocus) text.blur();
  typing = false;
  clearTimeout(idle);
  run();
}

function showStats(d) {
  const rows = [
    ["Số từ", `${d.word_count} / ${d.min_words}`, d.below_min_words && d.word_count > 0],
    ["Đoạn", d.paragraph_count],
    ["Câu", d.sentence_count],
    ["Từ mỗi câu", d.avg_sentence_length.toLocaleString("vi")],
    ["Mở bằng từ nối", `${Math.round(d.opening_linker_ratio * 100)}%`],
  ];
  stats.replaceChildren(...rows.map(([k, v, short]) => el("div", { className: short ? "short" : "" }, el("dt", { textContent: k }), el("dd", { textContent: v }))));
}

text.addEventListener("input", () => {
  typing = true;
  if (spot) spot = null;
  clearTimeout(idle);
  idle = setTimeout(() => { typing = false; render(); }, 700);
  run();
});
document.addEventListener("selectionchange", () => {
  if (document.activeElement !== text || typing || text.selectionStart !== text.selectionEnd || tab !== "issues") return;
  const p = text.selectionStart;
  select(issues.find((i) => shown(i) && !whole(i) && i.start_utf16 <= p && p <= i.end_utf16) ?? null);
});
document.addEventListener("click", (e) => {
  const path = e.composedPath();
  if (active && !path.includes(list) && !path.includes(sheet) && !path.includes(text)) select(null);
});
for (const r of document.querySelectorAll("[name=task]")) r.onchange = () => {
  const next = taskValue();
  const other = next === "TASK_1" ? "TASK_2" : "TASK_1";
  if (text.value === SAMPLES[other]) {
    text.value = SAMPLES[next];
    typing = false;
    clearTimeout(idle);
  }
  run();
};
for (const b of levels) b.onclick = () => { b.ariaPressed = String(b.ariaPressed !== "true"); render(); };
for (const b of tabs) b.onclick = () => setTab(b.dataset.tab);
const setText = (s) => {
  const keepFocus = !s || !isMobile() || document.activeElement === text;
  text.focus({ preventScroll: true });
  text.select();
  if (!document.execCommand(s ? "insertText" : "delete", false, s)) text.value = s;
  typing = false;
  clearTimeout(idle);
  text.setSelectionRange(0, 0);
  if (!keepFocus) text.blur();
  run();
};
$("sample").onclick = () => setText(SAMPLES[taskValue()]);
$("clear").onclick = () => setText("");
fixAll.onclick = () => replace(issues.filter((i) => i.auto_fix).map((i) => [i, i.suggestion]));

try {
  linter = await loadLinter(new URL("../js/assets/linter-data.json.gz", import.meta.url));
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(STORE)) ?? {}; } catch { /* bỏ qua bản nháp hỏng */ }
  const initialTask = saved.task === "TASK_1" || saved.task === "TASK_2" ? saved.task : "TASK_2";
  document.querySelector(`[value=${initialTask}]`).checked = true;
  text.value = saved.text || SAMPLES[initialTask];
  text.disabled = false;
  run();
} catch (e) {
  status.className = "bad";
  status.textContent = `Không tải được linter. Chạy "node js/build.mjs" rồi mở lại qua server tĩnh. (${e.message})`;
}
