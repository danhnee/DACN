# Lựa chọn đặc trưng đa mục tiêu bằng NSGA-II cho hệ thống phát hiện xâm nhập (IDS) trên thiết bị tài nguyên hạn chế

> **Học phần:** Đồ án Chuyên ngành — Học kỳ 1, Năm học 2026–2027, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ TP. Hồ Chí Minh (HUTECH)  
> **Giảng viên hướng dẫn:** ThS. Nguyễn Trọng Minh Hồng Phước  
> **Nhóm thực hiện (Nhóm 9):**
> - **Nguyễn Thành Danh** (`2380600275`) — Lead, lõi NSGA-II & Ablation
> - **Vũ Đức Nam** (`2380614839`) — Tiền xử lý dữ liệu, Khử trùng & Baselines
> - **Nguyễn Minh Nhật** (`2380601551`) — Đo kiểm biên Linux Cgroups v2 E1/E2, Đánh giá & Báo cáo

---

## 1. Giới thiệu và đóng góp chính

Đề tài kế thừa bộ dữ liệu **DataSense IIoT 2025** từ công trình của Firouzi et al. (Electronics 2025) [3] và kiểm chứng độc lập trên **NF-UQ-NIDS-v2** [5] (đã xử lý khử trùng lặp hoàn toàn trước khi chia tập). Đề tài **không** xem bản thân thuật toán NSGA-II là điểm mới, mà tập trung vào quy trình thực nghiệm chuẩn hóa, đánh giá công bằng và chứng minh hiệu quả tiết kiệm tài nguyên End-to-End trên môi trường giới hạn phần cứng:

1. **Khử trùng lặp dữ liệu triệt để trước khi chia tập:** Loại bỏ hoàn toàn `64,14%` trùng lặp Train–Test trên NF-UQ-NIDS-v2 (`167.820 -> 66.438` mẫu duy nhất, **0,0000% trùng lặp** giữa Train/Val/Test, giữ đủ `21/21` lớp).
2. **Chứng minh hiệu quả tiết kiệm tài nguyên End-to-End trên `.pcap` + `.json` thật (Cgroups v2 E1/E2):** Thời gian trích xuất đặc trưng `t_extract` chiếm **`87,7% – 99,96%`** tổng độ trễ xử lý IDS (`t_total = t_extract + t_pred`), trong khi `t_pred` của LightGBM 150 cây chỉ ~`0,6 ms` và bất biến theo `k`. Giảm từ `71 -> 17` đặc trưng (**NSGA-II Delta**) cắt trực tiếp **`27,3% – 41,3%` tổng độ trễ** và tăng **Thông lượng xử lý (Throughput) `+37,6%` đến `+70,3%`** trên cấu hình hạn chế nhất **E1 (`1 vCPU, 512 MB RAM`)**.
3. **Ablation Study 2 mục tiêu `(f1, f2)` vs. 3 mục tiêu `(f1, f2, f3)` qua 6 seeds:** Chứng minh thực nghiệm mục tiêu thứ ba $f_3 = t_{pred}$ không tối ưu thời gian suy luận trên LightGBM; bỏ $f_3$ thu gọn mặt Pareto ~2–2,6 lần, tiết kiệm `12,1%` thời gian tìm kiếm trên NF-UQ-Dedup (`533,2s/seed`) và nâng Test Macro-F1 của nghiệm Knee (`+0,93` đến `+1,23` điểm %).
4. **Phân tích sòng phẳng giá trị NSGA-II vs. Baselines & Chi phí tìm kiếm:** Đối chứng cùng mức `k` với 4 Baseline (`Random Selection`, `Mutual Information`, `Boruta rút gọn`, `LightGBM Importance`), làm rõ điều kiện nào `LightGBM Importance` nhanh và đủ dùng (DataSense 8 lớp) và điều kiện nào **NSGA-II vượt trội rõ rệt** (NF-UQ khử trùng 21 lớp mất cân bằng nặng: `+1,17` điểm % ở Delta và `+10,77` điểm % ở Knee nhờ bảo vệ các lớp tấn công hiếm như `Shellcode`, `Backdoor`, `Worms`, `Fuzzers`).
5. **Tái lập 1-chạm bằng Notebook độc lập:** Toàn bộ pipeline được tổng hợp vào một tệp Jupyter / Google Colab Notebook duy nhất (`DACN_Nhom9_NSGA2_IDS_Full_Pipeline.ipynb`), không phụ thuộc tệp `.py` bên ngoài, hỗ trợ chế độ chạy nhanh (`RUN_MODE = "quick"`) và chạy đầy đủ 6 seeds (`RUN_MODE = "full"`).

