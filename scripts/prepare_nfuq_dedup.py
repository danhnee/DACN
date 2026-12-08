#!/usr/bin/env python3
"""
prepare_nfuq_dedup.py
=====================
Khử trùng lặp dữ liệu NF-UQ-NIDS-v2 TRƯỚC KHI chia tập Train/Val/Test (Yêu cầu 1 của GVHD).
- Đọc: /mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn/data/nfuqnids_processed.parquet (167.820 dòng)
- Bỏ trùng theo toàn bộ 39 đặc trưng (drop_duplicates(subset=feats, keep="first")),
  đồng thời lưu bảng thống kê từng lớp trước/sau khử trùng và xác minh 0,00% dòng Test trùng với Train.
- Xuất:
  + /home/danh/.gemini/antigravity/scratch/dacn_v4/data/nfuqnids_dedup.parquet
  + /home/danh/.gemini/antigravity/scratch/dacn_v4/results/v4_nfuq_dedup_class_stats.csv
"""
import os
import sys
import numpy as np
import pandas as pd

SRC_DATA = "/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn/data"
sys.path.insert(0, SRC_DATA)
from common import load_split

V4_ROOT = "/home/danh/.gemini/antigravity/scratch/dacn_v4"
OUT_DATA = os.path.join(V4_ROOT, "data", "nfuqnids_dedup.parquet")
OUT_STATS = os.path.join(V4_ROOT, "results", "v4_nfuq_dedup_class_stats.csv")
os.makedirs(os.path.dirname(OUT_DATA), exist_ok=True)
os.makedirs(os.path.dirname(OUT_STATS), exist_ok=True)


def main():
    src_path = os.path.join(SRC_DATA, "nfuqnids_processed.parquet")
    df = pd.read_parquet(src_path)
    feats = [c for c in df.columns if c != "Attack"]
    assert len(feats) == 39, f"Expected 39 features, got {len(feats)}"

    n_orig = len(df)
    df_fl = df.drop_duplicates(subset=feats + ["Attack"], keep="first")
    df_dedup = df.drop_duplicates(subset=feats, keep="first").reset_index(drop=True)
    n_fl = len(df_fl)
    n_dedup = len(df_dedup)
    n_conflict = n_fl - n_dedup

    print(f"NF-UQ gốc:                         {n_orig:,} dòng")
    print(f"Sau bỏ trùng (39 feats + Attack):  {n_fl:,} dòng (bỏ {n_orig - n_fl:,})")
    print(f"Sau bỏ trùng (chỉ 39 feats):       {n_dedup:,} dòng (bỏ thêm {n_conflict:,} dòng mâu thuẫn nhãn)")

    # Lưu file Parquet mới
    df_dedup.to_parquet(OUT_DATA, index=False)
    print(f"Đã lưu: {OUT_DATA}")

    # Thống kê phân bố từng lớp
    vc_orig = df["Attack"].value_counts()
    vc_fl = df_fl["Attack"].value_counts()
    vc_dedup = df_dedup["Attack"].value_counts()
    stats_df = pd.DataFrame({
        "class": vc_orig.index,
        "orig_count": vc_orig.values,
        "dedup_feat_lbl_count": [int(vc_fl.get(c, 0)) for c in vc_orig.index],
        "dedup_feat_only_count": [int(vc_dedup.get(c, 0)) for c in vc_orig.index],
    })
    stats_df["retained_pct"] = (stats_df["dedup_feat_only_count"] / stats_df["orig_count"] * 100.0).round(2)
    stats_df.to_csv(OUT_STATS, index=False)
    print(f"Đã lưu thống kê lớp: {OUT_STATS}")

    # Kiểm chứng 0.00% trùng lặp giữa Train, Val và Test sau khi chia bằng load_split()
    _, (Xtr, ytr, Xva, yva, Xte, yte), classes = load_split(OUT_DATA)
    tr_hashes = {Xtr[i].tobytes() for i in range(len(Xtr))}
    dup_va_tr = sum(1 for i in range(len(Xva)) if Xva[i].tobytes() in tr_hashes)
    dup_te_tr = sum(1 for i in range(len(Xte)) if Xte[i].tobytes() in tr_hashes)
    print(f"[KIỂM CHỨNG] Val trùng Train:  {dup_va_tr} / {len(Xva)} ({100.0*dup_va_tr/len(Xva):.4f}%)")
    print(f"[KIỂM CHỨNG] Test trùng Train: {dup_te_tr} / {len(Xte)} ({100.0*dup_te_tr/len(Xte):.4f}%)")
    assert dup_va_tr == 0 and dup_te_tr == 0, "LỖI: Vẫn còn dòng trùng sau khử trùng!"
    print("[HOÀN TẤT] Xác minh 0.00% trùng lặp Train-Val-Test thành công.")


if __name__ == "__main__":
    main()
