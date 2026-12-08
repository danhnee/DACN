#!/usr/bin/env python3
"""
benchmark_real_edge.py
======================
Chuẩn hóa Edge Benchmark trên phần cứng thực tế (Real Cgroups v2 + CPU Affinity):
- E1: 1 vCPU (Core 0), 512 MB RAM (Hard Cap), 0 Swap.
- E2: 2 vCPUs (Cores 0, 1), 1024 MB RAM (Hard Cap), 0 Swap.

Thực thi không giả lập qua:
  E1: taskset -c 0 systemd-run --user --scope -p MemoryMax=512M -p MemorySwapMax=0 ...
  E2: taskset -c 0,1 systemd-run --user --scope -p MemoryMax=1G -p MemorySwapMax=0 ...

Đo đạc:
  - Latency (Median & IQR trên 30 lần lặp, warm-up 10 lần, batch size 1 và 1024)
  - Peak RSS Memory (KB) qua getrusage
  - Dung lượng mô hình (KB) trên đĩa

LƯU Ý: Tệp này thuộc phần bảo hiểm rủi ro cá nhân cục bộ, KHÔNG PUSH LÊN GITHUB.
"""
import os
import sys
import time
import json
import argparse
import subprocess
import resource
import numpy as np
import pandas as pd
import lightgbm as lgb

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
RESULTS_DIR = os.path.join(ROOT_DIR, "results")
VENV_PYTHON = "/home/danh/venv-dacn/bin/python"

if DATA_DIR not in sys.path:
    sys.path.insert(0, DATA_DIR)

try:
    from common import load_split, make_model
except ImportError:
    from data.common import load_split, make_model

def worker_measure(model_path, slice_path, profile, batch_size=1, warmups=10, reps=30):
    """
    Worker process: Chạy hoàn toàn bên trong scope cgroup thực tế.
    """
    # Load feature slice (5,000 samples)
    X_eval = np.load(slice_path)
    n_samples = len(X_eval)

    # Load pre-trained LightGBM Booster
    booster = lgb.Booster(model_file=model_path)

    n_jobs = 1 if profile == "E1" else 2
    latencies = []

    if batch_size == 1:
        sample_pool = X_eval[:min(100, n_samples)]
        # Warm-up 10 lần
        for i in range(warmups):
            row = sample_pool[i % len(sample_pool)].reshape(1, -1)
            _ = booster.predict(row, n_jobs=1)
        # 30 lần đo chuẩn
        for i in range(reps):
            row = sample_pool[i % len(sample_pool)].reshape(1, -1)
            t0 = time.perf_counter()
            _ = booster.predict(row, n_jobs=1)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)
    else:
        n_eval = min(batch_size, n_samples)
        batch = X_eval[:n_eval]
        # Warm-up 10 lần
        for _ in range(warmups):
            _ = booster.predict(batch, n_jobs=n_jobs)
        # 30 lần đo chuẩn
        for _ in range(reps):
            t0 = time.perf_counter()
            _ = booster.predict(batch, n_jobs=n_jobs)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)

    # Peak RSS (KB)
    peak_rss_kb = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

    lat_arr = np.array(latencies)
    median_ms = float(np.median(lat_arr))
    q75, q25 = np.percentile(lat_arr, [75, 25])
    iqr_ms = float(q75 - q25)

    out = {
        "median_ms": median_ms,
        "iqr_ms": iqr_ms,
        "peak_rss_kb": peak_rss_kb
    }
    # In JSON ra stdout để master thu thập
    print("BENCH_RESULT:" + json.dumps(out))

def run_isolated_cgroup_worker(model_path, slice_path, profile, batch_size):
    """
    Kích hoạt worker trong cgroup v2 thực tế bằng systemd-run + taskset.
    """
    python_bin = VENV_PYTHON if os.path.exists(VENV_PYTHON) else sys.executable
    script_path = os.path.abspath(__file__)

    if profile == "E1":
        # 1 CPU Core 0, 512M RAM cap, 0 swap
        cmd = [
            "taskset", "-c", "0",
            "systemd-run", "--user", "--scope",
            "-p", "MemoryMax=512M",
            "-p", "MemorySwapMax=0",
            python_bin, script_path,
            "--worker",
            "--model_path", model_path,
            "--slice_path", slice_path,
            "--profile", "E1",
            "--batch_size", str(batch_size)
        ]
    elif profile == "E2":
        # 2 CPU Cores 0, 1, 1024M RAM cap, 0 swap
        cmd = [
            "taskset", "-c", "0,1",
            "systemd-run", "--user", "--scope",
            "-p", "MemoryMax=1G",
            "-p", "MemorySwapMax=0",
            python_bin, script_path,
            "--worker",
            "--model_path", model_path,
            "--slice_path", slice_path,
            "--profile", "E2",
            "--batch_size", str(batch_size)
        ]
    else:
        raise ValueError(f"Profile không hợp lệ: {profile}")

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        if res.returncode == 137:
            print(f"  [CANH BAO OOM] Worker {profile} bị Kernel OOM-Killer tiêu diệt (Exit code 137 - vuot qua MemoryMax)!")
            return {"median_ms": -1.0, "iqr_ms": -1.0, "peak_rss_kb": 512 * 1024 if profile == "E1" else 1024 * 1024, "oom": True}
        print(f"Loi thuc thi worker: {res.stderr}")
        res.check_returncode()

    # Tim dong output bat dau bang BENCH_RESULT:
    for line in res.stdout.splitlines():
        if line.startswith("BENCH_RESULT:"):
            data_json = line[len("BENCH_RESULT:"):].strip()
            return json.loads(data_json)

    raise RuntimeError(f"Không nhận được kết quả từ worker cgroup:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")