---

## 2. Cấu trúc kho lưu trữ

```text
DACN/
├── README.md                                     # Tài liệu tổng quan dự án (tệp này)
├── DACN_Nhom9_NSGA2_IDS_Full_Pipeline.ipynb      # Notebook tổng hợp độc lập (Colab / Jupyter, 35 cells)
├── KetQua_ThucNghiem_DoAn_Nhom9_v2.docx          # Báo cáo tổng hợp toàn bộ kết quả thực nghiệm (v2)
├── LuanVan_DoAnChuyenNganh_Nhom9.docx            # Bản thảo báo cáo đồ án chuyên ngành (6 chương)
├── BaoCao_Tuan1_Nhom9.docx ~ BaoCao_Tuan8_Nhom9.docx
├── PROGRESS.md                                   # Nhật ký tiến độ thực hiện 10 tuần
├── AGENTS.md                                     # Quy chuẩn thực nghiệm và liêm chính khoa học
│
├── data/
│   ├── prepare_datasense.py                      # Tiền xử lý DataSense IIoT 2025 (whitelist 71 cột, chia thời gian)
│   ├── prepare_data.py                           # Lấy mẫu phân tầng & tiền xử lý NF-UQ-NIDS-v2 (39 cột)
│   ├── common.py                                 # Module dùng chung (LightGBM, Macro-F1, MCC, evaluate_solution)
│   ├── nsga2_fs.py                               # Lõi thuật toán NSGA-II 3 mục tiêu, cache/checkpoint
│   ├── baselines.py                              # 5 Baseline (All, Random 20 runs, MI, LGBM Importance, Boruta rút gọn)
│   ├── datasense_10sec_processed.parquet         # DataSense 10s đã chuẩn hóa (30.030 mẫu, 71 đặc trưng, 8 lớp)
│   ├── nfuqnids_processed.parquet                # NF-UQ-NIDS-v2 mẫu phân tầng gốc (167.820 mẫu, 39 cột, 21 lớp)
│   └── nfuqnids_dedup.parquet                    # NF-UQ-NIDS-v2 đã khử trùng trước chia tập (66.438 mẫu, 0% trùng)
│
├── scripts/
│   ├── prepare_nfuq_dedup.py                     # Khử trùng NF-UQ theo 39 cột trước chia tập & kiểm chứng 0% trùng
│   ├── nsga2_fs_ablation.py                      # NSGA-II hỗ trợ --n_obj {2, 3} + ghi timing.json
│   ├── run_v3_matched_baselines.py               # Đối chứng cùng mức k (6 seeds) & kiểm định Wilcoxon (v3)
│   ├── run_v4_experiments.py                     # Pipeline v4: NF-UQ khử trùng 6 seeds + Ablation 2-obj vs 3-obj
│   ├── benchmark_real_edge.py                    # Đo độ trễ t_pred & Peak RSS trên Linux Cgroups v2 E1/E2
│   ├── benchmark_end_to_end_real_ids.py          # Đo End-to-End (t_extract, t_pred, t_total, Throughput) trên .pcap/.json thật
│   ├── benchmark_search_cost.py                  # Đo chi phí tìm kiếm (Search Cost) Baselines vs NSGA-II
│   ├── eval_per_class_and_fpr.py                 # Confusion Matrix, Precision/Recall/F1 từng lớp & FPR/FNR
│   ├── analyze_duplicates_and_sensitivity.py     # Kiểm tra trùng lặp Test–Train & độ nhạy delta trên Validation
│   ├── check_shortcuts.py                        # Chẩn đoán đặc trưng hằng số, rò rỉ và ablation log_*
│   └── plot_paper_figures.py                     # Vẽ bộ biểu đồ khoa học 300 DPI từ CSV
│
├── docs/                                         # Tài liệu đối chiếu công trình gốc [3] & Slide bảo vệ
└── results/                                      # Toàn bộ số liệu CSV, logs, checkpoints & biểu đồ (v2, v3, v4)
    ├── README.md                                 # Mô tả chi tiết cấu trúc thư mục results/
    ├── figures/                                  # 5 biểu đồ khoa học chính (300 DPI)
    ├── kiemtra_21-11/                            # Báo cáo kiểm định độc lập 35 hạng mục
    ├── v2_ds_s42..s47/, v3_base_datasense_s*     # Kết quả 6 seeds & đối chứng matched-k trên DataSense
    ├── v4_nfuq_dedup_s42..s47/                   # Kết quả 6 seeds trên NF-UQ khử trùng (0% trùng)
    ├── v4_ablation_2obj_ds_s*, _nfuq_dedup_s*    # Ablation Study 2 mục tiêu (6 seeds x 2 bộ dữ liệu)
    ├── v4_end_to_end_ids/                        # Kết quả End-to-End .pcap/.json + Throughput (Cgroups v2 E1/E2)
    ├── v4_per_class_metrics/                     # Confusion Matrix, Recall/F1 từng lớp & FPR/FNR
    └── v4_search_cost/                           # Bảng chi phí tìm kiếm Baselines vs NSGA-II
```

