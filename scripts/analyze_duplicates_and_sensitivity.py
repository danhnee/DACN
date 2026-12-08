#!/usr/bin/env python3
"""
analyze_duplicates_and_sensitivity.py
=====================================
1. Tính chính xác tỷ lệ dòng Test trùng hoàn toàn vector đặc trưng với tập Train
   trên DataSense IIoT 2025 (1,74%) và NF-UQ-NIDS-v2 (64,14%).
2. Đánh giá Macro-F1 và MCC của Full Model, NSGA-II Delta và NSGA-II Knee qua 6 seeds
   trên phần tập Test KHÔNG TRÙNG với Train (Deduplicated Test) so với toàn bộ tập Test.
   Lưu kết quả vào: results/duplicate_test_f1_analysis.csv
3. Tính bảng khảo sát độ nhạy ngưỡng dung sai delta trên tập VALIDATION (từ final_eval.csv)
   qua 6 seeds (s42..s47) cho cả hai bộ dữ liệu.
   Lưu kết quả vào: results/delta_sensitivity_val.csv

Cách chạy:
  /home/danh/venv-dacn/bin/python scripts/analyze_duplicates_and_sensitivity.py
Thời gian chạy ước tính: ~2-3 phút (trên 1 máy Core i3).
"""
import os
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, matthews_corrcoef

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
RESULTS_DIR = os.path.join(ROOT_DIR, "results")

if DATA_DIR not in sys.path:
    sys.path.insert(0, DATA_DIR)

from common import load_split, make_model


def compute_duplicate_mask(Xtr: np.ndarray, Xte: np.ndarray) -> np.ndarray:
    """
    Trả về mảng boolean độ dài len(Xte): True nếu dòng Xte[i] trùng khớp hoàn toàn
    vector đặc trưng với ít nhất một dòng trong Xtr.
    """
    Xtr_c = np.ascontiguousarray(Xtr)
    Xte_c = np.ascontiguousarray(Xte)
    dt = np.dtype((np.void, Xtr_c.dtype.itemsize * Xtr_c.shape[1]))
    tr_view = Xtr_c.view(dt).ravel()
    te_view = Xte_c.view(dt).ravel()
    return np.isin(te_view, tr_view)


def run_duplicate_analysis():
    print("=== [1/2] PHÂN TÍCH TRÙNG LẶP TEST-TRAIN & ĐÁNH GIÁ F1 TRÊN TEST KHÔNG TRÙNG ===")
    datasets = [
        ("DataSense", os.path.join(DATA_DIR, "datasense_10sec_processed.parquet"), "v2_ds"),
        ("NF-UQ-NIDS-v2", os.path.join(DATA_DIR, "nfuqnids_processed.parquet"), "v2_nfuq"),
    ]
    seeds = [42, 43, 44, 45, 46, 47]
    rows = []

    for ds_name, parquet_path, prefix in datasets:
        feat_names, (Xtr, ytr, Xva, yva, Xte, yte), classes = load_split(parquet_path)
        dup_mask = compute_duplicate_mask(Xtr, Xte)
        n_test = len(Xte)
        n_dup = int(dup_mask.sum())
        n_dedup = int((~dup_mask).sum())
        dup_pct = (n_dup / n_test) * 100.0
        print(f"  * {ds_name}: Test={n_test}, Trùng Train={n_dup} ({dup_pct:.4f}%), Không trùng={n_dedup} ({100-dup_pct:.4f}%)")

        # Huấn luyện Full Model 1 lần (vì Full Model tất định qua mọi seed)
        clf_full = make_model(150, seed=42)
        clf_full.fit(Xtr, ytr)
        pred_full = clf_full.predict(Xte)
        full_f1_all = float(f1_score(yte, pred_full, labels=classes, average="macro", zero_division=0))
        full_f1_dedup = float(f1_score(yte[~dup_mask], pred_full[~dup_mask], labels=classes, average="macro", zero_division=0))
        full_f1_dup = float(f1_score(yte[dup_mask], pred_full[dup_mask], labels=classes, average="macro", zero_division=0)) if n_dup > 0 else np.nan
        full_mcc_all = float(matthews_corrcoef(yte, pred_full))
        full_mcc_dedup = float(matthews_corrcoef(yte[~dup_mask], pred_full[~dup_mask]))

        for s in seeds:
            fe_path = os.path.join(RESULTS_DIR, f"{prefix}_s{s}", "final_eval.csv")
            df_fe = pd.read_csv(fe_path)

            # Lưu dòng Full Model cho seed s
            rows.append({
                "dataset": ds_name,
                "seed": s,
                "solution_type": "full",
                "k": len(feat_names),
                "n_test_total": n_test,
                "n_test_dup_fullvec": n_dup,
                "dup_fullvec_pct": round(dup_pct, 4),
                "n_test_dedup": n_dedup,
                "test_f1_all": round(full_f1_all, 6),
                "test_f1_dedup": round(full_f1_dedup, 6),
                "test_f1_dup": round(full_f1_dup, 6),
                "f1_drop_dedup_vs_all_pp": round((full_f1_all - full_f1_dedup) * 100.0, 4),
                "test_mcc_all": round(full_mcc_all, 6),
                "test_mcc_dedup": round(full_mcc_dedup, 6),
            })

            for sol_tag, sol_label in [("chosen_delta", "delta"), ("knee_balanced", "knee")]:
                sub = df_fe[df_fe["selected"].str.contains(sol_tag, na=False)]
                if len(sub) == 0:
                    continue
                r0 = sub.iloc[0]
                sel_feats = [f.strip() for f in str(r0["features"]).split(";") if f.strip()]
                idx = [feat_names.index(f) for f in sel_feats]

                clf = make_model(150, seed=s)
                clf.fit(Xtr[:, idx], ytr)
                pred = clf.predict(Xte[:, idx])

                f1_all = float(f1_score(yte, pred, labels=classes, average="macro", zero_division=0))
                f1_dedup = float(f1_score(yte[~dup_mask], pred[~dup_mask], labels=classes, average="macro", zero_division=0))
                f1_dup = float(f1_score(yte[dup_mask], pred[dup_mask], labels=classes, average="macro", zero_division=0)) if n_dup > 0 else np.nan
                mcc_all = float(matthews_corrcoef(yte, pred))
                mcc_dedup = float(matthews_corrcoef(yte[~dup_mask], pred[~dup_mask]))

                rows.append({
                    "dataset": ds_name,
                    "seed": s,
                    "solution_type": sol_label,
                    "k": len(idx),
                    "n_test_total": n_test,
                    "n_test_dup_fullvec": n_dup,
                    "dup_fullvec_pct": round(dup_pct, 4),
                    "n_test_dedup": n_dedup,
                    "test_f1_all": round(f1_all, 6),
                    "test_f1_dedup": round(f1_dedup, 6),
                    "test_f1_dup": round(f1_dup, 6),
                    "f1_drop_dedup_vs_all_pp": round((f1_all - f1_dedup) * 100.0, 4),
                    "test_mcc_all": round(mcc_all, 6),
                    "test_mcc_dedup": round(mcc_dedup, 6),
                })

    df_out = pd.DataFrame(rows)
    out_csv = os.path.join(RESULTS_DIR, "duplicate_test_f1_analysis.csv")
    df_out.to_csv(out_csv, index=False)
    print(f"  -> Đã lưu: {out_csv}")

    # In tóm tắt Mean ± Std qua 6 seeds
    for ds_name in ["DataSense", "NF-UQ-NIDS-v2"]:
        print(f"\n  [Tóm tắt 6 seeds - {ds_name}]")
        for st in ["full", "delta", "knee"]:
            sub = df_out[(df_out["dataset"] == ds_name) & (df_out["solution_type"] == st)]
            print(
                f"    {st:6s}: F1_all = {sub['test_f1_all'].mean():.4f} ± {sub['test_f1_all'].std(ddof=1):.4f} | "
                f"F1_dedup = {sub['test_f1_dedup'].mean():.4f} ± {sub['test_f1_dedup'].std(ddof=1):.4f} | "
                f"Chênh (all - dedup) = {sub['f1_drop_dedup_vs_all_pp'].mean():.2f} điểm %"
            )


