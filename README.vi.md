# DO–SMC cho hệ lưu trữ năng lượng lai pin – siêu tụ

**Mô phỏng Python và so sánh bộ điều khiển trượt dựa trên bộ quan sát nhiễu phi tuyến (DO–SMC) cho điện áp bus DC của hệ lưu trữ năng lượng lai (HESS) trên xe điện, đối chiếu với PI và Robust MPC.**

[![verify](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB)
![numba](https://img.shields.io/badge/accelerated%20with-numba-00A3E0)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[English](README.md) · **Tiếng Việt**

Kho mã này chứa mã mô phỏng cho bài báo *Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty* (V. T. Ha, V. D. Minh, N. V. Hai, N. M. Huy — Trường Đại học Giao thông Vận tải, Hà Nội), chuẩn bị cho hội nghị GTSD 2026.

Mã mô phỏng một bus DC 400 V được cấp bởi pin Li-ion và siêu tụ (SC) qua hai bộ biến đổi boost hai chiều. Ba bộ điều khiển điện áp bus DC được so sánh trên **cùng plant, cùng phân bổ dòng, cùng giới hạn dòng, cùng profile tải và cùng nhiễu đo**:

| Bộ điều khiển | Ý tưởng |
|---|---|
| **DO–SMC** | Bộ quan sát nhiễu phi tuyến (NDO) + điều khiển trượt với mặt trượt tích phân, phương pháp được nghiên cứu trong bài báo |
| **PI** | Được chỉnh để có *cùng cực tín hiệu nhỏ* với DO–SMC, nên khác biệt duy nhất là bộ quan sát |
| **Robust MPC** | MPC offset-free, siết ràng buộc, dùng *cùng* ước lượng nhiễu với DO–SMC |

> [!NOTE]
> Mọi số liệu và hình ở đây do chính mã này tạo ra. Đây không phải bảng hay hình của bài báo: profile tải được dựng lại gần đúng từ hình trong bài, và các tham số bài báo không cho được giả định và ghi rõ (xem [Tham số và giả thiết](#tham-số-và-giả-thiết)).

<p align="center">
  <img src="results/figures/fig03_vdc_transient.png" alt="Điện áp bus DC của ba bộ điều khiển khi tăng tốc và hãm tái sinh" width="100%">
  <br>
  <sub><b>Điện áp bus DC khi tăng tốc 60 kW (t ≈ 1.1 s) và hãm tái sinh −30 kW (t ≈ 4.05 s)</b>: plant danh định, có nhiễu đo, seed 1. Bên phải: phóng to.</sub>
</p>

## Điểm nổi bật

- **Bộ mô phỏng biên dịch, chạy nhanh.** Kernel numba chạy mô hình trung bình (RK4, bước 5 µs) cho kịch bản 6 s trong chưa đến 1 s. Mô hình đóng-cắt PWM 20 kHz (bước 0.25 µs) được dùng để đo gợn dòng.
- **So sánh công bằng.** Cả ba bộ điều khiển dùng chung plant, phân bổ dòng pin/SC, giới hạn dòng, anti-windup, chu kỳ lấy mẫu 50 µs, trễ tính toán một mẫu và nhiễu đo.
- **Thống kê, không chỉ một lần chạy.** Monte Carlo ghép cặp (180 lần chạy) phủ sai lệch plant và tải ±10–50 %, có khoảng tin cậy 95 %.
- **Phân tích độ nhạy.** Quét hệ số bộ quan sát λ, hệ số chuyển mạch k<sub>s</sub>, hệ số mặt trượt c<sub>v</sub>, biến thể phân bổ dòng và bước tích phân.
- **Có kiểm chứng.** 16 kiểm tra tự động, gồm cân bằng năng lượng chính xác tới 10⁻¹⁴, gợn dòng PWM so với công thức giải tích, MPC không ràng buộc ≡ LQR, chặn trên sai số bộ quan sát và tính tất định.
- **Truy vết được.** Mọi bảng và hình được tạo lại từ dữ liệu chạy đã lưu bằng một lệnh. Mỗi lần chạy thô ghi lại seed, toàn bộ vector tham số và mã băm của code.

## Kết quả chính

**Kịch bản quá độ** (plant danh định, có nhiễu đo, seed 1; bảng đầy đủ: [`results/tables/table2_simulated_transient.md`](results/tables/table2_simulated_transient.md)):

| Chỉ tiêu | PI | Robust MPC | DO–SMC |
|---|---:|---:|---:|
| Độ lệch áp bus DC lớn nhất (V) | 45.99 | **3.73** | 43.21 |
| Thời gian xác lập ±2 V sau tăng tốc (s) | 0.189 | **0.161** | 0.179 |
| Sai số áp RMS (V) | 6.609 | **0.575** | 6.258 |
| Đỉnh dòng pin (A) | 80.4 | 80.4 | 80.4 |
| Gợn dòng pin đỉnh-đỉnh, mô hình PWM (A) | 2.62 | 2.62 | 2.62 |
| Thời gian một lần cập nhật bộ điều khiển, trung vị (µs) | 0.196 | 0.696 | **0.175** |

**Chu trình đô thị, Monte Carlo** (30 mẫu ghép cặp; độ lệch lớn nhất, trung bình ± độ lệch chuẩn): PI 13.189 ± 0.772 V · Robust MPC 0.553 ± 0.035 V · DO–SMC 11.459 ± 0.704 V.

**Mô phỏng cho thấy gì**

1. **Bộ quan sát có ích, nhưng mức cải thiện nhỏ.** PI và DO–SMC có cùng cực tín hiệu nhỏ, nên khác biệt đến từ NDO. NDO giảm độ lệch lớn nhất 2.59 V ở kịch bản quá độ (KTC 95 % ghép cặp: [−2.82, −2.35] V) và 1.73 V ở chu trình đô thị ([−1.76, −1.70] V).
2. **Với hệ số danh định, số hạng chuyển mạch là nút thắt.** k<sub>s</sub> = 120 V/s giới hạn phần hiệu chỉnh trượt ở C<sub>dc</sub>·k<sub>s</sub> ≈ 0.26 A. Trong khi đó sai số bộ quan sát đạt |D̃|<sub>max</sub> ≈ 4.6–5.1 kV/s tại các bước tải, nên điều kiện tiếp cận k<sub>s</sub> > |D̃|<sub>max</sub> (Eq. 38 của bài báo) không thỏa. Ngoài lớp biên, DO–SMC chỉ còn dựa vào D̂ và c<sub>v</sub>·e. Robust MPC có cùng ước lượng và cùng cực nhưng phản hồi tuyến tính không bị chặn, nên tốt hơn một bậc độ lớn (3.73 V so với 43.21 V).
3. **Thỏa điều kiện tiếp cận thì khoảng cách biến mất.** Tăng k<sub>s</sub> lên 5000 V/s thì Eq. 38 thỏa (φ<sub>s</sub> được tăng theo để giữ k<sub>s</sub>/φ<sub>s</sub> = 240 s⁻¹). Khi đó độ lệch lớn nhất giảm từ 43.16 V xuống 3.45 V, tương đương Robust MPC (3.62 V trong cùng điều kiện không nhiễu), với thời gian cập nhật chỉ khoảng một phần tư. Đây là một lần chạy không nhiễu ở kịch bản quá độ ([`table6`](results/tables/table6_sweep_ks.md)).
4. **Ứng suất pin do khâu phân bổ quyết định, không do bộ điều khiển điện áp.** Đỉnh dòng pin, gợn dòng, dòng RMS, SOC và lượng Ah qua pin như nhau ở cả ba bộ (sai khác dưới 0.01 %). Chúng do I<sub>b,max</sub> = 80 A, hằng số thời gian lọc thông thấp τ<sub>b</sub> và L–f<sub>sw</sub> của bộ biến đổi quyết định.
5. **Ràng buộc của MPC không lần nào kích hoạt trong các lần chạy danh định**, nên MPC làm việc như "NDO + LQR". Khi ràng buộc kích hoạt, một lần cập nhật mất 5.58 µs, so với 0.175 µs của DO–SMC.

Báo cáo đầy đủ, gồm mọi bảng, các mẫu Monte Carlo bất thường và thảo luận về các lần quét, ở [`docs/REPORT.vi.md`](docs/REPORT.vi.md).

## Hình

<table>
<tr>
<td width="50%"><img src="results/figures/fig02_load_transient.png" alt="Profile tải quá độ"><br><sub>Tải quá độ: 0 → 60 kW (tăng tốc), −30 kW (hãm tái sinh), 8 kW.</sub></td>
<td width="50%"><img src="results/figures/fig06_disturbance_estimate.png" alt="Nhiễu và ước lượng của NDO"><br><sub>Nhiễu tổng hợp D và ước lượng D̂ của NDO (lần chạy DO–SMC). Sai số D̃ tăng vọt tại các bước tải.</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig04_ib_transient.png" alt="Dòng pin"><br><sub>Dòng pin chạm giới hạn 80 A như nhau với cả ba bộ điều khiển.</sub></td>
<td><img src="results/figures/fig05_isc_transient.png" alt="Dòng siêu tụ"><br><sub>Siêu tụ cấp phần công suất quá độ còn lại.</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig12_sweep_ks_condition.png" alt="Hệ số chuyển mạch và sai số bộ quan sát"><br><sub>Quét k<sub>s</sub>: điều kiện k<sub>s</sub> > |D̃|<sub>max</sub> chỉ thỏa ở 5000 V/s.</sub></td>
<td><img src="results/figures/fig13_sweep_ks_maxdev.png" alt="Độ lệch lớn nhất theo hệ số chuyển mạch"><br><sub>Độ lệch áp bus DC lớn nhất theo k<sub>s</sub> (φ<sub>s</sub> = k<sub>s</sub>/240).</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig10_mc_maxdev_transient.png" alt="Monte Carlo, kịch bản quá độ"><br><sub>Monte Carlo, kịch bản quá độ (30 mẫu ghép cặp). Hai mẫu bị giới hạn công suất có độ lệch 57–110 V với mọi bộ điều khiển.</sub></td>
<td><img src="results/figures/fig10_mc_maxdev_urban.png" alt="Monte Carlo, chu trình đô thị"><br><sub>Monte Carlo, chu trình đô thị (30 mẫu ghép cặp).</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig07_load_urban.png" alt="Tải chu trình đô thị"><br><sub>Tải chu trình đô thị 60 s.</sub></td>
<td><img src="results/figures/fig08_soc_urban.png" alt="SOC pin và siêu tụ"><br><sub>SOC của pin và siêu tụ trong chu trình đô thị.</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig11_sweep_lambda.png" alt="Quét hệ số bộ quan sát"><br><sub>Quét λ: độ lệch lớn nhất giảm từ 174 V (λ = 50) xuống 10.6 V (λ = 1000).</sub></td>
<td><img src="results/figures/fig09_vdc_urban.png" alt="Điện áp bus DC, chu trình đô thị"><br><sub>Điện áp bus DC trong chu trình đô thị, kèm hình phóng to.</sub></td>
</tr>
</table>

Mọi hình cũng được lưu dạng PDF vector trong [`results/figures/`](results/figures).

## Mô hình và bộ điều khiển

```mermaid
flowchart TB
    subgraph CTRL["Bộ điều khiển số: Ts = 50 µs, trễ một mẫu"]
        OUTER["Vòng ngoài điện áp bus DC<br/>PI · DO–SMC + NDO · Robust MPC + NDO"]
        ALLOC["Phân bổ dòng pin / SC<br/>lọc thông thấp τ_b cho pin, phần còn lại cho SC<br/>giới hạn dòng + phân bổ lại phần thiếu"]
        IB["Vòng dòng pin<br/>PI + bù thuận điện áp"]
        IS["Vòng dòng SC<br/>PI + bù thuận điện áp"]
    end
    subgraph PLANT["Plant HESS: mô hình trung bình hoặc đóng-cắt PWM 20 kHz"]
        BB["Pin Li-ion<br/>+ nhánh boost hai chiều"]
        SB["Siêu tụ<br/>+ nhánh boost hai chiều"]
        BUS["Bus DC C_dc<br/>tham chiếu 400 V"]
        LOAD["Tải kéo P_L(t)<br/>công suất hằng"]
    end
    OUTER -->|"lệnh dòng tổng u"| ALLOC
    ALLOC -->|"tham chiếu i_b"| IB
    ALLOC -->|"tham chiếu i_sc"| IS
    IB -->|"duty d_b"| BB
    IS -->|"duty d_sc"| SB
    BB --> BUS
    SB --> BUS
    LOAD --> BUS
    BUS -.->|"đo v_dc, i_b, i_sc, v_b, v_sc + nhiễu"| OUTER
```

**Plant.** Hai nhánh boost hai chiều (mô hình trung bình) cấp cho bus DC, bus cấp cho tải kéo công suất hằng. Ở mô hình đóng-cắt, tỉ số điều chế d được thay bằng trạng thái khóa lấy từ sóng mang tam giác 20 kHz.

```math
\begin{aligned}
L_b\,\dot i_b &= v_b - r_b\, i_b - (1-d_b)\,v_{dc}, &\qquad v_b &= \mathrm{OCV}(\mathrm{SOC}) - R_0\, i_b \\
L_{sc}\,\dot i_{sc} &= v_{sc} - r_{sc}\, i_{sc} - (1-d_{sc})\,v_{dc}, &\qquad v_{sc} &= v_C - R_{esr}\, i_{sc} \\
C_{dc}\,\dot v_{dc} &= (1-d_b)\, i_b + (1-d_{sc})\, i_{sc} - P_L(t)/v_{dc} & & \\
C_{sc}\,\dot v_C &= -i_{sc}, &\qquad \dot{\mathrm{SOC}} &= -\eta_b\, i_b/(3600\,Q_b)
\end{aligned}
```

**Mô hình thiết kế vòng ngoài.** Tín hiệu điều khiển u là dòng tổng HESS bơm vào bus (Eq. 10 của bài báo với f = 0, g = 1/C<sub>dc</sub>). D gom dòng tải không đo, sai số bám của vòng dòng trong và sai lệch tham số, đơn vị V/s:

```math
\dot e_v = \frac{u}{C_{dc}} + D(t), \qquad e_v = v_{dc} - v_{dc}^{*}
```

**DO–SMC** kết hợp bộ quan sát nhiễu phi tuyến (Eqs. 13–14) với mặt trượt tích phân và luật điều khiển (Eqs. 18, 20):

```math
\hat D = z + \lambda e_v, \qquad \dot z = -\lambda z - \lambda\left(\frac{u}{C_{dc}} + \lambda e_v\right)
```

```math
s = e_v + c_v \int_0^t e_v\, d\tau, \qquad
u = C_{dc}\left(-\hat D - c_v e_v - k_s\, \mathrm{sat}\!\left(\frac{s}{\phi_s}\right)\right)
```

suy ra

```math
\dot s = -k_s\,\mathrm{sat}(s/\phi_s) + \tilde D, \qquad \dot{\tilde D} = \dot D - \lambda \tilde D, \qquad \tilde D = D - \hat D .
```

**Các bộ so sánh**

- **PI:** u = −C<sub>dc</sub>(k<sub>p</sub> e<sub>v</sub> + k<sub>i</sub> ∫e<sub>v</sub>), với k<sub>p</sub> = c<sub>v</sub> + k<sub>s</sub>/φ<sub>s</sub> và k<sub>i</sub> = c<sub>v</sub> k<sub>s</sub>/φ<sub>s</sub>. Cực vòng kín là {−c<sub>v</sub>, −k<sub>s</sub>/φ<sub>s</sub>} = {−100, −240} s⁻¹, trùng với DO–SMC trong lớp biên.
- **Robust MPC:** mô hình rời rạc e<sub>k+1</sub> = e<sub>k</sub> + T<sub>s</sub>δ<sub>k</sub>, ξ<sub>k+1</sub> = ξ<sub>k</sub> + T<sub>s</sub>e<sub>k</sub> với δ = u/C<sub>dc</sub> + D̂. D̂ được giữ hằng trên tầm dự báo, nên MPC là offset-free.
  - Tầm dự báo N = 20. Trọng số được chọn để MPC không ràng buộc trùng LQR có cực {−100, −240} s⁻¹; chi phí cuối lấy từ DARE.
  - Ràng buộc được siết theo từng bước dự báo với giả thiết |D̃| ≤ 2000 V/s (Chisci và cộng sự, 2001).
  - QP dạng hộp được giải bằng phương pháp tập tích cực primal–dual (Hintermüller và cộng sự, 2002).

**Dùng chung cho cả ba bộ:** anti-windup tích phân có điều kiện và giới hạn dòng tổng tính từ điện áp nguồn đo được.

**Phân bổ dòng pin/SC** (Eqs. 23–27, dạng công suất). Bộ lọc thông thấp giao phần chậm của P<sup>&#42;</sup> = v<sub>dc</sub>·u cho pin, phần còn lại cho SC. Khi một nguồn bão hòa, phần thiếu được chuyển sang nguồn kia:

```math
\tau_b \dot P_{lp} + P_{lp} = P^{*},\qquad
P_{sc} = \mathrm{sat}_{sc}\!\left(P^{*} - \mathrm{sat}_{b}(P_{lp})\right),\qquad
P_{b} = \mathrm{sat}_{b}\!\left(P^{*} - P_{sc}\right)
```

Giới hạn của pin là ±v<sub>b</sub>I<sub>b,max</sub>. Giới hạn của SC là ±v<sub>sc</sub>I<sub>sc,max</sub> trong cửa sổ điện áp 150–300 V. Nếu bỏ bước phân bổ lại (`alloc_mode: 0`, tức i<sub>sc</sub><sup>&#42;</sup> = i<sub>HESS</sub><sup>&#42;</sup> − i<sub>b</sub><sup>&#42;</sup> tính từ tham chiếu pin chưa bão hòa), bus sập ở ≈1.39 s trong kịch bản quá độ với cả ba bộ điều khiển ([`table8`](results/tables/table8_allocation_ablation.md)).

**Vòng dòng trong.** Vòng PI dòng có bù thuận điện áp, băng thông 800 Hz, tỉ số điều chế giới hạn trong [0, 0.95].

**Phương pháp số.** RK4 bước cố định 5 µs (mô hình trung bình) hoặc 0.25 µs (mô hình đóng-cắt). Giảm bước từ 5 µs xuống 1.25 µs làm kết quả thay đổi dưới 0.1 % ([`table9`](results/tables/table9_timestep_convergence.md)).

**Kịch bản**

- **Quá độ (6 s):** 0 → 60 kW ở ≈1.1 s, −30 kW ở ≈4.05 s, 8 kW ở ≈5.45 s, kèm dao động ±3 % ở 1.1 Hz.
- **Đô thị (60 s):** mười hai bước tải trong khoảng −32 đến +52 kW.
- Cả hai profile tải được dựng lại gần đúng từ hình trong bài báo ([`scenarios.py`](src/hess/scenarios.py)).

**Monte Carlo.** 30 mẫu × 3 bộ điều khiển × 2 kịch bản = 180 lần chạy. Cả ba bộ điều khiển dùng chung từng mẫu (thiết kế ghép cặp). Plant *thật* bị nhiễu loạn đều: C<sub>dc</sub> ±20 %, L ±10 %, r ±50 %, R<sub>0</sub> ±30 %, ESR ±30 %, tải ±10 %. Cả ba bộ cũng nhận cùng chuỗi nhiễu đo và giữ nguyên giá trị thiết kế danh định.

## Chạy lại

```bash
git clone https://github.com/DucMinhVu09/hess-do-smc.git
cd hess-do-smc
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python tests/verify.py                 # 16 kiểm tra -> results/verification.json (lần đầu có biên dịch numba)
python scripts/run_all.py nominal      # các lần chạy danh định quá độ + đô thị -> data/raw/nominal (~30 s)
python scripts/run_all.py report       # mọi bảng + hình từ dữ liệu đã lưu (vài giây)
python scripts/run_all.py all          # chạy lại toàn bộ từ đầu (~10 phút trên 2 lõi)
```

| Bước | Nội dung | Kết quả |
|---|---|---|
| `nominal` | Chạy quá độ 6 s + đô thị 60 s, 3 bộ điều khiển, seed 1 | `data/raw/nominal/`, `data/processed/nominal_metrics.json` |
| `sweeps` | Quét λ, k<sub>s</sub>, c<sub>v</sub>, biến thể phân bổ, bước tích phân (không nhiễu) | `data/processed/sweeps_metrics.json` |
| `switched` | Mô hình PWM 20 kHz ở kịch bản quá độ (gợn dòng) | `data/raw/switched/`, `data/processed/switched_metrics.json` |
| `timing` | Thời gian một lần cập nhật bộ điều khiển (vòng lặp biên dịch) | `data/processed/timing.json` |
| `montecarlo` | 180 lần chạy ghép cặp, số tiến trình đặt bằng `--nproc` | `data/raw/mc_*/`, `data/processed/montecarlo_metrics.json` |
| `report` | Chỉ tạo bảng và hình (không mô phỏng) | `results/tables/`, `results/figures/` |

Toàn bộ pipeline chạy hết 564 s trên CPU Xeon 2 lõi 2.1 GHz, trong đó Monte Carlo chiếm 443 s.

Dữ liệu thô dạng chuỗi thời gian (~240 MB) không lưu trong git. `report` tạo lại mọi bảng và các hình Monte Carlo/quét tham số từ `data/processed/`. Các hình chuỗi thời gian cần `data/raw/nominal/`: chạy `nominal` (khoảng 30 s) hoặc giải nén gói dữ liệu thô ở trang Releases ([`data/README.md`](data/README.md)).

## Cấu trúc thư mục

```
configs/nominal.yaml      mọi tham số kèm đơn vị và nguồn (PAPER-T1 / ASSUMED)
src/hess/
  params.py               vector tham số dùng chung giữa Python và numba
  kernel.py               plant (trung bình + đóng-cắt PWM), RK4, bộ điều khiển số, bộ giải QP hộp
  design.py               thiết kế Robust MPC: trọng số, ma trận condensed, siết ràng buộc
  scenarios.py            profile tải (quá độ, đô thị)
  sim.py                  hàm chạy: gọi kernel, lưu dữ liệu thô + metadata
  metrics.py              chỉ tiêu chất lượng (định nghĩa, đơn vị, cửa sổ)
  timing.py               đo thời gian cập nhật bộ điều khiển
  plots.py                hình kiểu IEEE (PDF vector + PNG 300 dpi)
scripts/run_all.py        pipeline dòng lệnh (nominal | sweeps | switched | timing | montecarlo | report | all)
tests/verify.py           16 kiểm tra vật lý / số học / tái lập
data/processed/           chỉ tiêu tổng hợp (JSON), nguồn của mọi bảng
data/raw/                 chuỗi thời gian thô (không đưa vào git; xem data/README.md)
results/tables/           Bảng 2–9 (Markdown + CSV)
results/figures/          Hình 2–13 (PDF + PNG)
docs/REPORT.vi.md         báo cáo mô phỏng đầy đủ (tiếng Anh: docs/REPORT.md)
```

## Tham số và giả thiết

Các giá trị lấy từ Table 1 của bài báo được gắn nhãn `PAPER-T1` trong [`configs/nominal.yaml`](configs/nominal.yaml). Các giá trị còn lại được gắn nhãn `ASSUMED`.

| Tham số | Giá trị | Nguồn |
|---|---|---|
| Điện áp tham chiếu / tụ bus DC | 400 V / 2.2 mF | Table 1 |
| Điện áp danh định / dung lượng pin | 300 V / 40 Ah | Table 1 |
| Điện dung / cửa sổ điện áp SC | 120 F / 150–300 V | Table 1 |
| Giới hạn dòng I<sub>b,max</sub> / I<sub>sc,max</sub> | 80 A / 180 A | Table 1 |
| Điện cảm L<sub>b</sub> / L<sub>sc</sub> | 1.5 mH / 1.0 mH | Table 1 |
| Hệ số bộ quan sát λ | 250 s⁻¹ | Table 1 |
| Hệ số chuyển mạch k<sub>s</sub> / bề dày lớp biên φ<sub>s</sub> | 120 V/s / 0.5 V | Table 1 |
| Hệ số mặt trượt c<sub>v</sub> | 100 s⁻¹ | giả định (quét 50–400) |
| Hằng số thời gian lọc thông thấp của pin τ<sub>b</sub> | 0.2 s | giả định |
| Điện trở nhánh r<sub>b</sub> / r<sub>sc</sub> | 30 mΩ / 20 mΩ | giả định |
| R<sub>0</sub> của pin / ESR của SC | 80 mΩ / 10 mΩ | giả định |
| OCV(SOC) | 300 V + 25 V·(SOC − 0.7) | giả định |
| SOC ban đầu / điện áp SC ban đầu | 0.7 / 250 V | giả định |
| Băng thông vòng dòng trong / giới hạn tỉ số điều chế | 800 Hz / [0, 0.95] | giả định |
| Tần số lấy mẫu = tần số PWM, trễ tính toán | 20 kHz, 1 mẫu | giả định |
| Nhiễu đo σ<sub>v</sub> / σ<sub>i</sub> | 0.2 V / 0.2 A | giả định |
| Tầm dự báo MPC / chặn trên giả định của \|D̃\| | 20 / 2000 V/s | giả định |

## Kiểm chứng

`python tests/verify.py` chạy 16 kiểm tra và ghi [`results/verification.json`](results/verification.json). Cả 16 kiểm tra đều đạt.

| Kiểm tra | Kết quả |
|---|---|
| NDO (Eqs. 13–14) tách riêng, nhiễu hằng | sai số → 1.2·10⁻⁸ (hội tụ về 0) |
| NDO tách riêng, nhiễu dốc ρ | sai số xác lập 200.0 = ρ/λ |
| Cân bằng năng lượng, mô hình trung bình / đóng-cắt | sai số tương đối 1.1·10⁻¹⁴ / 6.0·10⁻¹⁴ |
| Gợn dòng PWM so với công thức giải tích v·d·T<sub>s</sub>/L | pin 2.500 so với 2.499 A · SC 4.750 so với 4.688 A |
| Mô hình trung bình so với đóng-cắt, độ lệch lớn nhất | 43.21 so với 43.22 V |
| Bước tích phân 5 µs so với 1.25 µs | thay đổi < 0.1 % |
| MPC không ràng buộc ≡ LQR | sai lệch tương đối 7·10⁻¹⁴; cực −240, −100 s⁻¹ |
| Chặn trên của bộ quan sát (Eq. 17) trong vòng kín | \|D̃\|<sub>max</sub> = 4.62 kV/s ≤ ρ/λ = 10.7 kV/s |
| Tính tất định và reset bộ điều khiển | tín hiệu trùng khớp với cùng seed |
| Các hàm chỉ tiêu trên tín hiệu tính tay được | thời gian xác lập, phục hồi, tốc độ biến thiên khớp giá trị giải tích |
| Trạng thái xác lập khi nghỉ, bảng chỉ số tham số | \|e\| < 0.002 V · nhất quán |
| *Thông tin:* Eq. 38 với k<sub>s</sub> = 120 V/s | không thỏa (\|D̃\|<sub>max</sub> = 4.62 kV/s) |

## Giới hạn

- **Chỉ là mô phỏng offline:** không có HIL, không mô hình dead-time, tổn hao chuyển mạch, nhiệt hay lão hóa.
- **Profile tải gần đúng**, dựng lại bằng mắt từ hình trong bài báo. Nên thay bằng dữ liệu chu trình lái đo thực trước khi đưa ra kết luận định lượng.
- **Tham số giả định ảnh hưởng đến kết luận.** Ảnh hưởng của c<sub>v</sub>, λ và k<sub>s</sub> đã được lượng hóa bằng các lần quét.
- **Robust MPC ở đây là một cách thiết kế hợp lý** (offset-free, siết ràng buộc); các cách thiết kế MPC khác có thể cho kết quả khác.
- **Thời gian tính chỉ mang tính tương đối.** Số liệu đo bằng mã biên dịch trên CPU máy chủ, không phải trên bộ điều khiển nhúng.

## Trích dẫn

Nếu mã này hữu ích cho bạn, hãy trích dẫn bằng nút **Cite this repository** của GitHub (tạo từ [`CITATION.cff`](CITATION.cff)).

Bài báo liên quan: V. T. Ha, V. D. Minh, N. V. Hai, N. M. Huy, “Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty,” chuẩn bị cho 8th International Conference on Green Technology and Sustainable Development (GTSD 2026).

Các phương pháp dùng cho bộ so sánh:

- L. Chisci, J. A. Rossiter, G. Zappa, “Systems with persistent disturbances: predictive control with restricted constraints,” *Automatica*, 37(7), 1019–1028, 2001.
- M. Hintermüller, K. Ito, K. Kunisch, “The primal-dual active set strategy as a semismooth Newton method,” *SIAM J. Optim.*, 13(3), 865–888, 2002.

## Giấy phép

[MIT](LICENSE) © 2026 Vu Duc Minh
