#!/usr/bin/env python3
"""
nsga2_fs_ablation.py
====================
Bản mở rộng chuẩn hóa của data/nsga2_fs.py hỗ trợ:
  - --n_obj 3 : NSGA-II 3 mục tiêu (f1 = 1 - Val Macro-F1, f2 = k/d, f3 = t_pred) — cấu hình gốc.
  - --n_obj 2 : NSGA-II 2 mục tiêu (f1 = 1 - Val Macro-F1, f2 = k/d) — Ablation Study loại bỏ f3.
  - Ghi nhận chính xác thời gian tìm kiếm wall-clock (search_time_s), thời gian đánh giá cuối (final_eval_time_s),
    tổng số lượt fit mô hình (unique_evals) và Peak RSS vào timing.json để phục vụ so sánh chi phí tìm kiếm (Yêu cầu 4).

Tái sử dụng hoàn toàn các hàm từ data/common.py (load_split, make_model, measure_infer_time, calc_metrics,
evaluate_solution, subsample) để bảo đảm 100% đồng nhất với v2/v3.
"""
import argparse
import json
import os
import pickle
import resource
import sys
import time
import numpy as np
import pandas as pd
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import ElementwiseProblem
from pymoo.operators.crossover.pntx import TwoPointCrossover
from pymoo.operators.mutation.bitflip import BitflipMutation
from pymoo.operators.sampling.rnd import BinaryRandomSampling
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

SRC_DATA = "/mnt/EEAADB20AADAE3DD/Users/Danh/Documents/dacn/data"
sys.path.insert(0, SRC_DATA)
from common import (
    load_split,
    make_model,
    measure_infer_time,
    calc_metrics,
    evaluate_solution,
    subsample,
)

N_TIME_LOOP = 2000
N_REPEAT_LOOP = 3