def run_delta_sensitivity_val():
    print("\n=== [2/2] KHẢO SÁT ĐỘ NHẠY NGƯỠNG DELTA TRÊN TẬP VALIDATION ===")
    deltas = [0.002, 0.003, 0.004, 0.005, 0.006, 0.007, 0.008, 0.009, 0.010,
              0.011, 0.012, 0.013, 0.014, 0.015, 0.016, 0.017, 0.018, 0.019,
              0.020, 0.021, 0.022, 0.023, 0.024, 0.025]
    datasets = [
        ("DataSense", "v2_ds", 71),
        ("NF-UQ-NIDS-v2", "v2_nfuq", 39),
    ]
    seeds = [42, 43, 44, 45, 46, 47]
    rows = []

    for ds_name, prefix, d_total in datasets:
        for delta in deltas:
            ks = []
            val_f1s = []
            s42_k = None
            s42_val_f1 = None
            for s in seeds:
                fe_path = os.path.join(RESULTS_DIR, f"{prefix}_s{s}", "final_eval.csv")
                df_fe = pd.read_csv(fe_path)
                all_row = df_fe[df_fe["solution"] == "baseline_all"].iloc[0]
                pareto_df = df_fe[df_fe["solution"] != "baseline_all"].copy()
                val_all = float(all_row["val_macro_f1"])

                valid = pareto_df[pareto_df["val_macro_f1"] >= val_all - delta]
                if len(valid) > 0:
                    chosen = valid.sort_values(["n_features", "val_infer_s"]).iloc[0]
                else:
                    chosen = pareto_df.sort_values("val_macro_f1", ascending=False).iloc[0]

                k_val = int(chosen["n_features"])
                vf1 = float(chosen["val_macro_f1"])
                ks.append(k_val)
                val_f1s.append(vf1)
                if s == 42:
                    s42_k = k_val
                    s42_val_f1 = vf1

            rows.append({
                "dataset": ds_name,
                "delta": round(delta, 4),
                "delta_pp": round(delta * 100.0, 2),
                "s42_k": s42_k,
                "s42_reduction_pct": round((1.0 - s42_k / d_total) * 100.0, 2),
                "s42_val_macro_f1": round(s42_val_f1, 6),
                "mean_k_6seeds": round(float(np.mean(ks)), 2),
                "std_k_6seeds_ddof1": round(float(np.std(ks, ddof=1)), 2),
                "mean_reduction_pct_6seeds": round((1.0 - float(np.mean(ks)) / d_total) * 100.0, 2),
                "mean_val_f1_6seeds": round(float(np.mean(val_f1s)), 6),
                "std_val_f1_6seeds_ddof1": round(float(np.std(val_f1s, ddof=1)), 6),
                "k_per_seed_s42_to_s47": ";".join(str(x) for x in ks),
            })

    df_sens = pd.DataFrame(rows)
    out_csv = os.path.join(RESULTS_DIR, "delta_sensitivity_val.csv")
    df_sens.to_csv(out_csv, index=False)
    print(f"  -> Đã lưu: {out_csv}")


if __name__ == "__main__":
    run_duplicate_analysis()
    run_delta_sensitivity_val()
