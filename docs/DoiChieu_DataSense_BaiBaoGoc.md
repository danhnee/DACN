# BÁO CÁO ĐỐI CHIẾU PHƯƠNG PHÁP VÀ KẾT QUẢ VỚI CÔNG TRÌNH GỐC [3]

**Đề tài:** Lựa chọn đặc trưng đa mục tiêu bằng NSGA-II cho hệ thống phát hiện xâm nhập trên thiết bị tài nguyên hạn chế  
**Công trình đối chiếu gốc [3]:** A. Firouzi, R. R. Chowdhury, M. K. H.idi, et al., *"DataSense: A Real-Time Sensor-Based Benchmark Dataset for Attack Analysis in IIoT with Multi-Objective Feature Selection"*, Electronics, vol. 14, 2025.  
**Nhóm thực hiện:** Nhóm 9 (Nguyễn Thành Danh, Vũ Đức Nam, Nguyễn Minh Nhật)  
**Cập nhật:** 22/11/2026

---

## 1. Đặt vấn đề và Quan điểm Học thuật

Nhóm nghiên cứu kế thừa bộ dữ liệu **DataSense IIoT 2025** từ công trình của Firouzi et al. [3]. Theo quy tắc học thuật của nhóm (`AGENTS.md` Mục 1), nhóm **không xem bản thân việc sử dụng thuật toán NSGA-II là điểm mới**, bởi công trình gốc [3] đã áp dụng NSGA-II trên bộ dữ liệu này.

Thay vào đó, đề tài tập trung khảo sát và đối chiếu **4 điểm khác biệt về thiết kế thực nghiệm** giữa đề tài và công trình gốc [3], đồng thời báo cáo minh bạch cả kết quả thuận lợi lẫn các kết quả âm (negative results) và hạn chế thực nghiệm.

*(Lưu ý truy nguyên: Các thông tin về cấu hình của [3] dưới đây được ghi nhận trực tiếp từ văn bản bài báo [3]; hạng mục trích xuất chi tiết từng con số từ Bảng 8 của PDF gốc [3] vẫn đang là công việc chờ bàn giao của thành viên Nguyễn Minh Nhật theo `PROGRESS.md` Mục Bàn giao).*

---

## 2. Phân tích 4 Điểm Khác Biệt Giữa Đề Tài và Công Trình Gốc [3]

### Điểm 1: Thử nghiệm đưa thời gian suy luận thực tế ($t_{pred}$) vào hàm mục tiêu thứ ba (thay vì không có mục tiêu thời gian như [3])

- **Thiết kế của Firouzi et al. [3]:**  
  Công trình [3] tối ưu hóa 3 hàm mục tiêu gồm $-\text{MCC}$ (Matthews Correlation Coefficient), $-\text{RRS}$ và chuẩn $L_0$ (số lượng đặc trưng). Hàm mục tiêu của [3] **không có thành phần thời gian**.
- **Thiết kế và phát hiện thực nghiệm của đề tài:**  
  Đề tài cố định bộ phân lớp **LightGBM** và đưa thời gian suy luận trung vị trên tập Validation ($t_{pred}$) làm hàm mục tiêu thứ ba bên cạnh sai số phân lớp và tỷ lệ đặc trưng:
  $$\min f_1 = 1 - \text{Macro-F1}(S, \text{val}), \quad \min f_2 = \frac{|S|}{d}, \quad \min f_3 = t_{pred}(S, \text{val})$$
  **Kết quả thực nghiệm cần báo cáo trung thực:** Qua 6 seeds thực nghiệm (`results/kiemtra_21-11/C1_tuong_quan_f3_k.csv`), $f_3$ ($t_{pred}$) **không phân biệt được các nghiệm theo số đặc trưng $k$** (hệ số tương quan Pearson giữa $f_3$ và $k$ mang giá trị âm ở 5/6 seeds DataSense từ $-0.62$ đến $-0.53$ và gần 0 trên NF-UQ). Nguyên nhân là mô hình cây quyết định LightGBM với số cây và số lá tối đa cố định (`num_leaves=31`) có chi phí duyệt cây phụ thuộc vào độ sâu cây chứ không phụ thuộc tuyến tính vào số cột đầu vào $k$, khiến chênh lệch $t_{pred}$ giữa các nghiệm ($0.05 - 0.15\text{ ms}$) nhỏ hơn nhiễu lập lịch CPU của hệ điều hành. Do đó, ở bước chọn nghiệm cuối từ mặt Pareto (Bản vá A.6), nhóm chỉ sử dụng $(f_1, f_2)$ và đang xin ý kiến GVHD về việc giữ hay lược bỏ $f_3$.

