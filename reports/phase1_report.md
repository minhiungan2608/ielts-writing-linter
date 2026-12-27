# Giai đoạn 1: Khảo sát lỗi và đặc tả IELTS Writing Linter v0.1

Mọi con số lấy từ `dev` (2.284 bài, 24.742 edit), trừ khi ghi khác. Trên `eval` mới chỉ đếm số bài/edit, nhãn, band và kiểm tra trùng bài với `dev` (không trùng); chưa mine rule và chưa chạy rule nào.

## 1. Phân bố lỗi

| Nhóm (theo lý do đầu tiên giáo viên nêu) | Edit | % |
|---|---:|---:|
| Pure Code, xét theo *loại* lỗi | 6.560 | 26,5% |
| GECToR (ngữ cảnh) | 7.599 | 30,7% |
| Nội dung TR/TA/CC, ngoài phạm vi | 9.816 | 39,7% |
| Viết lại cho gọn/đa dạng, ngoài phạm vi | 767 | 3,1% |

Nhãn được gán bằng regex trên `explanation_vi`. Mẫu kiểm mới 100 edit khớp nhóm 82/100. Trong mẫu đó Pure Code thực tế khoảng 21%, GECToR khoảng 29%, nên hãy đọc bảng trên với sai số vài điểm phần trăm.

**Pure Code xét theo loại lỗi không đồng nghĩa với bắt được.** Edit có cảnh báo trỏ đúng chuỗi giáo viên đã bỏ:

| Mức bật | % tổng edit | % edit nhóm Pure Code | Cảnh báo/bài |
|---|---:|---:|---:|
| `error` | 4,2% | 6,7% | 0,64 |
| `error` + `warn` | 7,1% | 11,2% | 1,18 |
| tất cả | 9,4% | 12,8% | 1,67 |

Lý do: collocation và lặp từ (13,2% tổng edit) có đuôi rất dài; edit thường viết lại cả câu (48,5% dài từ 16 từ).

## 2. Top 50 cụm lỗi

Chỉ đếm khi cụm bị bỏ/sửa và lời giải thích nhắc đúng lỗi đó. Corpus không có mã học viên nên "% học viên" = % bài. Corpus không có đề bài, nên đề được suy ra bằng TF-IDF; 41/899 cụm bị loại vì hơn 1/3 số bài rơi vào một đề. Một edit có thể thuộc nhiều cụm. P = Pure Code, G = GECToR/ngữ cảnh.

| # | Cụm lỗi | Nhóm | Edit | % học viên |
|---:|---|:-:|---:|---:|
| 1 | Thiếu/thừa/sai mạo từ | G | 1116 | 31.3% |
| 2 | Hiện tại ↔ quá khứ khi tả số liệu | G | 772 | 25.8% |
| 3 | Sai giới từ sau danh/động/tính từ | P | 744 | 25.8% |
| 4 | Sai từ loại (danh/tính/trạng/động) | G | 609 | 20.9% |
| 5 | Không song song | G | 454 | 18.1% |
| 6 | Sai chính tả | P | 621 | 18.0% |
| 7 | Chủ–vị không hòa hợp | P | 505 | 17.6% |
| 8 | Comma splice / nối câu bằng dấu phẩy | P | 450 | 16.0% |
| 9 | Thiếu động từ / câu cụt | G | 465 | 15.4% |
| 10 | Danh từ đếm được để số ít | G | 407 | 14.3% |
| 11 | Thiếu/thừa dấu phẩy khác | P | 387 | 14.0% |
| 12 | Danh từ không đếm được dùng sai | P | 290 | 11.3% |
| 13 | It mơ hồ quy chiếu | G | 236 | 8.9% |
| 14 | Viết hoa | P | 242 | 8.5% |
| 15 | Hiện tại hoàn thành / quá khứ hoàn thành | G | 203 | 8.2% |
| 16 | Hai động từ chính trong một mệnh đề | G | 198 | 8.1% |
| 17 | % thay vì percentage points | P | 212 | 7.9% |
| 18 | Furthermore/Moreover chồng từ nối | P | 178 | 7.4% |
| 19 | As a result/Therefore/Consequently sai quan hệ | P | 176 | 6.7% |
| 20 | Firstly/First of all/To begin with máy móc | P | 148 | 6.5% |
| 21 | Sở hữu cách | P | 159 | 6.4% |
| 22 | However đặt sai/thừa/lặp | P | 149 | 6.1% |
| 23 | Phân từ treo | G | 150 | 6.1% |
| 24 | Gạch nối tính từ ghép | P | 151 | 5.9% |
| 25 | They/them mơ hồ quy chiếu | G | 128 | 5.1% |
| 26 | In addition/Additionally/Besides | P | 116 | 4.9% |
| 27 | On the other hand không có vế đối | P | 109 | 4.7% |
| 28 | significantly/dramatically quá mức số liệu | G | 91 | 3.7% |
| 29 | Secondly/Lastly/Finally đánh số ý | P | 83 | 3.5% |
| 30 | Interestingly/Surprisingly/Notably cảm tính | P | 70 | 3.0% |
| 31 | Meanwhile/Whereas dùng sai chức năng | G | 66 | 2.7% |
| 32 | Respectively gây rối | G | 63 | 2.6% |
| 33 | This/these thiếu danh từ | G | 69 | 2.6% |
| 34 | would/will/could dùng sai | G | 64 | 2.6% |
| 35 | Nội động từ dùng bị động | P | 63 | 2.5% |
| 36 | ratio/percentage/proportion/rate lẫn nhau | G | 61 | 2.5% |
| 37 | Viết tắt n't/'s | P | 50 | 2.1% |
| 38 | amount/number/quantity lẫn nhau | P | 44 | 1.9% |
| 39 | the given/provided chart | P | 45 | 1.9% |
| 40 | ngôi you/we trong bài học thuật | P | 48 | 1.8% |
| 41 | It can be seen that / it is clear that | P | 39 | 1.6% |
| 42 | majority dùng sai | G | 36 | 1.5% |
| 43 | trend dùng sai | G | 37 | 1.5% |
| 44 | a ↔ an | P | 36 | 1.4% |
| 45 | problem/issue/thing chung chung | G | 40 | 1.4% |
| 46 | On the contrary dùng thay by contrast | P | 28 | 1.2% |
| 47 | In my opinion + I think/agree | P | 28 | 1.2% |
| 48 | the former / the latter khó dõi | G | 27 | 1.1% |
| 49 | always/never/all tuyệt đối hóa | G | 23 | 1.0% |
| 50 | etc / and so on / and many more | P | 22 | 1.0% |

