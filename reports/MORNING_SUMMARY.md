# Tổng kết `v0.1.1`

**Đạt mọi tiêu chuẩn dừng ngay lần đo đầu, không cần vòng vá bổ sung.** `eval` chạy đúng 1 lần. Bản đã đo có hash `656820e9b3747341` và engine không đổi từ đó.

| | v0.1 | v0.1.1 | Ngưỡng |
|---|---|---|---|
| `pytest` | 280 | 457, qua hết | ≥ 320 |
| dev, bài học viên: error / warn / info | 1.595 / 1.208 / 1.133 | 1.581 / 1.200 / 1.121 | |
| dev, `upgraded_text`: error / warn | 1 / 2 | 0 / 1 | ≤ 1 / ≤ 3 |
| dev, latency p50 | 19,5 ms (đo trên eval) | 19,4 ms | < 25 ms |
| eval, số error (bỏ `diag.length`) | 88 | 87 | |
| eval, **Detection Precision** | 97,7% (86/88) | **98,9%** (86/87) | ≥ 95% |
| eval, **Full-Quality Precision** | 81,8% (72/88) | **97,7%** (85/87) | ≥ 92% |
| eval, `upgraded_text`: error / warn | 0 / 1 | 0 / 0 | 0 error |
| eval, latency p50 / p95 | 19,5 / 34,3 ms | 20,6 / 35,9 ms | |

Tính cả 9 cảnh báo `diag.length` thì có 96 error: 94 TP, 1 FP, 1 DEBATABLE.

## Hai ca còn sót (cả hai là `lex.spelling`)

- **FP, E025** `cerebrations`: từ hiếm nhưng có thật, bị sửa thành `celebrations`.
- **DEBATABLE, E040** `disappeard`: sai thật, nhưng câu cần danh từ `disappearance` mà danh sách chỉ có dạng động từ.

Mình không vá hai ca này vì chúng đến từ `eval`.

## Đọc các con số này thế nào

- Người chấm là một subagent, chưa phải người. File cho bạn chấm tay: `eval_human_review_v011.csv`, cột `verdict` để trống.
- Một phần mức tăng Full-Quality đến từ cách trình bày: 12 lỗi chính tả mơ hồ nay chỉ đưa danh sách; 11 ca được tính TP vì danh sách có từ đúng. Với 70 cảnh báo có gợi ý thay thẳng, 69 đúng.
- Hai lần chấm là hai lượt subagent khác nhau, tiêu chí cho danh sách gợi ý là mới.
- `eval` không còn hoàn toàn "mù": danh sách việc cần vá một phần xuất phát từ kết quả chấm v0.1 và phép đo ngoài trước đó. Mã chỉ được chỉnh theo `dev`.
- Có một bài mất 666 ms. Nhiều khả năng do bảng từ gợi ý được dựng ở lỗi chính tả đầu tiên, một lần mỗi tiến trình. Có thể dựng sẵn lúc khởi động ở bản sau.

## Đã đổi gì

- `suggestions` (tối đa 5) và `auto_fix`; `suggestion` chỉ có khi ứng viên đầu vượt trội.
- Rule mới: `lex.irregular-past`, `lex.affect-effect`, `lex.reach-to`, `lex.table-chart` (`warn`). Tổng 52 rule.
- Vá đại từ sở hữu, viết tắt, câu thiếu phẩy, câu hỏi đuôi; viết lại các giải thích mơ hồ.

---

# Chặng 5: độ bền và tiền trạm `v0.2`

## 1. Stress test: đạt

- Offset đúng và không có cảnh báo đè nhau trên toàn bộ 4.568 văn bản `dev` cùng 19 văn bản biên tự viết, gồm bài hơn 3.000 từ.
- Hai lượt chạy `dev` ở hai tiến trình riêng cho file kết quả giống hệt từng byte.
- Khi va chạm, giữ lần lượt: mức nặng hơn, có gợi ý sửa, span ngắn hơn, đứng trước. Áp dụng cho mọi mức độ, không chỉ `error`. Phần này làm **trước** khi chạy `eval`.
- Khi làm bản JS: offset đếm theo ký tự Unicode, còn JavaScript đếm UTF-16, nên bài có emoji phải quy đổi.

## 2. Browser-only và spaCy

| | Rule chạy được trên browser | Tỷ lệ cảnh báo dev |
|---|---|---|
| `error` | 22/32 | **84,3%** (1.332/1.581) |
| `warn` | 10/11 | **90,6%** (1.087/1.200) |
| `info` | 6/9 | 98,3% |

- Đo bằng cách chạy từng rule khi tắt model rồi so vị trí với bản đầy đủ. Cả 32 regex đều biên dịch được trong Node.
- `lex.irregular-past` tìm lỗi không cần spaCy, nhưng chọn giữa `rose` và `risen` có nhánh dùng POS.
- 14 rule cần spaCy: `sva-*`, `number-of-verb`, `there-be`, `one-of`, `det-noun`, `modal-base`, `linker-splice`, `comma-splice`, `fragment`, `double-conj`, `despite-clause`, `uncountable-s`, `affect-effect`.
- Dữ liệu tải về: **373 KB gzip** (1,2 MB khi bung), gần hết là từ điển 116.111 từ kèm tần suất. Chưa tính mã JS. Riêng model spaCy là 14,5 MB.

