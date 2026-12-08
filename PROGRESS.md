# PROGRESS — Nhóm 9 — cập nhật lần cuối: 2026-12-06 22:26 bởi Agent

## Trạng thái hiện tại
- Tuần: 8 / 10   Giai đoạn: Hoàn tất 6 yêu cầu bổ sung của GVHD (v4: NF-UQ khử trùng, Ablation 2-obj vs 3-obj, End-to-End PCAP/JSON, Search Cost, Per-class & FPR)
- Workspace chính: `/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn/` (Windows: `C:\Users\Danh\Documents\dacn\`). Đây là phân vùng NTFS dùng chung giữa Linux và Windows được thống nhất làm nơi làm việc duy nhất. *Lưu ý: Phân vùng NTFS dùng chung qua Linux driver có thể gây sai lệch độ trễ I/O đĩa, cần ghi nhận khi phân tích số đo thời gian.*
- Tình trạng so với lịch: Hoàn thành toàn bộ 6 yêu cầu bổ sung của GVHD (`results/v4_*`), sẵn sàng cập nhật tổng hợp kết quả gửi Thầy và biên soạn báo cáo tuần 8 + luận văn hoàn chỉnh.
- Người đang dùng agent: Nguyễn Thành Danh (Lead)
- Trạng thái phân vai (Roles): Đã chốt theo đúng AGENTS.md:
  * Nguyễn Thành Danh: Lead, lõi NSGA-II
  * Vũ Đức Nam: Data & Baseline
  * Nguyễn Minh Nhật: Edge & Eval (môi trường E1/E2, đo lường, báo cáo)

## Đánh giá theo tuần của đề tài
### Tuần 1 (Đã hoàn thành 100%)
- Danh: Đọc [3], chốt 4 điểm khác biệt tính mới ✅
- Nam: Khảo sát cấu trúc DataSense và NF-UQ ✅
- Nhật: Khảo sát tài liệu, soạn đề cương chi tiết v6 ✅
- Báo cáo: Đã nộp `BaoCao_Tuan1_Nhom9.docx` ✅

### Tuần 2 (Kỹ thuật xong - Báo cáo nợ)
- Danh: Thiết kế bài toán pymoo, mã hóa nhị phân, 3 hàm mục tiêu, quy tắc chọn nghiệm ✅ (trong `nsga2_fs.py` & `common.py`)
- Nam: Thống kê dữ liệu, lấy mẫu phân tầng NF-UQ, chia DataSense theo thời gian ✅ (trong `prepare_data.py`, `prepare_datasense.py`)
- Nhật: Đối chiếu mục 4–5 của [3] ⏳ Chưa hoàn tất (thiếu file văn bản sản phẩm đối chiếu); Tìm hiểu Dockerfile và cgroups ✅
- Báo cáo Tuần 2: Chưa gửi GVHD (đã quá hạn nhiều tuần, cần hoàn thiện và gửi bù ngay).

### Tuần 3 (Kỹ thuật xong)
| Việc | Người phụ trách | Hạn | Trạng thái | Sản phẩm (file) | Ghi chú |
|---|---|---|---|---|---|
| Module LightGBM wrapper, hàm chấm điểm chung | Danh | T4 | ✅ Xong | `data/common.py` | Chuẩn hóa 150 cây, auto-detect nhãn |
| Xuất Parquet, kiểm tra rò rỉ | Nam | T4 | ✅ Xong | `data/*.parquet` | Đã có 71 và 39 đặc trưng |
| Baseline All, Random, MI, LGBM Importance | Nam | T5 | ✅ Xong | `results/base_*_s42/` | Bảng số liệu đối chứng ban đầu |
| Giả lập E1/E2 độc lập bằng Linux CPU affinity | Nhật | T6 | ✅ Xong | `scripts/benchmark_edge.py` | Giả lập 1 vCPU (E1) và 2 vCPUs (E2) |
| Script benchmark (warm-up 10, lặp 30) | Nhật | T7 | ✅ Xong | `scripts/benchmark_edge.py` | Đo latency và peak RAM sơ bộ (tracemalloc / RSS quy trình) |
| Báo cáo tiến độ Tuần 3 cho GVHD | Nhật (Chủ biên), Danh | CN | ✅ Xong | `BaoCao_Tuan3_Nhom9.docx` | Đã gửi mail GVHD |

### Tuần 4 (Hoàn tất thực nghiệm đa seed v2 - Báo cáo nợ)
| Việc | Người phụ trách | Hạn | Trạng thái | Sản phẩm (file) | Ghi chú |
|---|---|---|---|---|---|
| Chạy lại 5 baseline chuẩn hóa v2 (DataSense s42) | Nam, Danh | T2 | ✅ Xong | `results/v2_base_datasense_s42/` | 20 random runs/k |
| Chạy lại NSGA-II v2 (DataSense s42) | Danh | T3 | ✅ Xong | `results/v2_ds_s42/` | 480 evals; Delta: k=17 F1=0.9700; Knee: k=13 F1=0.9501 |
| Chạy lại 5 baseline chuẩn hóa v2 (NF-UQ s42) | Nam, Danh | T4 | ✅ Xong | `results/v2_base_nfuq_s42/` | 20 random runs/k |
| Chạy lại NSGA-II v2 trên NF-UQ (s42) | Danh | T4 | ✅ Xong | `results/v2_nfuq_s42/` | 477 evals; Delta: k=13 F1=0.8808; Knee: k=9 F1=0.8396 |
| Mở rộng thực nghiệm đa seed v2 | Danh, Nam | T5 | ✅ Xong | `results/` | DataSense s42–s47 (6 seeds); NF-UQ s42–s47 (6 seeds) |
| Đo hiệu năng biên E1/E2 với giới hạn RAM cứng | Nhật | T6 | ⏳ Kế hoạch | `results/edge_benchmark_summary_v2.csv` | Chờ giải pháp giới hạn RAM cứng (cgroup/Docker) |
| Báo cáo tiến độ Tuần 4 cho GVHD | Danh (Chủ biên) | CN 08/11 | ✅ Đã soạn | `BaoCao_Tuan4_Nhom9.docx` | Đã tạo xong file, sẵn sàng gửi GVHD |

### Tuần 5 (09/11 – 15/11/2026)
| Việc | Người phụ trách | Hạn | Trạng thái | Sản phẩm (file) | Ghi chú |
|---|---|---|---|---|---|
| Rà soát, kiểm định độc lập số liệu v2 (Bước 1) | Danh | T4 | ✅ Xong | Báo cáo kiểm tra bước 1 | Phát hiện sai lệch std k, lệch s42, và so sánh lệch k |
| Sửa đổi tài liệu đồng bộ PROGRESS.md & README (Bước 2) | Danh | T5 | ✅ Xong | `PROGRESS.md`, `results/README.md` | Chuẩn hóa thông tin minh bạch, chính xác |
| Chạy Baseline đối chứng tại đúng k của NSGA-II (Bước 3) | Nam, Danh | T6 | ✅ Xong | `results/v3_base_...` | Đã hoàn tất 12 lượt chạy (6 seeds x 2 tập dữ liệu) |
| Kiểm định thống kê Wilcoxon theo cặp cùng k | Danh | T7 | ✅ Xong | `results/v3_wilcoxon_summary.csv` | Thống kê 16 cặp đối chứng qua 6 seeds |
| Hoàn thiện gửi Báo cáo Tuần 2 & Tuần 4 (bù) | Nam, Danh | T6 | ✅ Đã soạn | `BaoCao_Tuan2_Nhom9.docx`, `BaoCao_Tuan4_Nhom9.docx` | Sẵn sàng gửi Thầy Phước |
| Soạn và gửi Báo cáo Tuần 5 | Nam (Chủ biên) | CN 15/11 | ✅ Đã soạn | `BaoCao_Tuan5_Nhom9.docx` | Đã tạo xong file, sẵn sàng gửi GVHD |

### Tuần 6 (16/11 – 22/11/2026)
| Việc | Người phụ trách | Hạn | Trạng thái | Sản phẩm (file) | Ghi chú |
|---|---|---|---|---|---|
| Thống kê tần suất đặc trưng, khảo sát độ nhạy $\delta$ trên Validation & phân tích Knee | Danh | T4 | ✅ Xong | `results/delta_sensitivity_val.csv`, `results/kiemtra_21-11/B2_so_sanh_knee_chuanhoa.csv` | Thuần túy trên Validation qua 6 seeds |
| Kiểm tra trùng lặp mẫu Test–Train & đánh giá F1 trên tập Test khử trùng | Nam | T5 | ✅ Xong | `scripts/analyze_duplicates_and_sensitivity.py`, `results/duplicate_test_f1_analysis.csv` | DataSense trùng 1,74%; NF-UQ trùng 64,14% |
| Đo kiểm E1/E2 bằng Linux Cgroups v2 (24 kịch bản) & vẽ bộ 5 biểu đồ từ CSV | Nhật | T6 | ✅ Xong | `scripts/benchmark_real_edge.py`, `results/real_edge_benchmark_summary.csv`, `results/figures/` | MemoryMax=512M/1G + taskset |
| Rà soát độc lập toàn diện 35 hạng mục giữa code, CSV và tài liệu | Cả nhóm | T7 | ✅ Xong | `results/kiemtra_21-11/BaoCaoKiemTra.md` | Đồng nhất 100% số liệu gốc |
| Soạn và gửi Báo cáo Tuần 6 | Nhật (Chủ biên) | CN 22/11 | ✅ Đã soạn | `BaoCao_Tuan6_Nhom9.docx` | Đã tạo xong file, sẵn sàng gửi GVHD |

### Tuần 7 (23/11 – 29/11/2026)
| Việc | Người phụ trách | Hạn | Trạng thái | Sản phẩm (file) | Ghi chú |
|---|---|---|---|---|---|
| Hoàn thiện báo cáo đối chiếu phương pháp & cấu hình với công trình gốc [3] | Nhật, Danh | T4 | ✅ Xong | `docs/DoiChieu_DataSense_BaiBaoGoc.docx`, `.md` | Làm rõ 4 điểm khác biệt thực nghiệm |
| Kiểm định độc lập đa seed trên cả Macro-F1 và MCC (toàn bộ & khử trùng) | Nam, Danh | T5 | ✅ Xong | `results/kiemtra_21-11/A1_tonghop_seed.csv`, `results/duplicate_test_f1_analysis.csv` | Đồng bộ trung bình ± std (`ddof=1`) qua 6 seeds |
| Phân tích cấu trúc mặt Pareto 2D/3D, nhật ký `cache.pkl` và chuẩn hóa Knee min-max | Danh | T6 | ✅ Xong | `results/kiemtra_21-11/B2_so_sanh_knee_chuanhoa.csv`, `results/v2_*/cache.pkl` | Tách 47/144 (DataSense) và 66/137 (NF-UQ) nghiệm biên 2D |
| Phân tích kịch bản đo biên Cgroups v2 E1/E2 ở cả Batch 1 & Batch 1024 | Nhật | T7 | ✅ Xong | `results/real_edge_benchmark_summary.csv` | 24/24 kịch bản `oom_killed=False`, kích thước mô hình cố định |
| Soạn và gửi Báo cáo Tuần 7 | Danh (Chủ biên) | CN 29/11 | ✅ Đã soạn | `BaoCao_Tuan7_Nhom9.docx` | Đã tạo xong file từ mẫu chuẩn Tuần 5, sẵn sàng gửi GVHD |

### Tuần 8 (30/11 – 06/12/2026) — Thực nghiệm bổ sung v4 theo phản hồi GVHD
| Việc | Người phụ trách | Hạn | Trạng thái | Sản phẩm (file) | Ghi chú |
|---|---|---|---|---|---|
| YC 1: Khử trùng NF-UQ trước khi chia tập (66.438 dòng, 0% trùng) & chạy lại 6 seeds + Baseline matched-k + Wilcoxon | Nam, Danh | CN | ✅ Xong | `data/nfuqnids_dedup.parquet`, `results/v4_nfuq_dedup_*`, `results/v4_nfuq_dedup_wilcoxon.csv` | Delta vượt LGBM Imp `+1,17` đ%, Knee vượt `+10,77` đ% |
| YC 2: Ablation Study NSGA-II 2 mục tiêu `(f1,f2)` vs 3 mục tiêu `(f1,f2,f3)` (6 seeds x 2 tập) | Danh | CN | ✅ Xong | `results/v4_ablation_2obj_vs_3obj_summary.csv`, `results/v4_ablation_per_seed.csv` | 2-obj gọn Pareto 2x, tiết kiệm 533s/seed trên NF-UQ, tăng Knee F1 |
| YC 3: Đo `t_extract`, `t_pred`, `t_total` End-to-End trên 5 cặp `.pcap` + `.json` thật DataSense trong Cgroups v2 E1/E2 | Nhật, Danh | CN | ✅ Xong | `scripts/benchmark_end_to_end_real_ids.py`, `results/v4_end_to_end_ids/end_to_end_real_pcap_summary.csv` | `t_extract` chiếm 88–99,96%; Delta giảm `t_total` 27–41%, Knee giảm 41–50% |
| YC 4: So sánh chi phí tìm kiếm (Search Cost) NSGA-II vs Baselines | Nam, Danh | CN | ✅ Xong | `results/v4_search_cost/baselines_search_cost_s42.csv` | Đối chiếu 5,6–22,5s (LGBM Imp) vs 14,4–63,8 phút (NSGA-II 2-obj) |
| YC 5: Confusion Matrix, Precision/Recall/F1 từng lớp & FPR/FNR trên cả 2 tập (6 seeds) | Nhật, Nam | CN | ✅ Xong | `results/v4_per_class_metrics/` (CSV + PNG) | Làm rõ ưu thế NSGA-II bảo vệ lớp hiếm & nguyên nhân FPR trên NF-UQ |
| YC 6: Chốt cấu hình chính $\delta = 0{,}01$, giữ Knee làm phương án đối chứng | Cả nhóm | T7 | ✅ Chốt theo GVHD | `PROGRESS.md` | Đã khóa quy tắc thống nhất toàn đề tài |

## Bàn giao giữa các bạn
| Từ | Cho | Sản phẩm | Hạn | Đã giao? |
|---|---|---|---|---|
| Nam | Danh | File Parquet sạch DataSense 10s & NF-UQ | T2 | ✅ Đã giao (`data/*.parquet`) |
| Danh | Nam, Nhật | Module `common.py` và hàm chấm điểm | T3 | ✅ Đã giao (`data/common.py`) |
| Nhật | Cả nhóm | Môi trường giả lập E1/E2 & script đo chuẩn | T3 | ✅ Đã giao (`scripts/benchmark_edge.py`) |
| Nhật | Cả nhóm | Tài liệu đối chiếu mục 4–5 của [3] | T2 (nợ) | ❌ Chưa giao đủ (còn thiếu trích xuất chi tiết Bảng 8 của PDF [3]) |

## Vấn đề phát sinh / đã giải quyết
- **Môi trường biên E1/E2 và giới hạn RAM:** Bản v1 (`scripts/benchmark_edge.py`) sử dụng `os.sched_setaffinity`; bản nâng cấp (`scripts/benchmark_real_edge.py` và `scripts/benchmark_end_to_end_real_ids.py`) đã tích hợp đầy đủ giới hạn cứng RAM 512MB/1GB qua Linux Cgroups v2 (`systemd-run --user --scope -p MemoryMax=512M/1G -p MemorySwapMax=0`) kết hợp `taskset`.
- **Thống nhất không gian làm việc:** Sử dụng duy nhất phân vùng NTFS `/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn/` (Windows: `C:\Users\Danh\Documents\dacn\`) làm thư mục làm việc chính của dự án để đảm bảo tính đồng bộ giữa hai hệ điều hành dual-boot.
- **Tiến độ báo cáo tuần:** Chuẩn bị cập nhật tệp tổng hợp kết quả v4, Báo cáo Tuần 8 và bản thảo Luận văn hoàn chỉnh gửi Thầy Phước.

## Quyết định đã chốt
- 2026-10-19: Chọn cửa sổ 10 giây (30.030 mẫu, 71 đặc trưng) cho DataSense IIoT 2025.
- 2026-10-19: Chia dữ liệu DataSense theo trục thời gian trong từng kịch bản (60% train / 20% val / 20% test).
- 2026-10-19: Cố định 150 cây cho LightGBM khi đo kiểm đối chứng baseline để bảo đảm so sánh thời gian công bằng.
- 2026-10-19: Hoàn thiện đề cương chi tiết v6 (`DeCuong_DeTai_DACN_Nhom9_v6.docx`).
- 2026-10-28: Thêm quy tắc làm việc AI Agent (`AGENTS.md`) và khởi tạo `PROGRESS.md`.
- 2026-10-28: Hoàn tất bản vá mã nguồn toàn diện: tách `common.py`, cố định hàm `evaluate_solution` 150 cây, lưu `cache.pkl` ra đĩa, kiểm tra cứng $d \in (71, 39)$, sửa lỗi resume checkpoint và cố định labels tính Macro-F1.
- 2026-10-28: Chốt lại vai trò nhóm đúng theo `AGENTS.md`.
- 2026-11-01: Hoàn tất script đo lường biên `scripts/benchmark_edge.py` và hoàn thành `BaoCao_Tuan3_Nhom9.docx`.
- 2026-11-06: Hoàn tất 10 bản vá A.1–A.10 (resume gen, băm cache, đo ngẫu nhiên 5k mẫu, Knee xác định trên $(f_1, f_2)$, độc lập random mask, whitelist 71 feats, chẩn đoán shortcut).
- 2026-11-06: Thống nhất chạy lại toàn bộ thuật toán mới (kết quả lưu `results/v2_...`, không ghi đè kết quả cũ) để đảm bảo tính nhất quán khoa học 100%.
- 2026-12-05 (Theo phản hồi chính thức của GVHD): **Chốt $\delta = 0{,}01$ (1 điểm phần trăm trên Validation) làm cấu hình thực nghiệm chính; giữ Knee làm phương án đối chứng.** Khử trùng NF-UQ-NIDS-v2 trước khi chia tập (`nfuqnids_dedup.parquet`, 66.438 dòng, 0% trùng Train–Test).

## Quyết định đang chờ
1. **Số lượng seed thực nghiệm:** Đã chạy đồng nhất đủ 6 seeds (s42–s47) cho toàn bộ thực nghiệm v2, v3 và v4 (DataSense, NF-UQ khử trùng, Ablation 2-obj vs 3-obj).
2. **Trích xuất chi tiết Bảng 8 của bài báo gốc [3]:** Còn chờ thành viên Nguyễn Minh Nhật bổ sung số liệu nguyên văn từ PDF [3].
3. **Khung chương báo cáo cuối (6 chương):** Sẵn sàng tích hợp toàn bộ kết quả v4 (YC 1–6) vào `LuanVan_DoAnChuyenNganh_Nhom9.docx` và tệp tổng hợp kết quả gửi Thầy.

## Nhật ký phiên làm việc (mới nhất ở trên)
- 2026-12-07: Hoàn tất Yêu cầu 7 (Notebook độc lập `.ipynb`) và xuất bản báo cáo tổng hợp kết quả v2 gửi GVHD:
  + Tạo và chạy kiểm thử thành công `22/22` code cells (kèm lưu sẵn output & 7 biểu đồ) cho tệp `DACN_Nhom9_NSGA2_IDS_Full_Pipeline.ipynb` (`1,5 MB`, 35 cells: 13 Markdown + 22 Code, chạy được trên Google Colab / Jupyter, không phụ thuộc `.py` ngoài, hỗ trợ `RUN_MODE = "quick"` và `"full"`, ghi rõ điều kiện Linux Cgroups v2).
  + Bổ sung chỉ số **Throughput (packets/s, windows/s)** và **CPU Duty Cycle (%)** vào `results/v4_end_to_end_ids/end_to_end_real_pcap_summary_with_throughput.csv` (trên lũ DoS E1, NSGA-II Delta tăng thông lượng `+70,3%` từ `88.036 -> 149.957` gói/s; Knee tăng `+99,0%` lên `175.193` gói/s).
  + Biên dịch hoàn chỉnh `KetQua_ThucNghiem_DoAn_Nhom9_v2.docx` (`1,8 MB`, qua `scripts/generate_ketqua_doan_v2.py`) đáp ứng trọn vẹn 7/7 yêu cầu bổ sung của Thầy Phước.
- 2026-12-06: Hoàn tất trọn bộ 6 yêu cầu bổ sung của GVHD (`results/v4_*`) và đồng bộ về thư mục chính:
  + YC 1 (NF-UQ khử trùng 66.438 dòng, 0% trùng): Delta ($k=14{,}67$) đạt `Test F1 = 0,8214 ± 0,0056`, vượt `LGBM Imp` `+1,17` đ% (5/6 seeds), vượt `Boruta` `+1,15` đ% (5/6), vượt `MI` `+3,47` đ% (6/6), vượt `Random` `+2,67` đ% (6/6); Knee ($k=6{,}83$) vượt `LGBM Imp` `+10,77` đ% và `Boruta` `+12,41` đ% (6/6).
  + YC 2 (Ablation 2-obj vs 3-obj, 6 seeds x 2 tập): 2-obj rút gọn mặt Pareto ~2–2,6x (`24 -> 9,3–12,3`), tiết kiệm 13,1% thời gian tìm kiếm trên NF-UQ (bỏ 533,2s đo $f_3$), tăng Knee F1 `+0,93` đến `+1,23` đ%, trong khi Delta F1 khác biệt không có ý nghĩa thống kê ($p = 0,3125$ và $p = 0,4375$).
  + YC 3 (End-to-End trên 5 cặp `.pcap` + `.json` thật của DataSense trong Cgroups v2 E1/E2): `t_extract` chiếm 88–99,96% `t_total`; trên lũ DoS (`123.867` gói/10s, E1), `NSGA2_Delta` giảm `t_total` từ `1.407,0 ms` xuống `826,0 ms` (**`-41,3%`**) và `Knee` xuống `707,0 ms` (**`-49,7%`**), `0/50` kịch bản bị OOM.
  + YC 4 & 5: Hoàn tất đo chi phí tìm kiếm Baselines vs NSGA-II, Confusion Matrix, Recall/F1 từng lớp và FPR/FNR cho cả DataSense và NF-UQ-Dedup.
  + Bước tiếp theo: Cập nhật tệp tổng hợp kết quả `KetQua_ThucNghiem_DoAn_Nhom9.docx` (v2), Báo cáo Tuần 8 và bản thảo Luận văn 6 chương.
- 2026-11-29: Khởi tạo và xuất bản `BaoCao_Tuan7_Nhom9.docx` (Chủ biên: Nguyễn Thành Danh) qua `scripts/generate_baocao_tuan7.py` theo đúng mẫu chuẩn XML của `BaoCao_Tuan5_Nhom9.docx`:
  + Tổng hợp báo cáo đối chiếu với công trình gốc [3], thống kê kiểm định đa seed cho cả hai chỉ số Macro-F1 và MCC (trên toàn bộ tập Test và phần Test không trùng lặp), phân tích cấu trúc nghiệm không trội 2D/3D trên mặt trước Pareto (47/144 nghiệm trên DataSense, 66/137 nghiệm trên NF-UQ), kiểm tra tỷ lệ khớp `cache.pkl` (2.879/2.880 và 2.867/2.880), đối chiếu nghiệm Knee chuẩn hóa min-max, và phân tích đầy đủ 24 kịch bản đo biên Cgroups v2 E1/E2 ở cả hai chế độ `Batch = 1` và `Batch = 1024`.
  + Điểm dừng: Đã hoàn tất tệp `BaoCao_Tuan7_Nhom9.docx`. Bước tiếp theo: Gửi email báo cáo tuần cho Thầy Phước và triển khai giai đoạn Tuần 8–9.
- 2026-11-22: Khắc phục toàn diện 4 nhóm vấn đề phản biện sâu (Hình mâu thuẫn với chữ, Phát biểu quá mức so với dữ liệu, Thông tin bài báo gốc [3], Cấu trúc luận văn 6 chương & trích dẫn [1]..[6]) và khởi tạo `BaoCao_Tuan6_Nhom9.docx` (Chủ biên: Nguyễn Minh Nhật):
  + Tạo và chạy `scripts/analyze_duplicates_and_sensitivity.py` xuất 2 tệp CSV mới: `results/duplicate_test_f1_analysis.csv` (lượng hóa F1 trên phần Test không trùng Train: DataSense `0.9753` Full / `0.9710 ± 0.0022` Delta; NF-UQ giảm từ `0.8872` xuống `0.8211` Full và từ `0.8804 ± 0.0020` xuống `0.8080 ± 0.0042` Delta do 64,14% dòng Test trùng Train) và `results/delta_sensitivity_val.csv` (khảo sát độ nhạy $\delta$ thuần túy trên Validation qua 6 seeds).
  + Vẽ lại Hình 1 (chỉ dùng `Val Macro-F1`, tách biên không trội 2D $(f_1, f_2)$ và các điểm giữ lại do nhiễu $f_3$), Hình 4 (độ nhạy $\delta$ trên Validation cho cả Seed 42 và TB 6 seeds $\pm$ std) và Hình 5 (tách riêng từng tập dữ liệu kèm `Median ± IQR` từ `results/real_edge_benchmark_summary.csv`).
  + Biên dịch lại `LuanVan_DoAnChuyenNganh_Nhom9.docx`, `docs/DoiChieu_DataSense_BaiBaoGoc.docx` / `.md` và xuất `BaoCao_Tuan6_Nhom9.docx` qua `scripts/generate_baocao_tuan6.py`.
- 2026-11-21: Hoàn tất kiểm tra độc lập toàn diện 8 nhóm mục (A–H) theo yêu cầu Lead; xuất bản tệp báo cáo `results/kiemtra_21-11/BaoCaoKiemTra.md` kèm 7 bảng CSV phụ trợ. Được Lead phê duyệt phương án chuẩn hóa toàn diện tài liệu: Đã hoàn tất đính chính toàn bộ Slide bảo vệ (`docs/Slide_BaoVe_DoAn_Nhom9.md`), Báo cáo đối chiếu (`docs/DoiChieu_DataSense_BaiBaoGoc.md`), mã nguồn luận văn (`scripts/build_full_thesis_docx.py`) và script vẽ hình (`scripts/plot_paper_figures.py`) theo đúng số liệu thực tế từ CSV v3/v2. Điểm dừng: Toàn bộ tài liệu báo cáo và mã nguồn đã đồng nhất 100% với số liệu gốc thực nghiệm. Bước tiếp theo: Họp nhóm chốt các quyết định treo và gửi báo cáo tuần bù cho GVHD.

## Báo cáo tuần
| Tuần | Chủ biên | Đã gửi GVHD? | Phản hồi của GVHD |
|---|---|---|---|
| Tuần 1 | Danh | Đã nộp (`BaoCao_Tuan1_Nhom9.docx`) | Đã hoàn tất |
| Tuần 2 | Nam | Đã soạn nháp (`BaoCao_Tuan2_Nhom9.docx`) | Chưa gửi GVHD (quá hạn, cần gửi bù ngay) |
| Tuần 3 | Nhật | Đã nộp (`BaoCao_Tuan3_Nhom9.docx`) | Đã gửi mail GVHD |
| Tuần 4 | Danh | Đã soạn (`BaoCao_Tuan4_Nhom9.docx`) | Sẵn sàng gửi Thầy Phước |
| Tuần 5 | Nam | Đã soạn (`BaoCao_Tuan5_Nhom9.docx`) | Sẵn sàng gửi Thầy Phước |
| Tuần 6 | Nhật | Đã soạn (`BaoCao_Tuan6_Nhom9.docx`) | Sẵn sàng gửi Thầy Phước |
| Tuần 7 | Danh | Đã soạn (`BaoCao_Tuan7_Nhom9.docx`) | Sẵn sàng gửi Thầy Phước |
| Tuần 8 | Nam | Đã soạn (`BaoCao_Tuan8_Nhom9.docx`) | Sẵn sàng gửi Thầy Phước |
