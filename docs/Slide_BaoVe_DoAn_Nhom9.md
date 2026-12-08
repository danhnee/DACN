# SLIDE BÁO CÁO BẢO VỆ ĐỒ ÁN CHUYÊN NGÀNH — NHÓM 9
**Đề tài:** Lựa chọn đặc trưng đa mục tiêu bằng NSGA-II cho hệ thống phát hiện xâm nhập trên thiết bị tài nguyên hạn chế  
**Giảng viên hướng dẫn:** ThS. Nguyễn Trọng Minh Hồng Phước  
**Sinh viên thực hiện:**
1. Nguyễn Thành Danh (Lead — Thuật toán lõi NSGA-II & Tích hợp hệ thống)
2. Vũ Đức Nam (Data & Baselines — Tiền xử lý dữ liệu & Mô hình đối chứng)
3. Nguyễn Minh Nhật (Edge & Eval — Môi trường biên Cgroups v2 & Báo cáo)

---

## 1. Bối Cảnh & Đặt Vấn Đề

* **Bối cảnh thực tế:**
  * Các hệ thống mạng điều khiển công nghiệp (IIoT / SCADA) và mạng doanh nghiệp chịu nhiều mối đe dọa tấn công (DoS/DDoS, Reconnaissance, MitM, Ransomware).
  * Hệ thống phát hiện xâm nhập mạng (NIDS) dựa trên học máy thường được đặt tại các thiết bị biên (Gateway / Edge devices) có tài nguyên hạn chế (1–2 vCPU, RAM 512 MB – 1 GB).
* **Bài toán nghiên cứu:**
  * Dữ liệu luồng mạng có số chiều lớn ($d = 71$ trên DataSense; $d = 39$ trên NF-UQ-NIDS-v2), chứa các đặc trưng dư thừa.
  * Cần tìm tập con đặc trưng nhỏ ($k \ll d$) trên tập Validation sao cho giữ được độ chính xác phân lớp đa lớp mất cân bằng (đo bằng **Macro-F1** và **MCC**), đồng thời khảo sát ảnh hưởng thực tế của việc giảm số chiều lên thời gian suy luận và tài nguyên bộ nhớ trong môi trường giới hạn tài nguyên.

---

## 2. Đối Chiếu & 4 Điểm Khác Biệt So Với Công Trình Gốc [3]

> **Công trình gốc [3]:** A. Firouzi et al., *"DataSense: A Real-Time Sensor-Based Benchmark Dataset for Attack Analysis in IIoT with Multi-Objective Feature Selection"*, Electronics (2025).

Nhóm **không xem việc sử dụng NSGA-II là điểm mới**, mà khảo sát 4 điểm khác biệt về thiết kế thực nghiệm so với [3]:

1. **Thử nghiệm mục tiêu thời gian suy luận ($t_{pred}$) trong hàm mục tiêu:** [3] tối ưu $-\text{MCC}$, $-\text{RRS}$ và chuẩn $L_0$ (không có mục tiêu thời gian). Đề tài thử nghiệm đưa thời gian suy luận $f_3 = t_{pred}(S)$ của LightGBM vào hàm mục tiêu thứ ba và kiểm chứng thực nghiệm xem $t_{pred}$ có phân biệt được các nghiệm theo $k$ hay không.
2. **Wrapper trực tiếp trên không gian nhị phân $\{0, 1\}^d$:** [3] khảo sát hơn 80 đặc trưng, dùng Sparse Group Lasso (SGL) kết hợp NSGA-II (chọn ra tập 12 và 17 đặc trưng) trên 22 mô hình. Đề tài áp dụng danh sách trắng chống rò rỉ ($d = 71$ và $d = 39$) và tìm kiếm Wrapper trực tiếp với bộ phân lớp LightGBM cố định.
3. **Đo kiểm trong môi trường giới hạn tài nguyên Cgroups v2 và quy tắc chọn nghiệm trên Validation:** [3] đo CPU time và bộ nhớ trên máy chủ Dell PowerEdge R530 (125 GB RAM). Đề tài đo trong môi trường giới hạn cứng bằng Linux Cgroups v2 (`MemoryMax=512M` cho E1, `1G` cho E2) kết hợp `taskset`, và áp dụng quy tắc chọn nghiệm cố định trên tập Validation trước khi đánh giá tập Test.
4. **Đối chứng cùng số đặc trưng $k$ (Matched-$k$) qua 6 seeds:** [3] chỉ đối chứng giảm chiều với PCA và không có kiểm định thống kê. Đề tài đối chứng tại đúng mức $k$ của nghiệm NSGA-II với 4 phương pháp chọn đặc trưng (`Random Selection`, `Mutual Information`, `LightGBM Importance`, `Boruta rút gọn`) qua 6 seeds khởi tạo.

