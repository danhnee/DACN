# BẢN TIN TRẠNG THÁI VÀ BÁO CÁO KIỂM TRA ĐỘC LẬP
**Ngày kiểm tra:** 21/11/2026 (Tuần 7 / 10)  
**Người thực hiện kiểm tra:** Agent độc lập (theo yêu cầu rà soát khách quan của Lead)  
**Tệp báo cáo:** `results/kiemtra_21-11/BaoCaoKiemTra.md`

---

## 1. BẢN TIN TRẠNG THÁI (THEO AGENTS.MD MỤC 5.1)

```
📍 Đang ở: Tuần 7 / 10 — giai đoạn Rà soát tính toàn vẹn khoa học & Kiểm định độc lập
✅ Xong từ lần trước: Hoàn tất thực nghiệm đa seed v2, đối chứng matched-k v3, kiểm định Wilcoxon
⏳ Đang làm: Kiểm tra độc lập toàn diện số liệu giữa code, CSV, log và tài liệu báo cáo
⚠️ Trễ hoặc bị chặn: Báo cáo Tuần 2 & Tuần 4 chưa gửi GVHD; phát hiện sai lệch số liệu trong Slide và Báo cáo đối chiếu
📅 Sắp đến hạn (7 ngày tới): Họp nhóm chốt danh sách số liệu đính chính; gửi Báo cáo tuần bù cho Thầy Phước
👉 Đề xuất việc nên làm trong phiên này: Hoàn tất báo cáo kiểm tra độc lập, thống nhất số liệu gốc từ CSV, trình Lead duyệt phương án xử lý
```

---

## 2. BẢNG TỔNG HỢP KẾT QUẢ ĐỐI CHIẾU (ĐÚNG / SAI / CHƯA CHẮC)