Chi tiết: `browser_split.json`.

## 3. Kiểm toán mã nguồn

- `linter/schema.json` đã có, output được kiểm theo schema trong test. CLI chạy sạch với `--format json` và `--format text`.
- `scripts/30_audit_repo.py` quét mọi file không bị `.gitignore` chặn.
- Đã sửa: 8 câu test của v0.1 trùng bài mẫu `dev`, 5 import thừa.
- Đã thêm vào `.gitignore` các file báo cáo chứa câu học viên. File vẫn còn trên máy.
- **Chưa đối chiếu trực tiếp với `corpus/external/`**, vì bạn đã cấm đọc lại thư mục đó. Căn cứ hiện có: test mới đều tự viết và `corpus/` bị chặn.

## 4. Khảo sát GECToR trên `dev`

| Kích thước từ điển nhãn | Phủ thao tác (bài chưa thấy) | Phủ trọn cả chỗ sửa |
|---|---|---|
| top-200 | 60,0% | 34,0% |
| top-500 | 67,3% | 42,2% |
| top-1000 | 71,5% | 48,2% |
| top-2000 | 75,5% | 53,7% |
| top-5000 | 75,5% | 53,7% |

- Đường cong dừng ở khoảng 1.456 nhãn vì `dev` hết nhãn để học, không phải vì đã đủ. 70% số nhãn chỉ xuất hiện một lần.
- Chỉ **8,8%** chỗ sửa của giáo viên (2.178/24.739) là sửa sát. Phần còn lại là viết lại ý, không hợp với kiểu gắn nhãn này.
- Trong nhóm sửa sát: mạo từ 9,9%, giới từ 9,2%, chia động từ 6,7%, số nhiều 4,6%, từ loại 1,9%. Chọn từ và diễn đạt chiếm 56,8%.
- `v0.1.1` chỉ chạm **3,0%** số thao tác sửa sát (chính tả 35,3%, mạo từ 1,7%, giới từ 1,8%). Đây không phải recall chuẩn, vì giáo viên không sửa hết lỗi và nhiều chỗ sửa là lựa chọn văn phong.

Chi tiết: `v02_gector_feasibility.json`.

## Kết luận: port `v0.1.1` lên browser trước

1. **Browser đã sẵn sàng.** Giữ được 84% `error` và 91% `warn` với khoảng 373 KB dữ liệu, không cần server.
2. **`v0.2` chưa đủ dữ liệu.** 2.178 chỗ sửa sát là quá ít để train, nên phải có thêm dữ liệu GEC với giấy phép hợp với open source.
3. **`v0.2` vẫn đáng làm sau đó.** Mạo từ, giới từ, chia động từ và số nhiều chiếm khoảng 30% thao tác sửa sát, và rule hiện gần như chưa chạm tới. `dev` nên dùng để đo, không dùng làm nguồn train chính.

---

# Chặng cuối: bản browser

**Parity: khớp 100% trên 11.390 văn bản**, không cảnh báo nào lệch. Python tắt spaCy, 38 rule (22 error, 10 warn, 6 info).

| Bộ đối chiếu | Khớp |
|---|---|
| Câu tự viết và văn bản biên | 522/522 |
| Chuỗi ngẫu nhiên có emoji, dấu lạ, khoảng trắng lạ | 6.000/6.000 |
| 6.000 từ làm sai ngẫu nhiên (soi thứ hạng gợi ý) | 300/300 |
| Toàn bộ `dev` (bài học viên và bản viết lại) | 4.568/4.568 |

- So mọi trường của cảnh báo, `diagnostics`, từng token với spaCy, và offset UTF-16. `pytest` chạy bản rút gọn với 300 bài `dev` lấy mẫu lúc chạy.
- Đã cố tình phá bản JS ở 4 chỗ. Lần đầu bài test bỏ sót 2 chỗ, nên mình thêm bộ từ sai chính tả và phép so token; giờ bắt được cả 4.
- Dữ liệu tải về **288 KB gzip**, nhỏ hơn ước lượng 373 KB dù đã thêm bảng tokenizer.
- Tốc độ đo trong Node: khởi tạo khoảng 0,4 giây (đã làm nóng sẵn), mỗi bài p50 1,2 ms, p95 4 ms. Trong 600 bài đo, bài chậm nhất 13 ms.
- Chưa kiểm kiểu bằng `tsc`, vì máy không có và mình không tải thêm gói. Mã được bỏ kiểu bằng công cụ có sẵn trong Node.
- Demo mới thử trong trình duyệt nhân Chromium, chưa thử Safari và Firefox.

## Sáng mai chạy

```bash
cd ~/ielts_linter_lab
.venv/bin/python scripts/quick_review.py     # chấm tay: 1 TP, 2 FP, 3 DEBATABLE, s, b (quay lại), q
python3 -m http.server 8000                  # rồi mở http://localhost:8000/demo/
```