---

## 3. Kiến Trúc Phương Pháp & Quy Trình Thực Nghiệm

```text
               +-------------------------------------------------+
               |        DỮ LIỆU ĐẦU VÀO & CHIA TẬP CỐ ĐỊNH       |
               |  - DataSense (10s): d = 71, 8 lớp, 30.030 mẫu   |
               |    (Chia theo thời gian: 18.377 / 5.836 / 5.817)|
               |  - NF-UQ-NIDS-v2:  d = 39, 21 lớp, 167.820 mẫu  |
               |    (Chia phân tầng: 100.692 / 33.564 / 33.564)  |
               +-----------------------+-------------------------+
                                       | Tập Train & Validation (Cô lập Test)
                                       v
               +-------------------------------------------------+
               |       PHA TÌM KIẾM NSGA-II (480 ĐÁNH GIÁ)       |
               |  - Mã hóa nhị phân x in {0, 1}^d                |
               |  - Quần thể 24 cá thể x 20 thế hệ               |
               |  - Two-Point Crossover, Bit-flip Mutation       |
               |  - LightGBM 60 cây (trên <= 40.000 mẫu Train)   |
               |  - 3 mục tiêu trên Val: f1=1-F1, f2=k/d, f3=t   |
               +-----------------------+-------------------------+
                                       | Huấn luyện lại mặt Pareto (LightGBM 150 cây)
                                       v
               +-------------------------------------------------+
               |      CHỌN NGHIỆM TRÊN TẬP VALIDATION (f1, f2)   |
               |  * Nghiệm chọn delta: Val F1 >= Val F1_all-0.01 |
               |  * Nghiệm Knee: min sqrt((1-Val F1)^2 + (k/d)^2)|
               +-----------------------+-------------------------+
                                       | Mở tập Test đánh giá nghiệm đã chọn
                                       v
               +-------------------------------------------------+
               |   ĐỐI CHỨNG MATCHED-k (v3) & ĐO CGROUPS E1/E2   |
               +-------------------------------------------------+
```

---

## 4. Dữ Liệu Nghiên Cứu, Tiền Xử Lý & Kiểm Soát Trùng Lặp

| Chỉ tiêu kỹ thuật | DataSense IIoT 2025 (Dữ liệu chính) | NF-UQ-NIDS-v2 (Dữ liệu kiểm chứng) |
|---|:---:|:---:|
| **Bản chất mẫu** | Cửa sổ thời gian 10 giây (Mạng + Log Modbus) | Bản ghi luồng mạng tổng hợp NetFlow |
| **Số đặc trưng sạch ($d$)** | **71 đặc trưng** (64 `network_*`, 7 `log_*`) | **39 đặc trưng** (đã loại bỏ IP, Port) |
| **Số lớp phân loại** | 8 lớp (Benign + 7 nhóm tấn công) | 21 lớp (Benign + 20 loại tấn công) |
| **Quy mô mẫu** | 30.030 mẫu | 167.820 mẫu (lấy mẫu phân tầng) |
| **Chiến lược chia tập** | **Theo thời gian trong từng kịch bản:**<br>18.377 / 5.836 / 5.817 (0 vi phạm thứ tự thời gian) | **Phân tầng cố định (`random_state=0`):**<br>100.692 / 33.564 / 33.564 |
| **Tỷ lệ dòng Test trùng vector đặc trưng với Train** | **1,74%** (`101 / 5.817` dòng Test)<br>*(Không trùng: 5.716 dòng — 98,26%)* | **64,14%** (`21.528 / 33.564` dòng Test)<br>*(Không trùng: 12.036 dòng — 35,86%)* |

