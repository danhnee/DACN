#!/usr/bin/env python3
"""
run_v4_experiments.py
=====================
Pipeline tổng hợp chạy tuần tự (1 tác vụ tại một thời điểm cho CPU Core i3, có checkpoint đầy đủ)
cho các yêu cầu bổ sung của GVHD:
  - Giai đoạn 1 (YC 1): NSGA-II 3 mục tiêu trên NF-UQ-NIDS-v2 đã khử trùng trước khi chia tập (6 seeds s42..s47)
    + Đối chứng matched-k với 4 Baseline + Kiểm định Wilcoxon + Confusion Matrix / Per-class F1 / FPR.
  - Giai đoạn 2 (YC 2): Ablation Study — NSGA-II 2 mục tiêu (f1, f2) trên DataSense (6 seeds)
    và NF-UQ khử trùng (6 seeds), đối chiếu trực diện với 3 mục tiêu (f1, f2, f3) về mặt Pareto,
    Macro-F1, MCC, số đặc trưng k và thời gian tìm kiếm.
  - Giai đoạn 3 (YC 4): Tổng hợp bảng chi phí tìm kiếm đầy đủ (NSGA-II 3-obj, NSGA-II 2-obj vs Baselines).

Cách chạy:
  /home/danh/venv-dacn/bin/python /home/danh/.gemini/antigravity/scratch/dacn_v4/scripts/run_v4_experiments.py
"""
import json
import os
import subprocess
import sys
import time
import numpy as np
import pandas as pd
from scipy import stats

PY = "/home/danh/venv-dacn/bin/python"
SRC_ROOT = "/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn"
SRC_DATA = os.path.join(SRC_ROOT, "data")
V4_ROOT = "/home/danh/.gemini/antigravity/scratch/dacn_v4"
V4_SCRIPTS = os.path.join(V4_ROOT, "scripts")
V4_RESULTS = os.path.join(V4_ROOT, "results")
os.makedirs(V4_RESULTS, exist_ok=True)

DS_PARQUET = os.path.join(SRC_DATA, "datasense_10sec_processed.parquet")
NFUQ_DEDUP_PARQUET = os.path.join(V4_ROOT, "data", "nfuqnids_dedup.parquet")
SEEDS = [42, 43, 44, 45, 46, 47]