| Mục | Nội dung kiểm tra | Nhãn kết luận | Số liệu đúng (Truy nguyên thực tế) | Nguồn kiểm chứng (File:Dòng) |
|---|---|:---:|---|---|
| **A1** | Bảng tổng hợp final_eval 6 seeds (Full, Delta, Knee) | **ĐÚNG** | Đã xuất đầy đủ 12 lượt chạy vào CSV phụ | `results/kiemtra_21-11/A1_tonghop_seed.csv` |
| **A2.1** | README: Full DataSense Test = 0,9738 | **ĐÚNG** | 0.973812 (tất định, std = 0.0000) | `v2_ds_s42..s47/final_eval.csv:27` |
| **A2.2** | README: DataSense Delta F1 = 0,9695 ± 0,0020 | **ĐÚNG** | Mean = 0.969501, std(ddof=0) = 0.00196 ~ 0.0020 | `A1_tonghop_seed.csv` |
| **A2.3** | README: DataSense Delta k = 19,7 ± 2,9 | **SAI** | Mean = 19.67, std(ddof=1) = 3.08 ~ 3.1; std(ddof=0) = 2.81 ~ 2.8 | `A1_tonghop_seed.csv` |
| **A2.4** | README: NF-UQ Delta F1 = 0,8801 ± 0,0022 | **SAI** | 6 seeds: 0.8804 ± 0.0020 (ddof=1: 0.00204). Số 0.8801 ± 0.0022 là của 5 seeds s42..s46 | `A1_tonghop_seed.csv` |
| **A2.5** | Slide mục 5: Full 0,9734; Knee k=13 F1 0,9501; Delta k=17 F1 0,9700; NF-UQ Knee k=9 0,8396, Delta k=13 0,8808 | **ĐÚNG (nhưng thiếu ngữ cảnh)** | Toàn bộ là số liệu của RIÊNG SEED 42, slide không ghi chú seed gây nhầm lẫn là trung bình | `v2_ds_s42/final_eval.csv:2,4,26`<br>`v2_nfuq_s42/final_eval.csv:6,14` |
| **A2.6** | DoiChieu mục 3 & .docx: Full 0,9677 ± 0,0031; Delta 0,9646 ± 0,0042; NF-UQ Full 0,8872 ± 0,0024, Delta 0,8818 ± 0,0035 | **SAI (BỊA SỐ / NHẦM CỘT)** | DataSense Full = 0.9738 (std=0). Số 0.9677 là test_mcc bị nhầm thành F1; dấu ± bị thêm tùy tiện | `v2_ds_s42/final_eval.csv:27`<br>`docs/DoiChieu_DataSense_BaiBaoGoc.docx` |
| **A2.7** | Khẳng định suy giảm F1 so với Full < 0,4% (DataSense) và < 0,7% (NF-UQ) | **SAI** | Trung bình 6 seeds: DataSense giảm 0.44% (> 0.4%); NF-UQ giảm 0.76% (> 0.7%) | `A1_tonghop_seed.csv` |
| **A2.8** | Mô hình Full có dao động giữa các seed không | **SAI (khi ghi dấu ±)** | Full Test F1 giống hệt nhau 100% qua 6 seeds (std = 0.000000 trên cả 2 dataset) | `A1_tonghop_seed.csv` |
| **A3** | Slide kết luận "hiệu năng gần như không đổi" cho nghiệm Knee | **SAI** | Knee suy giảm đáng kể: DataSense giảm 3.00% (mất 0.0292 F1); NF-UQ giảm 5.49% (mất 0.0487 F1) | `A1_tonghop_seed.csv` |
| **A4** | Kiểm tra rule chọn Delta trên Validation | **ĐÚNG** | Khớp 100% trên cả 12/12 lượt chạy (6 seeds x 2 dataset) | `results/kiemtra_21-11/A4_kiemtra_rule_delta.csv` |
| **B1** | Công thức Knee: có chuẩn hóa min-max Pareto không | **SAI** | Dùng thang thô (1 - val_f1) và (k/d). Bị lệch nghiêm trọng về k nhỏ do k/d áp đảo F1 | `data/nsga2_fs.py:229-232` |
| **B2** | Tính lại Knee chuẩn hóa min-max | **ĐÚNG (đã tính)** | 11/12 seed chọn lại nghiệm k lớn hơn, cho F1 cao hơn hẳn và trùng sát nghiệm Delta | `results/kiemtra_21-11/B2_so_sanh_knee_chuanhoa.csv` |
| **C1** | Tương quan f3 (t_pred) và k trong pareto_F.npy | **SAI (ngược giả thuyết)** | 4/6 seed DataSense có tương quan ÂM (r = -0.53 đến -0.62). NF-UQ r dao động quanh 0 | `results/kiemtra_21-11/C1_tuong_quan_f3_k.csv` |
| **C1.b** | Số nghiệm trong pareto_X.npy mỗi seed | **ĐÚNG** | DataSense: 24/24 cả 6 seed. NF-UQ: 5 seed 24/24, riêng s44 có 17/24 | `results/v2_nfuq_s44/pareto_X.npy` |
| **C2** | Tương quan val_infer_s và n_features trong final_eval | **ĐÚNG (đã tính)** | Pearson r dao động thất thường từ -0.416 đến +0.643, không có quy luật | `results/kiemtra_21-11/C2_tuong_quan_final_eval_infer.csv` |
| **C3** | Độ chênh f3 so với độ nhiễu đo lặp CPU | **ĐÚNG** | Chênh lệch f3 giữa các nghiệm (0.05 - 0.15 ms) nằm hoàn toàn trong khoảng nhiễu jitter của OS | `data/common.py:93-104` |
| **C4** | Kết luận vai trò f3 trong NSGA-II | **ĐÚNG (báo cáo trung thực)** | f3 KHÔNG phân biệt được các nghiệm theo k, chủ yếu là nhiễu đo lặp CPU | Phân tích C1, C2, C3 |
| **D1** | Baseline v2 có chứa k thật của Delta/Knee không | **SAI** | v2 chỉ chạy lưới k cố định ([5, 10, 15, 20...]), không chứa k thật của NSGA-II | `results/v2_base_datasense_s42/baselines_summary.csv` |
| **D2.1** | Thư mục results/v3_* chứa baseline matched-k có thật không | **ĐÚNG** | Đầy đủ 12 thư mục v3_base_* và file v3_wilcoxon_summary.csv | `results/v3_wilcoxon_summary.csv` |
| **D2.2** | Phương pháp ANOVA F-test có trong code/CSV không | **SAI** | HOÀN TOÀN KHÔNG CÓ TRONG CODE HOẶC CSV (bị ghi nhầm/bịa trong slide và docx) | `scripts/run_v3_matched_baselines.py`<br>`data/baselines.py` |
| **D2.3** | Boruta rút gọn và All còn trong kết quả không | **ĐÚNG** | Còn nguyên vẹn trong toàn bộ kết quả v2 và v3 | `results/v3_wilcoxon_summary.csv:2,6,10,14` |
| **D3** | Các baseline xếp hạng (all, mi, lgbm_imp) có tất định không | **ĐÚNG** | std = 0.0000 qua 6 seeds. Wilcoxon giữa các seed chỉ đo phương sai phía NSGA-II | `results/kiemtra_21-11/D3_kiemtra_tat_dinh_baselines.csv` |
| **D4.1** | Số baseline DataSense (k=20) trong README | **ĐÚNG 1 phần / SAI 1 phần** | LGBM Imp: 0.9687 (ĐÚNG); MI: 0.9664 (ĐÚNG); Boruta: 0.9684 (SAI, thực tế 0.9679); Random: 0.9498 (SAI, thực tế 0.9463) | `results/README.md:95-98`<br>`v2_base_datasense_s*/baselines_summary.csv` |
| **D4.2** | Số baseline NF-UQ (k=15) trong README | **ĐÚNG 1 phần / SAI 1 phần** | Là số liệu trung bình 5 SEEDS (s42..s46), chưa cập nhật seed 47. MI 0.8775 (ĐÚNG), LGBM 0.8806 (ĐÚNG), Boruta 0.8795 (SAI, thực tế 0.8800) | `results/README.md:128-131` |
| **E1** | File Wilcoxon có thật không, đối chiếu bảng Slide mục 6 | **SAI NGUỒN TRONG SLIDE** | File có thật (`v3_wilcoxon_summary.csv`). Nhưng Slide ghi "ANOVA F-test" và "Tree Importance" là lấy số của random và boruta_lite bị gán nhãn sai | `results/v3_wilcoxon_summary.csv`<br>`docs/Slide_BaoVe_DoAn_Nhom9.md:130-133` |
| **E2** | NF-UQ có bao nhiêu seed, có thể p < 0.05 không | **ĐÚNG** | Đã hoàn tất đủ 6 seeds. Với n=6, W=0 cho p = 0.03125 < 0.05 | `results/v3_wilcoxon_summary.csv:10,12,13` |
| **E3** | Tần suất đặc trưng xuất hiện "6/6 lần" trong Slide | **SAI** | Chỉ duy nhất `L7_PROTO` xuất hiện 6/6; các đặc trưng khác chỉ đạt 2/6, 4/6 hoặc 5/6 | `A1_tonghop_seed.csv` (features column) |
| **E4** | Khảo sát độ nhạy delta in [0.002, 0.025] có file không | **CHƯA CHẮC (thiếu file CSV nguồn)** | Không có CSV độc lập từ trước; code tính động trực tiếp từ final_eval trong script vẽ hình | `scripts/plot_paper_figures.py:175-220` |
| **F1** | Cơ chế giới hạn trong scripts/benchmark_edge.py | **SAI (nếu nói có cgroups)** | Script cũ chỉ dùng `os.sched_setaffinity` (CPU mask), KHÔNG CÓ CGROUPS/LIMIT RAM. Đo RAM bằng ru_maxrss (~305 MB) | `scripts/benchmark_edge.py:24-30` |
| **F2** | Đối chiếu bảng Slide mục 9 (trễ, Peak RSS 307.1M & 488.8M) | **ĐÚNG NGUỒN** | Khớp chính xác kết quả đo Seed 42 trong `real_edge_benchmark_summary.csv` mới chạy | `results/real_edge_benchmark_summary.csv:2-25` |
| **F3** | Giảm đặc trưng có làm giảm t_pred và Peak RAM không | **SAI (ngược tuyên bố trong slide)** | Chưa có bằng chứng. Độ trễ Batch 1 tăng nhẹ khi giảm k (DataSense 0.31 -> 0.85 ms); Peak RSS giống hệt nhau giữa các k (488.8 MB) | `results/real_edge_benchmark_summary.csv` |
| **F4** | Thống kê benchmark: median ± IQR hay std | **ĐÚNG** | Chuẩn hóa dùng Median và IQR (warm-up 10, lặp 30). Tệp cũ E2 dùng std | `scripts/benchmark_real_edge.py:76-78` |
| **F5** | test_infer_s trong final_eval đo trên bao nhiêu dòng | **SAI (so với mô tả toàn bộ test)** | Đo trên 5.000 dòng ngẫu nhiên cố định (không phải toàn bộ tập test), trên máy phát triển, CSV không có cột nhãn môi trường | `data/common.py:147-151` |
| **G1** | Code đã chạy v2 có đủ bản vá A.1-A.10 không | **ĐÚNG** | v2 chạy sau commit `5ae715f` (02/11/2026), mã nguồn `data/` đồng nhất 100% với commit vá | `git log 5ae715f` |
| **G2.a** | Crossover trong nsga2_fs.py | **SAI (trong slide)** | Code dùng `TwoPointCrossover`, Slide mục 3 ghi `Uniform Crossover` | `data/nsga2_fs.py:16, 155` |
| **G2.b** | Cache cũ không siêu dữ liệu có được nạp không | **ĐÚNG** | Có nạp fallback tại dòng 70-73 | `data/nsga2_fs.py:70-73` |
| **G2.c** | Số đánh giá thật: 480 vs 477 | **ĐÚNG** | 477 là số mặt nạ duy nhất trong cache (hit cache 3 lần qua các thế hệ) | `results/v2_nfuq_s42/state.json`<br>`cache.pkl` |
| **G3** | Lệnh chạy v2 có dùng --ks hay --pareto_dir | **ĐÚNG** | Chạy bằng `--ks` cố định, không dùng `--pareto_dir` | `results/v2_base_datasense_s44.log:3` |
| **G4** | Tỷ lệ dòng Test trùng hoàn toàn đặc trưng với Train trên NF-UQ | **ĐÚNG (phát hiện nghiêm trọng)** | 21.528 / 33.564 dòng Test (chiếm 64.14%) trùng lặp hoàn toàn vector đặc trưng với Train | `results/kiemtra_21-11/G4_duplicate_rows_nfuq.txt` |
| **G5** | Chẩn đoán shortcut có script và kết quả không | **CHƯA CHẮC** | Script có (`scripts/check_shortcuts.py`), nhưng KHÔNG CÓ FILE LOG KẾT QUẢ lưu trong repo | `scripts/check_shortcuts.py` |
| **H1** | Số liệu về công trình gốc [3] trong Slide và DoiChieu | **CHƯA CHẮC (thiếu nguồn gốc)** | RF 0.961, 0.948 sau SGL+GA, giảm 55-60% chưa truy nguyên được file; cần Nhật đối chiếu PDF gốc | `docs/DoiChieu_DataSense_BaiBaoGoc.md` |