* **Phân tích ảnh hưởng của trùng lặp mẫu Test–Train (`scripts/analyze_duplicates_and_sensitivity.py`):**
  * Trên **DataSense**, việc chia theo thời gian giúp 98,26% tập Test là mẫu mới hoàn toàn; Test Macro-F1 trên phần không trùng đạt `0.9753` (Full) và `0.9710 ± 0.0022` (NSGA-II Delta).
  * Trên **NF-UQ-NIDS-v2**, do công cụ tấn công tự động sinh nhiều bản ghi NetFlow có cùng thống kê gói tin nên khi chia phân tầng có 64,14% dòng Test trùng vector với Train. Khi chỉ chấm trên **12.036 dòng Test không trùng**, Test Macro-F1 giảm từ `0.8872` xuống **`0.8211`** (Full, giảm 6,61 điểm %) và từ `0.8804 ± 0.0020` xuống **`0.8080 ± 0.0042`** (NSGA-II Delta, giảm 7,23 điểm %). Đây là hạn chế quan trọng của phép chia phân tầng trên NF-UQ cần được ghi nhận minh bạch.

---

## 5. Kết Quả 1: Mặt Trước Pareto & Tổng Hợp 6 Seeds (s42..s47)

* **Kết quả trên tập Validation và tập Test (nguồn: `results/kiemtra_21-11/A1_tonghop_seed.csv`):**
  * Trên mặt trước Pareto 24 cá thể (Hình 1), một số điểm có cùng hoặc nhiều hơn số đặc trưng $k$ nhưng `Val Macro-F1` thấp hơn do được giữ lại bởi mục tiêu thứ ba $f_3$ (nhiễu thời gian suy luận). Đường biên không trội thực sự trên 2 chiều $(f_1, f_2)$ tăng đơn điệu theo $k$.

| Tập dữ liệu | Phương pháp / Nghiệm | Số đặc trưng $k$ (TB 6 seeds) | Số đặc trưng $k$ (Seed 42) | Val Macro-F1 (TB 6 seeds) | Test Macro-F1 (TB 6 seeds) | Test Macro-F1 (Seed 42) | Chênh lệch Test F1 so với Full (TB 6 seeds) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **DataSense**<br>($d = 71$) | **Full Model** | 71 | 71 | $0.9700 \pm 0.0000$ | **$0.9738 \pm 0.0000$** | $0.9738$ | — |
| | **NSGA-II Delta** | **$19.67 \pm 3.08$** *(giảm 72,3%)* | **17** *(giảm 76,1%)* | $0.9628 \pm 0.0019$ | **$0.9695 \pm 0.0021$** | $0.9700$ | **$-0.43$ điểm %** *($-0.44\%$ tương đối)* |
| | **NSGA-II Knee** | $15.33 \pm 3.08$ *(giảm 78,4%)* | 13 *(giảm 81,7%)* | $0.9361 \pm 0.0105$ | $0.9446 \pm 0.0106$ | $0.9501$ | **$-2.92$ điểm %** *($-3.00\%$ tương đối)* |
| **NF-UQ-NIDS-v2**<br>($d = 39$) | **Full Model** | 39 | 39 | $0.8842 \pm 0.0000$ | **$0.8872 \pm 0.0000$** | $0.8872$ | — |
| | **NSGA-II Delta** | **$13.50 \pm 1.87$** *(giảm 65,4%)* | **13** *(giảm 66,7%)* | $0.8758 \pm 0.0015$ | **$0.8804 \pm 0.0020$** | $0.8808$ | **$-0.69$ điểm %** *($-0.77\%$ tương đối)* |
| | **NSGA-II Knee** | $6.67 \pm 1.37$ *(giảm 82,9%)* | 9 *(giảm 76,9%)* | $0.8332 \pm 0.0126$ | $0.8385 \pm 0.0117$ | $0.8396$ | **$-4.87$ điểm %** *($-5.49\%$ tương đối)* |

*(Ghi chú: Tại Seed 42 trên DataSense, Delta giảm tuyệt đối $0.38$ điểm % [tương đối $0.39\%$]; Knee giảm tuyệt đối $2.37$ điểm % [tương đối $2.43\%$ tính theo số làm tròn 4 chữ số, hoặc $2.44\%$ tính theo số gốc]).*

---

## 6. Kết Quả 2: Đối Chứng Cùng Số Đặc Trưng (Matched-$k$) Qua 6 Seeds

* **Bản chất phép so sánh (`results/v3_wilcoxon_summary.csv`):**
  * Các baseline được huấn luyện tại đúng số đặc trưng $k$ của nghiệm NSGA-II trên từng seed.
  * Vì phép chia Train/Val/Test cố định, 6 seeds chỉ đo phương sai của bộ tối ưu NSGA-II. Với $n = 6$, giá trị $p$ hai phía nhỏ nhất của kiểm định Wilcoxon là $0.03125$; nếu hiệu chỉnh đa phép kiểm (Bonferroni hoặc Holm cho 8 phép kiểm của nghiệm Delta, ngưỡng $\alpha / 8 \approx 0.00625$) thì không có phép kiểm nào đạt ngưỡng ý nghĩa sau hiệu chỉnh. Do đó, cần xem xét trực tiếp hiệu số trung bình và số seed thắng:

