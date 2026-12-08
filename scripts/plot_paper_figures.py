#!/usr/bin/env python3
"""
plot_paper_figures.py
=====================
Tạo bộ 5 biểu đồ khoa học (300 DPI) đồng nhất 100% với số liệu CSV và nguyên tắc học thuật:
- Hình 1: Mặt trước Pareto trên tập VALIDATION (Val Macro-F1 vs k), tách biệt các điểm
  không trội 2D (f1, f2) và các điểm chỉ được giữ lại do nhiễu f3 (t_pred). Không hiển thị
  Test Macro-F1 của toàn bộ mặt Pareto để bảo đảm nguyên tắc chỉ đánh giá Test cho nghiệm cuối.
- Hình 2: Phân bố Test Macro-F1 qua 6 seeds (s42..s47) so với 4 Baseline tại cùng k của nghiệm Delta.
- Hình 3: Tần suất xuất hiện đặc trưng trong nghiệm Delta qua 6 seeds.
- Hình 4: Khảo sát độ nhạy ngưỡng dung sai delta trên tập VALIDATION (từ results/delta_sensitivity_val.csv),
  hiển thị cả Seed 42 và Trung bình ± Độ lệch chuẩn qua 6 seeds.
- Hình 5: Đo lường hiệu năng biên Cgroups v2 (E1 vs E2) tách riêng từng bộ dữ liệu, hiển thị
  Median ± IQR từ 30 lần đo cho Batch=1, Batch=1024 và Peak RSS toàn tiến trình.

Cách chạy:
  /home/danh/venv-dacn/bin/python scripts/plot_paper_figures.py
Thời gian chạy ước tính: ~10 giây.
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10.5,
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9,
    "figure.titlesize": 13,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight"
})

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT_DIR, "results")
FIG_DIR = os.path.join(RESULTS_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

SEEDS = [42, 43, 44, 45, 46, 47]


def get_2d_nondominated_mask(k_arr: np.ndarray, val_f1_arr: np.ndarray) -> np.ndarray:
    """
    Xác định các nghiệm không trội trên mặt phẳng 2 mục tiêu (min k, max val_macro_f1).
    Nghiệm i bị trội nếu tồn tại nghiệm j có (k_j <= k_i và f1_j >= f1_i) và ít nhất 1 dấu ngặt.
    Nếu trùng cả k và val_f1, chỉ giữ điểm đầu tiên để vẽ đường biên đơn điệu.
    """
    n = len(k_arr)
    is_nd = np.ones(n, dtype=bool)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            if (k_arr[j] <= k_arr[i] and val_f1_arr[j] >= val_f1_arr[i]) and (
                k_arr[j] < k_arr[i] or val_f1_arr[j] > val_f1_arr[i]
            ):
                is_nd[i] = False
                break
            elif k_arr[j] == k_arr[i] and val_f1_arr[j] == val_f1_arr[i] and j < i:
                is_nd[i] = False
                break
    return is_nd


def plot_fig1_pareto_fronts():
    print("[1/5] Vẽ Hình 1: Mặt trước Pareto trên tập Validation (Val Macro-F1 vs k)...")
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.5))

    datasets = [
        ("DataSense IIoT 2025 (Validation, Seed 42)", os.path.join(RESULTS_DIR, "v2_ds_s42", "final_eval.csv"), axes[0]),
        ("NF-UQ-NIDS-v2 (Validation, Seed 42)", os.path.join(RESULTS_DIR, "v2_nfuq_s42", "final_eval.csv"), axes[1])
    ]

    for title, eval_path, ax in datasets:
        if not os.path.exists(eval_path):
            continue
        df = pd.read_csv(eval_path)
        all_row = df[df["solution"].str.contains("baseline_all", na=False)]
        pareto_rows = df[df["solution"].str.startswith("pareto_")].copy()

        k_arr = pareto_rows["n_features"].to_numpy()
        vf1_arr = pareto_rows["val_macro_f1"].to_numpy()
        nd_2d_mask = get_2d_nondominated_mask(k_arr, vf1_arr)

        dom_2d = pareto_rows[~nd_2d_mask]
        nd_2d = pareto_rows[nd_2d_mask].sort_values("n_features")

        # 1. Các điểm bị trội trên 2D (chỉ không trội trong 3D do nhiễu f3)
        if len(dom_2d) > 0:
            ax.scatter(
                dom_2d["n_features"], dom_2d["val_macro_f1"],
                facecolors="none", edgecolors="#7f7f7f", s=55, linewidths=1.2, alpha=0.8,
                label="Nghiệm giữ lại do $f_3$ (bị trội trên $f_1, f_2$)"
            )

        # 2. Các điểm không trội thực sự trên 2D (f1, f2)
        ax.scatter(
            nd_2d["n_features"], nd_2d["val_macro_f1"],
            color="#1f78b4", s=65, alpha=0.9, zorder=4,
            label="Biên không trội 2D ($f_1, f_2$ trên Val)"
        )
        ax.plot(
            nd_2d["n_features"], nd_2d["val_macro_f1"],
            color="#1f78b4", linestyle="-", linewidth=1.5, alpha=0.8, zorder=3
        )

        # 3. Baseline All & Ngưỡng chọn delta = 0.01 trên Validation
        if len(all_row) > 0:
            k_all = int(all_row.iloc[0]["n_features"])
            vf1_all = float(all_row.iloc[0]["val_macro_f1"])
            ax.axhline(vf1_all, color="#d95f02", linestyle="--", linewidth=1.3, alpha=0.85,
                       label=f"Full Model ($k={k_all}$, Val F1={vf1_all:.4f})")
            ax.axhline(vf1_all - 0.01, color="#e6ab02", linestyle=":", linewidth=1.4, alpha=0.95,
                       label=f"Ngưỡng $\\delta = 0.01$ (Val F1 $\\geq$ {vf1_all - 0.01:.4f})")

        # 4. Nghiệm Knee
        knee_row = df[df["selected"].str.contains("knee_balanced", na=False)]
        if len(knee_row) > 0:
            k_knee = int(knee_row.iloc[0]["n_features"])
            vf1_knee = float(knee_row.iloc[0]["val_macro_f1"])
            ax.scatter(k_knee, vf1_knee, color="#1b9e77", s=140, marker="s", zorder=6,
                       label=f"Nghiệm Knee ($k={k_knee}$, Val F1={vf1_knee:.4f})")

        # 5. Nghiệm Delta
        delta_row = df[df["selected"].str.contains("chosen_delta", na=False)]
        if len(delta_row) > 0:
            k_delta = int(delta_row.iloc[0]["n_features"])
            vf1_delta = float(delta_row.iloc[0]["val_macro_f1"])
            ax.scatter(k_delta, vf1_delta, color="#e7298a", s=210, marker="*", zorder=7,
                       label=f"Nghiệm chọn $\\delta$ ($k={k_delta}$, Val F1={vf1_delta:.4f})")

        ax.set_title(title, fontweight="bold", pad=10)
        ax.set_xlabel("Số lượng đặc trưng được chọn ($k$)")
        ax.set_ylabel("Macro-F1 trên tập Validation (Val Macro-F1)")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="lower right", framealpha=0.92, fontsize=8.5)

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "fig1_pareto_fronts.png")
    plt.savefig(out_path)
    plt.close()
    print(f"  -> Đã lưu: {out_path}")


def plot_fig2_boxplot_wilcoxon():
    print("[2/5] Vẽ Hình 2: Phân bố Test Macro-F1 qua 6 seeds tại cùng k của nghiệm Delta...")
    records = []

    for ds_name, v2_prefix, v3_base_prefix in [
        ("DataSense", "v2_ds", "v3_base_datasense"),
        ("NF-UQ-NIDS-v2", "v2_nfuq", "v3_base_nfuq")
    ]:
        for s in SEEDS:
            fe_path = os.path.join(RESULTS_DIR, f"{v2_prefix}_s{s}", "final_eval.csv")
            k_delta = None
            if os.path.exists(fe_path):
                df_fe = pd.read_csv(fe_path)
                d_row = df_fe[df_fe["selected"].str.contains("chosen_delta", na=False)]
                if len(d_row) > 0:
                    k_delta = int(d_row.iloc[0]["n_features"])
                    records.append({"Dataset": ds_name, "Seed": s, "Method": "NSGA-II Delta", "Test Macro-F1": float(d_row.iloc[0]["test_macro_f1"])})
                k_row = df_fe[df_fe["selected"].str.contains("knee_balanced", na=False)]
                if len(k_row) > 0:
                    records.append({"Dataset": ds_name, "Seed": s, "Method": "NSGA-II Knee", "Test Macro-F1": float(k_row.iloc[0]["test_macro_f1"])})
                all_row = df_fe[df_fe["solution"].str.contains("baseline_all", na=False)]
                if len(all_row) > 0:
                    records.append({"Dataset": ds_name, "Seed": s, "Method": "All Features", "Test Macro-F1": float(all_row.iloc[0]["test_macro_f1"])})

            v3_path = os.path.join(RESULTS_DIR, f"{v3_base_prefix}_s{s}", "baselines_summary.csv")
            if os.path.exists(v3_path) and k_delta is not None:
                df_v3 = pd.read_csv(v3_path)
                col_f1 = "test_f1" if "test_f1" in df_v3.columns else "test_macro_f1"
                for m_filter, m_label in [
                    ("lgbm_imp", "LightGBM Importance"),
                    ("mi", "Mutual Info"),
                    ("boruta_lite", "Boruta rút gọn"),
                    ("random", "Random Selection")
                ]:
                    sub = df_v3[(df_v3["method"] == m_filter) & (df_v3["k"] == k_delta)]
                    if len(sub) > 0:
                        records.append({"Dataset": ds_name, "Seed": s, "Method": m_label, "Test Macro-F1": float(sub.iloc[0][col_f1])})

    df_plot = pd.DataFrame(records)
    order = ["All Features", "NSGA-II Delta", "NSGA-II Knee", "LightGBM Importance", "Mutual Info", "Boruta rút gọn", "Random Selection"]

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.8), sharey=False)
    for i, ds_name in enumerate(["DataSense", "NF-UQ-NIDS-v2"]):
        ax = axes[i]
        sub_df = df_plot[df_plot["Dataset"] == ds_name]
        avail_order = [m for m in order if m in sub_df["Method"].unique()]
        sns.boxplot(
            data=sub_df, x="Method", y="Test Macro-F1", hue="Method",
            order=avail_order, palette="Set2", ax=ax, width=0.52,
            boxprops=dict(alpha=0.85), legend=False
        )
        sns.stripplot(
            data=sub_df, x="Method", y="Test Macro-F1",
            order=avail_order, color="black", size=5.5, jitter=0.18, ax=ax, alpha=0.75
        )
        ax.set_title(f"{ds_name} (Phân bố Test Macro-F1 qua 6 Seeds tại $k_{{\\Delta}}$)", fontweight="bold", pad=10)
        ax.tick_params(axis="x", rotation=30)
        for lbl in ax.get_xticklabels():
            lbl.set_horizontalalignment("right")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.set_xlabel("")

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "fig2_boxplot_wilcoxon_6seeds.png")
    plt.savefig(out_path)
    plt.close()
    print(f"  -> Đã lưu: {out_path}")


def plot_fig3_feature_frequency():
    print("[3/5] Vẽ Hình 3: Tần suất lựa chọn đặc trưng qua 6 seeds...")
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.8))

    for idx, (ds_name, prefix) in enumerate([("DataSense", "v2_ds"), ("NF-UQ-NIDS-v2", "v2_nfuq")]):
        freq = {}
        total_seeds = 0
        for s in SEEDS:
            fe_path = os.path.join(RESULTS_DIR, f"{prefix}_s{s}", "final_eval.csv")
            if not os.path.exists(fe_path):
                continue
            df_fe = pd.read_csv(fe_path)
            d_row = df_fe[df_fe["selected"].str.contains("chosen_delta", na=False)]
            if len(d_row) > 0:
                total_seeds += 1
                feats = [f.strip() for f in str(d_row.iloc[0]["features"]).split(";") if f.strip()]
                for f in feats:
                    freq[f] = freq.get(f, 0) + 1

        sorted_feats = sorted(freq.items(), key=lambda x: (-x[1], x[0]))[:15]
        names = [x[0] for x in sorted_feats]
        counts = [x[1] for x in sorted_feats]

        ax = axes[idx]
        y_pos = np.arange(len(names))
        colors = ["#2b5c8f" if c == total_seeds else "#6baed6" for c in counts]
        bars = ax.barh(y_pos, counts, color=colors, edgecolor="black", height=0.65)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(names, fontsize=9)
        ax.invert_yaxis()
        ax.set_xlabel("Số lần xuất hiện trong nghiệm $\\delta$ (trên 6 Seeds)")
        ax.set_title(f"Top 15 đặc trưng theo tần suất chọn - {ds_name}", fontweight="bold", pad=10)
        ax.set_xlim(0, total_seeds + 0.7)
        ax.grid(True, linestyle="--", alpha=0.3, axis="x")

        for bar in bars:
            w = bar.get_width()
            ax.text(w + 0.1, bar.get_y() + bar.get_height() / 2.0, f"{int(w)}/{total_seeds}", va="center", fontsize=9, fontweight="bold")

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "fig3_feature_frequency_heatmap.png")
    plt.savefig(out_path)
    plt.close()
    print(f"  -> Đã lưu: {out_path}")


def plot_fig4_delta_sensitivity():
    print("[4/5] Vẽ Hình 4: Khảo sát độ nhạy ngưỡng dung sai Delta trên tập Validation...")
    sens_csv = os.path.join(RESULTS_DIR, "delta_sensitivity_val.csv")
    if not os.path.exists(sens_csv):
        print("  [Bỏ qua] Chưa có results/delta_sensitivity_val.csv")
        return

    df_sens = pd.read_csv(sens_csv)
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.4))

    for idx, ds_name in enumerate(["DataSense", "NF-UQ-NIDS-v2"]):
        sub = df_sens[df_sens["dataset"] == ds_name].sort_values("delta_pp")
        x = sub["delta_pp"].to_numpy()
        mean_k = sub["mean_k_6seeds"].to_numpy()
        std_k = sub["std_k_6seeds_ddof1"].to_numpy()
        s42_k = sub["s42_k"].to_numpy()
        mean_vf1 = sub["mean_val_f1_6seeds"].to_numpy()

        ax = axes[idx]
        ax2 = ax.twinx()

        # Đường trung bình 6 seeds + dải ±1 std
        p_mean = ax.plot(x, mean_k, color="#1f78b4", marker="o", markersize=4.5, linewidth=2.0,
                         label="Số đặc trưng $k$ (TB 6 seeds $\\pm$ 1 std)")
        ax.fill_between(x, mean_k - std_k, mean_k + std_k, color="#1f78b4", alpha=0.18)

        # Đường Seed 42
        p_s42 = ax.plot(x, s42_k, color="#ff7f00", marker="s", markersize=4.5, linestyle="--", linewidth=1.6,
                        label="Số đặc trưng $k$ (Seed 42)")

        # Đường Val Macro-F1 trung bình 6 seeds trên trục phụ
        p_vf1 = ax2.plot(x, mean_vf1, color="#33a02c", linestyle="-.", linewidth=1.8,
                         label="Val Macro-F1 (TB 6 seeds)")

        # Đánh dấu mốc khảo sát delta = 1.0 điểm %
        p_vline = ax.axvline(1.0, color="#e31a1c", linestyle=":", linewidth=1.6,
                             label=r"Ngưỡng khảo sát $\delta = 1.0$ điểm %")

        ax.set_xlabel(r"Ngưỡng dung sai suy giảm $\delta$ trên Validation (điểm phần trăm)")
        ax.set_ylabel("Số lượng đặc trưng được chọn ($k$)", color="#1f78b4")
        ax2.set_ylabel("Val Macro-F1 (trung bình 6 seeds)", color="#33a02c")
        ax.set_title(rf"Khảo sát độ nhạy $\delta$ trên Validation - {ds_name}", fontweight="bold", pad=10)
        ax.grid(True, linestyle="--", alpha=0.35)

        lines = p_mean + p_s42 + p_vf1 + [p_vline]
        labels = [l.get_label() for l in lines]
        ax.legend(lines, labels, loc="upper right", framealpha=0.92, fontsize=8.5)

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "fig4_delta_sensitivity.png")
    plt.savefig(out_path)
    plt.close()
    print(f"  -> Đã lưu: {out_path}")


def plot_fig5_edge_benchmark():
    print("[5/5] Vẽ Hình 5: Đo lường hiệu năng biên E1 vs E2 tách riêng từng bộ dữ liệu (Median ± IQR)...")
    bench_csv = os.path.join(RESULTS_DIR, "real_edge_benchmark_summary.csv")
    if not os.path.exists(bench_csv):
        print("  [Bỏ qua] Chưa có results/real_edge_benchmark_summary.csv")
        return

    df = pd.read_csv(bench_csv)
    fig, axes = plt.subplots(2, 2, figsize=(14.2, 9.5))

    method_labels = {
        "All_Features": "Full Model",
        "NSGA2_Knee": "NSGA-II Knee",
        "NSGA2_Delta": "NSGA-II Delta"
    }
    methods_order = ["All_Features", "NSGA2_Knee", "NSGA2_Delta"]
    profiles = ["E1", "E2"]
    colors = {"E1": "#fd8d3c", "E2": "#41ab5d"}

    # Panel (a) & (b): Batch = 1 tách riêng DataSense và NF-UQ-NIDS-v2 kèm thanh sai số IQR thực tế
    for idx, ds_name in enumerate(["DataSense", "NF-UQ-NIDS-v2"]):
        ax = axes[0, idx]
        sub = df[(df["dataset"] == ds_name) & (df["batch_size"] == 1)]
        x = np.arange(len(methods_order))
        width = 0.34

        for p_idx, prof in enumerate(profiles):
            medians = []
            iqrs = []
            ks = []
            for m in methods_order:
                row = sub[(sub["method"] == m) & (sub["profile"] == prof)]
                medians.append(float(row.iloc[0]["median_ms"]))
                iqrs.append(float(row.iloc[0]["iqr_ms"]))
                ks.append(int(row.iloc[0]["k"]))

            offset = (p_idx - 0.5) * width
            bars = ax.bar(
                x + offset, medians, width, yerr=iqrs, capsize=4,
                label=f"{prof} ({'1 vCPU, 512M' if prof == 'E1' else '2 vCPU, 1G'})",
                color=colors[prof], edgecolor="black", alpha=0.88,
                error_kw=dict(lw=1.2, capthick=1.2)
            )
            for b, med, iqr in zip(bars, medians, iqrs):
                ax.text(b.get_x() + b.get_width() / 2.0, b.get_height() + iqr + 0.03,
                        f"{med:.2f}", ha="center", va="bottom", fontsize=8.5)

        xtick_names = [f"{method_labels[m]}\n($k={int(sub[sub['method']==m].iloc[0]['k'])}$)" for m in methods_order]
        ax.set_xticks(x)
        ax.set_xticklabels(xtick_names)
        ax.set_ylabel("Độ trễ suy luận Median $\\pm$ IQR (ms)")
        ax.set_title(f"({'a' if idx == 0 else 'b'}) Độ trễ đơn gói (Batch=1) - {ds_name}", fontweight="bold", pad=8)
        ax.set_ylim(0, max(sub["median_ms"] + sub["iqr_ms"]) * 1.25)
        ax.grid(True, linestyle="--", alpha=0.35, axis="y")
        ax.legend(loc="upper left", fontsize=8.5)

    # Panel (c): Độ trễ theo lô Batch = 1024 tách riêng từng bộ dữ liệu và từng profile
    ax_c = axes[1, 0]
    sub_b1024 = df[df["batch_size"] == 1024].copy()
    groups = [
        ("DataSense", "E1", "DS - E1"),
        ("DataSense", "E2", "DS - E2"),
        ("NF-UQ-NIDS-v2", "E1", "NF-UQ - E1"),
        ("NF-UQ-NIDS-v2", "E2", "NF-UQ - E2"),
    ]
    x_c = np.arange(len(groups))
    w_c = 0.25
    m_colors = {"All_Features": "#2b5c8f", "NSGA2_Knee": "#1b9e77", "NSGA2_Delta": "#e7298a"}

    for m_idx, m in enumerate(methods_order):
        meds = []
        iqrs = []
        for ds_name, prof, _ in groups:
            r = sub_b1024[(sub_b1024["dataset"] == ds_name) & (sub_b1024["profile"] == prof) & (sub_b1024["method"] == m)]
            meds.append(float(r.iloc[0]["median_ms"]))
            iqrs.append(float(r.iloc[0]["iqr_ms"]))
        offset = (m_idx - 1) * w_c
        ax_c.bar(
            x_c + offset, meds, w_c, yerr=iqrs, capsize=3,
            label=method_labels[m], color=m_colors[m], edgecolor="black", alpha=0.88
        )

    ax_c.set_xticks(x_c)
    ax_c.set_xticklabels([g[2] for g in groups])
    ax_c.set_ylabel("Độ trễ lô 1024 mẫu Median $\\pm$ IQR (ms)")
    ax_c.set_title("(c) Độ trễ theo lô (Batch=1024) tách riêng từng tập dữ liệu", fontweight="bold", pad=8)
    ax_c.grid(True, linestyle="--", alpha=0.35, axis="y")
    ax_c.legend(loc="upper left", fontsize=8.5)

    # Panel (d): Peak RSS toàn tiến trình tách riêng từng tập dữ liệu
    ax_d = axes[1, 1]
    sub_rss = df[df["batch_size"] == 1].copy()
    sub_rss["peak_rss_mb"] = sub_rss["peak_rss_kb"] / 1000.0
    for m_idx, m in enumerate(methods_order):
        rss_vals = []
        for ds_name, prof, _ in groups:
            r = sub_rss[(sub_rss["dataset"] == ds_name) & (sub_rss["profile"] == prof) & (sub_rss["method"] == m)]
            rss_vals.append(float(r.iloc[0]["peak_rss_mb"]))
        offset = (m_idx - 1) * w_c
        ax_d.bar(
            x_c + offset, rss_vals, w_c,
            label=method_labels[m], color=m_colors[m], edgecolor="black", alpha=0.88
        )

    ax_d.axhline(512, color="red", linestyle="--", linewidth=1.4, label="Ngưỡng MemoryMax E1 (512 MB)")
    ax_d.set_xticks(x_c)
    ax_d.set_xticklabels([g[2] for g in groups])
    ax_d.set_ylabel("Peak RSS toàn tiến trình (MB)")
    ax_d.set_title("(d) Peak RSS tiến trình Python (ru_maxrss, gồm dữ liệu nạp)", fontweight="bold", pad=8)
    ax_d.set_ylim(0, 600)
    ax_d.grid(True, linestyle="--", alpha=0.35, axis="y")
    ax_d.legend(loc="upper left", fontsize=8.2)

    plt.tight_layout()
    out_path = os.path.join(FIG_DIR, "fig5_edge_latency_ram_comparison.png")
    plt.savefig(out_path)
    plt.close()
    print(f"  -> Đã lưu: {out_path}")


def main():
    print("=" * 65)
    print("KHỞI TẠO BỘ BIỂU ĐỒ KHOA HỌC CHUẨN HÓA (300 DPI)")
    print("=" * 65)
    plot_fig1_pareto_fronts()
    plot_fig2_boxplot_wilcoxon()
    plot_fig3_feature_frequency()
    plot_fig4_delta_sensitivity()
    plot_fig5_edge_benchmark()
    print("\n[HOÀN TẤT] Toàn bộ 5 biểu đồ đã được cập nhật tại: results/figures/")


if __name__ == "__main__":
    main()
