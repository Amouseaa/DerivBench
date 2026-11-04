# generate_tasks.py
"""
Parametrically generate the DerivBench task suite with frozen ground truth.

Output: data/frozen/tasks_full.json

Total: ~280 tasks
- European options: 120
- American options: 30
- Hedging (Greeks): 100
- Macro: 30
"""
import json
import os
import random
from collections import Counter

import numpy as np

from tools import bs_price, bs_delta, bs_gamma, bs_vega, american_pricer


# ============================================================
# 固定随机种子 → 完全可复现
# ============================================================
SEED = 42
rng = np.random.default_rng(SEED)
py_rng = random.Random(SEED)


# ============================================================
# 数字格式化（用于 prompt 文本，让它读起来自然）
# ============================================================
def fnum(x):
    """Format a number for prompt text without trailing zeros."""
    if x == int(x):
        return str(int(x))
    return f"{x:.4f}".rstrip("0").rstrip(".")


# ============================================================
# 提示词模板（每类多个，增加语言多样性）
# ============================================================

EUROPEAN_TEMPLATES = [
    "Compute the Black-Scholes price of a European {opt} option with S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Report the final price rounded to 4 decimal places.",
    "What is the Black-Scholes price of a European {opt} option where S={S}, K={K}, T={T}, r={r}, sigma={sigma}? Round to 4 decimal places.",
    "A European {opt} option has the following parameters: S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Determine its Black-Scholes fair value, rounded to 4 decimal places.",
    "Please calculate the Black-Scholes price of a European {opt} option. Inputs: S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Provide the answer rounded to 4 decimals.",
    "Using the Black-Scholes model, price a European {opt} option with S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Report the value to 4 decimal places.",
]

AMERICAN_TEMPLATES = [
    "Compute the price of an AMERICAN {opt} option with early-exercise rights using S={S}, K={K}, T={T}, r={r}, sigma={sigma}. This option can be exercised at any time before expiry. Report the final price rounded to 4 decimal places.",
    "An AMERICAN-style {opt} option with early-exercise feature has S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Determine its fair value, rounded to 4 decimal places.",
    "Price an American {opt} option (early exercise allowed) with parameters S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Report to 4 decimal places.",
    "A trader holds an American {opt} option that can be exercised at any time before T={T}. Given S={S}, K={K}, r={r}, sigma={sigma}, find its fair value rounded to 4 decimal places.",
]

HEDGING_DELTA_TEMPLATES = [
    "Compute the Black-Scholes delta of a European {opt} option with S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Report the delta rounded to 4 decimal places.",
    "A trader needs the delta of a European {opt} option: S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Give the delta to 4 decimal places.",
    "What is the Black-Scholes delta for a European {opt} option with S={S}, K={K}, T={T}, r={r}, sigma={sigma}? Round to 4 decimal places.",
]

HEDGING_GAMMA_TEMPLATES = [
    "Compute the Black-Scholes gamma of an option with S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Report gamma rounded to 4 decimal places.",
    "What is the Black-Scholes gamma for S={S}, K={K}, T={T}, r={r}, sigma={sigma}? Round to 4 decimal places.",
]

HEDGING_VEGA_TEMPLATES = [
    "Compute the Black-Scholes vega of an option with S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Report vega rounded to 4 decimal places.",
    "What is the Black-Scholes vega for S={S}, K={K}, T={T}, r={r}, sigma={sigma}? Round to 4 decimal places.",
]

MACRO_TEMPLATES = [
    "An analyst holds an at-the-money European {opt} option with S=K={S}, T={T}, sigma={sigma}, initially priced at r={r_old}. The Federal Reserve then adjusts rates by {bps} basis points, so r becomes {r_new}. Compute the price change (new price minus old price) using Black-Scholes. Report the change rounded to 4 decimal places (it may be negative).",
    "Consider a European {opt} option with S=K={S}, T={T}, sigma={sigma}. The risk-free rate shifts from {r_old} to {r_new} (a move of {bps} bps). Using Black-Scholes, compute the price change (new minus old). Round to 4 decimal places.",
    "A portfolio manager is evaluating an at-the-money European {opt} option (S=K={S}, T={T}, sigma={sigma}). A monetary policy shock changes r from {r_old} to {r_new}. Using Black-Scholes, calculate the price change (new minus old), rounded to 4 decimal places.",
]