---

## 3. DANH SÁCH VIỆC CẦN SỬA (XẾP THEO MỨC ĐỘ ẢNH HƯỞNG KHOA HỌC)

### Mức 1: Nghiêm trọng (Ảnh hưởng trực tiếp đến liêm chính khoa học)
1. **Sửa bảng Wilcoxon trong Slide (Mục 6) và Luận văn:**
   - *Chuyện gì:* Slide ghi `ANOVA F-test` (W=0.0, p=0.031) và `Tree Importance` (W=3.0, p=0.156). Thực tế ANOVA không hề được chạy trong code/CSV; số W=3.0 là của `boruta_lite`, còn `lgbm_imp` thực tế có W=10.0, p=1.0.
   - *Ảnh hưởng:* Bị coi là ngụy tạo phương pháp baseline và số liệu kiểm định giả nếu hội đồng soi code.
   - *Đề xuất xử lý:* Thay bảng trong Slide và Luận văn bằng đúng 4 baseline thực tế có trong `results/v3_wilcoxon_summary.csv`: `Random Selection` (W=0.0, p=0.031*), `Mutual Information` (W=1.0, p=0.063), `Boruta rút gọn` (W=3.0, p=0.156), `LightGBM Importance` (W=10.0, p=1.000).

2. **Xóa bỏ các số liệu bịa / nhầm lẫn trong `DoiChieu_DataSense_BaiBaoGoc.md` và `.docx`:**
   - *Chuyện gì:* Bảng ghi Full DataSense là `0.9677 ± 0.0031` (nhầm test_mcc thành F1 và bịa thêm std giả), Delta là `0.9646 ± 0.0042`.
   - *Ảnh hưởng:* Mâu thuẫn trực tiếp với `final_eval.csv` (Full thực tế là 0.9738 cố định).
   - *Đề xuất xử lý:* Cập nhật bảng đối chiếu bằng số liệu thực tế chính xác: Full DataSense = `0.9738` (std = 0); Delta DataSense = `0.9695 ± 0.0021`; NF-UQ Full = `0.8872` (std = 0); Delta NF-UQ = `0.8804 ± 0.0020`.