## 3. Rule khởi điểm

48 rule: 29 `error`, 10 `warn`, 9 `info`. "Sạch" = số cảnh báo trên `upgraded_text` của dev, gần như đều là báo oan. "Chấm tay" = đúng/tổng, do Claude chấm; một phần mẫu đã dùng để chỉnh rule nên số này lạc quan.

| rule_id | Mức | Hit | Sạch | Chấm tay | Ví dụ |
|---|---|---:|---:|---:|---|
| `lex.spelling` | error | 540 | 6 | 76/80 | enviroment → environment |
| `diag.length` | error | 179 | 0 | – | Task 2: 210 từ → >= 250 từ |
| `syn.det-noun` | error | 72 | 3 | 25/25 | these period → these periods |
| `lex.fixed-phrase` | error | 71 | 0 | 19/20 | in term of cost → in terms of cost |
| `lex.number-millions` | error | 69 | 0 | 15/15 | 15 millions people → 15 million people |
| `orth.decimal-comma` | error | 59 | 0 | 15/15 | 29,80% → 29.80% |
| `syn.linker-splice` | error | 57 | 8 | 30/30 | It is cheap, however it breaks → It is cheap; however, it breaks |
| `lex.a-an` | error | 41 | 0 | 20/20 | an useful way → a useful way |
| `lex.misform` | error | 40 | 0 | 20/20 | table chart → table |
| `lex.uncountable-s` | error | 35 | 0 | 20/20 | useful informations → useful information |
| `orth.proper-noun` | error | 35 | 0 | 15/15 | in canada → in Canada |
| `syn.fragment` | error | 34 | 0 | 29/30 | While shops grew by 7%. → Shops grew by 7%. |
| `orth.lower-i` | error | 28 | 0 | 15/15 | i believe → I believe |
| `syn.modal-base` | error | 26 | 4 | 20/20 | this will helps → this will help |
| `lex.between-to` | error | 25 | 0 | 15/15 | between 1990 to 2005 → between 1990 and 2005 |
| `lex.double-word` | error | 20 | 0 | 9/9 | makes the the country → makes the country |
| `syn.be-intransitive` | error | 20 | 0 | 20/20 | is belong to → belongs to |
| `lex.amount-plural` | error | 19 | 0 | 15/15 | the amount of people → the number of people |
| `syn.sva-pronoun` | error | 16 | 1 | 16/16 | it help people → it helps people |
| `orth.age-hyphen` | error | 15 | 0 | 15/15 | 45 years old group → 45-year-old group |
| `lex.follow-by` | error | 14 | 0 | 14/15 | tennis, following by golf → tennis, followed by golf |
| `lex.double-comparative` | error | 9 | 0 | 9/9 | more cheaper → cheaper |
| `syn.number-of-verb` | error | 8 | 0 | 8/8 | the number of visits were → the number of visits was |
| `syn.there-be` | error | 8 | 0 | 8/8 | There is many reasons → There are many reasons |
| `syn.one-of` | error | 8 | 0 | 8/8 | one of the main cause → one of the main causes |
| `lex.article-clash` | error | 6 | 0 | 6/6 | the its juice → its juice |
| `lex.account-for` | error | 5 | 0 | 5/5 | accounted 40% → accounted for 40% |
| `lex.its-possessive` | error | 5 | 0 | 5/5 | it's population → its population |
| `lex.then-than` | error | 4 | 0 | 4/4 | rather then → rather than |
| `orth.missing-space` | warn | 371 | 0 | 15/15 | life.Furthermore → life. Furthermore |
| `orth.space-punct` | warn | 224 | 0 | 15/15 | fields , so → fields, so |
| `lex.informal` | warn | 161 | 7 | 20/20 | kids → children |
| `lex.contraction` | warn | 144 | 0 | 20/20 | don't → do not |
| `syn.sva-noun` | warn | 127 | 15 | 40/45 | The lakes starts → The lakes start |
| `orth.sentence-case` | warn | 71 | 0 | 15/15 | noodles. the second → noodles. The second |
| `lex.redundant` | warn | 53 | 1 | – | still remained → remained |
| `syn.linker-comma` | warn | 52 | 0 | 20/20 | However there are → However, there are |
| `lex.opinion-double` | warn | 24 | 0 | – | In my opinion, I think → I think |
| `diag.percent-point` | warn | 1 | 0 | – | rose by 7% from 12% to 19% → rose by 7 percentage points |
| `lex.template` | info | 366 | 1 | – | This essay will discuss both views. → (nêu thẳng quan điểm) |
| `diag.linker-density` | info | 274 | 1 | – | Firstly... Moreover... Furthermore... → giảm bớt từ nối đầu câu |
| `lex.given-chart` | info | 215 | 0 | – | The given chart shows → The chart shows |
| `lex.info-about` | info | 185 | 8 | – | gives information about → compares |
| `lex.etc` | info | 47 | 1 | – | buses, trains, etc. → public transport such as buses and trains |
| `syn.comma-splice` | info | 21 | 1 | 14/20 | Many people agree, they think so → Many people agree. They think so |
| `diag.linker-repeat` | info | 21 | 0 | – | However... However... However... → đổi cách nối ý |
| `syn.double-conj` | info | 0 | 3 | – | Although it is cheap, but → Although it is cheap, |
| `syn.despite-clause` | info | 0 | 0 | – | despite it is cheap → although it is cheap |

