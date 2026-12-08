#!/usr/bin/env python3
"""
eval_per_class_and_fpr.py
=========================
Yêu cầu 5 của GVHD: Bổ sung Confusion Matrix, Precision, Recall, F1-score theo từng loại tấn công
và tỷ lệ cảnh báo sai (False Positive Rate / FAR) + tỷ lệ bỏ sót tấn công (FNR).

Đánh giá đồng nhất trên cấu hình LightGBM 150 cây cố định qua 6 seeds (s42..s47) cho:
  - Full (tất cả đặc trưng)
  - NSGA-II Delta (δ = 0.01 — cấu hình chính)
  - NSGA-II Knee (đối chứng)
  - LightGBM Feature Importance tại đúng mức k của nghiệm Delta

Hỗ trợ chạy cho DataSense ngay lập tức và tự động bổ sung NF-UQ dedup khi có kết quả v4_nfuq_dedup_s*.
"""
import argparse
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix, f1_score, matthews_corrcoef
from sklearn.preprocessing import LabelEncoder

SRC_ROOT = "/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn"
SRC_DATA = os.path.join(SRC_ROOT, "data")
sys.path.insert(0, SRC_DATA)
from common import load_split, make_model, subsample

V4_ROOT = "/home/danh/.gemini/antigravity/scratch/dacn_v4"
OUT_DIR = os.path.join(V4_ROOT, "results", "v4_per_class_metrics")
os.makedirs(OUT_DIR, exist_ok=True)

SEEDS = [42, 43, 44, 45, 46, 47]


def get_class_names(parquet_path, label_col=None):
    df = pd.read_parquet(parquet_path)
    if label_col is None:
        label_col = "Attack" if "Attack" in df.columns else "label"
    le = LabelEncoder()
    le.fit(df[label_col])
    return list(le.classes_)


def get_lgbm_imp_mask(Xtr, ytr, k, seed, n_fit=40000):
    Xfit, yfit = subsample(Xtr, ytr, n_fit, seed) if len(Xtr) > n_fit else (Xtr, ytr)
    m = make_model(120, lr=0.08, n_jobs=2, seed=seed)
    m.fit(Xfit, yfit)
    imp = m.booster_.feature_importance(importance_type="gain")
    order = np.argsort(imp)[::-1]
    mask = np.zeros(Xtr.shape[1], dtype=bool)
    mask[order[:k]] = True
    return mask


def compute_binary_alarm_rates(y_true, y_pred, benign_idx):
    """
    Tính tỷ lệ cảnh báo sai (FPR / FAR) và tỷ lệ bỏ sót tấn công (FNR):
      - Negative (0) = Benign
      - Positive (1) = Bất kỳ lớp tấn công nào (!= benign_idx)
    FPR = FP / (FP + TN) = tỷ lệ mẫu Benign bị báo nhầm là tấn công.
    FNR = FN / (FN + TP) = tỷ lệ mẫu Tấn công bị bỏ sót là Benign.
    """
    is_attack_true = (y_true != benign_idx)
    is_attack_pred = (y_pred != benign_idx)
    tn = int(np.sum((~is_attack_true) & (~is_attack_pred)))
    fp = int(np.sum((~is_attack_true) & is_attack_pred))
    fn = int(np.sum(is_attack_true & (~is_attack_pred)))
    tp = int(np.sum(is_attack_true & is_attack_pred))
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    det_rate = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    return {
        "TN_benign_correct": tn,
        "FP_false_alarm": fp,
        "FN_missed_attack": fn,
        "TP_attack_detected": tp,
        "FPR_pct": fpr * 100.0,
        "FNR_pct": fnr * 100.0,
        "Detection_Rate_pct": det_rate * 100.0,
    }


