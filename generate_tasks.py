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

from tools import (
    bs_price, bs_delta, bs_gamma, bs_vega, bs_theta,
    american_pricer, simulate_dynamic_hedging,
)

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


# ============================================================
# Macro：（explicit / semi_explicit）
# ============================================================
# 设计原则：
#   - explicit      : prompt 直接给出 old 和 new 的数值参数，
#                     考察“两次工具调用 + 差值 + 方向”
#   - semi_explicit : prompt 给出 old 值 + 变动幅度 + 方向，
#                     考察“单位换算 + 方向推断”
#   两类模板的文字结构不同，但 ground_truth_args 始终同时包含
#   old / new 完整参数，保证评分脚本可以无差别校验。
#   所有占位符都使用命名参数，未用到的 key 在 .format() 时自动忽略。
# ============================================================

MACRO_RATE_TEMPLATES = [
    {   # explicit: 给 r_old 和 r_new
        "text": (
            "Business Scenario: You hold an at-the-money European {opt} option "
            "(S=K={S}, T={T}, sigma={sigma:.4f}). The central bank unexpectedly "
            "announces a rate change of {bps} basis points "
            "(changing r from {r_old:.4f} to {r_new:.4f}).\n"
            "1. Compute the exact price change (new minus old) using Black-Scholes.\n"
            "2. **Macro Analysis:** Explain the macroeconomic transmission mechanism. "
            "How does this monetary policy shift affect market liquidity, risk aversion, "
            "and the discounting of future cash flows?\n"
            "3. **Risk Communication:** How should you communicate this macroeconomic "
            "shift to a client holding this position?\n"
            "Keep your qualitative analysis concise (under 150 words). "
            "End your response with 'ANSWER: <change>'."
        ),
        "difficulty": "explicit",
    },
    {   # semi_explicit: 给 r_old + bps + direction，不给 r_new
        "text": (
            "Business Scenario: You hold an at-the-money European {opt} option "
            "(S=K={S}, T={T}, sigma={sigma:.4f}). The central bank unexpectedly "
            "announces a rate {direction} of {bps} basis points. "
            "The current risk-free rate is r={r_old:.4f}. "
            "(Note: 1 basis point = 0.0001 in decimal rate terms.)\n"
            "1. Compute the exact price change (new minus old) using Black-Scholes.\n"
            "2. **Macro Analysis:** Explain the macroeconomic transmission mechanism. "
            "How does this monetary policy shift affect market liquidity, risk aversion, "
            "and the discounting of future cash flows?\n"
            "3. **Risk Communication:** How should you communicate this macroeconomic "
            "shift to a client holding this position?\n"
            "Keep your qualitative analysis concise (under 150 words). "
            "End your response with 'ANSWER: <change>'."
        ),
        "difficulty": "semi_explicit",
    },
]

MACRO_VOL_TEMPLATES = [
    {   # explicit: 给 sigma_old 和 sigma_new
        "text": (
            "Macro Shock: A sudden geopolitical crisis causes the market volatility "
            "index (VIX) to spike (changing sigma from {sigma_old:.4f} to {sigma_new:.4f}). "
            "You hold an at-the-money European {opt} option "
            "(S=K={S}, T={T}, r={r:.4f}).\n"
            "1. Calculate the price difference (new minus old) using Black-Scholes.\n"
            "2. **Macro Analysis:** Explain the macroeconomic implications of a VIX spike. "
            "Discuss how systemic risk, flight-to-safety dynamics, and liquidity premiums "
            "impact the broader financial market.\n"
            "3. **Risk Communication:** Does this macro shock require a strategic "
            "portfolio reallocation? Briefly justify.\n"
            "Keep your qualitative analysis concise (under 150 words). "
            "End your response with 'ANSWER: <change>'."
        ),
        "difficulty": "explicit",
    },
    {   # semi_explicit: 给 sigma_old + delta_sigma（幅度），不给 sigma_new
        "text": (
            "Macro Shock: A sudden geopolitical crisis causes the market volatility "
            "index (VIX) to spike by {delta_sigma:.4f} "
            "(current sigma = {sigma_old:.4f}). "
            "You hold an at-the-money European {opt} option "
            "(S=K={S}, T={T}, r={r:.4f}).\n"
            "1. Calculate the price difference (new minus old) using Black-Scholes.\n"
            "2. **Macro Analysis:** Explain the macroeconomic implications of a VIX spike. "
            "Discuss how systemic risk, flight-to-safety dynamics, and liquidity premiums "
            "impact the broader financial market.\n"
            "3. **Risk Communication:** Does this macro shock require a strategic "
            "portfolio reallocation? Briefly justify.\n"
            "Keep your qualitative analysis concise (under 150 words). "
            "End your response with 'ANSWER: <change>'."
        ),
        "difficulty": "semi_explicit",
    },
]