---

### Điểm 2: Wrapper trực tiếp trên không gian đặc trưng đầu vào đã lọc rò rỉ, không qua bước lọc Sparse Group Lasso (SGL)

- **Thiết kế của Firouzi et al. [3]:**  
  [3] khảo sát trên tập đặc trưng gốc gồm **hơn 80 đặc trưng**, áp dụng Sparse Group Lasso (SGL) kết hợp NSGA-II để thu được các tập con cuối gồm **12 và 17 đặc trưng**, sau đó đánh giá trên **22 mô hình học máy** khác nhau.
- **Thiết kế của đề tài:**  
  Đề tài áp dụng danh sách trắng (**whitelist 71 đặc trưng số** cho cửa sổ 10 giây của DataSense: 64 cột `network_*` và 7 cột `log_*`; và **39 đặc trưng số** cho NF-UQ-NIDS-v2) sau khi loại bỏ các trường định danh mạng và nhãn phụ (`FORBIDDEN_KEYWORDS` trong `data/common.py`). Giải thuật NSGA-II thực hiện tìm kiếm **Wrapper trực tiếp trên không gian nhị phân $\{0, 1\}^d$** với một bộ phân lớp LightGBM thống nhất (60 cây trong pha tìm kiếm 480 cá thể; 150 cây cố định trong pha đánh giá cuối).

---

### Điểm 3: Đo kiểm trong môi trường giới hạn tài nguyên bằng Linux Cgroups v2 và quy tắc chọn nghiệm cố định trên tập Validation

- **Thiết kế của Firouzi et al. [3]:**  
  [3] thực hiện đo thời gian CPU (CPU time) và bộ nhớ trên máy chủ **Dell PowerEdge R530 (125 GB RAM)**, không sử dụng Raspberry Pi và không đặt giới hạn trần RAM/CPU của thiết bị biên.
- **Thiết kế và kết quả đo của đề tài:**  
  - **Môi trường giới hạn tài nguyên Cgroups v2 (`scripts/benchmark_real_edge.py`, `results/real_edge_benchmark_summary.csv`):** Thực hiện đo 24 kịch bản (Seed 42) bằng cơ chế `systemd-run --user --scope` kết hợp `taskset`:
    * **Cấu hình E1:** 1 vCPU (Core 0), `MemoryMax=512M`, `MemorySwapMax=0`.
    * **Cấu hình E2:** 2 vCPUs (Cores 0, 1), `MemoryMax=1G`, `MemorySwapMax=0`.
    *(Lưu ý kỹ thuật: Với `MemoryMax`, nhân Linux thực hiện thu hồi trang nhớ trước và chỉ kích hoạt OOM-Killer nếu không thể thu hồi; chỉ số `ru_maxrss` đo bộ nhớ đỉnh của toàn bộ tiến trình Python bao gồm cả dữ liệu nạp nên giữ nguyên ở mức $307.1\text{ MB}$ trên DataSense và $488.8\text{ MB}$ trên NF-UQ cho mọi mức $k$).*
  - **Quy tắc chọn nghiệm trên tập Validation:**
    * **Nghiệm chọn $\delta$ ($\delta = 0.01$, tức 1,00 điểm phần trăm tuyệt đối):** Nghiệm có số đặc trưng $k$ nhỏ nhất thỏa $\text{Val Macro-F1} \ge \text{Val Macro-F1}_{\text{all}} - 0.01$ (đang chờ GVHD xác nhận ngưỡng $\delta$).
    * **Nghiệm Knee:** Nghiệm có khoảng cách Euclid nhỏ nhất tới $(0, 0)$ trên thang đo thô $[0, 1]$ của $(1 - \text{Val Macro-F1})$ và $(k/d)$.

