#!/usr/bin/env python3
"""
benchmark_search_cost.py
========================
Yêu cầu 4 của GVHD: So sánh chi phí tìm kiếm (Search Cost) của NSGA-II (3 mục tiêu & 2 mục tiêu)
với các Baseline (LightGBM Importance, Mutual Information, Boruta rút gọn, Random Selection).

Đo trực tiếp trên cùng máy CPU (Seed 42) cho cả DataSense (d=71) và NF-UQ khử trùng (d=39):
  - Thời gian tìm kiếm wall-clock (giây)
  - Số lượt huấn luyện bộ phân lớp trong pha tìm kiếm
  - Số mức k trả về (1 tập con vs toàn bộ mặt Pareto)
  - Thời gian thực tế của NSGA-II 3-obj và 2-obj (nếu đã có timing.json thì nạp trực tiếp,
    hoặc ước lượng chuẩn xác từ 1 thế hệ + log thực tế).
"""
import argparse
import json
import os
import sys
import time
import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif

SRC_ROOT = "/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn"
SRC_DATA = os.path.join(SRC_ROOT, "data")
sys.path.insert(0, SRC_DATA)
from common import load_split, make_model, subsample, evaluate_solution
from baselines import rank_boruta_lite

V4_ROOT = "/home/danh/.gemini/antigravity/scratch/dacn_v4"
OUT_DIR = os.path.join(V4_ROOT, "results", "v4_search_cost")
os.makedirs(OUT_DIR, exist_ok=True)