def benchmark_dataset(ds_name, data_path, v2_dir, v3_base_dir, tmp_dir):
    print(f"\n=======================================================")
    print(f"BẮT ĐẦU BENCHMARK TRÊN TẬP DỮ LIỆU: {ds_name}")
    print(f"=======================================================")

    feats, (Xtr, ytr, Xva, yva, Xte, yte), classes = load_split(data_path)
    d = len(feats)

    # 5,000 samples cố định
    rng = np.random.default_rng(0)
    idx_te = rng.choice(len(Xte), min(5000, len(Xte)), replace=False)
    Xte_5k = np.ascontiguousarray(Xte[idx_te], dtype=np.float32)

    # Danh sách các nghiệm cần đo
    models_to_test = []

    # 1. Toàn bộ đặc trưng (Baseline All)
    models_to_test.append(("All_Features", np.ones(d, dtype=bool), d))

    # Đọc nghiệm NSGA-II từ final_eval.csv
    final_eval_path = os.path.join(v2_dir, "final_eval.csv")
    if os.path.exists(final_eval_path):
        df_final = pd.read_csv(final_eval_path)
        # Knee solution
        knee_row = df_final[df_final["selected"].str.contains("knee_balanced", na=False)]
        if len(knee_row) > 0:
            k_feats = knee_row.iloc[0]["features"].split(";")
            mask_knee = np.array([f in k_feats for f in feats])
            models_to_test.append(("NSGA2_Knee", mask_knee, int(mask_knee.sum())))

        # Delta solution
        delta_row = df_final[df_final["selected"].str.contains("chosen_delta", na=False)]
        if len(delta_row) > 0:
            d_feats = delta_row.iloc[0]["features"].split(";")
            mask_delta = np.array([f in d_feats for f in feats])
            models_to_test.append(("NSGA2_Delta", mask_delta, int(mask_delta.sum())))

    # Đọc thêm baseline đối chứng cùng k từ v3_base_dir nếu có
    v3_eval_path = os.path.join(v3_base_dir, "baselines_eval.csv")
    if os.path.exists(v3_eval_path):
        df_v3 = pd.read_csv(v3_eval_path)
        # Lấy baseline quan trọng nhất: Mutual_Info và LightGBM_Importance ở mức k của Delta
        target_k = models_to_test[-1][2] if len(models_to_test) >= 3 else 15
        for m_name in ["Mutual_Info", "Tree_Importance", "LightGBM_Importance"]:
            row_b = df_v3[(df_v3["method"] == m_name) & (df_v3["k"] == target_k)]
            if len(row_b) > 0:
                b_feats = row_b.iloc[0]["features"].split(";")
                b_mask = np.array([f in b_feats for f in feats])
                models_to_test.append((f"{m_name}_k{target_k}", b_mask, int(b_mask.sum())))
                break

    results = []
    out_csv = os.path.join(RESULTS_DIR, "real_edge_benchmark_summary.csv")

    for method, mask, k in models_to_test:
        reduction_pct = round((1.0 - k / d) * 100.0, 1)
        model_path = os.path.join(tmp_dir, f"model_{ds_name}_{method}_{k}.txt")
        slice_path = os.path.join(tmp_dir, f"slice_{ds_name}_{method}_{k}.npy")

        if not os.path.exists(model_path):
            print(f"\n--- [Huấn luyện mô hình] {method} (k={k}/{d}, giảm {reduction_pct}%) ---", flush=True)
            clf = make_model(n_estimators=150, n_jobs=2, seed=42)
            clf.fit(Xtr[:, mask], ytr)
            clf.booster_.save_model(model_path)
            np.save(slice_path, Xte_5k[:, mask])
        else:
            print(f"\n--- [Tải mô hình có sẵn] {method} (k={k}/{d}, giảm {reduction_pct}%) ---", flush=True)

        model_size_kb = round(os.path.getsize(model_path) / 1024.0, 2)
        if not os.path.exists(slice_path):
            np.save(slice_path, Xte_5k[:, mask])

        # Đọc các kết quả đã đo trước đó nếu có
        existing_keys = set()
        if os.path.exists(out_csv):
            try:
                df_ex = pd.read_csv(out_csv)
                for _, r in df_ex.iterrows():
                    existing_keys.add((r["dataset"], r["method"], r["profile"], int(r["batch_size"])))
            except Exception:
                pass

        for profile in ["E1", "E2"]:
            for bs in [1, 1024]:
                if (ds_name, method, profile, bs) in existing_keys:
                    print(f"  [Đã có sẵn] {ds_name} | {method} | {profile} | Batch={bs}", flush=True)
                    continue

                res = run_isolated_cgroup_worker(model_path, slice_path, profile, bs)
                row = {
                    "dataset": ds_name,
                    "method": method,
                    "k": k,
                    "total_features": d,
                    "reduction_pct": reduction_pct,
                    "profile": profile,
                    "cpu_cores": 1 if profile == "E1" else 2,
                    "ram_limit_mb": 512 if profile == "E1" else 1024,
                    "batch_size": bs,
                    "median_ms": round(res["median_ms"], 3),
                    "iqr_ms": round(res["iqr_ms"], 3),
                    "peak_rss_kb": res["peak_rss_kb"],
                    "model_size_kb": model_size_kb,
                    "oom_killed": res.get("oom", False)
                }
                results.append(row)
                oom_str = " [OOM!]" if row["oom_killed"] else ""
                print(f"  [{profile} - {row['cpu_cores']} CPU / {row['ram_limit_mb']}M RAM] {method:18s} (k={k:2d}) | Batch={bs:4d} | Median={row['median_ms']:7.3f} ms | IQR={row['iqr_ms']:6.3f} ms | Peak RSS={row['peak_rss_kb']:6d} KB | Model={model_size_kb} KB{oom_str}", flush=True)

                # Lưu ngay từng dòng vào CSV để bảo đảm an toàn dữ liệu
                df_curr = pd.DataFrame([row])
                header = not os.path.exists(out_csv)
                df_curr.to_csv(out_csv, mode="a", header=header, index=False)

    return results