| Cặp đối chứng cùng $k$ | Tập dữ liệu | Mean NSGA-II | Mean Baseline | Hiệu số (điểm %) | Số seed NSGA-II cao hơn | Thống kê $W$ ($p$ chưa hiệu chỉnh) |
|---|---|:---:|:---:|:---:|:---:|:---:|
| **Delta vs Random Selection** | DataSense | $0.9695$ | $0.9393$ | **$+3.02$ điểm %** | **6 / 6 seeds** | $W = 0.0$ ($p = 0.031$) |
| **Delta vs Mutual Information** | DataSense | $0.9695$ | $0.9654$ | **$+0.41$ điểm %** | **5 / 6 seeds** | $W = 1.0$ ($p = 0.063$) |
| **Delta vs Boruta rút gọn** | DataSense | $0.9695$ | $0.9675$ | **$+0.20$ điểm %** | **4 / 6 seeds** | $W = 3.0$ ($p = 0.156$) |
| **Delta vs LightGBM Importance** | DataSense | $0.9695$ | $0.9698$ | **$-0.03$ điểm %** | **3 / 6 seeds** | $W = 10.0$ ($p = 1.000$) |
| **Delta vs Random Selection** | NF-UQ | $0.8804$ | $0.8460$ | **$+3.43$ điểm %** | **6 / 6 seeds** | $W = 0.0$ ($p = 0.031$) |
| **Delta vs Mutual Information** | NF-UQ | $0.8804$ | $0.8657$ | **$+1.47$ điểm %** | **6 / 6 seeds** | $W = 0.0$ ($p = 0.031$) |
| **Delta vs Boruta rút gọn** | NF-UQ | $0.8804$ | $0.8783$ | **$+0.21$ điểm %** | **6 / 6 seeds** | $W = 0.0$ ($p = 0.031$) |
| **Delta vs LightGBM Importance** | NF-UQ | $0.8804$ | $0.8793$ | **$+0.10$ điểm %** | **5 / 6 seeds** | $W = 2.0$ ($p = 0.094$) |

* **Lưu ý đối với nghiệm Knee:** Trên DataSense, nghiệm Knee ($0.9446$) thấp hơn cả `Boruta rút gọn` ($0.9672$), `LightGBM Importance` ($0.9656$) và `Mutual Information` ($0.9591$) ở cả 6/6 seeds do công thức khoảng cách Euclid trên thang thô $[0, 1]$ bị mục tiêu $k/d$ chi phối, đẩy $k$ xuống quá thấp.

---

## 7. Kết Quả 3: Thống Kê Tần Suất Đặc Trưng Được Chọn Qua 6 Seeds

* **Thống kê mô tả từ cột `features` của nghiệm Delta qua 6 seeds (Hình 3):**
  * **Trên DataSense IIoT 2025:**
    * Xuất hiện **5/6 seeds**: `network_packet-size_min`, `network_time-delta_avg`, `network_window-size_std_deviation`.
    * Xuất hiện **4/6 seeds**: `network_fragmentation-score`, `network_payload-length_max`, `network_window-size_min`.
    * Nhóm đặc trưng cảm biến Modbus (`log_data-ranges_avg`, `log_data-ranges_min`): xuất hiện **2/6 seeds**.
  * **Trên NF-UQ-NIDS-v2:**
    * Xuất hiện **6/6 seeds**: `L7_PROTO`.
    * Xuất hiện **4/6 seeds**: `MIN_TTL`, `FLOW_DURATION_MILLISECONDS`, `MAX_IP_PKT_LEN`, `SHORTEST_FLOW_PKT`, `TCP_FLAGS`, `RETRANSMITTED_IN_BYTES`, `DNS_TTL_ANSWER`, `NUM_PKTS_1024_TO_1514_BYTES`.
* **Giới hạn diễn giải:** Tần suất xuất hiện chỉ phản ánh mức độ lặp lại của đặc trưng trong các nghiệm Pareto được chọn trên tập chia cố định này; tần suất chọn không tự chứng minh mối quan hệ nhân quả hay ý nghĩa vật lý của đặc trưng.

---

## 8. Kết Quả 4: Khảo Sát Độ Nhạy Ngưỡng Dung Sai $\delta$ Trên Tập Validation