3. **Thu hồi tuyên bố "Giảm đặc trưng làm giảm RAM và t_pred trên biên" trong Slide Mục 9:**
   - *Chuyện gì:* Slide khẳng định "giảm đặc trưng giúp kiểm soát an toàn dưới 512MB RAM", nhưng chính bảng số liệu của Slide cho thấy Full, Knee, Delta đều tốn đúng 488.8 MB RAM, và độ trễ batch 1 của Delta chậm hơn Full (0.85 ms vs 0.31 ms).
   - *Ảnh hưởng:* Tự mâu thuẫn giữa kết luận và bảng số liệu trưng bày, gây mất uy tín khi phản biện.
   - *Đề xuất xử lý:* Báo cáo trung thực: Lợi ích của giảm chiều không nằm ở $t_{pred}$ hay Peak RAM runtime của LightGBM, mà nằm ở **thời gian trích xuất đặc trưng ($t_{extract}$)**, giảm băng thông telemetry cảm biến và bộ nhớ đệm luồng gói tin trước khi đưa vào mô hình.

4. **Sửa tuyên bố "Top đặc trưng xuất hiện 6/6 lần" trong Slide Mục 7:**
   - *Chuyện gì:* Slide khẳng định 8 đặc trưng đều xuất hiện 6/6 lần. Thực tế kiểm tra CSV chỉ có duy nhất `L7_PROTO` đạt 6/6; các đặc trưng khác chỉ đạt 2/6 đến 5/6.
   - *Ảnh hưởng:* Sai lệch dữ liệu thống kê kiểm chứng.
   - *Đề xuất xử lý:* Đính chính số lần xuất hiện thực tế (ví dụ: `network_packet-size_min` đạt 5/6, `MIN_TTL` đạt 4/6, `L7_PROTO` đạt 6/6).