---

### Điểm 4: Đối chứng với 4 phương pháp chọn đặc trưng tại cùng số lượng đặc trưng ($k$) qua 6 seeds khởi tạo

- **Thiết kế của Firouzi et al. [3]:**  
  Phương pháp giảm chiều đối chứng duy nhất trong [3] là **PCA** (phép chiếu biến đổi tuyến tính, không bảo toàn tên đặc trưng gốc), và [3] **không thực hiện kiểm định thống kê**.
- **Thiết kế và kết quả của đề tài:**  
  - **Đối chứng cùng mức $k$ (`results/v3_base_*`):** Với mỗi seed `s42..s47`, đề tài chạy 4 phương pháp chọn đặc trưng đối chứng (`Random Selection` với 20 lần lặp/mức $k$, phương pháp đơn biến `Mutual Information`, và hai phương pháp dựa trên cây là `LightGBM Importance` và `Boruta rút gọn`) tại **đúng số lượng đặc trưng $k$** của nghiệm NSGA-II tương ứng, huấn luyện bằng cùng hàm `evaluate_solution` (LightGBM 150 cây cố định).
  - **Thống kê mô tả và kiểm định Wilcoxon (`results/v3_wilcoxon_summary.csv`):**
    * Do phép chia Train/Val/Test được giữ cố định (`meta_split` theo thời gian trên DataSense; `random_state=0` trên NF-UQ), 6 seeds chỉ thay đổi hạt giống khởi tạo của NSGA-II và các phương pháp có yếu tố ngẫu nhiên.
    * Với $n = 6$ seeds, giá trị $p$ hai phía nhỏ nhất có thể đạt được của kiểm định Wilcoxon là $p = 0.03125$ (khi thắng 6/6 seeds, $W = 0$). Nếu áp dụng hiệu chỉnh đa phép kiểm (Bonferroni hoặc Holm cho 8 cặp so sánh của nghiệm Delta, ngưỡng $\alpha / 8 \approx 0.00625$), không có cặp nào vượt qua ngưỡng ý nghĩa sau hiệu chỉnh.
    * Xét theo số lần thắng trên 6 seeds: Trên DataSense, `NSGA-II Delta` ($0.9695$) cao hơn `Random Selection` ($0.9393$) ở 6/6 seeds (hiệu số trung bình $+3.02$ điểm phần trăm), cao hơn `Mutual Information` ($0.9654$) ở 5/6 seeds ($+0.41$ điểm phần trăm), cao hơn `Boruta rút gọn` ($0.9675$) ở 4/6 seeds ($+0.20$ điểm phần trăm), và tương đương `LightGBM Importance` ($0.9698$, chênh $-0.03$ điểm phần trăm, $W = 10, p = 1.000$). Trên NF-UQ-NIDS-v2, `NSGA-II Delta` ($0.8804$) cao hơn `Random Selection` ($0.8460$), `Mutual Information` ($0.8657$) và `Boruta rút gọn` ($0.8783$) ở cả 6/6 seeds, và cao hơn `LightGBM Importance` ($0.8793$) ở 5/6 seeds ($+0.10$ điểm phần trăm). Ngược lại, `NSGA-II Knee` trên DataSense ($0.9446$) thấp hơn cả `Boruta rút gọn`, `LightGBM Importance` và `Mutual Information` ở 6/6 seeds do công thức khoảng cách Euclid trên thang thô $[0, 1]$ kéo $k$ xuống quá thấp.

---

## 3. Bảng Tổng Hợp Đối Chiếu Giữa Công Trình Gốc [3] và Đề Tài