Script chấm lưu sau mỗi phím, mở lại thì tiếp tục ở ca chưa chấm.

`corpus/external/` đã được xóa hoàn toàn. Engine Python và rule không đổi, `eval` không chạy lại.

---

## Independent QA (Antigravity)

Thực hiện kiểm định độc lập và hoàn thiện phát hành cho `v0.1.1` (giữ nguyên toàn bộ lõi `linter/`, `rules_bank.json`, thuật toán khớp lỗi `js/`, không đụng `corpus/`, không chạy lại `eval`).

### 1. TypeScript, Unit Tests & Parity

- **TypeScript (`npx --yes -p typescript tsc --noEmit` trên `js/`):** **PASS — 0 lỗi** (đạt cả `strict`, `noUncheckedIndexedAccess`, `erasableSyntaxOnly`, `verbatimModuleSyntax`; không cần sửa mã nguồn `js/`).
- **Python (`pytest`):** **465/465 pass** (bao gồm `tests/test_js_parity.py`).
- **JS (`npm test` trong `js/`):** **9/9 pass**.

### 2. Kiểm thử trình duyệt thực tế (`demo/`)

Kiểm thử trực tiếp qua server tĩnh trên Chromium ở cả màn hình desktop (`1280×800`) và di động (`390×844`):

- **Console & Network:** 0 lỗi console, 0 cảnh báo lỗi runtime, 100% request tải tài nguyên (`demo.css`, `demo.js`, `js/dist/*`, `linter-data.json.gz`) trả `HTTP 200`.
- **Luồng đã kiểm thử:** tải bài mẫu, chuyển `Task 1`/`Task 2`, bật/tắt bộ lọc mức độ, xóa và gõ mới, dán đoạn có emoji (`😀`, `👩‍👩‍👧`) và dấu nháy cong (`’`), sửa từng lỗi, sửa hàng loạt (`#fixall` / `auto_fix`), hoàn tác (`Cmd+Z` trên macOS), và bố cục màn hình điện thoại (`390×844`).
- **Highlight & Layout:** Lớp `#mirror` khớp từng pixel với `#text`, không lệch vạch gạch chân sau emoji hay dấu nháy cong; chế độ di động không tràn ngang (`scrollWidth == innerWidth == 390px`).
- **Vá UX tối giản trong `demo/demo.js` (đã xác minh lại trên trình duyệt):**
  1. Gộp thao tác sửa hàng loạt trong `replace()` thành một lệnh `execCommand` nguyên tử trên đoạn bao phủ các lỗi, giúp **1 lần `Ctrl+Z`/`Cmd+Z`** hoàn tác trọn gói toàn bộ lượt `auto_fix` (trước đó phải bấm hoàn tác cho từng lỗi một).
  2. Bổ sung đóng thẻ cảnh báo nổi `#issues li.on` trên di động khi bấm ra ngoài `#issues` và `#text` (dùng `e.composedPath()` để tránh mất node sau khi `render()` cập nhật DOM).

### 3. Cross-Model Blind QA trên `eval`

Chấm mù độc lập toàn bộ 96 cảnh báo từ `reports/_blind_eval_v011.jsonl` (ẩn `rule_id`, không đọc trước kết quả của Claude) và lưu tại `reports/eval_antigravity_review_v011.csv`:

- **Antigravity:** 95 `TP`, 1 `FP`, 0 `DEBATABLE` (tổng precision **99,0%**; bỏ `diag.length`: 86/87 = **98,9%**).
- **Claude (`eval_subagent_review_v011.csv`):** 94 `TP`, 1 `FP`, 1 `DEBATABLE`.
- **Tỷ lệ đồng thuận tuyệt đối (exact agreement):** **95/96 (98,96%)** — bỏ `diag.length`: **86/87 (98,85%)**.
- Hai model cùng độc lập đánh **FP** cho đúng 1 ca: `E025` (`lex.spelling`, `cerebrations` -> `celebrations`).

**Danh sách ca bất đồng giữa 2 model (1 ca):**

| `alert_id` | `rule_id` | `matched_text` | `suggestion` | Antigravity | Claude | Ghi chú |
|---|---|---|---|---|---|---|
| `E040` | `lex.spelling` | `disappeard` | `null` (`["disappeared", "disappears", "disappear"]`) | **TP** | **DEBATABLE** | Cả hai đều xác nhận `disappeard` sai chính tả thật và danh sách gợi ý thiếu danh từ `disappearance` (vị trí sau `the ... of`). Antigravity chấm `TP` vì không ép `auto_fix` sai; Claude chấm `DEBATABLE` vì thiếu dạng từ đúng ngữ cảnh trong danh sách gợi ý. |

### 4. Gói mở nguồn & Kiểm toán repo

- Đã thêm `LICENSE` (MIT), cập nhật `README.md` ghi rõ benchmark `eval` là *Cross-Model Blind AI QA*, và bổ sung `reports/eval_antigravity_review*` vào `.gitignore`.
- Đã chạy `scripts/30_audit_repo.py`: **0 vấn đề**.