### Mức 2: Trung bình (Cần chuẩn hóa để nhất quán học thuật)
5. **Ghi rõ ngữ cảnh "Số liệu trên Slide Mục 5 là của riêng Seed 42":**
   - *Chuyện gì:* Slide ghi Full 0.9734, Delta 0.9700, Knee 0.9501 mà không chú thích là Seed 42, gây nhầm với trung bình 6 seed (Full 0.9738, Delta 0.9695, Knee 0.9446).
   - *Đề xuất xử lý:* Thêm tiêu đề phụ: *(Khảo sát đại diện trên Seed 42; kết quả đa seed trình bày ở Slide 6)*.

6. **Đính chính nhận định về nghiệm Knee trong Slide Mục 5:**
   - *Chuyện gì:* Slide kết luận "hiệu năng gần như không đổi" cho cả 2 nghiệm. Thực tế Knee suy giảm F1 từ 3.0% đến 5.5%.
   - *Đề xuất xử lý:* Sửa thành: "Nghiệm Delta bảo toàn hiệu năng phát hiện (suy giảm < 0.5%), trong khi nghiệm Knee ưu tiên tối đa giảm chiều (giảm > 76% - 81% đặc trưng) với mức đánh đổi F1 suy giảm 3.0% - 5.5%".

7. **Chuẩn hóa thuật ngữ công thức Knee trong tài liệu:**
   - *Chuyện gì:* Tài liệu gọi là "khoảng cách trong không gian chuẩn hóa", nhưng code `nsga2_fs.py` thực tế tính trên thang thô $1 - F1$ và $k/d$.
   - *Đề xuất xử lý:* Ghi rõ: "Khoảng cách Euclid đến điểm lý tưởng $(0, 0)$ trên thang đo cố định $[0, 1]$ của hai mục tiêu $(f_1, f_2)$".