* **Dữ liệu khảo sát thuần túy trên tập Validation (`results/delta_sensitivity_val.csv`, Hình 4):**
  * Khi $\delta = 0.5$ điểm phần trăm (`0.005`):
    * Tại Seed 42: DataSense chọn **$k = 23$** (`Val F1 = 0.9663`), NF-UQ chọn **$k = 16$** (`Val F1 = 0.8802`).
    * Trung bình 6 seeds: DataSense chọn $k = 24.17 \pm 1.94$, NF-UQ chọn $k = 17.50 \pm 2.26$.
  * Diễn biến trên **DataSense**:
    * Tại Seed 42: số đặc trưng giữ nguyên ở mức **$k = 17$** (`Val F1 = 0.9611`) trong suốt khoảng $\delta \in [0.9, 1.6]$ điểm %, sau đó tiếp tục giảm xuống **$k = 16$** tại $\delta = 1.7$ điểm % và **$k = 13$** tại $\delta = 2.4$ điểm % (không bão hòa ở $1.5\%$).
    * Trung bình 6 seeds: $k$ giảm từ $19.67 \pm 3.08$ ($\delta = 1.0$ điểm %) xuống $18.83 \pm 2.14$ ($\delta = 1.5$ điểm %) và $16.83 \pm 3.19$ ($\delta = 2.5$ điểm %).
  * Diễn biến trên **NF-UQ-NIDS-v2**:
    * Tại Seed 42: $k$ giữ ở mức $16$ trong đoạn $\delta \in [0.5, 0.9]$ điểm %, sau đó nhảy bậc từ **$16$ xuống $13$** ngay tại $\delta = 1.0$ điểm % (`Val F1 = 0.8743`), và giảm xuống $k = 11$ từ $\delta \ge 1.4$ điểm %.
    * Trung bình 6 seeds: $k$ giảm liên tục từ $14.33 \pm 1.37$ ($\delta = 0.9$ điểm %) xuống $13.50 \pm 1.87$ ($\delta = 1.0$ điểm %) và $9.50 \pm 1.38$ ($\delta = 2.5$ điểm %).
* **Nhận xét khách quan:** Kết quả $k$ trên NF-UQ nhạy với việc chọn ngưỡng quanh mốc $\delta = 1.0$ điểm phần trăm. Ngưỡng $\delta = 1.0$ điểm phần trăm hiện là tham số thiết kế và đang trong danh sách chờ GVHD xác nhận (`AGENTS.md` Mục 7).

---

## 9. Kết Quả 5: Đo Kiểm Môi Trường Giới Hạn Tài Nguyên Cgroups v2 (E1 / E2)

* **Thiết lập đo (`scripts/benchmark_real_edge.py`, `results/real_edge_benchmark_summary.csv`, 24 kịch bản trên Seed 42, Hình 5):**
  * **E1:** `taskset -c 0` (1 vCPU), `MemoryMax=512M`, `MemorySwapMax=0`.
  * **E2:** `taskset -c 0,1` (2 vCPUs), `MemoryMax=1G`, `MemorySwapMax=0`.
  * Mỗi kịch bản chạy warm-up 10 lần, đo lặp 30 lần trên lát cắt 5.000 mẫu, thống kê bằng **Median $\pm$ IQR**.

| Tập dữ liệu | Nghiệm | Số đặc trưng $k$ | Trễ E1 Batch=1 (Median $\pm$ IQR) | Trễ E2 Batch=1 (Median $\pm$ IQR) | Trễ E1 Batch=1024 (Median $\pm$ IQR) | Trễ E2 Batch=1024 (Median $\pm$ IQR) | Peak RSS tiến trình (`ru_maxrss`) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **DataSense** | **Full** | 71 | $0.31 \pm 0.06\text{ ms}$ | $0.32 \pm 0.04\text{ ms}$ | $201.0 \pm 16.6\text{ ms}$ | $125.2 \pm 37.2\text{ ms}$ | $307.1 - 311.6\text{ MB}$ |
| **DataSense** | **Knee** | 13 | $0.61 \pm 0.22\text{ ms}$ | $0.74 \pm 0.24\text{ ms}$ | $287.3 \pm 73.2\text{ ms}$ | $294.4 \pm 129.1\text{ ms}$ | $307.1\text{ MB}$ |
| **DataSense** | **Delta** | 17 | $0.85 \pm 0.43\text{ ms}$ | $0.44 \pm 0.41\text{ ms}$ | $230.9 \pm 7.9\text{ ms}$ | $140.7 \pm 66.6\text{ ms}$ | $307.1\text{ MB}$ |
| **NF-UQ** | **Full** | 39 | $0.92 \pm 0.64\text{ ms}$ | $1.15 \pm 0.99\text{ ms}$ | $781.3 \pm 45.3\text{ ms}$ | $533.4 \pm 138.4\text{ ms}$ | $488.8\text{ MB}$ |
| **NF-UQ** | **Knee** | 9 | $0.81 \pm 0.23\text{ ms}$ | $0.78 \pm 0.17\text{ ms}$ | $720.3 \pm 88.3\text{ ms}$ | $453.1 \pm 48.0\text{ ms}$ | $488.8\text{ MB}$ |
| **NF-UQ** | **Delta** | 13 | $1.04 \pm 0.31\text{ ms}$ | $1.24 \pm 0.36\text{ ms}$ | $1006.8 \pm 93.3\text{ ms}$ | $679.7 \pm 130.9\text{ ms}$ | $488.8\text{ MB}$ |

