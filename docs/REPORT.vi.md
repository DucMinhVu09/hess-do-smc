# Báo cáo mô phỏng: so sánh DO–SMC cho hệ HESS

[English](REPORT.md) · **Tiếng Việt** · [Về README](../README.vi.md)

- **Ngày chạy:** 2026-11-06.
- **Môi trường:** Python 3.13, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, numba 0.68.1; CPU Intel Xeon 2.1 GHz, 2 lõi.
- **Thời gian chạy:** `python scripts/run_all.py all` hết 564 s.
- **Kiểm chứng:** `python tests/verify.py` đạt **16/16** kiểm tra.

Mọi số dưới đây lấy từ `results/tables/*.md`. `scripts/run_all.py report` dựng các bảng đó từ `data/processed/*.json`, vốn được tính từ các lần chạy thô trong `data/raw/`.

## Mục lục

1. [Đã chạy những gì](#1-đã-chạy-những-gì)
2. [Kịch bản quá độ](#2-kịch-bản-quá-độ-danh-định)
3. [Chu trình đô thị](#3-chu-trình-đô-thị-danh-định)
4. [Monte Carlo](#4-monte-carlo-ghép-cặp)
5. [Quét tham số](#5-quét-tham-số-kịch-bản-quá-độ-không-nhiễu)
6. [Biến thể phân bổ dòng](#6-biến-thể-phân-bổ-dòng)
7. [Mô hình đóng-cắt PWM và gợn dòng](#7-mô-hình-đóng-cắt-pwm-và-gợn-dòng)
8. [Thời gian tính](#8-thời-gian-tính)
9. [Hội tụ theo bước tích phân](#9-hội-tụ-theo-bước-tích-phân)
10. [Kiểm chứng](#10-kiểm-chứng)
11. [Giả thiết và giới hạn](#11-giả-thiết-và-giới-hạn)

## 1. Đã chạy những gì

| Nhóm | Nội dung | Tệp kết quả |
|---|---|---|
| Danh định | Kịch bản quá độ 6 s (tăng tốc / hãm tái sinh) và chu trình đô thị 60 s; 3 bộ điều khiển; có nhiễu đo; seed 1 | `table2_simulated_transient`, `table3_simulated_urban`, Hình 2–9 |
| Monte Carlo ghép cặp | 30 mẫu × 3 bộ điều khiển × 2 kịch bản = 180 lần chạy. Cả ba bộ điều khiển dùng chung từng mẫu: cùng sai lệch tham số plant (C<sub>dc</sub> ±20 %, L ±10 %, r ±50 %, R<sub>0</sub> ±30 %, ESR ±30 %, tải ±10 %) và cùng chuỗi nhiễu | `table4_montecarlo_*`, Hình 10 |
| Quét tham số | λ; k<sub>s</sub> (giữ k<sub>s</sub>/φ<sub>s</sub> = 240 s⁻¹); c<sub>v</sub>; biến thể phân bổ dòng; bước tích phân | `table5`–`table9`, Hình 11–13 |
| Mô hình đóng-cắt PWM | Kịch bản quá độ, sóng mang 20 kHz, bước 0.25 µs, dùng để đo gợn dòng | `data/processed/switched_metrics.json` |
| Thời gian tính | Thời gian một lần cập nhật bộ điều khiển (vòng lặp numba biên dịch) | `data/processed/timing.json` |

**Định nghĩa chỉ tiêu** ([`src/hess/metrics.py`](../src/hess/metrics.py)):

- Mọi chỉ tiêu tính trên tín hiệu thật của plant, không phải tín hiệu đo có nhiễu.
- Chỉ tiêu "toàn cục" lấy t ≥ 0.5 s.
- Cửa sổ sự kiện bắt đầu ngay trước bước tải và kết thúc 0.1 s trước sự kiện kế tiếp.
- **Thời gian xác lập:** thời điểm đầu tiên mà sau đó |e| nằm trong ±2 V đến hết cửa sổ.
- **Thời gian phục hồi SC:** thời gian từ đỉnh |i<sub>sc</sub>| đến khi |i<sub>sc</sub>| giữ dưới 10 % giá trị đỉnh.

## 2. Kịch bản quá độ (danh định)

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation, t>=0.5 s (V) | 45.99 | 3.73 | 43.21 |
| Max. voltage deviation, accel. event (V) | 40.93 | 2.92 | 37.65 |
| Max. voltage deviation, regen. event (V) | 45.99 | 3.73 | 43.21 |
| Settling time ±2 V, accel. (s) | 0.189 | 0.161 | 0.179 |
| Settling time ±2 V, regen. (s) | 0.214 | 0.179 | 0.203 |
| RMS voltage error, t>=0.5 s (V) | 6.609 | 0.575 | 6.258 |
| Battery-current peak \|i_b\| (A) | 80.4 | 80.4 | 80.4 |
| Max battery slew, 1 ms avg (A/s) | 2386 | 2202 | 2433 |
| SC current recovery to 10 % peak, accel. (s) | n/a | n/a | n/a |
| SC current recovery to 10 % peak, regen. (s) | 1.152 | 1.151 | 1.152 |
| Battery ripple p-p, switched model, 2-3.5 s (A) | 2.62 | 2.62 | 2.62 |
| SC ripple p-p, switched model, 2-3.5 s (A) | 4.76 | 4.76 | 4.76 |
| Controller update time, median (us) | 0.196 | 0.696 | 0.175 |
| Current-limit violation (>1 % over limit) | No | No | No |
| Max \|i_b\| above limit (A) | 0.41 | 0.41 | 0.41 |
| Max NDO error \|D~\| (V/s) | – | 5653 | 5070 |
| Status | ok | ok | ok |

**Nhận xét**

1. **DO–SMC so với PI.** DO–SMC tốt hơn PI một chút: −2.78 V trong lần chạy này và trung bình −2.59 V trong Monte Carlo (mục 4). PI được chỉnh để có cùng cực tín hiệu nhỏ {−c<sub>v</sub>, −k<sub>s</sub>/φ<sub>s</sub>} = {−100, −240} s⁻¹ với DO–SMC, nên phần cải thiện đến từ bộ quan sát.
2. **Robust MPC tốt hơn một bậc độ lớn** (3.73 V so với 43.21 V), dù dùng cùng ước lượng D̂ và cùng cực tín hiệu nhỏ. Khác biệt nằm ở số hạng chuyển mạch:
   - Với k<sub>s</sub> = 120 V/s, phần hiệu chỉnh trượt lớn nhất chỉ là C<sub>dc</sub>·k<sub>s</sub> ≈ 0.26 A.
   - Ngoài lớp biên (|s| > φ<sub>s</sub>), DO–SMC chỉ còn bù D̂ cộng với khâu c<sub>v</sub>·e.
   - Tại các bước tải, sai số ước lượng đạt |D̃|<sub>max</sub> ≈ 5.1 kV/s (dòng "Max NDO error"), lớn hơn k<sub>s</sub> rất nhiều. Điều kiện tiếp cận k<sub>s</sub> > |D̃|<sub>max</sub> (Eq. 38) không thỏa (mục 5).
3. **Mặt trượt tích phân bị windup sau bước tải lớn.**
   - Trong lúc áp sụt khi tăng tốc 60 kW, mặt trượt s = e + c<sub>v</sub>∫e lệch tới s ≈ −258 V tại t ≈ 1.16 s.
   - Khi s ở xa ngoài lớp biên, luật điều khiển cho ė = −c<sub>v</sub>e + k<sub>s</sub> + D̃. Sai số vì thế nằm quanh e ≈ k<sub>s</sub>/c<sub>v</sub> = 1.2 V trong khi s chỉ hồi về với tốc độ ≈ k<sub>s</sub> = 120 V/s.
   - s quay lại lớp biên ở t ≈ 3.23 s. Trung bình sai số là 0.9–1.6 V trong khoảng 1.5–3.2 s, đỉnh 1.94 V, vừa sát mép dải ±2 V. PI không có "bậc" này: sai số trung bình của nó trong 1.5–3.0 s là −0.10 V.
   - Hiện tượng này giải thích các mẫu DO–SMC xác lập chậm ở mục 4 và trường hợp c<sub>v</sub> = 50 s⁻¹ ở mục 5.
4. **Ứng suất pin không phụ thuộc bộ điều khiển điện áp.** Đỉnh dòng pin (80.4 A), gợn dòng và thời gian phục hồi SC như nhau ở cả ba bộ; tốc độ biến thiên dòng pin lớn nhất chênh nhau dưới 10 % (2202–2433 A/s). Các đại lượng này do I<sub>b,max</sub>, bộ lọc thông thấp τ<sub>b</sub> và L–f<sub>sw</sub> của bộ biến đổi quyết định.
5. **Phục hồi dòng SC sau tăng tốc là "n/a" ở cả ba bộ.** Pin bão hòa ở 80 A trong suốt pha 60 kW nên SC phải gánh phần còn lại liên tục. Đây là hệ quả vật lý của giới hạn dòng. Sau hãm tái sinh, thời gian phục hồi ≈1.15 s, như nhau cho cả ba bộ.
6. **Không vi phạm giới hạn dòng.** Phần vượt 0.41 A trên 80 A là quá độ của vòng dòng trong, nhỏ hơn dung sai 1 %.

## 3. Chu trình đô thị (danh định)

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation (V) | 13.39 | 0.54 | 11.60 |
| RMS voltage error (V) | 1.551 | 0.071 | 1.335 |
| Battery-current peak (A) | 80.5 | 80.5 | 80.5 |
| Battery RMS current (A) | 66.62 | 66.62 | 66.62 |
| Battery Ah throughput (Ah) | 0.9841 | 0.9840 | 0.9841 |
| Final battery SOC (%) | 68.835 | 68.835 | 68.835 |
| Min SC voltage (V) | 237.7 | 237.7 | 237.7 |
| Current-limit violation | No | No | No |

Thứ hạng giống kịch bản quá độ: Robust MPC 0.54 V, DO–SMC 11.60 V, PI 13.39 V. Các đại lượng của pin (đỉnh, RMS, lượng Ah, SOC cuối) và áp SC nhỏ nhất trùng nhau trong phạm vi 0.01 % giữa ba bộ.

## 4. Monte Carlo ghép cặp

**Kịch bản quá độ**

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation (V) mean ± std [min, max] | 47.735 ± 12.243 [41.972, 110.446] | 8.972 ± 21.517 [3.350, 110.557] | 45.147 ± 12.792 [39.317, 110.518] |
| RMS voltage error (V) mean ± std [min, max] | 7.149 ± 3.025 [5.970, 22.557] | 1.483 ± 3.941 [0.516, 21.194] | 6.799 ± 3.010 [5.643, 22.142] |
| Battery-current peak (A) mean ± std [min, max] | 80.550 ± 0.787 [80.338, 84.714] | 80.553 ± 0.805 [80.337, 84.811] | 80.549 ± 0.787 [80.337, 84.713] |
| Settling ±2 V accel. (s) mean ± std [min, max] | 0.189 ± 0.001 [0.186, 0.191] (NaN=2) | 0.161 ± 0.003 [0.154, 0.166] (NaN=2) | 0.365 ± 0.566 [0.178, 2.240] (NaN=2) |
| Failed runs / total | 0/30 | 0/30 | 0/30 |
| Runs with current-limit violation | 1 | 1 | 1 |
| Paired Δ max dev (DO-SMC − PI) mean [95 % CI] (V) |  |  | -2.588 [-2.822, -2.353] |
| Paired Δ max dev (DO-SMC − Robust MPC) mean [95 % CI] (V) |  |  | 36.175 [32.445, 39.905] |

**Chu trình đô thị**

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation (V) mean ± std [min, max] | 13.189 ± 0.772 [12.010, 14.614] | 0.553 ± 0.035 [0.489, 0.609] | 11.459 ± 0.704 [10.369, 12.763] |
| RMS voltage error (V) mean ± std [min, max] | 1.531 ± 0.088 [1.399, 1.690] | 0.071 ± 0.004 [0.064, 0.079] | 1.316 ± 0.084 [1.189, 1.468] |
| Battery-current peak (A) mean ± std [min, max] | 80.423 ± 0.030 [80.366, 80.486] | 80.423 ± 0.030 [80.366, 80.486] | 80.423 ± 0.030 [80.366, 80.486] |
| Failed runs / total | 0/30 | 0/30 | 0/30 |
| Runs with current-limit violation | 0 | 0 | 0 |
| Paired Δ max dev (DO-SMC − PI) mean [95 % CI] (V) |  |  | -1.730 [-1.758, -1.702] |
| Paired Δ max dev (DO-SMC − Robust MPC) mean [95 % CI] (V) |  |  | 10.906 [10.654, 11.158] |

**Nhận xét**

1. **DO–SMC so với PI.** Hiệu ghép cặp nhỏ nhưng có ý nghĩa thống kê rõ: −2.588 V (KTC 95 %: [−2.822, −2.353]) ở kịch bản quá độ và −1.730 V ([−1.758, −1.702]) ở chu trình đô thị.
2. **DO–SMC so với Robust MPC.** Hiệu ghép cặp là +36.2 V (quá độ) và +10.9 V (đô thị), nghiêng về MPC.
3. **Hai mẫu bị giới hạn công suất (mẫu 1 và 25) ảnh hưởng như nhau đến cả ba bộ.**
   - Hệ số tải ≈1.088 đẩy đỉnh tải lên ≈67 kW, sát mức ≈69 kW mà HESS cấp được trong giới hạn dòng.
   - Lệnh dòng tổng bị bão hòa 8–16 % thời gian và độ lệch lớn nhất lên tới 57–110 V với mọi bộ điều khiển.
   - Các giá trị NaN của thời gian xác lập và lần vi phạm giới hạn dòng duy nhất (mẫu 25, đỉnh dòng pin 84.7 A) đến từ hai mẫu này.
   - Đây là giới hạn công suất của hệ, không phải hạn chế của bộ điều khiển nào. Hai mẫu vẫn được giữ trong thống kê.
4. **Các mẫu DO–SMC xác lập chậm.** Ở 3/30 mẫu (0, 3 và 21), DO–SMC cần 1.30–2.24 s để xác lập sau tăng tốc, trong khi PI và MPC xác lập dưới 0.2 s ở mọi mẫu không bị giới hạn công suất. Ở các mẫu này, "bậc" windup của mục 2 (e ≈ k<sub>s</sub>/c<sub>v</sub> cộng dao động tải 1.1 Hz) chạm mép dải ±2 V, nên chỉ xác lập khi s quay về lớp biên.

## 5. Quét tham số (kịch bản quá độ, không nhiễu)

**Hệ số bộ quan sát λ**

| DO-SMC, λ sweep | max \|e\| (V) | RMS e (V) | max \|D~\| (V/s) |
|---|---|---|---|
| λ = 50 | 173.72 | 54.137 | 34964 |
| λ = 100 | 108.77 | 16.735 | 13726 |
| λ = 250 | 43.16 | 6.258 | 4621 |
| λ = 500 | 21.91 | 3.046 | 2415 |
| λ = 1000 | 10.61 | 1.452 | 1995 |

**Hệ số chuyển mạch k<sub>s</sub>** (φ<sub>s</sub> = k<sub>s</sub>/240, nên độ dốc tín hiệu nhỏ trong lớp biên không đổi)

| DO-SMC, ks sweep | max \|e\| (V) | RMS e (V) | max \|D~\| (V/s) | Eq.(38) ks>\|D~\|max |
|---|---|---|---|---|
| ks = 120, φ = 0.500 | 43.16 | 6.258 | 4621 | no |
| ks = 500, φ = 2.083 | 39.73 | 5.707 | 4658 | no |
| ks = 1000, φ = 4.167 | 35.22 | 5.021 | 4708 | no |
| ks = 2000, φ = 8.333 | 26.22 | 3.555 | 4814 | no |
| ks = 5000, φ = 20.833 | 3.45 | 0.541 | 4955 | yes |

**Hệ số mặt trượt c<sub>v</sub>** (hệ số PI thay đổi theo c<sub>v</sub> để hai bộ giữ cùng cực)

| cv (1/s) | PI max\|e\| (V) | DO-SMC max\|e\| (V) | PI settle accel (s) | DO-SMC settle accel (s) |
|---|---|---|---|---|
| cv = 50 | 91.38 | 81.86 | 0.207 | 2.260 |
| cv = 100 | 45.94 | 43.16 | 0.189 | 0.180 |
| cv = 200 | 24.49 | 23.00 | 0.175 | 0.169 |
| cv = 400 | 12.64 | 11.86 | 0.160 | 0.156 |

**Nhận xét**

1. **λ.** Tăng λ làm giảm |D̃|<sub>max</sub>, đại lượng được Eq. 17 chặn trên bởi ρ<sub>D</sub>/λ: từ 35.0 kV/s ở λ = 50 xuống 2.0 kV/s ở λ = 1000. Với λ ≥ 250, độ lệch giảm gần tỉ lệ với 1/λ: 43.16 V ở λ = 250, 21.91 V ở 500 và 10.61 V ở 1000.
2. **k<sub>s</sub>.** Điều kiện tiếp cận k<sub>s</sub> > |D̃|<sub>max</sub> chỉ thỏa ở k<sub>s</sub> = 5000 V/s. Khi đó độ lệch giảm còn 3.45 V, tương đương Robust MPC (3.62 V trong cùng điều kiện không nhiễu, `table8`). Như vậy khi Eq. 38 thỏa, DO–SMC đạt chất lượng đúng như phân tích dự đoán; với k<sub>s</sub> danh định 120 V/s, điều kiện này không thỏa trong mô phỏng. Trường hợp k<sub>s</sub> = 5000 V/s mới là một lần chạy không nhiễu ở kịch bản quá độ, chưa qua Monte Carlo.
3. **c<sub>v</sub>.** Với c<sub>v</sub> = 50 s⁻¹, DO–SMC xác lập chậm (2.26 s). "Bậc" e ≈ k<sub>s</sub>/c<sub>v</sub> = 2.4 V nằm ngoài dải ±2 V, nên sai số chỉ xác lập khi mặt trượt bị windup quay về lớp biên (mục 2). Với c<sub>v</sub> ≥ 100 s⁻¹, "bậc" này nằm trong dải.

## 6. Biến thể phân bổ dòng

| Allocation | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| paper_literal_eq24_27 | FAILED(bus out of range), max\|e\|=199.59 V | FAILED(bus out of range), max\|e\|=199.54 V | FAILED(bus out of range), max\|e\|=199.49 V |
| redistribute | ok, max\|e\|=45.94 V | ok, max\|e\|=3.62 V | ok, max\|e\|=43.16 V |

- **`paper_literal_eq24_27` (`alloc_mode: 0`):** cài Eqs. 24–27 đúng như viết, với i<sub>sc</sub><sup>&#42;</sup> = i<sub>HESS</sub><sup>&#42;</sup> − i<sub>b</sub><sup>&#42;</sup> lấy từ tham chiếu pin chưa bão hòa.
  - Khi pin bão hòa ở 80 A, phần tham chiếu pin vượt giới hạn không được nguồn nào cấp.
  - Bus DC sập ở ≈1.39 s với cả ba bộ điều khiển.
- **`redistribute` (`alloc_mode: 1`, mặc định):** sau khi bão hòa, phần thiếu được chuyển sang nguồn còn dư. Mọi kết quả khác dùng biến thể này.

## 7. Mô hình đóng-cắt PWM và gợn dòng

Trung vị gợn dòng cuộn cảm đỉnh-đỉnh trong mỗi chu kỳ đóng-cắt (`data/processed/switched_metrics.json`):

| Cửa sổ | Gợn dòng pin (A), PI / MPC / DO–SMC | Gợn dòng SC (A), PI / MPC / DO–SMC |
|---|---|---|
| Nghỉ, 0.3–0.9 s | 2.50 / 2.50 / 2.50 | 4.63 / 4.75 / 4.75 |
| Kéo tải, 2.0–3.5 s | 2.62 / 2.62 / 2.62 | 4.76 / 4.76 / 4.76 |
| Hãm tái sinh, 4.7–5.3 s | 2.37 / 2.37 / 2.37 | 4.70 / 4.70 / 4.70 |

Gợn dòng do L, f<sub>sw</sub>, điện áp nguồn và tỉ số điều chế quyết định. Nó gần như không phụ thuộc bộ điều khiển điện áp vòng ngoài và khớp với giá trị giải tích v·d·T<sub>s</sub>/L (mục 10). Mô hình trung bình và mô hình đóng-cắt cũng cho cùng độ lệch lớn nhất với DO–SMC: 43.21 V và 43.22 V.

## 8. Thời gian tính

Trung vị thời gian của một lần cập nhật đầy đủ bộ điều khiển (vòng ngoài, phân bổ, vòng dòng trong). Mỗi số là trung vị của 7 lần lặp, mỗi lần 200 000 lần cập nhật trong vòng lặp biên dịch trên CPU Xeon 2.1 GHz (`data/processed/timing.json`):

| Bộ điều khiển | Trung vị (µs) | Nhỏ nhất–lớn nhất (µs) | Tỉ lệ lần cập nhật có QP kích hoạt |
|---|---:|---:|---:|
| PI | 0.196 | 0.187–0.228 | – |
| Robust MPC | 0.696 | 0.649–0.843 | 1.5 % |
| DO–SMC | 0.175 | 0.169–0.183 | – |
| Robust MPC, ép ràng buộc kích hoạt | 5.577 | 5.419–5.959 | 93.6 % |

- **Ràng buộc QP không lần nào kích hoạt trong các lần chạy danh định** (`qp_active_frac` = 0 ở mọi lần chạy danh định). Khi đó MPC làm việc như "bù D̂ + LQR", và chi phí chủ yếu là bước giải không ràng buộc.
- **Chi phí tính toán thêm của MPC chỉ xuất hiện khi ràng buộc kích hoạt:** 5.6 µs so với 0.17 µs của DO–SMC.
- **Đây là chỉ báo tương đối** cho mã biên dịch trên CPU máy chủ, không phải thời gian chạy trên vi điều khiển hay DSP.

## 9. Hội tụ theo bước tích phân

| plant step | max\|e\| PI | max\|e\| Robust MPC | max\|e\| DO-SMC | ib_pk PI | ib_pk Robust MPC | ib_pk DO-SMC |
|---|---|---|---|---|---|---|
| n_sub=10 (h=5.00 us) | 45.9431 | 3.6151 | 43.1644 | 80.1198 | 80.1194 | 80.1197 |
| n_sub=20 (h=2.50 us) | 45.9431 | 3.5792 | 43.1644 | 80.1198 | 80.1194 | 80.1197 |
| n_sub=40 (h=1.25 us) | 45.9431 | 3.6186 | 43.1644 | 80.1198 | 80.1194 | 80.1197 |

Giảm bước tích phân plant hai lần liên tiếp (5 → 1.25 µs) làm độ lệch lớn nhất thay đổi dưới 0.1 %.

## 10. Kiểm chứng

`python tests/verify.py` → [`results/verification.json`](../results/verification.json):

| # | Kiểm tra | Kết quả |
|---|---|---|
| 1 | Bảng chỉ số tham số nhất quán giữa Python và kernel numba | đạt |
| 2 | NDO (Eqs. 13–14) tách riêng, nhiễu hằng | sai số cuối 1.2·10⁻⁸, hội tụ về 0 |
| 3 | NDO tách riêng, nhiễu dốc ρ = 5·10⁴ V/s² | sai số xác lập 200.0 V/s = ρ/λ |
| 4–6 | Các hàm chỉ tiêu trên tín hiệu tính tay được | xác lập 0.1610 s (đúng 0.1609), phục hồi 0.4606 s (0.4605), tốc độ biến thiên 500.0 A/s (500) |
| 7 | MPC không ràng buộc ≡ LQR, bước điều khiển đầu | sai lệch tương đối 7.3·10⁻¹⁴; cực −240, −100 s⁻¹ |
| 8 | Tính tất định và reset bộ điều khiển giữa các lần chạy | tín hiệu trùng khớp |
| 9 | Cân bằng năng lượng, mô hình trung bình | sai số tương đối 1.1·10⁻¹⁴ |
| 10 | Cân bằng năng lượng, mô hình đóng-cắt PWM | sai số tương đối 6.0·10⁻¹⁴ |
| 11 | Gợn dòng PWM so với công thức giải tích v·d·T<sub>s</sub>/L (cửa sổ nghỉ) | pin 2.500 so với 2.499 A; SC 4.750 so với 4.688 A |
| 12 | Mô hình trung bình so với mô hình đóng-cắt, độ lệch lớn nhất | 43.21 so với 43.22 V |
| 13 | Bước tích phân 5 µs so với 1.25 µs | thay đổi tương đối 9.7·10⁻⁴ |
| 14 | Chặn trên của bộ quan sát (Eq. 17) trong vòng kín | \|D̃\|<sub>max</sub> = 4.62 kV/s ≤ ρ<sub>D</sub>/λ = 10.7 kV/s |
| 15 | *Thông tin:* Eq. 38 với k<sub>s</sub> = 120 V/s | không thỏa (\|D̃\|<sub>max</sub> = 4.62 kV/s); chỉ báo cáo, không đánh giá đạt/không đạt |
| 16 | Trạng thái xác lập trước sự kiện đầu tiên | \|e\| lớn nhất = 0.0016 V |

## 11. Giả thiết và giới hạn

- **Tham số giả định.** Các tham số bài báo không cho được ghi `ASSUMED` trong [`configs/nominal.yaml`](../configs/nominal.yaml). Quan trọng nhất là c<sub>v</sub> = 100 s⁻¹, τ<sub>b</sub> = 0.2 s và cấu hình MPC. Kết luận định lượng phụ thuộc vào các lựa chọn này; ảnh hưởng của c<sub>v</sub>, λ, k<sub>s</sub> đã được lượng hóa bằng các lần quét.
- **Profile tải gần đúng.** Profile được dựng lại bằng mắt từ hình trong bài báo ([`src/hess/scenarios.py`](../src/hess/scenarios.py)); nên thay bằng dữ liệu chu trình lái đo thực nếu có.
- **Chỉ là mô phỏng offline:** không có HIL, không mô hình dead-time, tổn hao chuyển mạch, nhiệt hay lão hóa. Mô hình đóng-cắt có độ phân giải tỉ số điều chế 0.5 % (lưới 0.25 µs).
- **Một trong nhiều cách thiết kế MPC.** Robust MPC ở đây (offset-free, siết ràng buộc theo Chisci, Rossiter & Zappa, 2001) là một cách hợp lý; các cách thiết kế MPC khác có thể cho kết quả khác.