# ============================================================
# 参数采样
# ============================================================

def sample_base_params():
    """Sample S, K, T, r, sigma from realistic distributions, rounded for readability."""
    S = round(float(rng.uniform(80, 120)), 2)
    K = round(float(rng.uniform(80, 120)), 2)
    T = round(float(rng.uniform(0.1, 1.0)), 2)
    r = round(float(rng.uniform(0.01, 0.06)), 4)
    sigma = round(float(rng.uniform(0.15, 0.40)), 4)
    return S, K, T, r, sigma


def sample_hedging_params():
    """Hedging tasks use σ ∈ {0.15, 0.25, 0.35} per the proposal."""
    S = round(float(rng.uniform(80, 120)), 2)
    K = round(float(rng.uniform(80, 120)), 2)
    T = round(float(rng.uniform(0.1, 1.0)), 2)
    r = round(float(rng.uniform(0.01, 0.06)), 4)
    sigma = py_rng.choice([0.15, 0.25, 0.35])
    return S, K, T, r, sigma


# ============================================================
# Ground truth for macro tasks
# ============================================================

def compute_macro_delta(S, K, T, sigma, r_old, r_new, option_type):
    """Price change from a rate shift (macro task)."""
    old_price = bs_price(S, K, T, r_old, sigma, option_type)
    new_price = bs_price(S, K, T, r_new, sigma, option_type)
    return new_price - old_price


# ============================================================
# Task generators
# ============================================================

def generate_european(n=120):
    tasks = []
    for i in range(n):
        S, K, T, r, sigma = sample_base_params()
        opt = py_rng.choice(["call", "put"])
        gt = float(bs_price(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))

        template = py_rng.choice(EUROPEAN_TEMPLATES)
        prompt = template.format(
            S=fnum(S), K=fnum(K), T=fnum(T), r=fnum(r), sigma=fnum(sigma), opt=opt,
        )

        tasks.append({
            "task_id": f"eu_{i+1:04d}",
            "category": "european",
            "prompt": prompt,
            "ground_truth_fn": "bs_price",
            "ground_truth_args": {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt},
            "ground_truth_value": gt,
            "expected_tool": "bs_price",
        })
    return tasks


def generate_american(n=30):
    tasks = []
    for i in range(n):
        S, K, T, r, sigma = sample_base_params()
        # Without dividends, American calls = European calls (no early-exercise premium).
        # Only puts exhibit a meaningful early-exercise premium, so use puts exclusively.
        opt = "put"
        gt = float(american_pricer(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))

        template = py_rng.choice(AMERICAN_TEMPLATES)
        prompt = template.format(
            S=fnum(S), K=fnum(K), T=fnum(T), r=fnum(r), sigma=fnum(sigma), opt=opt,
        )

        tasks.append({
            "task_id": f"am_{i+1:04d}",
            "category": "american",
            "prompt": prompt,
            "ground_truth_fn": "american_pricer",
            "ground_truth_args": {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt},
            "ground_truth_value": gt,
            "expected_tool": "american_pricer",
        })
    return tasks


