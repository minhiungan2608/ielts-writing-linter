# IELTS Writing Linter v0.2.0

**Dùng thử trực tiếp:** https://linter.theieltsmyth.com — chạy 100% cục bộ trên trình duyệt, bài viết của bạn không bao giờ được gửi lên máy chủ.

Thuần code (regex, spaCy, từ điển SCOWL/Hunspell), không gọi LLM. Bắt ít nhưng chắc — **79 rule tổng**, trong đó **66 rule chạy trực tiếp trên trình duyệt** (0 dependency, **277,8 KB gzip** dữ liệu).

## Có gì mới ở `v0.2.0`

- **Gói lỗi giao thoa Việt–Anh & bẫy IELTS (chạy 100% trình duyệt):** cấu trúc kép (`Although ..., but`, `Because ..., so`), giới từ/động từ bẫy (`In my point of view`, `I am strongly agree`, `cope up with`, `explain me`, `lacks of`, `comprises of`, `do a mistake`, `marry with`, `will able to`, `most of people`, `almost people`, `too much cars`, `pay attention on`, `have an impact to`, `prefer ... than`, `the reason ... is because`), 17 danh từ không đếm được (`informations`, `advices`, `equipments`…), hòa hợp đại từ bất định (`everyone are/have`) và `there have/has + danh từ`.
- **Soi từ lặp & nhịp câu (`diagnostics`):**
  - `repeated_words`: lọc stopwords, số và từ dưới 4 chữ; thống kê top từ nội dung lặp `>= 4` lần kèm vị trí để tô sáng trực tiếp trên khung viết.
  - `long_sentences`: phát hiện câu quá dài (`> 40` từ) kèm vị trí.
  - `wall_of_text` (`diag.wall-of-text`, mức `info`): nhắc tách đoạn khi một đoạn vượt `> 150` từ hoặc bài đủ độ dài nhưng dồn thành một đoạn duy nhất.
- **Chính tả & giải thích chính xác hơn (từ `v0.1.2`):** tách hẳn từ điển hợp lệ SCOWL/Hunspell (`en_GB-large` + `en_US-large`) khỏi bảng tần suất xếp hạng `wordfreq`; `lex.irregular-past` hiển thị đúng bộ 3 cột của động từ bị bắt (ví dụ `maked` → `make, made, made`).

## Bản Python (đầy đủ 79 rule)

```bash
pip install . && python -m spacy download en_core_web_sm
ielts-lint essay.txt --task 2              # hoặc: python -m linter essay.txt --task 2
ielts-lint essay.txt --task 1 --format json --min-severity warn
```

```python
from linter import lint_essay
result = lint_essay(text, task_type="TASK_2")   # {"issues": [...], "diagnostics": {...}, ...}
```

- `start_char`/`end_char` là offset trên đúng chuỗi truyền vào. `suggestion` thay thẳng cho `matched_text`, hoặc `null` khi không chắc.
- `suggestions`: tối đa 5 ứng viên, tốt nhất đứng đầu. Lỗi chính tả mơ hồ có `suggestions` nhưng `suggestion` là `null`.
- `auto_fix`: `true` khi là `error` và có `suggestion`; giao diện chỉ nên sửa một chạm khi cờ này bật.
- Offset đếm theo ký tự Unicode như Python; JavaScript đếm UTF-16 nên cung cấp thêm `start_utf16`/`end_utf16` và `spans_utf16`.
- Cảnh báo không bao giờ đè lên nhau. Khi va chạm giữ lỗi nặng hơn, rồi lỗi có gợi ý, rồi span ngắn hơn.
- Output theo `linter/schema.json` (JSON Schema 2020-12).
- Cảnh báo cấp bài (`diag.length`, `diag.linker-density`, `diag.wall-of-text`) có `start_char == end_char == 0`.
- `error`: gần như chắc chắn sai. `warn`: nên sửa. `info`: gợi ý văn phong/bố cục.
- Exit code CLI: 0 không có `error`, 1 có `error`, 2 không đọc được file.
- Pattern, mức độ, lời giải thích nằm trong `linter/data/rules_bank.json`; matcher cú pháp ở `linter/matchers.py`.
- Test: `pip install ".[dev]"`, `node js/build.mjs`, rồi `pytest`. Các test cần dữ liệu riêng tự bỏ qua khi không có dữ liệu.

## Bản trình duyệt (`js/` & `demo/`)

66 rule không cần spaCy, 0 dependency, **277,8 KB gzip** dữ liệu (chạy 100% cục bộ trên trình duyệt, không gửi dữ liệu lên server). Kết quả khớp 100% từng cảnh báo và từng trường `diagnostics` với bản Python khi tắt spaCy.

```bash
node js/build.mjs                            # dựng js/dist, cần Node >= 22.13
python3 -m http.server 8000                  # rồi mở http://localhost:8000/ (tự chuyển sang /demo/)
```

```js
import { loadLinter } from "./js/dist/index.js";
const linter = await loadLinter("./js/assets/linter-data.json.gz");
const { issues, diagnostics } = linter.lint(text, "TASK_2");
```

- Dùng `start_utf16`/`end_utf16` (và `spans_utf16` trong `diagnostics.repeated_words`) để cắt chuỗi/tô sáng trong JavaScript. `start_char`/`end_char` và `spans` giữ nghĩa Unicode như bản Python.
- Sau khi đổi rule: chạy `scripts/40_build_js_assets.py`, rồi `scripts/41_js_parity.py` để đối chiếu.
- Cần trình duyệt có regex lookbehind và `DecompressionStream` (Safari 16.4 trở lên, Chrome, Edge, Firefox bản mới).

## Đánh giá (`eval`)

Đo trên 120 bài `eval` khóa riêng (`v0.2.0`, hash `e98c3e8c36930fb5`), 97 cảnh báo mức `error` (không tính `diag.length`):

| Chỉ số | Kết quả | Nghĩa |
|---|---|---|
| Detection Precision | **99,0%** (96/97) | Chỗ bị báo đúng là có lỗi |
| Full-Quality Precision | **97,9%** (95/97) | Báo đúng, và gợi ý cũng đúng |
| Đối chứng sạch (`upgraded_text`, 120 bài) | **0 / 0 / 0** | `0` error, `0` warn, `0` info trên 30.281 từ |

- Đây là **Blind AI QA**: hai mô hình AI chấm mù độc lập tập cảnh báo cơ sở (không thấy `rule_id`), đồng thuận 95/96 cảnh báo; toàn bộ chênh lệch của `v0.1.2` (+10 lỗi chính tả mới) và `v0.2.0` (0 thay đổi mức `error`, +1 `warn`, +3 `info`) được duyệt trực tiếp từng ca. Kết quả này **chưa thay thế giám khảo người**.
- Bài viết của học viên và các file chấm không nằm trong repo vì lý do riêng tư.

## Giấy phép

- **Mã nguồn và các rule:** [MIT](LICENSE).
- **Dữ liệu đóng gói** (`linter/data/en_words.txt.gz`, `linter/data/en_proper.txt.gz`, `js/assets/linter-data.json.gz`): theo giấy phép của bên thứ ba (gói JS khai báo `MIT AND CC-BY-SA-4.0`), gồm wordfreq (CC BY-SA 4.0), spaCy (MIT) và SCOWL/Hunspell (`en_GB-large` & `en_US-large`). Chi tiết trong [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); hãy giữ file này khi phân phối lại.