| Hạng mục đối chiếu | Firouzi et al. 2025 [3] | Đề tài Nhóm 9 — DataSense IIoT 2025 | Đề tài Nhóm 9 — NF-UQ-NIDS-v2 |
|---|---|---|---|
| **Hàm mục tiêu tối ưu** | $-\text{MCC}$, $-\text{RRS}$, $L_0$ *(không có thời gian)* | $f_1 = 1 - \text{Macro-F1}_{\text{val}}$, $f_2 = k/d$, $f_3 = t_{\text{pred}}$ *(kết quả âm: $f_3$ nhiễu, chọn nghiệm theo $f_1, f_2$)* | $f_1 = 1 - \text{Macro-F1}_{\text{val}}$, $f_2 = k/d$, $f_3 = t_{\text{pred}}$ *(chọn nghiệm theo $f_1, f_2$)* |
| **Cơ chế chọn đặc trưng** | SGL + NSGA-II | Wrapper NSGA-II trực tiếp trên $\{0, 1\}^{71}$ | Wrapper NSGA-II trực tiếp trên $\{0, 1\}^{39}$ |
| **Mô hình phân lớp** | 22 mô hình học máy | LightGBM cố định (tìm kiếm 60 cây; đánh giá cuối 150 cây) | LightGBM cố định (tìm kiếm 60 cây; đánh giá cuối 150 cây) |
| **Số đặc trưng ban đầu ($d$)** | Hơn 80 đặc trưng | 71 đặc trưng số (whitelist cửa sổ 10 giây) | 39 đặc trưng số NetFlow (bỏ IP, Port) |
| **Số đặc trưng nghiệm chọn** | Tập cuối: 12 và 17 đặc trưng *(chi tiết Bảng 8 đang chờ Nhật đối chiếu)* | **Delta (6 seeds):** $19.67 \pm 3.08$ (giảm $72.3\%$; s42: $k=17$, giảm $76.1\%$)<br>**Knee (6 seeds):** $15.33 \pm 3.08$ (giảm $78.4\%$; s42: $k=13$, giảm $81.7\%$) | **Delta (6 seeds):** $13.50 \pm 1.87$ (giảm $65.4\%$; s42: $k=13$, giảm $66.7\%$)<br>**Knee (6 seeds):** $6.67 \pm 1.37$ (giảm $82.9\%$; s42: $k=9$, giảm $76.9\%$) |
| **Test Macro-F1 (Full Model)** | *(Đang chờ Nhật trích xuất nguyên văn Bảng 8 của [3])* | **$0.9738$** (tất định qua 6 seeds, $\text{std} = 0$)<br>*(Trên tập Test khử trùng 98,26%: $0.9753$)* | **$0.8872$** (tất định qua 6 seeds, $\text{std} = 0$)<br>*(Trên tập Test khử trùng 35,86%: $0.8211$)* |
| **Test Macro-F1 (Nghiệm Delta)** | *(Đang chờ Nhật trích xuất nguyên văn Bảng 8 của [3])* | **$0.9695 \pm 0.0021$** (`ddof=1`; s42: $0.9700$)<br>*(Trên tập Test khử trùng: $0.9710 \pm 0.0022$)* | **$0.8804 \pm 0.0020$** (`ddof=1`; s42: $0.8808$)<br>*(Trên tập Test khử trùng: $0.8080 \pm 0.0042$)* |
| **Test Macro-F1 (Nghiệm Knee)** | Không tách riêng quy tắc Knee vs Delta | **$0.9446 \pm 0.0106$** (`ddof=1`; s42: $0.9501$) | **$0.8385 \pm 0.0117$** (`ddof=1`; s42: $0.8396$) |
| **Chênh lệch Test F1 so với Full** | *(Đang chờ đối chiếu Bảng 8)* | **Delta:** giảm **$0.43$ điểm %** ($0.44\%$ tương đối; s42 giảm $0.38$ điểm %)<br>**Knee:** giảm **$2.92$ điểm %** ($3.00\%$ tương đối; s42 giảm $2.37$ điểm %) | **Delta:** giảm **$0.69$ điểm %** ($0.77\%$ tương đối; s42 giảm $0.64$ điểm %)<br>**Knee:** giảm **$4.87$ điểm %** ($5.49\%$ tương đối; s42 giảm $4.76$ điểm %) |
| **Phương pháp Baseline** | PCA (biến đổi tuyến tính) | Cùng mức $k$: Random (20 lần), MI, LightGBM Importance, Boruta rút gọn | Cùng mức $k$: Random (20 lần), MI, LightGBM Importance, Boruta rút gọn |
| **Kiểm định thống kê** | Không thực hiện | Wilcoxon bắt cặp 6 seeds: Delta thắng Random 6/6, MI 5/6, Boruta 4/6, ngang LGBM Imp ($W=10$) | Wilcoxon bắt cặp 6 seeds: Delta thắng Random, MI, Boruta ở 6/6 seeds, thắng LGBM Imp 5/6 seeds |
| **Môi trường đo tài nguyên** | Máy chủ Dell PowerEdge R530 (125 GB RAM) | Cgroups v2 E1 (`1 vCPU, 512M`) & E2 (`2 vCPU, 1G`) trên máy i3 (`real_edge_benchmark_summary.csv`) | Cgroups v2 E1 (`1 vCPU, 512M`) & E2 (`2 vCPU, 1G`) trên máy i3 (`real_edge_benchmark_summary.csv`) |
| **Độ trễ E1 Batch=1 (Median $\pm$ IQR)** | Không đo theo cấu hình E1/E2 | Full: $0.31 \pm 0.06\text{ ms}$; Knee: $0.61 \pm 0.22\text{ ms}$; Delta: $0.85 \pm 0.43\text{ ms}$ *(giảm $k$ không giảm $t_{\text{pred}}$)* | Full: $0.92 \pm 0.64\text{ ms}$; Knee: $0.81 \pm 0.23\text{ ms}$; Delta: $1.04 \pm 0.31\text{ ms}$ *(giảm $k$ không giảm $t_{\text{pred}}$)* |
| **Peak RSS toàn tiến trình (E1/E2)** | Đo bộ nhớ trên máy chủ 125 GB RAM | $307.1 - 311.6\text{ MB}$ (`ru_maxrss` gồm cả dữ liệu nạp, không đổi theo $k$) | $488.8\text{ MB}$ (`ru_maxrss` gồm cả dữ liệu nạp, không đổi theo $k$) |