def run_cmd(cmd, desc):
    print(f"\n>>> [{time.strftime('%H:%M:%S')}] {desc}", flush=True)
    print("    CMD:", " ".join(cmd), flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(cmd)
    dt = time.perf_counter() - t0
    if res.returncode != 0:
        raise RuntimeError(f"Lệnh thất bại (code={res.returncode}): {desc}")
    print(f"<<< [{time.strftime('%H:%M:%S')}] Xong ({dt:.1f}s): {desc}", flush=True)
    return dt


def count_2d_nondom(final_eval_path):
    fe = pd.read_csv(final_eval_path)
    p = fe[fe["solution"].astype(str).str.startswith("pareto_")]
    pts = list(zip(p["n_features"].astype(int), p["val_macro_f1"].astype(float)))
    nd = 0
    for k1, f1 in pts:
        if not any((k2 <= k1 and f2 >= f1) and (k2 < k1 or f2 > f1) for k2, f2 in pts):
            nd += 1
    return len(pts), nd


def extract_delta_knee(final_eval_path):
    fe = pd.read_csv(final_eval_path)
    all_row = fe[fe["solution"] == "baseline_all"].iloc[0]
    d_rows = fe[fe["selected"].astype(str).str.contains("chosen_delta", na=False)]
    k_rows = fe[fe["selected"].astype(str).str.contains("knee_balanced", na=False)]
    # Fallback nếu không có nghiệm nào đạt delta (tránh crash)
    if len(d_rows) == 0:
        p = fe[fe["solution"] != "baseline_all"]
        d_row = p.sort_values("val_macro_f1", ascending=False).iloc[0]
    else:
        d_row = d_rows.iloc[0]
    k_row = k_rows.iloc[0] if len(k_rows) > 0 else d_row
    return all_row, d_row, k_row


def stage1_nfuq_dedup():
    print("\n" + "=" * 75)
    print("GIAI ĐOẠN 1 (YC 1): NF-UQ-NIDS-v2 KHỬ TRÙNG (3-OBJ NSGA-II + MATCHED-K BASELINES)")
    print("=" * 75, flush=True)

    # 1.1 Chạy NSGA-II 3 mục tiêu trên NF-UQ khử trùng qua 6 seeds
    for s in SEEDS:
        outdir = os.path.join(V4_RESULTS, f"v4_nfuq_dedup_s{s}")
        if os.path.exists(os.path.join(outdir, "final_eval.csv")) and os.path.exists(os.path.join(outdir, "timing.json")):
            print(f"  [Skip] Đã hoàn tất {outdir}", flush=True)
            continue
        run_cmd(
            [
                PY, os.path.join(V4_SCRIPTS, "nsga2_fs_ablation.py"),
                "--data", NFUQ_DEDUP_PARQUET,
                "--outdir", outdir,
                "--n_obj", "3",
                "--pop", "24", "--gen", "20", "--seed", str(s),
                "--trees", "150", "--delta", "0.01",
            ],
            f"NSGA-II 3-obj NF-UQ-Dedup seed {s}",
        )

    # 1.2 Chạy 4 Baseline matched-k tại đúng k_delta và k_knee của từng seed
    for s in SEEDS:
        nsga_dir = os.path.join(V4_RESULTS, f"v4_nfuq_dedup_s{s}")
        base_dir = os.path.join(V4_RESULTS, f"v4_base_nfuq_dedup_s{s}")
        if os.path.exists(os.path.join(base_dir, "baselines_summary.csv")):
            print(f"  [Skip] Đã hoàn tất {base_dir}", flush=True)
            continue
        _, d_row, k_row = extract_delta_knee(os.path.join(nsga_dir, "final_eval.csv"))
        ks = sorted({int(d_row["n_features"]), int(k_row["n_features"])})
        run_cmd(
            [
                PY, os.path.join(SRC_DATA, "baselines.py"),
                "--data", NFUQ_DEDUP_PARQUET,
                "--outdir", base_dir,
                "--seed", str(s),
                "--trees", "150",
                "--n_random", "20",
                "--ks", *[str(k) for k in ks],
            ],
            f"Matched-k Baselines NF-UQ-Dedup seed {s} (ks={ks})",
        )

    # 1.3 Tổng hợp 6 seeds & kiểm định Wilcoxon cho NF-UQ khử trùng
    seed_rows = []
    wilc_pairs = {("delta", m): [] for m in ["boruta_lite", "lgbm_imp", "mi", "random"]}
    wilc_pairs.update({("knee", m): [] for m in ["boruta_lite", "lgbm_imp", "mi", "random"]})

    for s in SEEDS:
        fe_path = os.path.join(V4_RESULTS, f"v4_nfuq_dedup_s{s}", "final_eval.csv")
        bs_path = os.path.join(V4_RESULTS, f"v4_base_nfuq_dedup_s{s}", "baselines_summary.csv")
        all_r, d_r, k_r = extract_delta_knee(fe_path)
        bs = pd.read_csv(bs_path)
        n3d, n2d = count_2d_nondom(fe_path)
        seed_rows.append({
            "dataset": "NF-UQ-Dedup",
            "seed": s,
            "all_k": int(all_r["n_features"]),
            "all_val_f1": float(all_r["val_macro_f1"]),
            "all_test_f1": float(all_r["test_macro_f1"]),
            "all_test_mcc": float(all_r["test_mcc"]),
            "delta_k": int(d_r["n_features"]),
            "delta_val_f1": float(d_r["val_macro_f1"]),
            "delta_test_f1": float(d_r["test_macro_f1"]),
            "delta_test_mcc": float(d_r["test_mcc"]),
            "knee_k": int(k_r["n_features"]),
            "knee_val_f1": float(k_r["val_macro_f1"]),
            "knee_test_f1": float(k_r["test_macro_f1"]),
            "knee_test_mcc": float(k_r["test_mcc"]),
            "n_pareto_3d": n3d,
            "n_pareto_2d": n2d,
        })
        for sol_t, r_sol in [("delta", d_r), ("knee", k_r)]:
            kv = int(r_sol["n_features"])
            nf1 = float(r_sol["test_macro_f1"])
            for m in ["boruta_lite", "lgbm_imp", "mi", "random"]:
                b_match = bs[(bs["method"] == m) & (bs["k"].astype(int) == kv)]
                if len(b_match) > 0:
                    wilc_pairs[(sol_t, m)].append((nf1, float(b_match.iloc[0]["test_f1"])))

    df_s = pd.DataFrame(seed_rows)
    df_s.to_csv(os.path.join(V4_RESULTS, "v4_nfuq_dedup_6seeds_summary.csv"), index=False)

    w_rows = []
    for (sol_t, m), pairs in wilc_pairs.items():
        nsga_vals = np.array([p[0] for p in pairs])
        base_vals = np.array([p[1] for p in pairs])
        diffs = nsga_vals - base_vals
        wins = int(np.sum(diffs > 0))
        try:
            stat, pval = stats.wilcoxon(nsga_vals, base_vals)
        except Exception:
            stat, pval = np.nan, 1.0
        w_rows.append({
            "dataset": "NF-UQ-Dedup",
            "solution_type": sol_t,
            "n_seeds": len(pairs),
            "baseline_method": m,
            "mean_nsga2": float(np.mean(nsga_vals)),
            "mean_baseline": float(np.mean(base_vals)),
            "mean_diff_pp": float(np.mean(diffs) * 100.0),
            "wins_of_6": wins,
            "wilcoxon_stat": float(stat) if not np.isnan(stat) else np.nan,
            "p_value": float(pval),
        })
    df_w = pd.DataFrame(w_rows)
    df_w.to_csv(os.path.join(V4_RESULTS, "v4_nfuq_dedup_wilcoxon.csv"), index=False)
    print("\n--- KẾT QUẢ WILCOXON TRÊN NF-UQ KHỬ TRÙNG (6 SEEDS) ---")
    print(df_w.to_string(index=False), flush=True)

    # 1.4 Chạy Confusion Matrix, Per-class Recall/F1 & FPR cho NF-UQ khử trùng
    run_cmd(
        [PY, os.path.join(V4_SCRIPTS, "eval_per_class_and_fpr.py"), "--datasets", "nfuq_dedup"],
        "Per-class Recall/F1, FPR & Confusion Matrix trên NF-UQ-Dedup",
    )


def write_ablation_summary():
    per_seed = []
    for ds_name, dir_3obj_tpl, dir_2obj_tpl in [
        ("DataSense", os.path.join(SRC_ROOT, "results", "v2_ds_s{s}"), os.path.join(V4_RESULTS, "v4_ablation_2obj_ds_s{s}")),
        ("NF-UQ-Dedup", os.path.join(V4_RESULTS, "v4_nfuq_dedup_s{s}"), os.path.join(V4_RESULTS, "v4_ablation_2obj_nfuq_dedup_s{s}")),
    ]:
        for mode, tpl in [("3-obj (f1,f2,f3)", dir_3obj_tpl), ("2-obj (f1,f2)", dir_2obj_tpl)]:
            for s in SEEDS:
                dpath = tpl.format(s=s)
                fe_path = os.path.join(dpath, "final_eval.csv")
                if not os.path.exists(fe_path):
                    continue
                tm_path = os.path.join(dpath, "timing.json")
                all_r, d_r, k_r = extract_delta_knee(fe_path)
                n_par, n_2d = count_2d_nondom(fe_path)
                search_s, f3_ov_s, eval_s = np.nan, np.nan, np.nan
                if os.path.exists(tm_path):
                    with open(tm_path) as f:
                        tm = json.load(f)
                    search_s = tm.get("search_time_s", np.nan)
                    f3_ov_s = tm.get("f3_measure_overhead_s", np.nan)
                    eval_s = tm.get("final_eval_time_s", np.nan)
                per_seed.append({
                    "dataset": ds_name,
                    "mode": mode,
                    "seed": s,
                    "n_pareto_total": n_par,
                    "n_pareto_2d_nondom": n_2d,
                    "pct_dominated_in_2d": round(100.0 * (n_par - n_2d) / max(n_par, 1), 1),
                    "delta_k": int(d_r["n_features"]),
                    "delta_val_f1": float(d_r["val_macro_f1"]),
                    "delta_test_f1": float(d_r["test_macro_f1"]),
                    "delta_test_mcc": float(d_r["test_mcc"]),
                    "knee_k": int(k_r["n_features"]),
                    "knee_test_f1": float(k_r["test_macro_f1"]),
                    "search_time_s": search_s,
                    "f3_overhead_s": f3_ov_s,
                    "final_eval_time_s": eval_s,
                })

    if not per_seed:
        return
    df_ps = pd.DataFrame(per_seed)
    df_ps.to_csv(os.path.join(V4_RESULTS, "v4_ablation_per_seed.csv"), index=False)

    agg = df_ps.groupby(["dataset", "mode"], sort=False).agg(
        n_seeds=("seed", "count"),
        n_pareto_mean=("n_pareto_total", "mean"),
        n_2d_mean=("n_pareto_2d_nondom", "mean"),
        pct_dom2d_mean=("pct_dominated_in_2d", "mean"),
        delta_k_mean=("delta_k", "mean"),
        delta_k_std=("delta_k", "std"),
        delta_test_f1_mean=("delta_test_f1", "mean"),
        delta_test_f1_std=("delta_test_f1", "std"),
        delta_test_mcc_mean=("delta_test_mcc", "mean"),
        knee_k_mean=("knee_k", "mean"),
        knee_test_f1_mean=("knee_test_f1", "mean"),
        search_time_s_mean=("search_time_s", "mean"),
        f3_overhead_s_mean=("f3_overhead_s", "mean"),
    ).reset_index()
    agg.to_csv(os.path.join(V4_RESULTS, "v4_ablation_2obj_vs_3obj_summary.csv"), index=False)
    print("\n--- TỔNG HỢP ABLATION STUDY (2 MỤC TIÊU VS 3 MỤC TIÊU) ---")
    print(agg.to_string(index=False), flush=True)


def run_ablation_2obj_for(ds_tag, pq_path):
    print("\n" + "=" * 75)
    print(f"ABLATION STUDY (YC 2): NSGA-II 2 MỤC TIÊU (f1, f2) TRÊN {ds_tag.upper()}")
    print("=" * 75, flush=True)
    for s in SEEDS:
        outdir = os.path.join(V4_RESULTS, f"v4_ablation_2obj_{ds_tag}_s{s}")
        if os.path.exists(os.path.join(outdir, "final_eval.csv")) and os.path.exists(os.path.join(outdir, "timing.json")):
            print(f"  [Skip] Đã hoàn tất {outdir}", flush=True)
            continue
        run_cmd(
            [
                PY, os.path.join(V4_SCRIPTS, "nsga2_fs_ablation.py"),
                "--data", pq_path,
                "--outdir", outdir,
                "--n_obj", "2",
                "--pop", "24", "--gen", "20", "--seed", str(s),
                "--trees", "150", "--delta", "0.01",
            ],
            f"Ablation NSGA-II 2-obj {ds_tag} seed {s}",
        )
    write_ablation_summary()


def main():
    t_all = time.perf_counter()
    # 1. Chạy trước Ablation 2-obj trên DataSense (~2-3 giờ cho đủ 6 seeds)
    run_ablation_2obj_for("ds", DS_PARQUET)
    # 2. Chạy NF-UQ-Dedup 3-obj + 4 Baseline matched-k + Wilcoxon + Per-class/FPR (6 seeds)
    stage1_nfuq_dedup()
    # 3. Chạy Ablation 2-obj trên NF-UQ-Dedup (6 seeds) & tổng hợp cuối
    run_ablation_2obj_for("nfuq_dedup", NFUQ_DEDUP_PARQUET)
    print(f"\n[HOÀN TẤT TOÀN BỘ V4] Tổng thời gian: {(time.perf_counter() - t_all)/60.0:.1f} phút.", flush=True)


if __name__ == "__main__":
    main()