## 4. Đặc tả

**Cấu trúc rule** (`rules_bank.draft.json`): `rule_id`, `tier`, `severity`, `matcher`, `explanation_vi`, `examples`, `evidence_dev`. `matcher.type` là `regex` (pattern, exclude, pos_not), `spacy` (tên hàm và tham số) hoặc `diagnostic` (tính trên cả bài).

**Luồng chạy:** văn bản → spaCy parse một lần → regex + spaCy matcher + diagnostic → gộp cảnh báo chồng nhau (ưu tiên error > warn > info) → giới hạn số lần lặp của một rule trong bài → JSON.

**Latency đo thử (Apple M1):** spaCy p50 13 ms, p95 22 ms; rule p50 3 ms, p95 8 ms mỗi bài.

## 5. Benchmark

Không tính precision bằng "cảnh báo trùng edit": edit phủ 70% ký tự, và cụm hai từ chọn ngẫu nhiên cũng nằm trong edit 76% số lần, biến mất ở bản sửa 59% số lần.

| Chỉ số | Cách đo |
|---|---|
| Precision | Giáo viên chấm mù từng cảnh báo trên `eval`: đúng / oan / tùy văn phong. Báo kèm khoảng tin cậy Wilson 95% |
| Precision proxy (tự động) | % cảnh báo có chuỗi bị bỏ ở bản sửa, luôn đặt cạnh mức nền ngẫu nhiên |
| False Positive Rate | Cảnh báo/1.000 từ trên `upgraded_text`; cộng số báo oan/bài từ nhãn chấm tay |
| Coverage | % edit được trỏ đúng, tách theo nhóm lỗi; % bài có ít nhất 1 cảnh báo |
| Latency | p50/p95 ms/bài, gồm cả parse, 1 tiến trình |

**Tự động hạ cấp chạy trên `dev`, không chạy trên `eval`:** precision chấm tay < 90% → `warn`; < 75% hoặc tỷ lệ sửa không hơn mức nền → `info`; dưới 10 hit → gắn cờ `support: low`. Ba lý do: `error` dự kiến chỉ có khoảng 68 cảnh báo trên 120 bài nên đa số rule có 0–3 hit, không đủ để xét từng rule; chỉnh rule theo `eval` sẽ làm hỏng tập khóa; `eval` chỉ chạy một lần cho mỗi bản phát hành để lấy số tổng. Với 67 cảnh báo, phải có tối đa 1 báo oan thì cận dưới 95% mới vượt 90%.