---

## 4. Tóm tắt Kết luận Đối chiếu

1. **Về mặt phương pháp:** Đề tài thiết lập được quy trình chia dữ liệu theo thời gian trên DataSense (tỷ lệ trùng mẫu Test–Train chỉ $1.74\%$), cô lập tập Test trong suốt quá trình tiến hóa, và đối chứng cùng số đặc trưng $k$ với 4 baseline chọn đặc trưng (thay vì chỉ so với PCA như [3]).
2. **Về kết quả thực nghiệm:** Nghiệm chọn theo ngưỡng $\delta = 0.01$ giữ mức suy giảm Test Macro-F1 ở $0.43$ điểm phần trăm trên DataSense (khi giảm trung bình $72.3\%$ số đặc trưng) và $0.69$ điểm phần trăm trên NF-UQ-NIDS-v2 (khi giảm trung bình $65.4\%$ số đặc trưng).
3. **Về các phát hiện âm và hạn chế cần ghi nhận rõ:**
   - Thời gian suy luận $t_{pred}$ của LightGBM và bộ nhớ Peak RSS toàn tiến trình (`ru_maxrss`) không giảm khi cắt giảm số đặc trưng $k$; giả thuyết rằng giảm đặc trưng giúp giảm thời gian trích xuất đặc trưng luồng mạng ($t_{extract}$) chưa được đo trực tiếp trong phạm vi đề tài và được xác định là hướng phát triển tiếp theo.
   - Trên tập kiểm chứng NF-UQ-NIDS-v2, có $64.14\%$ dòng Test trùng vector 39 đặc trưng với tập Train; khi đánh giá riêng trên $35.86\%$ dòng Test không trùng (`results/duplicate_test_f1_analysis.csv`), Test Macro-F1 của mô hình Full là $0.8211$ và của NSGA-II Delta là $0.8080 \pm 0.0042$.