* **Các kết luận trung thực từ số liệu đo:**
  1. **Giảm đặc trưng không làm giảm thời gian suy luận $t_{pred}$ của LightGBM:** Ở E1 Batch=1, nghiệm Delta có trung vị chậm hơn Full ($0.85\text{ ms}$ so với $0.31\text{ ms}$ trên DataSense; $1.04\text{ ms}$ so với $0.92\text{ ms}$ trên NF-UQ), củng cố phát hiện ở Phần C rằng $f_3$ ($t_{pred}$) không phân biệt được nghiệm theo $k$.
  2. **Peak RSS (`ru_maxrss`) giữ nguyên giữa các mô hình và giữa E1/E2:** Con số $307.1\text{ MB}$ và $488.8\text{ MB}$ đo đỉnh bộ nhớ của toàn bộ tiến trình Python (bao gồm trình thông dịch, thư viện và mảng dữ liệu nạp), không phản ánh riêng kích thước mô hình.
  3. **Về thời gian trích xuất đặc trưng ($t_{extract}$):** Đề tài không đo $t_{extract}$; việc giảm số đặc trưng giúp tiết kiệm chi phí trích xuất đặc trưng từ gói tin thô chỉ được nêu như một **giả thuyết và hướng phát triển tiếp theo**.

---

## 10. Tổng Hợp Hạn Chế & Các Quyết Định Đang Chờ GVHD

### Hạn chế của thực nghiệm:
1. **Không có thiết bị nhúng vật lý:** Môi trường E1/E2 được thiết lập bằng Linux Cgroups v2 và CPU affinity trên một máy phát triển Intel Core i3 duy nhất.
2. **Phép chia dữ liệu cố định:** 6 seeds chỉ thay đổi quá trình tìm kiếm của bộ tối ưu trên cùng một phép chia Train/Val/Test cố định.
3. **Trùng lặp mẫu trên NF-UQ-NIDS-v2:** Có 64,14% dòng Test trùng vector đặc trưng với Train; khi đánh giá trên phần Test không trùng, Macro-F1 của nghiệm Delta giảm từ $0.8804$ xuống $0.8080$.
4. **Mục tiêu $f_3$ ($t_{pred}$) nhiễu và công thức Knee lệch về $k$ nhỏ:** $f_3$ không tương quan thuận với $k$; công thức Knee trên thang thô $[0, 1]$ làm nghiệm Knee mất $2.92$ điểm % F1 trên DataSense và $4.87$ điểm % trên NF-UQ.

### Các nội dung xin ý kiến GVHD & Hướng phát triển:
* Xin ý kiến GVHD về việc giữ hay loại bỏ mục tiêu $f_3$ ($t_{pred}$), chốt ngưỡng $\delta = 0.01$, và chuẩn hóa min–max cho công thức chọn nghiệm Knee.
* **Hướng phát triển:** Đo trực tiếp thời gian trích xuất đặc trưng ($t_{extract}$) từ luồng gói tin PCAP/Modbus trên máy tính nhúng đơn bo (Single-Board Computer như Raspberry Pi 4 hoặc Jetson Nano), và khử trùng lặp vector đặc trưng trước khi chia tập trên dữ liệu NetFlow.

---

# CẢM ƠN THẦY VÀ HỘI ĐỒNG ĐÃ LẮNG NGHE!
### Q & A — THẢO LUẬN VÀ XIN Ý KIẾN ĐÓNG GÓP