> *Lưu ý: Dữ liệu thô dung lượng lớn (`data/raw_files/*.pcap`, `*.tar.xz`, `*.zip`) được loại trừ trong `.gitignore`.*

---

## 3. Tóm tắt kết quả thực nghiệm chính (6 seeds `s42–s47`, `ddof = 1`)

*Quy chuẩn thống nhất theo góp ý GVHD: **Delta ($\delta = 0{,}01$ trên Validation)** là cấu hình thực nghiệm chính; **Knee** là phương án đối chứng.*

### 3.1. Hiệu năng chính & Đối chứng cùng mức $k$ (LightGBM 150 cây cố định)

| Tập dữ liệu | Cấu hình | Số đặc trưng $k$ | Giảm chiều | Test Macro-F1 | Test MCC | Chênh vs. Full |
|---|---|---:|---:|---:|---:|---:|
| **DataSense IIoT 2025** ($d=71$, chia thời gian) | Full (Tất cả) | 71 | 0,0% | 0,9738 | 0,9677 | Mốc chuẩn |
| **DataSense IIoT 2025** | **NSGA-II Delta ($\delta=0{,}01$)** | **19,67 ± 3,08** | **72,3%** | **0,9695 ± 0,0021** | **0,9612 ± 0,0017** | **$-0{,}43$ điểm %** |
| **DataSense IIoT 2025** | NSGA-II Knee *(đối chứng)* | 15,33 ± 3,08 | 78,4% | 0,9446 ± 0,0106 | 0,9366 ± 0,0100 | $-2{,}92$ điểm % |
| **NF-UQ-NIDS-v2 Khử trùng** ($d=39$, `0,00%` trùng) | Full (Tất cả) | 39 | 0,0% | 0,8336 | 0,8443 | Mốc chuẩn |
| **NF-UQ-NIDS-v2 Khử trùng** | **NSGA-II Delta ($\delta=0{,}01$)** | **14,67 ± 1,75** | **62,4%** | **0,8214 ± 0,0056** | **0,8382 ± 0,0035** | **$-1{,}22$ điểm %** |
| **NF-UQ-NIDS-v2 Khử trùng** | NSGA-II Knee *(đối chứng)* | 6,83 ± 1,33 | 82,5% | 0,7813 ± 0,0182 | 0,8125 ± 0,0078 | $-5{,}23$ điểm % |

**Đối chứng Matched-$k$ qua 6 seeds (`results/v3_wilcoxon_summary.csv`, `results/v4_nfuq_dedup_wilcoxon.csv`):**
- **DataSense (Delta):** Cao hơn `Random` ở `6/6` seeds (`+3,02` đ%), `Mutual Information` ở `5/6` seeds (`+0,41` đ%), `Boruta rút gọn` ở `4/6` seeds (`+0,20` đ%), và tương đương `LightGBM Importance` (`-0,03` đ%, $W = 10, p = 1{,}000$).
- **NF-UQ-Dedup (Delta):** Cao hơn `Random` (`+2,67` đ%, `6/6`), `Mutual Information` (`+3,47` đ%, `6/6`), **`Boruta rút gọn` (`+1,15` đ%, `5/6`)** và **`LightGBM Importance` (`+1,17` đ%, `5/6`)**. Ở mức cắt giảm sâu **Knee** ($k = 6{,}83$), NSGA-II vượt **`Boruta rút gọn` (`+12,41` đ%, `6/6`)** và **`LightGBM Importance` (`+10,77` đ%, `6/6`)** nhờ bảo vệ tốt các lớp tấn công hiếm (`Shellcode +10,45` đ%, `Backdoor +6,83` đ%, `Fuzzers +3,47` đ%, `Worms +9,7` đ% Recall).