class FSProblemAblation(ElementwiseProblem):
    def __init__(self, Xtr, ytr, Xva, yva, classes, n_obj=3, cache_path=None, seed=0):
        assert n_obj in (2, 3), "n_obj phải là 2 hoặc 3"
        super().__init__(n_var=Xtr.shape[1], n_obj=n_obj, xtype=bool)
        self.Xtr, self.ytr, self.Xva, self.yva = Xtr, ytr, Xva, yva
        self.classes = classes
        self.seed = seed
        self.n_obj_mode = n_obj

        rng = np.random.default_rng(0)
        idx_time = rng.choice(len(Xva), min(N_TIME_LOOP, len(Xva)), replace=False)
        self.Xva_time = np.ascontiguousarray(Xva[idx_time], dtype=np.float32)

        self.config_meta = {
            "n_var": int(Xtr.shape[1]),
            "n_tr": int(Xtr.shape[0]),
            "n_va": int(Xva.shape[0]),
            "classes": [int(c) for c in classes],
            "seed": int(seed),
            "trees": 60,
            "n_obj": int(n_obj),
        }

        self.cache_path = cache_path
        self.cache = {}
        self.fit_calls_this_run = 0
        self.infer_time_overhead_s = 0.0
        if cache_path and os.path.exists(cache_path):
            try:
                with open(cache_path, "rb") as f:
                    loaded = pickle.load(f)
                if isinstance(loaded, dict) and loaded.get("config") == self.config_meta:
                    self.cache = loaded["cache"]
                    print(f"  [Cache] Đã nạp {len(self.cache)} tập đặc trưng từ {cache_path}")
            except Exception as e:
                print(f"  [Cache] Khởi tạo rỗng ({e})")
                self.cache = {}

    def _evaluate(self, x, out, *args, **kwargs):
        mask = np.asarray(x, dtype=bool)
        if mask.sum() == 0:
            out["F"] = [1.0] * self.n_obj_mode
            return
        key = mask.tobytes()
        if key in self.cache:
            out["F"] = self.cache[key]
            return

        m = make_model(60, lr=0.08, n_jobs=2, seed=self.seed)
        m.fit(self.Xtr[:, mask], self.ytr)
        self.fit_calls_this_run += 1

        pred_full = m.predict(self.Xva[:, mask], n_jobs=1)
        f1, _ = calc_metrics(self.yva, pred_full, self.classes)
        f2 = float(mask.sum() / mask.size)

        if self.n_obj_mode == 3:
            t_ov0 = time.perf_counter()
            t_med = measure_infer_time(m, self.Xva_time[:, mask], repeats=N_REPEAT_LOOP)
            self.infer_time_overhead_s += (time.perf_counter() - t_ov0)
            F = [1.0 - f1, f2, t_med]
        else:
            F = [1.0 - f1, f2]

        self.cache[key] = F
        out["F"] = F

    def save_cache(self):
        if self.cache_path:
            with open(self.cache_path, "wb") as f:
                pickle.dump({"config": self.config_meta, "cache": self.cache}, f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--label", default=None)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--n_obj", type=int, default=3, choices=[2, 3])
    ap.add_argument("--pop", type=int, default=24)
    ap.add_argument("--gen", type=int, default=20)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n_fit", type=int, default=40000)
    ap.add_argument("--trees", type=int, default=150)
    ap.add_argument("--delta", type=float, default=0.01)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    feats, data, classes = load_split(args.data, args.label)
    Xtr, ytr, Xva, yva, Xte, yte = data

    if len(Xtr) > args.n_fit:
        Xfit, yfit = subsample(Xtr, ytr, args.n_fit, args.seed)
    else:
        Xfit, yfit = Xtr, ytr

    state_path = os.path.join(args.outdir, "state.json")
    pop_path = os.path.join(args.outdir, "pop.npy")
    cache_path = os.path.join(args.outdir, "cache.pkl")
    pareto_x_path = os.path.join(args.outdir, "pareto_X.npy")
    pareto_f_path = os.path.join(args.outdir, "pareto_F.npy")
    timing_path = os.path.join(args.outdir, "timing.json")

    problem = FSProblemAblation(
        Xfit, yfit, Xva, yva, classes, n_obj=args.n_obj, cache_path=cache_path, seed=args.seed
    )

    done = 0
    elapsed_search_prev = 0.0
    infer_ov_prev = 0.0
    sampling = BinaryRandomSampling()
    if os.path.exists(state_path) and os.path.exists(pop_path):
        try:
            with open(state_path, "r") as f:
                st_obj = json.load(f)
            done = st_obj["gen"]
            elapsed_search_prev = float(st_obj.get("elapsed_search_s", 0.0))
            infer_ov_prev = float(st_obj.get("infer_overhead_s", 0.0))
            sampling = np.load(pop_path)
            print(f"Tiếp tục từ thế hệ {done} (đã chạy {elapsed_search_prev:.1f}s)")
        except Exception as e:
            print(f"Cảnh báo checkpoint: {e}, khởi tạo mới.")
            done = 0

    t_search_start = time.perf_counter()
    remaining = args.gen - done
    if remaining > 0:
        term_gen = remaining + 1 if done > 0 else remaining
        algo = NSGA2(
            pop_size=args.pop,
            sampling=sampling,
            crossover=TwoPointCrossover(),
            mutation=BitflipMutation(),
            eliminate_duplicates=True,
        )
        algo.setup(problem, termination=("n_gen", term_gen), seed=args.seed, verbose=False)
        is_first_after_resume = (done > 0)
        while algo.has_next():
            algo.next()
            if is_first_after_resume:
                is_first_after_resume = False
                continue
            done += 1
            cur_elapsed = elapsed_search_prev + (time.perf_counter() - t_search_start)
            cur_infer_ov = infer_ov_prev + problem.infer_time_overhead_s
            np.save(pop_path, algo.pop.get("X"))
            with open(state_path, "w") as f:
                json.dump({
                    "gen": done,
                    "n_obj": args.n_obj,
                    "elapsed_search_s": round(cur_elapsed, 3),
                    "infer_overhead_s": round(cur_infer_ov, 3),
                }, f, indent=2)
            problem.save_cache()
            best = algo.pop.get("F")[:, 0].min()
            print(
                f"[n_obj={args.n_obj} | s{args.seed}] gen {done}/{args.gen} | "
                f"best Val F1={1.0 - best:.4f} | cache={len(problem.cache)} | t={cur_elapsed:.1f}s",
                flush=True,
            )

        res = algo.result()
        np.save(pareto_x_path, res.X)
        np.save(pareto_f_path, res.F)
        total_search_s = elapsed_search_prev + (time.perf_counter() - t_search_start)
        total_infer_ov_s = infer_ov_prev + problem.infer_time_overhead_s
    else:
        print(f"Đã đủ {done}/{args.gen} thế hệ. Bỏ qua tiến hóa.")
        total_search_s = elapsed_search_prev
        total_infer_ov_s = infer_ov_prev

    Xp = np.load(pareto_x_path)
    if Xp.ndim == 1:
        Xp = Xp.reshape(1, -1)
    Xp = Xp.astype(bool)

    t_eval_start = time.perf_counter()
    candidates = [("baseline_all", np.ones(len(feats), dtype=bool))]
    candidates += [(f"pareto_{i}", m) for i, m in enumerate(Xp)]
    rows = []
    for name, mask in candidates:
        if mask.sum() == 0:
            continue
        row, _ = evaluate_solution(mask, data, classes, trees=args.trees, seed=args.seed, timing=True, repeats=5)
        row["solution"] = name
        row["selected"] = ""
        row["features"] = ";".join(np.array(feats)[mask])
        rows.append(row)
    final_eval_s = time.perf_counter() - t_eval_start

    out = pd.DataFrame(rows)
    base_val_f1 = out.loc[out["solution"] == "baseline_all", "val_macro_f1"].values[0]
    pareto_df = out[out["solution"] != "baseline_all"].copy()

    # Chọn nghiệm chính Delta (δ = 0.01)
    valid_df = pareto_df[pareto_df["val_macro_f1"] >= (base_val_f1 - args.delta)]
    if len(valid_df) > 0:
        best_idx = valid_df.sort_values(["n_features", "val_infer_s"]).index[0]
        out.loc[best_idx, "selected"] = f"chosen_delta({args.delta})"

    # Chọn nghiệm đối chứng Knee trên thang [0, 1] của (f1, f2)
    if len(pareto_df) > 1:
        f1_loss = 1.0 - pareto_df["val_macro_f1"].to_numpy()
        f2_norm = pareto_df["n_features"].to_numpy() / len(feats)
        dist_ideal = np.sqrt(f1_loss ** 2 + f2_norm ** 2)
        knee_idx = pareto_df.index[np.argmin(dist_ideal)]
        cur_tag = out.loc[knee_idx, "selected"]
        out.loc[knee_idx, "selected"] = (cur_tag + ";knee_balanced").strip(";")

    out = out.sort_values("n_features")
    out.to_csv(os.path.join(args.outdir, "final_eval.csv"), index=False)

    peak_rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timing_info = {
        "data": args.data,
        "n_obj": args.n_obj,
        "seed": args.seed,
        "pop": args.pop,
        "gen": args.gen,
        "unique_masks_evaluated": len(problem.cache),
        "n_pareto_solutions": int(len(Xp)),
        "search_time_s": round(total_search_s, 3),
        "f3_measure_overhead_s": round(total_infer_ov_s, 3),
        "final_eval_time_s": round(final_eval_s, 3),
        "total_time_s": round(total_search_s + final_eval_s, 3),
        "peak_rss_kb": int(peak_rss_kb),
    }
    with open(timing_path, "w") as f:
        json.dump(timing_info, f, indent=2)
    print(f"[HOÀN TẤT] {args.outdir} | search={total_search_s:.1f}s | eval={final_eval_s:.1f}s | pareto={len(Xp)}")


if __name__ == "__main__":
    main()