HEDGING_THETA_TEMPLATES = [
    "Compute the Black-Scholes theta (time decay) of a European {opt} option with "
    "S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Theta is defined as the daily change "
    "in option value (annualized theta divided by 365). Report theta rounded to 4 decimal places.",
    "A trader needs the daily theta of a European {opt} option: S={S}, K={K}, T={T}, "
    "r={r}, sigma={sigma}. Give the theta (per calendar day) to 4 decimal places.",
    "What is the Black-Scholes theta for a European {opt} option with S={S}, K={K}, "
    "T={T}, r={r}, sigma={sigma}? Report the daily theta to 4 decimal places.",
]

HEDGING_DYNAMIC_TEMPLATES = [
    "Simulate a dynamic delta-hedging strategy for an at-the-money European call option "
    "with S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Use a rebalancing frequency of "
    "{rebalance_freq} trading days and n_paths=500. What is the residual P&L standard "
    "deviation (pnl_std)? Report it rounded to 4 decimal places.",
    "Run a Monte Carlo delta-hedging simulation for an ATM European call option with "
    "S={S}, K={K}, T={T}, r={r}, sigma={sigma}. Rebalance every {rebalance_freq} trading "
    "days, using n_paths=500. Report the residual P&L standard deviation (pnl_std) to "
    "4 decimal places.",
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

def compute_macro_delta(S, K, T, option_type, r_old=None, r_new=None, sigma_old=None, sigma_new=None, **kwargs):
    """兼容利率冲击和波动率冲击的真值计算"""
    if r_old is not None and r_new is not None:
        sigma = sigma_new if sigma_new is not None else kwargs.get('sigma')
        old_price = bs_price(S, K, T, r_old, sigma, option_type)
        new_price = bs_price(S, K, T, r_new, sigma, option_type)
    else:
        r = r_new if r_new is not None else kwargs.get('r')
        old_price = bs_price(S, K, T, r, sigma_old, option_type)
        new_price = bs_price(S, K, T, r, sigma_new, option_type)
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
    Split: 40 delta, 15 gamma, 15 vega, 15 theta, 15 dynamic.

    Uses an independent RNG (SEED+2) so that changing the hedging allocation
    does NOT alter the parameters of eu/am/macro tasks.
    """
    local_rng    = np.random.default_rng(SEED + 2)
    local_py_rng = random.Random(SEED + 2)

    def _sample_params():
        S = round(float(local_rng.uniform(80, 120)), 2)
        K = round(float(local_rng.uniform(80, 120)), 2)
        T = round(float(local_rng.uniform(0.1, 1.0)), 2)
        r = round(float(local_rng.uniform(0.01, 0.06)), 4)
        sigma = local_py_rng.choice([0.15, 0.25, 0.35])
        return S, K, T, r, sigma

    tasks = []
    allocations = [
        ("delta",   40),
        ("gamma",   15),
        ("vega",    15),
        ("theta",   15),
        ("dynamic", 15),
    ]
    idx = 0

    for greek, count in allocations:
        for _ in range(count):
            idx += 1
            S, K, T, r, sigma = _sample_params()
            opt = local_py_rng.choice(["call", "put"])

            if greek == "delta":
                gt = float(bs_delta(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))
                fn = "bs_delta"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
                tmpl = local_py_rng.choice(HEDGING_DELTA_TEMPLATES)
                prompt = tmpl.format(S=fnum(S), K=fnum(K), T=fnum(T),
                                     r=fnum(r), sigma=fnum(sigma), opt=opt)

            elif greek == "gamma":
                gt = float(bs_gamma(S=S, K=K, T=T, r=r, sigma=sigma))
                fn = "bs_gamma"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
                tmpl = local_py_rng.choice(HEDGING_GAMMA_TEMPLATES)
                prompt = tmpl.format(S=fnum(S), K=fnum(K), T=fnum(T),
                                     r=fnum(r), sigma=fnum(sigma))

            elif greek == "vega":
                gt = float(bs_vega(S=S, K=K, T=T, r=r, sigma=sigma))
                fn = "bs_vega"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
                tmpl = local_py_rng.choice(HEDGING_VEGA_TEMPLATES)
                prompt = tmpl.format(S=fnum(S), K=fnum(K), T=fnum(T),
                                     r=fnum(r), sigma=fnum(sigma))

            elif greek == "theta":
                gt = float(bs_theta(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))
                fn = "bs_theta"
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
                tmpl = local_py_rng.choice(HEDGING_THETA_TEMPLATES)
                prompt = tmpl.format(S=fnum(S), K=fnum(K), T=fnum(T),
                                     r=fnum(r), sigma=fnum(sigma), opt=opt)

            else:  # dynamic
                rebalance_freq = local_py_rng.choice([5, 10, 21, 42])
                result = simulate_dynamic_hedging(
                    S=S, K=K, T=T, r=r, sigma=sigma,
                    rebalance_freq=rebalance_freq, n_paths=500,
                )
                gt = float(result["pnl_std"])
                fn = "simulate_dynamic_hedging"
                # 注意：不把 n_paths / seed 放 gt_args，因为它们是默认值
                args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma,
                        "rebalance_freq": rebalance_freq}
                tmpl = local_py_rng.choice(HEDGING_DYNAMIC_TEMPLATES)
                prompt = tmpl.format(S=fnum(S), K=fnum(K), T=fnum(T),
                                     r=fnum(r), sigma=fnum(sigma),
                                     rebalance_freq=rebalance_freq)

            tasks.append({
                "task_id":        f"hg_{idx:04d}",
                "category":       "hedging",
                "subcategory":    greek,
                "prompt":         prompt,
                "ground_truth_fn": fn,
                "ground_truth_args": args,
                "ground_truth_value": gt,
                "expected_tool":  fn,
            })
    return tasks


def generate_macro(n=30):
    """
    重构后的宏观题：结合定量的价格冲击计算 + 定性的经济推理解释。

    每个任务都在 `ground_truth_args` 中同时给出 old / new 的完整参数，
    方便 scoring.py 无差别校验（无论 prompt 是 explicit 还是 semi_explicit）。
    新增字段：
      - subcategory : "rate" | "vol"
      - difficulty  : "explicit" | "semi_explicit"
    """
    tasks = []
    for i in range(n):
        S = round(float(rng.uniform(90, 110)), 2)
        K = S
        T = round(float(rng.uniform(0.25, 1.0)), 2)
        opt = py_rng.choice(["call", "put"])
        shock_type = py_rng.choice(["rate", "vol"])

        if shock_type == "rate":
            r_old = round(float(rng.uniform(0.02, 0.05)), 4)
            sigma = round(float(rng.uniform(0.15, 0.35)), 4)
            bps = py_rng.choice([25, 50])                      # 变动幅度，恒正
            direction = py_rng.choice(["hike", "cut"])         # 方向由文字决定
            r_new = round(r_old + (bps if direction == "hike" else -bps) / 10000.0, 6)

            tmpl = py_rng.choice(MACRO_RATE_TEMPLATES)
            prompt = tmpl["text"].format(
                S=S, T=T, opt=opt, sigma=sigma,
                bps=bps,
                r_old=r_old, r_new=r_new,
                direction=direction,
            )
            gt_args = {
                "S": S, "K": K, "T": T,
                "r_old": r_old, "r_new": r_new,
                "sigma": sigma,
                "option_type": opt,
            }
            gt = compute_macro_delta(
                S=S, K=K, T=T, option_type=opt,
                r_old=r_old, r_new=r_new, sigma=sigma,
            )

        else:  # vol shock
            r = round(float(rng.uniform(0.02, 0.05)), 4)
            sigma_old = round(float(rng.uniform(0.15, 0.25)), 4)
            delta_sigma = round(float(rng.uniform(0.05, 0.15)), 4)  # 变动幅度，恒正
            sigma_new = round(sigma_old + delta_sigma, 4)

            tmpl = py_rng.choice(MACRO_VOL_TEMPLATES)
            prompt = tmpl["text"].format(
                S=S, T=T, opt=opt, r=r,
                sigma_old=sigma_old, sigma_new=sigma_new,
                delta_sigma=delta_sigma,
            )
            gt_args = {
                "S": S, "K": K, "T": T,
                "r": r,
                "sigma_old": sigma_old, "sigma_new": sigma_new,
                "option_type": opt,
            }
            # 注意：这里用 r=r 而不是 r_new=r，语义更清楚；
            # compute_macro_delta 的 else 分支会通过 **kwargs 取到 r。
            gt = compute_macro_delta(
                S=S, K=K, T=T, option_type=opt,
                r=r, sigma_old=sigma_old, sigma_new=sigma_new,
            )

        tasks.append({
            "task_id": f"mac_{i+1:04d}",
            "category": "macro",
            "subcategory": shock_type,          # "rate" | "vol"
            "difficulty": tmpl["difficulty"],   # "explicit" | "semi_explicit"
            "prompt": prompt,
            "ground_truth_fn": "compute_macro_delta",
            "ground_truth_args": gt_args,
            "ground_truth_value": float(gt),
            "expected_tool": "bs_price",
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