### 3.2. Ablation Study: NSGA-II 2 mục tiêu `(f1, f2)` vs. 3 mục tiêu `(f1, f2, f3)`

| Tập dữ liệu | Cấu hình | Số nghiệm Pareto | % bị trội trên 2D | Delta $k$ | Delta Test F1 | Knee Test F1 | Thời gian tìm kiếm | Phí đo $f_3$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **DataSense** | 3-obj `(f1,f2,f3)` | 24,0 | 67,4% | 19,67 ± 3,08 | 0,9695 ± 0,0021 | 0,9446 | *(v2)* | *(v2)* |
| **DataSense** | **2-obj `(f1,f2)`** | **9,3** | **34,4%** | **18,17 ± 3,25** | **0,9676 ± 0,0035** | **0,9569** (`+1,23` đ%) | **862,8s** (~14,4 phút) | **0,0s** |
| **NF-UQ-Dedup** | 3-obj `(f1,f2,f3)` | 23,8 | 67,8% | 14,67 ± 1,75 | 0,8214 ± 0,0056 | 0,7813 | 4.408,1s (~73,5 phút) | **533,2s** (`12,1%`) |
| **NF-UQ-Dedup** | **2-obj `(f1,f2)`** | **12,3** | **40,8%** | **14,00 ± 4,34** | **0,8191 ± 0,0032** | **0,7906** (`+0,93` đ%) | **3.831,0s** (~63,8 phút) | **0,0s** |

*(Khác biệt Delta Test F1 giữa 2-obj và 3-obj không có ý nghĩa thống kê: $p = 0{,}3125$ trên DataSense và $p = 0{,}4375$ trên NF-UQ-Dedup).*

### 3.3. Đo kiểm End-to-End IDS trên 5 cặp `.pcap` + `.json` thật (Linux Cgroups v2 E1: `1 vCPU, 512 MB RAM`)

| Kịch bản thật (gói/10s) | Mô hình ($k$) | $t_{extract}$ (ms) | $t_{pred}$ (ms) | **$t_{total}$ (ms)** | **Giảm $t_{total}$** | **Throughput (pkts/s)** | **Tăng TP** | **CPU Duty** |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`web`** (748 pkts) | Full (71) / **Delta (17)** / Knee (13) | 7,61 / **5,40** / 4,12 | 0,62 / **0,60** / 0,62 | 8,22 / **5,97** / 4,85 | **$-27{,}3\%$** / $-40{,}9\%$ | 90,9k / **125,1k** / 153,9k | **$+37{,}6\%$** / $+69{,}3\%$ | 0,08% / **0,06%** |
| **`bruteforce`** (8.022 pkts) | Full (71) / **Delta (17)** / Knee (13) | 84,99 / **56,41** / 49,30 | 0,64 / **0,68** / 0,73 | 85,69 / **57,12** / 50,06 | **$-33{,}3\%$** / $-41{,}6\%$ | 93,6k / **140,4k** / 160,2k | **$+50{,}0\%$** / $+71{,}2\%$ | 0,86% / **0,57%** |
| **`recon`** (42.762 pkts) | Full (71) / **Delta (17)** / Knee (13) | 480,25 / **293,92** / 256,01 | 0,62 / **0,67** / 0,65 | 481,31 / **294,75** / 256,65 | **$-38{,}8\%$** / $-46{,}7\%$ | 88,8k / **145,1k** / 166,6k | **$+63{,}3\%$** / $+87{,}5\%$ | 4,81% / **2,95%** |
| **`dos`** (123.867 pkts) | Full (71) / **Delta (17)** / Knee (13) | 1.406,4 / **825,2** / 706,2 | 0,65 / **0,68** / 0,64 | 1.407,0 / **826,0** / 707,0 | **$-41{,}3\%$** / $-49{,}7\%$ | 88,0k / **150,0k** / 175,2k | **$+70{,}3\%$** / $+99{,}0\%$ | 14,07% / **8,26%** |

*(Toàn bộ `50/50` kịch bản đo trên cả E1 và E2 có `oom_killed = False`, Peak RSS `468,1 MB < 512 MB`, kích thước mô hình ~`3,9 MB`).*

![End-to-End IDS Latency](results/v4_end_to_end_ids/fig_end_to_end_t_total.png)
![Ablation & Throughput](results/v4_end_to_end_ids/fig_v4_ablation_and_throughput.png)