def main():
    parser = argparse.ArgumentParser(description="Real Hardware Isolated Edge Benchmark Suite")
    parser.add_argument("--worker", action="store_true", help="Internal worker flag")
    parser.add_argument("--model_path", help="Path to saved model")
    parser.add_argument("--slice_path", help="Path to test slice")
    parser.add_argument("--profile", choices=["E1", "E2"], default="E1")
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--out", default=os.path.join(RESULTS_DIR, "real_edge_benchmark_summary.csv"))
    args = parser.parse_args()

    if args.worker:
        worker_measure(args.model_path, args.slice_path, args.profile, args.batch_size)
        return

    print("=" * 75)
    print("CHUẨN HÓA THỰC NGHIỆM BIÊN E1 & E2 BẰNG CGROUPS V2 & CPU AFFINITY THỰC TẾ")
    print("  E1: 1 vCPU (Core 0), 512 MB RAM (Hard Cap), 0 Swap")
    print("  E2: 2 vCPUs (Cores 0, 1), 1024 MB RAM (Hard Cap), 0 Swap")
    print("=" * 75)

    tmp_dir = "/tmp/bench_real_edge"
    os.makedirs(tmp_dir, exist_ok=True)

    all_results = []

    # 1. Benchmark DataSense
    ds_res = benchmark_dataset(
        ds_name="DataSense",
        data_path=os.path.join(DATA_DIR, "datasense_10sec_processed.parquet"),
        v2_dir=os.path.join(RESULTS_DIR, "v2_ds_s42"),
        v3_base_dir=os.path.join(RESULTS_DIR, "v3_base_datasense_s42"),
        tmp_dir=tmp_dir
    )
    all_results.extend(ds_res)

    # 2. Benchmark NF-UQ-NIDS-v2
    nfuq_res = benchmark_dataset(
        ds_name="NF-UQ-NIDS-v2",
        data_path=os.path.join(DATA_DIR, "nfuqnids_processed.parquet"),
        v2_dir=os.path.join(RESULTS_DIR, "v2_nfuq_s42"),
        v3_base_dir=os.path.join(RESULTS_DIR, "v3_base_nfuq_s42"),
        tmp_dir=tmp_dir
    )
    all_results.extend(nfuq_res)

    # Kiem tra file ket qua tong hop
    if os.path.exists(args.out):
        df_final = pd.read_csv(args.out)
        print(f"\n[HOÀN TẤT] Tổng cộng {len(df_final)} lượt đo benchmark biên thực tế đã lưu tại: {args.out}")
    else:
        print(f"\n[HOÀN TẤT] Toàn bộ kết quả benchmark biên thực tế đã lưu tại: {args.out}")

if __name__ == "__main__":
    main()