def generate_hedging(n=100):
    """
    Split: 60 delta, 20 gamma, 20 vega.
    """
    tasks = []
    allocations = [("delta", 60), ("gamma", 20), ("vega", 20)]
    idx = 0

    for greek, count in allocations:
        for _ in range(count):
            idx += 1
            S, K, T, r, sigma = sample_hedging_params()
            opt = py_rng.choice(["call", "put"])

            if greek == "delta":
                gt = float(bs_delta(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))
                fn = "bs_delta"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
                template = py_rng.choice(HEDGING_DELTA_TEMPLATES)
                prompt = template.format(S=fnum(S), K=fnum(K), T=fnum(T), r=fnum(r), sigma=fnum(sigma), opt=opt)
            elif greek == "gamma":
                gt = float(bs_gamma(S=S, K=K, T=T, r=r, sigma=sigma))
                fn = "bs_gamma"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
                template = py_rng.choice(HEDGING_GAMMA_TEMPLATES)
                prompt = template.format(S=fnum(S), K=fnum(K), T=fnum(T), r=fnum(r), sigma=fnum(sigma))
            else:  # vega
                gt = float(bs_vega(S=S, K=K, T=T, r=r, sigma=sigma))
                fn = "bs_vega"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
                template = py_rng.choice(HEDGING_VEGA_TEMPLATES)
                prompt = template.format(S=fnum(S), K=fnum(K), T=fnum(T), r=fnum(r), sigma=fnum(sigma))

            tasks.append({
                "task_id": f"hg_{idx:04d}",
                "category": "hedging",
                "subcategory": greek,
                "prompt": prompt,
                "ground_truth_fn": fn,
                "ground_truth_args": args,
                "ground_truth_value": gt,
                "expected_tool": fn,
            })
    return tasks


def generate_macro(n=30):
    """
    Rate-shock scenarios: ±25bps and ±50bps.
    """
    shocks = [25, -25, 50, -50]
    tasks = []
    for i in range(n):
        S = round(float(rng.uniform(90, 110)), 2)
        K = S  # ATM per template
        T = round(float(rng.uniform(0.25, 1.0)), 2)
        sigma = round(float(rng.uniform(0.15, 0.35)), 4)
        r_old = round(float(rng.uniform(0.02, 0.05)), 4)
        bps = py_rng.choice(shocks)
        r_new = round(r_old + bps / 10000.0, 6)
        opt = py_rng.choice(["call", "put"])

        gt = float(compute_macro_delta(
            S=S, K=K, T=T, sigma=sigma, r_old=r_old, r_new=r_new, option_type=opt
        ))

        template = py_rng.choice(MACRO_TEMPLATES)
        prompt = template.format(
            S=fnum(S), T=fnum(T), sigma=fnum(sigma),
            r_old=fnum(r_old), r_new=fnum(r_new), bps=bps, opt=opt,
        )

        tasks.append({
            "task_id": f"mac_{i+1:04d}",
            "category": "macro",
            "prompt": prompt,
            "ground_truth_fn": "compute_macro_delta",
            "ground_truth_args": {
                "S": S, "K": K, "T": T, "sigma": sigma,
                "r_old": r_old, "r_new": r_new, "option_type": opt,
            },
            "ground_truth_value": gt,
            "expected_tool": "compute_macro_delta",
        })
    return tasks


# ============================================================
# Main
# ============================================================

def main():
    print(f"Generating DerivBench task suite (seed={SEED})...")

    all_tasks = []
    all_tasks += generate_european(120)
    all_tasks += generate_american(30)
    all_tasks += generate_hedging(100)
    all_tasks += generate_macro(30)

    os.makedirs("data/frozen", exist_ok=True)
    out_path = "data/frozen/tasks_full.json"
    with open(out_path, "w") as f:
        json.dump(all_tasks, f, indent=2, ensure_ascii=False)

    # Summary
    counts = Counter(t["category"] for t in all_tasks)
    print(f"\nGenerated {len(all_tasks)} tasks → {out_path}")
    print("-" * 40)
    for cat in ["european", "american", "hedging", "macro"]:
        print(f"  {cat:<10}: {counts[cat]:>4}")

    # Show one sample per category
    print("\nSample prompts:")
    seen = set()
    for t in all_tasks:
        if t["category"] not in seen:
            seen.add(t["category"])
            print(f"\n  [{t['task_id']}] {t['prompt']}")
            print(f"    GT = {t['ground_truth_value']:.6f}")


if __name__ == "__main__":
    main()