### 3.4. Tỷ lệ cảnh báo sai (FPR) & Chi phí tìm kiếm
- **DataSense (8 lớp):** `NSGA-II Delta` đạt **FPR = `0,90 ± 0,25%`**, `Detection Rate = 97,14%`; `LightGBM Importance` mất `5,59s` tìm kiếm (1 lượt fit) và đạt F1 tương đương (`0,9698` vs `0,9695`), trong khi NSGA-II 2-obj mất `862,8s` (~14,4 phút) nhưng trả về trọn mặt Pareto.
- **NF-UQ-Dedup (21 lớp):** `LightGBM Importance` mất `22,52s` nhưng giảm mạnh F1 lớp hiếm (`0,8097`), trong khi NSGA-II 2-obj/3-obj mất `63,8 / 73,5` phút offline nhưng vượt `+1,17` đ% ở Delta và `+10,77` đ% ở Knee. Tỷ lệ cảnh báo sai trên NF-UQ-Dedup cao ở cả Full (`48,15%`) lẫn Delta (`49,51%`) do `93,9%` (`588/626`) mẫu `Benign` bị nhầm riêng sang `Infilteration` (19 lớp tấn công còn lại chỉ gây `2,9%` FPR).

---

## 4. Hướng dẫn chạy và tái lập kết quả

### Cách 1: Chạy trực tiếp bằng Notebook độc lập (Google Colab / Jupyter — Khuyên dùng)
1. Mở tệp [`DACN_Nhom9_NSGA2_IDS_Full_Pipeline.ipynb`](DACN_Nhom9_NSGA2_IDS_Full_Pipeline.ipynb) trên **Google Colab** hoặc **Jupyter Notebook**.
2. Đảm bảo thư mục `data/` chứa 2 tệp nhẹ (`8,2 MB`): `datasense_10sec_processed.parquet` và `nfuqnids_processed.parquet`.
3. Ở Cell cấu hình (Phần 2), chọn:
   - `RUN_MODE = "quick"` để chạy kiểm tra nhanh toàn bộ `22/22` cells.
   - `RUN_MODE = "full"` để tái lập đầy đủ 6 seeds (`pop=24, gen=20, 150 cây`, có checkpoint theo thế hệ).

### Cách 2: Chạy trực tiếp từng script trên Linux (tái lập giới hạn cứng Cgroups v2 E1/E2)

```bash
# Cài đặt thư viện
pip install numpy pandas pyarrow lightgbm scikit-learn scipy pymoo matplotlib seaborn

# 1. Khử trùng NF-UQ trước khi chia tập (xác minh 0.00% trùng Train-Val-Test)
python3 scripts/prepare_nfuq_dedup.py

# 2. Chạy trọn bộ v4 (6 seeds Ablation 2-obj DataSense + 6 seeds NF-UQ-Dedup 3-obj/2-obj + Matched-k Baselines + Wilcoxon + Per-class/FPR)
python3 scripts/run_v4_experiments.py

# 3. Đo chi phí tìm kiếm Baselines
python3 scripts/benchmark_search_cost.py

# 4. Đo End-to-End IDS (.pcap + .json thật) trong Linux Cgroups v2 E1 (1 vCPU, 512M) & E2 (2 vCPU, 1G)
# Yêu cầu: Linux kernel >= 5.x hỗ trợ cgroup2, systemd --user và taskset
python3 scripts/benchmark_end_to_end_real_ids.py
```

---

## 5. Tài liệu tham khảo chính
1. K. Deb et al., *"A fast and elitist multiobjective genetic algorithm: NSGA-II,"* IEEE Trans. Evol. Comput., vol. 6, no. 2, pp. 182–197, 2002.
2. G. Ke et al., *"LightGBM: A Highly Efficient Gradient Boosting Decision Tree,"* NeurIPS, vol. 30, 2017.
3. A. Firouzi et al., *"DataSense: A Real-Time Sensor-Based Benchmark Dataset for Attack Analysis in IIoT with Multi-Objective Feature Selection,"* Electronics, vol. 14, no. 20, Art. 4095, 2025.
4. J. Blank and K. Deb, *"pymoo: Multi-Objective Optimization in Python,"* IEEE Access, vol. 8, pp. 89497–89509, 2020.
5. M. Sarhan, S. Layeghy, and M. Portmann, *"Towards a Standard Feature Set for Network Intrusion Detection System Datasets,"* Mobile Networks and Applications, 2022.
6. G. Chandrashekar and F. Sahin, *"A survey on feature selection methods,"* Computers & Electrical Engineering, vol. 40, no. 1, pp. 16–28, 2014.