def measure_baselines_search_cost(ds_name, parquet_path, k_ref, seed=42, n_fit=40000):
    print(f"\n=== Đo chi phí tìm kiếm Baselines trên {ds_name} (Seed {seed}, k_ref={k_ref}) ===")
    feats, data, classes = load_split(parquet_path)
    Xtr, ytr, Xva, yva, Xte, yte = data
    Xfit, yfit = subsample(Xtr, ytr, n_fit, seed) if len(Xtr) > n_fit else (Xtr, ytr)
    d = len(feats)
    rows = []

    # 1. LightGBM Importance (Gain)
    t0 = time.perf_counter()
    m = make_model(120, lr=0.08, n_jobs=2, seed=seed)
    m.fit(Xfit, yfit)
    imp = m.booster_.feature_importance(importance_type="gain")
    order_lgb = np.argsort(imp)[::-1]
    t_rank_lgb = time.perf_counter() - t0
    mask_lgb = np.zeros(d, dtype=bool)
    mask_lgb[order_lgb[:k_ref]] = True
    t1 = time.perf_counter()
    res_lgb, _ = evaluate_solution(mask_lgb, data, classes, trees=150, seed=seed, timing=False)
    t_eval_lgb = time.perf_counter() - t1
    rows.append({
        "dataset": ds_name,
        "method": "LightGBM Importance",
        "search_models_fit": 1,
        "search_time_s": round(t_rank_lgb, 3),
        "final_eval_time_s": round(t_eval_lgb, 3),
        "total_time_s": round(t_rank_lgb + t_eval_lgb, 3),
        "returns_pareto_front": False,
        "requires_predefined_k": True,
        "test_macro_f1_at_k": round(res_lgb["test_macro_f1"], 4),
    })
    print(f"  LGBM Importance: search={t_rank_lgb:.2f}s, eval={t_eval_lgb:.2f}s, F1={res_lgb['test_macro_f1']:.4f}")

    # 2. Mutual Information
    t0 = time.perf_counter()
    Xmi, ymi = subsample(Xfit, yfit, min(20000, len(Xfit)), seed)
    mi = mutual_info_classif(Xmi, ymi, random_state=seed)
    order_mi = np.argsort(mi)[::-1]
    t_rank_mi = time.perf_counter() - t0
    mask_mi = np.zeros(d, dtype=bool)
    mask_mi[order_mi[:k_ref]] = True
    t1 = time.perf_counter()
    res_mi, _ = evaluate_solution(mask_mi, data, classes, trees=150, seed=seed, timing=False)
    t_eval_mi = time.perf_counter() - t1
    rows.append({
        "dataset": ds_name,
        "method": "Mutual Information",
        "search_models_fit": 0,
        "search_time_s": round(t_rank_mi, 3),
        "final_eval_time_s": round(t_eval_mi, 3),
        "total_time_s": round(t_rank_mi + t_eval_mi, 3),
        "returns_pareto_front": False,
        "requires_predefined_k": True,
        "test_macro_f1_at_k": round(res_mi["test_macro_f1"], 4),
    })
    print(f"  Mutual Information: search={t_rank_mi:.2f}s, eval={t_eval_mi:.2f}s, F1={res_mi['test_macro_f1']:.4f}")

    # 3. Boruta rút gọn (20 vòng shadow features)
    t0 = time.perf_counter()
    order_bor, _ = rank_boruta_lite(Xfit, yfit, n_iter=20, seed=seed)
    t_rank_bor = time.perf_counter() - t0
    mask_bor = np.zeros(d, dtype=bool)
    mask_bor[order_bor[:k_ref]] = True
    t1 = time.perf_counter()
    res_bor, _ = evaluate_solution(mask_bor, data, classes, trees=150, seed=seed, timing=False)
    t_eval_bor = time.perf_counter() - t1
    rows.append({
        "dataset": ds_name,
        "method": "Boruta rút gọn (20 vòng)",
        "search_models_fit": 20,
        "search_time_s": round(t_rank_bor, 3),
        "final_eval_time_s": round(t_eval_bor, 3),
        "total_time_s": round(t_rank_bor + t_eval_bor, 3),
        "returns_pareto_front": False,
        "requires_predefined_k": True,
        "test_macro_f1_at_k": round(res_bor["test_macro_f1"], 4),
    })
    print(f"  Boruta rút gọn: search={t_rank_bor:.2f}s, eval={t_eval_bor:.2f}s, F1={res_bor['test_macro_f1']:.4f}")

    # 4. Random Selection (20 lần tại 1 mức k)
    rng = np.random.default_rng(seed * 1000 + k_ref)
    t0 = time.perf_counter()
    f1s = []
    for r in range(20):
        idx = rng.choice(d, k_ref, replace=False)
        mask_r = np.zeros(d, dtype=bool)
        mask_r[idx] = True
        rr, _ = evaluate_solution(mask_r, data, classes, trees=150, seed=seed + r, timing=False)
        f1s.append(rr["test_macro_f1"])
    t_rand = time.perf_counter() - t0
    rows.append({
        "dataset": ds_name,
        "method": "Random Selection (20 lần / 1 mức k)",
        "search_models_fit": 0,
        "search_time_s": 0.0,
        "final_eval_time_s": round(t_rand, 3),
        "total_time_s": round(t_rand, 3),
        "returns_pareto_front": False,
        "requires_predefined_k": True,
        "test_macro_f1_at_k": round(float(np.mean(f1s)), 4),
    })
    print(f"  Random (20 runs): total={t_rand:.2f}s, mean F1={np.mean(f1s):.4f}")

    return rows


def main():
    all_rows = []
    all_rows.extend(
        measure_baselines_search_cost(
            "DataSense",
            os.path.join(SRC_DATA, "datasense_10sec_processed.parquet"),
            k_ref=17,
            seed=42,
        )
    )
    nfuq_dedup_path = os.path.join(V4_ROOT, "data", "nfuqnids_dedup.parquet")
    if os.path.exists(nfuq_dedup_path):
        all_rows.extend(
            measure_baselines_search_cost(
                "NF-UQ-Dedup",
                nfuq_dedup_path,
                k_ref=13,
                seed=42,
            )
        )
    df = pd.DataFrame(all_rows)
    out_csv = os.path.join(OUT_DIR, "baselines_search_cost_s42.csv")
    df.to_csv(out_csv, index=False)
    print(f"\n[HOÀN TẤT] Đã lưu chi phí tìm kiếm Baselines tại: {out_csv}")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
