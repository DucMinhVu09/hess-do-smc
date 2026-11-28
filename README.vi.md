# DO–SMC cho hệ lưu trữ năng lượng lai pin – siêu tụ

Mã mô phỏng Python cho bài báo **"Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty"** của V. T. Ha, V. D. Minh, N. V. Hai và N. M. Huy.

[![verify](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB)
![numba](https://img.shields.io/badge/accelerated%20with-numba-00A3E0)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[English](README.md) · **Tiếng Việt**

<p align="center">
  <img src="assets/fig1_architecture.png" alt="Tầng công suất HESS và kiến trúc điều khiển DO–SMC" width="100%">
  <br>
  <sub>Kiến trúc điều khiển DO–SMC cho hệ HESS pin – siêu tụ (Fig. 1 của bài báo).</sub>
</p>

## Tổng quan

Hệ thống là bộ lưu trữ năng lượng lai của xe điện: pin Li-ion và siêu tụ nối vào bus DC 400 V qua hai bộ biến đổi DC–DC hai chiều, cấp cho hệ truyền động kéo. Bộ quan sát nhiễu phi tuyến (NDO) ước lượng nhiễu tải tổng hợp trên bus DC, và bộ điều khiển trượt với mặt trượt tích phân dùng ước lượng đó để giữ điện áp bus ở giá trị đặt. Lệnh dòng được chia cho hai nguồn: pin nhận thành phần chậm, siêu tụ nhận các quá độ nhanh, mỗi nguồn trong giới hạn dòng của nó.

Mã mô phỏng bộ điều khiển này (DO–SMC) cùng với bộ PI và Robust MPC trên cùng hệ thống, gồm:

- mô hình bộ biến đổi trung bình và đóng-cắt PWM 20 kHz, tích phân RK4, biên dịch bằng numba;
- kịch bản quá độ (tăng tốc và hãm tái sinh) và chu trình lái đô thị 60 s;
- các chỉ tiêu: độ lệch điện áp bus DC, thời gian xác lập, đỉnh dòng và tốc độ biến thiên dòng pin, thời gian phục hồi dòng siêu tụ, gợn dòng, thời gian tính của bộ điều khiển và vi phạm giới hạn dòng;
- chạy Monte Carlo với sai lệch tham số và tải;
- các bài kiểm tra tự động chạy sau mỗi lần push.

## Bắt đầu

```bash
git clone https://github.com/DucMinhVu09/hess-do-smc.git
cd hess-do-smc
pip install -r requirements.txt          # đã chạy thử với Python 3.13

python scripts/run_all.py all            # toàn bộ mô phỏng, bảng và hình (~10 phút trên 2 lõi)
python tests/verify.py                   # các bài kiểm tra
```

Từng phần của pipeline cũng có thể chạy riêng:

| Lệnh | Chạy |
|---|---|
| `python scripts/run_all.py nominal` | kịch bản quá độ và chu trình đô thị, ba bộ điều khiển |
| `python scripts/run_all.py switched` | mô hình đóng-cắt PWM (gợn dòng) |
| `python scripts/run_all.py timing` | thời gian tính của bộ điều khiển |
| `python scripts/run_all.py montecarlo --nproc 4` | chạy Monte Carlo (180 lần mô phỏng) |
| `python scripts/run_all.py report` | bảng và hình từ các lần chạy đã lưu |

Bảng được ghi vào `results/tables/` (Markdown và CSV), hình vào `results/figures/` (PDF và PNG), dữ liệu chạy vào `data/` ([định dạng](data/README.md)).

## Phương pháp

Vòng ngoài được thiết kế trên sai số điện áp bus DC e<sub>v</sub> = v<sub>dc</sub> − v<sub>dc</sub><sup>&#42;</sup>, với tín hiệu điều khiển là dòng tổng HESS u và nhiễu tổng hợp D(t):

```math
\dot e_v = \frac{u}{C_{dc}} + D(t) \qquad (10)
```

**Bộ quan sát nhiễu** (13)–(14):

```math
\hat D = z + \lambda e_v, \qquad \dot z = -\lambda z - \lambda\left(\frac{u}{C_{dc}} + \lambda e_v\right)
```

**Mặt trượt và luật điều khiển** (18), (20):

```math
s = e_v + c_v \int_0^t e_v\, d\tau, \qquad
u = C_{dc}\left(-\hat D - c_v e_v - k_s\, \mathrm{sat}\!\left(\frac{s}{\phi_s}\right)\right)
```

**Phân bổ dòng** (23)–(27): bộ lọc thông thấp với hằng số thời gian τ<sub>b</sub> cho ra tham chiếu dòng pin, siêu tụ nhận phần còn lại. Hai tham chiếu được giới hạn trong ±I<sub>b,max</sub> và ±I<sub>sc,max</sub>; khi một nguồn chạm giới hạn, phần còn thiếu chuyển sang nguồn kia. Mỗi bộ biến đổi có vòng dòng PI bên trong với bù thuận điện áp.

**Bộ so sánh.** Bộ PI được chỉnh để có cùng cực vòng kín với DO–SMC, {−c<sub>v</sub>, −k<sub>s</sub>/φ<sub>s</sub>}. Robust MPC là MPC offset-free (dùng cùng ước lượng nhiễu D̂), tầm dự báo 20 bước với chi phí cuối LQR, siết ràng buộc theo sai số ước lượng, và giải QP bằng phương pháp tập tích cực primal–dual.

Mọi bộ điều khiển chạy ở 20 kHz, có trễ tính toán một mẫu và nhiễu đo.

## Tham số mô phỏng

| Tham số | Giá trị |
|---|---|
| Điện áp đặt v<sub>dc</sub><sup>&#42;</sup> / tụ bus DC C<sub>dc</sub> | 400 V / 2.2 mF |
| Pin | 300 V, 40 Ah, R<sub>0</sub> = 80 mΩ |
| Siêu tụ | 120 F, 150–300 V, ESR = 10 mΩ |
| Giới hạn dòng I<sub>b,max</sub> / I<sub>sc,max</sub> | 80 A / 180 A |
| Điện cảm L<sub>b</sub> / L<sub>sc</sub> | 1.5 mH / 1.0 mH |
| Hệ số bộ quan sát λ | 250 s⁻¹ |
| Mặt trượt c<sub>v</sub> / hệ số chuyển mạch k<sub>s</sub> / lớp biên φ<sub>s</sub> | 100 s⁻¹ / 120 V/s / 0.5 V |
| Hằng số thời gian lọc thông thấp của pin τ<sub>b</sub> | 0.2 s |
| Băng thông vòng dòng trong | 800 Hz |
| Tần số lấy mẫu và PWM | 20 kHz |

Danh sách đầy đủ kèm đơn vị nằm trong [`configs/nominal.yaml`](configs/nominal.yaml).

## Cấu trúc thư mục

```
assets/                   hình kiến trúc
configs/nominal.yaml      tham số mô phỏng
src/hess/
  params.py               vector tham số dùng chung giữa Python và numba
  kernel.py               plant (trung bình + đóng-cắt PWM), RK4, bộ điều khiển, bộ giải QP
  design.py               thiết kế Robust MPC
  scenarios.py            profile tải (quá độ, đô thị)
  sim.py                  chạy mô phỏng, lưu dữ liệu và metadata
  metrics.py              chỉ tiêu chất lượng
  timing.py               đo thời gian tính của bộ điều khiển
  plots.py                vẽ hình (PDF + PNG 300 dpi)
scripts/run_all.py        pipeline mô phỏng
tests/verify.py           các bài kiểm tra
data/                     dữ liệu chạy, do pipeline tạo ra (định dạng trong data/README.md)
```

`tests/verify.py` kiểm tra sự hội tụ của bộ quan sát, cân bằng năng lượng của mô hình trung bình và đóng-cắt, gợn dòng PWM so với giá trị giải tích, MPC không ràng buộc so với LQR, các hàm chỉ tiêu, và tính tất định của các lần chạy.

## Trích dẫn

Nếu dùng mã này, vui lòng trích dẫn bài báo:

> V. T. Ha, V. D. Minh, N. V. Hai, N. M. Huy, "Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty," 2026.

## Giấy phép

[MIT](LICENSE) © 2026 Vu Duc Minh