def plot_cm_comparison(cm_full, cm_delta, class_names, ds_label, out_png):
    """Vẽ song song 2 Confusion Matrix chuẩn hóa theo hàng (Recall %) cho Full vs NSGA-II Delta (Seed 42)."""
    n_cls = len(class_names)
    figsize = (15, 6.2) if n_cls <= 10 else (20, 9.2)
    annot_size = 8.5 if n_cls <= 10 else 6.0
    fig, axes = plt.subplots(1, 2, figsize=figsize, dpi=300)

    for ax, cm, title in [
        (axes[0], cm_full, f"{ds_label} — Full Model (Row-Normalized %)"),
        (axes[1], cm_delta, f"{ds_label} — NSGA-II Delta (δ=0.01, Seed 42)"),
    ]:
        row_sums = cm.sum(axis=1, keepdims=True)
        cm_pct = np.divide(cm * 100.0, row_sums, out=np.zeros_like(cm, dtype=float), where=row_sums != 0)
        sns.heatmap(
            cm_pct,
            annot=True,
            fmt=".1f",
            cmap="Blues",
            xticklabels=class_names,
            yticklabels=class_names,
            vmin=0,
            vmax=100,
            cbar_kws={"label": "Recall (%)"},
            annot_kws={"size": annot_size},
            ax=ax,
        )
        ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
        ax.set_xlabel("Nhãn dự đoán (Predicted)", fontsize=10)
        ax.set_ylabel("Nhãn thực tế (True)", fontsize=10)
        ax.tick_params(axis="x", rotation=45, labelsize=8 if n_cls <= 10 else 7)
        ax.tick_params(axis="y", rotation=0, labelsize=8 if n_cls <= 10 else 7)

    plt.tight_layout()
    plt.savefig(out_png)
    plt.close()
    print(f"  -> Đã lưu Confusion Matrix: {out_png}")