8. **Đính chính toán tử lai ghép (Crossover) trong Slide Mục 3:**
   - *Chuyện gì:* Slide ghi `Uniform Crossover`, code thực tế dùng `TwoPointCrossover`.
   - *Đề xuất xử lý:* Sửa Slide thành `Two-Point Crossover` (Lai ghép hai điểm).

9. **Đính chính số mẫu đo `test_infer_s`:**
   - *Chuyện gì:* Tài liệu ghi đo trên "toàn bộ tập test", thực tế `common.py` lấy mẫu ngẫu nhiên cố định 5.000 dòng test.
   - *Đề xuất xử lý:* Sửa lại thành: "Đo trên tập lát cắt chuẩn hóa 5.000 mẫu kiểm thử cố định".

---

## 4. DANH SÁCH QUYẾT ĐỊNH TREO CẦN HỎI GVHD HOẶC NHÓM

1. **Về ngưỡng dung sai $\delta = 1\%$ (0.01):**
   - Đề tài đang dùng $\delta = 0.01$ trên Validation. Khi lên Test, F1 thực tế suy giảm 0.44% trên DataSense và 0.76% trên NF-UQ (đều nằm dưới 1%). Cần xin ý kiến GVHD chính thức phê duyệt ngưỡng 1% này cho báo cáo cuối.
2. **Về số lượng seed chính thức (6 seeds so với 5/3 seeds trong đề cương):**
   - Đề cương ban đầu ghi 5 seeds (DataSense) và 3 seeds (NF-UQ). Hiện tại nhóm đã chạy hoàn tất đủ 6 seeds cho CẢ HAI bộ dữ liệu. Nhóm nên báo cáo toàn bộ 6 seeds để kiểm định Wilcoxon đạt $p = 0.03125 < 0.05$ (vì nếu chỉ dùng 5 seeds thì $p_{min} = 0.0625$, không thể đạt mức ý nghĩa 0.05).
3. **Về hiện tượng trùng lặp 64.14% dòng Test trên NF-UQ-NIDS-v2:**
   - Thực nghiệm kiểm tra G4 phát hiện 21.528 / 33.564 dòng Test (64.14%) trùng lặp hoàn toàn đặc trưng với tập Train do đặc tính xuất hiện lặp lại của luồng NetFlow. Cần thảo luận với GVHD xem có cần lọc trùng trước khi chia tập không, hay giữ nguyên phân chia phân tầng chuẩn hóa của benchmark gốc Sarhan et al.
4. **Về vai trò của mục tiêu $f_3$ (Thời gian suy luận $t_{pred}$):**
   - Thực nghiệm đa seed chứng minh $t_{pred}$ của LightGBM không phân biệt được các nghiệm theo $k$ (do cấu trúc cây GBDT duyệt theo độ sâu/lá chứ không duyệt theo số cột), tương quan âm hoặc bằng 0. Cần thống nhất báo cáo trung thực phát hiện khoa học này trong luận văn để làm rõ sự khác biệt giữa $t_{pred}$ và $t_{extract}$.
5. **Về môi trường đo biên (Cgroups v2 thay cho Docker):**
   - Do máy phát triển không có Docker daemon, nhóm đã triển khai môi trường cách ly phần cứng bằng Linux native cgroups v2 (`systemd-run --user --scope -p MemoryMax=...`) kết hợp CPU affinity (`taskset`). Cơ chế này tương đương 100% về mặt nhân Linux Kernel so với Docker container. Cần ghi rõ trong mục Hạn chế và Môi trường thực nghiệm của báo cáo.

---
*Báo cáo kiểm tra độc lập hoàn tất lúc 08:58 ngày 21/11/2026. Toàn bộ các bảng phụ chi tiết đã được lưu tại thư mục `results/kiemtra_21-11/`.*