def evaluate_dataset(ds_tag, ds_label, parquet_path, nsga_dir_pattern):
    print(f"\n==================== {ds_label} ====================")
    feats, data, classes = load_split(parquet_path)
    Xtr, ytr, Xva, yva, Xte, yte = data
    class_names = get_class_names(parquet_path)
    benign_candidates = [i for i, c in enumerate(class_names) if c.lower() == "benign"]
    assert len(benign_candidates) == 1, f"Không tìm thấy lớp Benign duy nhất trong {class_names}"
    benign_idx = benign_candidates[0]
    feat_to_idx = {f: i for i, f in enumerate(feats)}

    alarm_rows = []
    per_class_rows = []
    cm_full_s42 = None
    cm_delta_s42 = None

    for seed in SEEDS:
        res_dir = nsga_dir_pattern.format(seed=seed)
        fe_path = os.path.join(res_dir, "final_eval.csv")
        if not os.path.exists(fe_path):
            print(f"  [Bỏ qua] Chưa có {fe_path}")
            continue
        fe = pd.read_csv(fe_path)
        delta_row = fe[fe["selected"].astype(str).str.contains("chosen_delta", na=False)].iloc[0]
        knee_row = fe[fe["selected"].astype(str).str.contains("knee_balanced", na=False)].iloc[0]

        def mask_from_row(r):
            m = np.zeros(len(feats), dtype=bool)
            for ft in str(r["features"]).split(";"):
                ft = ft.strip()
                if ft:
                    m[feat_to_idx[ft]] = True
            return m

        mask_full = np.ones(len(feats), dtype=bool)
        mask_delta = mask_from_row(delta_row)
        mask_knee = mask_from_row(knee_row)
        mask_lgbm = get_lgbm_imp_mask(Xtr, ytr, int(mask_delta.sum()), seed=seed)

        models_to_eval = [
            ("Full", mask_full),
            ("NSGA2_Delta", mask_delta),
            ("NSGA2_Knee", mask_knee),
            ("LGBM_Imp_at_kDelta", mask_lgbm),
        ]

        for mname, mask in models_to_eval:
            clf = make_model(150, lr=0.08, n_jobs=2, seed=seed)
            clf.fit(Xtr[:, mask], ytr)
            yp = clf.predict(Xte[:, mask], n_jobs=1)
            macro_f1 = float(f1_score(yte, yp, labels=classes, average="macro", zero_division=0))
            mcc = float(matthews_corrcoef(yte, yp))
            alarms = compute_binary_alarm_rates(yte, yp, benign_idx)

            alarm_rows.append({
                "dataset": ds_tag,
                "seed": seed,
                "method": mname,
                "k": int(mask.sum()),
                "test_macro_f1": macro_f1,
                "test_mcc": mcc,
                **alarms,
            })

            rep = classification_report(
                yte, yp, labels=classes, target_names=class_names, output_dict=True, zero_division=0
            )
            for cname in class_names:
                per_class_rows.append({
                    "dataset": ds_tag,
                    "seed": seed,
                    "method": mname,
                    "class": cname,
                    "support": int(rep[cname]["support"]),
                    "precision": float(rep[cname]["precision"]),
                    "recall": float(rep[cname]["recall"]),
                    "f1": float(rep[cname]["f1-score"]),
                })

            if seed == 42:
                cm = confusion_matrix(yte, yp, labels=classes)
                if mname == "Full":
                    cm_full_s42 = cm
                    pd.DataFrame(cm, index=class_names, columns=class_names).to_csv(
                        os.path.join(OUT_DIR, f"cm_{ds_tag}_Full_s42.csv")
                    )
                elif mname == "NSGA2_Delta":
                    cm_delta_s42 = cm
                    pd.DataFrame(cm, index=class_names, columns=class_names).to_csv(
                        os.path.join(OUT_DIR, f"cm_{ds_tag}_NSGA2_Delta_s42.csv")
                    )

        print(f"  Xong seed {seed}")

    if not alarm_rows:
        return

    df_alarm = pd.DataFrame(alarm_rows)
    df_alarm.to_csv(os.path.join(OUT_DIR, f"fpr_fnr_per_seed_{ds_tag}.csv"), index=False)

    # Bảng tóm tắt FPR / FNR trung bình ± std qua 6 seeds
    agg_alarm = df_alarm.groupby("method", sort=False).agg(
        k_mean=("k", "mean"),
        k_std=("k", "std"),
        f1_mean=("test_macro_f1", "mean"),
        f1_std=("test_macro_f1", "std"),
        mcc_mean=("test_mcc", "mean"),
        mcc_std=("test_mcc", "std"),
        FPR_pct_mean=("FPR_pct", "mean"),
        FPR_pct_std=("FPR_pct", "std"),
        FNR_pct_mean=("FNR_pct", "mean"),
        FNR_pct_std=("FNR_pct", "std"),
        Det_pct_mean=("Detection_Rate_pct", "mean"),
        Det_pct_std=("Detection_Rate_pct", "std"),
    ).reset_index()
    agg_alarm.to_csv(os.path.join(OUT_DIR, f"fpr_fnr_summary_{ds_tag}.csv"), index=False)
    print("\n--- Tóm tắt FPR / FNR (6 seeds, ddof=1) ---")
    print(agg_alarm.to_string(index=False))

    # Bảng tóm tắt từng lớp tấn công
    df_pc = pd.DataFrame(per_class_rows)
    df_pc.to_csv(os.path.join(OUT_DIR, f"per_class_raw_{ds_tag}.csv"), index=False)
    agg_pc = df_pc.groupby(["class", "method"], sort=False).agg(
        support=("support", "first"),
        precision_mean=("precision", "mean"),
        recall_mean=("recall", "mean"),
        recall_std=("recall", "std"),
        f1_mean=("f1", "mean"),
        f1_std=("f1", "std"),
    ).reset_index()
    agg_pc.to_csv(os.path.join(OUT_DIR, f"per_class_summary_{ds_tag}.csv"), index=False)
    print("\n--- Tóm tắt Recall & F1 theo lớp (Full vs NSGA2_Delta vs LGBM_Imp) ---")
    piv = agg_pc.pivot(index=["class", "support"], columns="method", values=["recall_mean", "f1_mean"])
    print(piv.round(4).to_string())

    if cm_full_s42 is not None and cm_delta_s42 is not None:
        plot_cm_comparison(
            cm_full_s42,
            cm_delta_s42,
            class_names,
            ds_label,
            os.path.join(OUT_DIR, f"fig_cm_{ds_tag}_s42.png"),
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="+", default=["datasense"], choices=["datasense", "nfuq_dedup", "nfuq_orig"])
    args = ap.parse_args()

    if "datasense" in args.datasets:
        evaluate_dataset(
            "datasense",
            "DataSense IIoT 2025",
            os.path.join(SRC_DATA, "datasense_10sec_processed.parquet"),
            os.path.join(SRC_ROOT, "results", "v2_ds_s{seed}"),
        )
    if "nfuq_orig" in args.datasets:
        evaluate_dataset(
            "nfuq_orig",
            "NF-UQ-NIDS-v2 (Gốc)",
            os.path.join(SRC_DATA, "nfuqnids_processed.parquet"),
            os.path.join(SRC_ROOT, "results", "v2_nfuq_s{seed}"),
        )
    if "nfuq_dedup" in args.datasets:
        evaluate_dataset(
            "nfuq_dedup",
            "NF-UQ-NIDS-v2 (Khử trùng)",
            os.path.join(V4_ROOT, "data", "nfuqnids_dedup.parquet"),
            os.path.join(V4_ROOT, "results", "v4_nfuq_dedup_s{seed}"),
        )


if __name__ == "__main__":
    main()
