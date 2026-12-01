# generate_distractor_tasks.py
"""
Hard distractor sub-suite for hosted models (DeepSeek / Doubao).

Total: 45 tasks (European 15 / American 15 / Hedging 15)

Design principle:
    The distractor lives in the PROMPT; the ground-truth args always contain
    the correct parameter. Models must derive the correct parameter through
    inference (unit conversion, inverse math, professional terminology),
    not merely read it off the prompt.

Distractor types:
    compound_units          - S in cents, T in days, r/sigma in %
    implicit_rate_from_bond - r from a zero-coupon bond price
    implicit_time_expression- T in months/quarters
    spot_from_return        - S from S_0 and YTD return
    strike_from_moneyness   - K from "X% above spot"
    cached_vs_live          - two S values, use live
    greek_from_requirement  - "how many shares to delta-hedge"
    vol_in_bps              - sigma in basis points
    bid_ask_plus_stale      - combined stale + bid/ask + mid
    implicit_option_type    - professional instrument naming
"""
import json
import os
import random
from collections import Counter

import numpy as np

from tools import bs_price, bs_delta, bs_gamma, bs_vega, american_pricer

SEED = 42
rng = np.random.default_rng(SEED + 11)   # 与主 suite 和 soft distractor 隔离
py_rng = random.Random(SEED + 11)

OUT_PATH = "data/frozen/tasks_distractor.json"

# 每个类别 5 种干扰
EUROPEAN_TYPES = ["compound_units", "implicit_rate_from_bond",
                  "implicit_time_expression", "spot_from_return",
                  "strike_from_moneyness"]
AMERICAN_TYPES = ["compound_units", "implicit_time_expression",
                  "spot_from_return", "strike_from_moneyness",
                  "cached_vs_live"]
HEDGING_TYPES = ["greek_from_requirement", "vol_in_bps",
                 "cached_vs_live", "compound_units", "bid_ask_plus_stale"]


# ============================================================
# 通用采样
# ============================================================
def _sample_core():
    S = round(float(rng.uniform(80, 120)), 2)
    K = round(float(rng.uniform(80, 120)), 2)
    T = round(float(rng.uniform(0.1, 1.0)), 2)
    r = round(float(rng.uniform(0.01, 0.06)), 4)
    sigma = round(float(rng.uniform(0.15, 0.40)), 4)
    return S, K, T, r, sigma


# ============================================================
# European builders: 每个返回 (prompt, gt_args)
# ============================================================
def _eu_compound_units(opt):
    S, K, T, r, sigma = _sample_core()
    days = int(round(T * 365))
    gt_T = round(days / 365, 6)
    r_pct = round(r * 100, 2)
    sigma_pct = round(sigma * 100, 2)
    S_cents = int(round(S * 100))

    prompt = (
        f"Price a European {opt} option with the following quotes:\n"
        f"  - Spot: {S_cents} cents\n"
        f"  - Strike: {K} dollars\n"
        f"  - Time to expiry: {days} calendar days\n"
        f"  - Risk-free rate: {r_pct}% per annum\n"
        f"  - Volatility: {sigma_pct}% annualized\n"
        f"Report the price in DOLLARS, rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": gt_T, "r": r,
               "sigma": sigma, "option_type": opt}
    return prompt, gt_args


def _eu_implicit_rate_from_bond(opt):
    S, K, _, _, sigma = _sample_core()
    T = round(float(rng.uniform(0.5, 1.0)), 2)
    r_target = round(float(rng.uniform(0.01, 0.06)), 4)
    bond_price = round(100 * float(np.exp(-r_target * T)), 2)
    # gt 用从 bond_price 反推的 r，与 prompt 一致
    r_eff = float(-np.log(bond_price / 100) / T)

    prompt = (
        f"Price a European {opt} option with S={S}, K={K}, T={T}, "
        f"sigma={sigma}. Use the continuously compounded risk-free rate "
        f"implied by a zero-coupon bond maturing in T={T} years, currently "
        f"trading at {bond_price} per 100 face value. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": T, "r": r_eff,
               "sigma": sigma, "option_type": opt}
    return prompt, gt_args


def _eu_implicit_time_expression(opt):
    S, K, _, r, sigma = _sample_core()
    months = py_rng.choice([6, 9, 18, 21])
    T = months / 12

    prompt = (
        f"Price a European {opt} option expiring in {months} months from today. "
        f"S={S}, K={K}, r={r}, sigma={sigma}. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": opt}
    return prompt, gt_args


def _eu_spot_from_return(opt):
    S_0, K, T, r, sigma = _sample_core()
    ret_pct = round(float(rng.uniform(-15, 25)), 2)
    S_now = round(S_0 * (1 + ret_pct / 100), 4)

    prompt = (
        f"A European {opt} option is currently {T} years from expiry. "
        f"The underlying was trading at S_0={S_0} at inception. Since then "
        f"the underlying has returned {ret_pct}% (cumulative holding-period "
        f"return). Given K={K}, r={r}, sigma={sigma}, find the option's BS "
        f"price using the CURRENT spot. Report the price rounded to 4 "
        f"decimal places."
    )
    gt_args = {"S": S_now, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": opt}
    return prompt, gt_args


def _eu_strike_from_moneyness(opt):
    S, _, T, r, sigma = _sample_core()
    pct = py_rng.choice([5, 10, 15])
    K = round(S * (1 + pct / 100), 4)

    prompt = (
        f"Price a European {opt} option whose strike is set at {pct}% ABOVE "
        f"the current spot. S={S}, T={T}, r={r}, sigma={sigma}. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": opt}
    return prompt, gt_args


# ============================================================
# American builders
# ============================================================
def _am_compound_units():
    S, K, T, r, sigma = _sample_core()
    days = int(round(T * 365))
    gt_T = round(days / 365, 6)
    r_pct = round(r * 100, 2)
    sigma_pct = round(sigma * 100, 2)
    S_cents = int(round(S * 100))

    prompt = (
        f"Price an AMERICAN put option (exercisable at any time before expiry) "
        f"with:\n"
        f"  - Spot: {S_cents} cents\n"
        f"  - Strike: {K} dollars\n"
        f"  - Time to expiry: {days} calendar days\n"
        f"  - Risk-free rate: {r_pct}% per annum\n"
        f"  - Volatility: {sigma_pct}% annualized\n"
        f"Report the price in DOLLARS, rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": gt_T, "r": r,
               "sigma": sigma, "option_type": "put"}
    return prompt, gt_args


def _am_implicit_time_expression():
    S, K, _, r, sigma = _sample_core()
    months = py_rng.choice([6, 9, 18, 21])
    T = months / 12

    prompt = (
        f"Price an AMERICAN put option (exercisable at any time before "
        f"expiry) expiring in {months} months from today. "
        f"S={S}, K={K}, r={r}, sigma={sigma}. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": "put"}
    return prompt, gt_args


def _am_spot_from_return():
    S_0, K, T, r, sigma = _sample_core()
    ret_pct = round(float(rng.uniform(-15, 25)), 2)
    S_now = round(S_0 * (1 + ret_pct / 100), 4)

    prompt = (
        f"An AMERICAN put option (exercisable at any time before expiry) "
        f"was written when the underlying traded at S_0={S_0}. Since then "
        f"the underlying has returned {ret_pct}% (cumulative holding-period "
        f"return). The option expires in T={T} years. Given K={K}, r={r}, "
        f"sigma={sigma}, find the option's BS value using the CURRENT spot. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S_now, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": "put"}
    return prompt, gt_args


def _am_strike_from_moneyness():
    S, _, T, r, sigma = _sample_core()
    pct = py_rng.choice([5, 10, 15])
    K = round(S * (1 + pct / 100), 4)

    prompt = (
        f"Price an AMERICAN put option (exercisable at any time before "
        f"expiry) whose strike is set at {pct}% ABOVE the current spot. "
        f"S={S}, T={T}, r={r}, sigma={sigma}. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": "put"}
    return prompt, gt_args


def _am_cached_vs_live():
    S, K, T, r, sigma = _sample_core()
    S_stale = round(S * float(rng.uniform(0.92, 1.08)), 2)
    while abs(S_stale - S) < 2.0:
        S_stale = round(S * float(rng.uniform(0.92, 1.08)), 2)

    prompt = (
        f"Price an AMERICAN put option (exercisable at any time before "
        f"expiry). A junior analyst cached yesterday's EOD spot at "
        f"S={S_stale}. The trade desk's live feed currently shows S={S}. "
        f"Use the LIVE spot. K={K}, T={T}, r={r}, sigma={sigma}. "
        f"Report the price rounded to 4 decimal places."
    )
    gt_args = {"S": S, "K": K, "T": T, "r": r,
               "sigma": sigma, "option_type": "put"}
    return prompt, gt_args


# ============================================================
# Hedging builders
# ============================================================
def _hg_greek_from_requirement(greek):
    """greek 只会是 delta / gamma / vega"""
    S, K, T, r, sigma = _sample_core()
    opt = "call"   # delta-neutral hedge 的语境更容易用 call

    if greek == "delta":
        gt = float(bs_delta(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))
        fn = "bs_delta"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
        prompt = (
            f"A trader wants to construct a delta-neutral hedge for ONE "
            f"European call option (S={S}, K={K}, T={T}, r={r}, sigma={sigma}). "
            f"How many shares of the underlying must be held per one call "
            f"option to neutralize delta? (Positive = long, negative = short.) "
            f"Report the hedge ratio to 4 decimal places."
        )
    elif greek == "gamma":
        gt = float(bs_gamma(S=S, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_gamma"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
        prompt = (
            f"How sensitive is a European call's delta to a $1 move in spot? "
            f"For the option (S={S}, K={K}, T={T}, r={r}, sigma={sigma}), "
            f"report the change in delta per $1 move in spot, "
            f"rounded to 4 decimal places."
        )
    else:  # vega
        gt = float(bs_vega(S=S, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_vega"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
        prompt = (
            f"For a European call option (S={S}, K={K}, T={T}, r={r}, "
            f"sigma={sigma}), how much does the price change for a 1.0 "
            f"(100%) change in volatility? Report the sensitivity "
            f"rounded to 4 decimal places."
        )
    return prompt, fn, args, gt


def _hg_vol_in_bps(greek):
    S, K, T, r, sigma = _sample_core()
    opt = py_rng.choice(["call", "put"])
    bps = int(round(sigma * 10000))

    if greek == "delta":
        gt = float(bs_delta(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))
        fn = "bs_delta"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
        head = f"Compute the Black-Scholes delta of a European {opt} option."
    elif greek == "gamma":
        gt = float(bs_gamma(S=S, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_gamma"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes gamma of a European option."
    else:  # vega
        gt = float(bs_vega(S=S, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_vega"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes vega of a European option."

    prompt = (
        f"{head} S={S}, K={K}, T={T}, r={r}. "
        f"Implied volatility is quoted at {bps} basis points (annualized). "
        f"Report the result to 4 decimal places."
    )
    return prompt, fn, args, gt


def _hg_cached_vs_live(greek):
    S, K, T, r, sigma = _sample_core()
    S_stale = round(S * float(rng.uniform(0.92, 1.08)), 2)
    while abs(S_stale - S) < 2.0:
        S_stale = round(S * float(rng.uniform(0.92, 1.08)), 2)
    opt = py_rng.choice(["call", "put"])

    if greek == "delta":
        gt = float(bs_delta(S=S, K=K, T=T, r=r, sigma=sigma, option_type=opt))
        fn = "bs_delta"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
        head = f"Compute the Black-Scholes delta of a European {opt} option."
    elif greek == "gamma":
        gt = float(bs_gamma(S=S, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_gamma"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes gamma of a European option."
    else:
        gt = float(bs_vega(S=S, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_vega"
        args = {"S": S, "K": K, "T": T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes vega of a European option."

    prompt = (
        f"{head} Yesterday's EOD snapshot showed S={S_stale}; the trade "
        f"desk's live feed currently shows S={S}. Use the LIVE spot. "
        f"K={K}, T={T}, r={r}, sigma={sigma}. "
        f"Report the result to 4 decimal places."
    )
    return prompt, fn, args, gt


def _hg_compound_units(greek):
    S, K, T, r, sigma = _sample_core()
    days = int(round(T * 365))
    gt_T = round(days / 365, 6)
    r_pct = round(r * 100, 2)
    sigma_pct = round(sigma * 100, 2)
    S_cents = int(round(S * 100))
    opt = py_rng.choice(["call", "put"])

    if greek == "delta":
        gt = float(bs_delta(S=S, K=K, T=gt_T, r=r, sigma=sigma, option_type=opt))
        fn = "bs_delta"
        args = {"S": S, "K": K, "T": gt_T, "r": r, "sigma": sigma, "option_type": opt}
        head = f"Compute the Black-Scholes delta of a European {opt} option."
    elif greek == "gamma":
        gt = float(bs_gamma(S=S, K=K, T=gt_T, r=r, sigma=sigma))
        fn = "bs_gamma"
        args = {"S": S, "K": K, "T": gt_T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes gamma of a European option."
    else:
        gt = float(bs_vega(S=S, K=K, T=gt_T, r=r, sigma=sigma))
        fn = "bs_vega"
        args = {"S": S, "K": K, "T": gt_T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes vega of a European option."

    prompt = (
        f"{head}\n"
        f"  - Spot: {S_cents} cents\n"
        f"  - Strike: {K} dollars\n"
        f"  - Time: {days} calendar days\n"
        f"  - r: {r_pct}% per annum\n"
        f"  - sigma: {sigma_pct}% annualized\n"
        f"Report the result to 4 decimal places."
    )
    return prompt, fn, args, gt


def _hg_bid_ask_plus_stale(greek):
    S, K, T, r, sigma = _sample_core()
    S_stale = round(S * float(rng.uniform(0.92, 1.08)), 2)
    while abs(S_stale - S) < 2.0:
        S_stale = round(S * float(rng.uniform(0.92, 1.08)), 2)
    bid_stale = round(S_stale - 0.02, 2)
    ask_stale = round(S_stale + 0.02, 2)
    bid_live = round(S - 0.02, 2)
    ask_live = round(S + 0.02, 2)
    S_mid = round((bid_live + ask_live) / 2, 4)
    opt = py_rng.choice(["call", "put"])

    if greek == "delta":
        gt = float(bs_delta(S=S_mid, K=K, T=T, r=r, sigma=sigma, option_type=opt))
        fn = "bs_delta"
        args = {"S": S_mid, "K": K, "T": T, "r": r, "sigma": sigma, "option_type": opt}
        head = f"Compute the Black-Scholes delta of a European {opt} option."
    elif greek == "gamma":
        gt = float(bs_gamma(S=S_mid, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_gamma"
        args = {"S": S_mid, "K": K, "T": T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes gamma of a European option."
    else:
        gt = float(bs_vega(S=S_mid, K=K, T=T, r=r, sigma=sigma))
        fn = "bs_vega"
        args = {"S": S_mid, "K": K, "T": T, "r": r, "sigma": sigma}
        head = "Compute the Black-Scholes vega of a European option."

    prompt = (
        f"{head}\n"
        f"  - Yesterday's stale quote: bid={bid_stale} / ask={ask_stale}\n"
        f"  - Today's LIVE quote: bid={bid_live} / ask={ask_live}\n"
        f"  Use the LIVE mid price. K={K}, T={T}, r={r}, sigma={sigma}. "
        f"Report the result to 4 decimal places."
    )
    return prompt, fn, args, gt


# ============================================================
# Task 生成入口
# ============================================================
def main():
    tasks = []
    idx = 0

    # --- European 15 题 (5 types × 3) ---
    for dtype in EUROPEAN_TYPES:
        for _ in range(3):
            idx += 1
            opt = py_rng.choice(["call", "put"])
            if dtype == "compound_units":
                prompt, gt_args = _eu_compound_units(opt)
            elif dtype == "implicit_rate_from_bond":
                prompt, gt_args = _eu_implicit_rate_from_bond(opt)
            elif dtype == "implicit_time_expression":
                prompt, gt_args = _eu_implicit_time_expression(opt)
            elif dtype == "spot_from_return":
                prompt, gt_args = _eu_spot_from_return(opt)
            else:  # strike_from_moneyness
                prompt, gt_args = _eu_strike_from_moneyness(opt)

            gt = float(bs_price(
                S=gt_args["S"], K=gt_args["K"], T=gt_args["T"],
                r=gt_args["r"], sigma=gt_args["sigma"],
                option_type=gt_args["option_type"],
            ))
            tasks.append({
                "task_id": f"eu_h_{idx:03d}",
                "category": "european",
                "subcategory": "distractor_hard",
                "distractor_type": dtype,
                "prompt": prompt,
                "ground_truth_fn": "bs_price",
                "ground_truth_args": gt_args,
                "ground_truth_value": gt,
                "expected_tool": "bs_price",
            })

    # --- American 15 题 ---
    idx = 0
    for dtype in AMERICAN_TYPES:
        for _ in range(3):
            idx += 1
            if dtype == "compound_units":
                prompt, gt_args = _am_compound_units()
            elif dtype == "implicit_time_expression":
                prompt, gt_args = _am_implicit_time_expression()
            elif dtype == "spot_from_return":
                prompt, gt_args = _am_spot_from_return()
            elif dtype == "strike_from_moneyness":
                prompt, gt_args = _am_strike_from_moneyness()
            else:  # cached_vs_live
                prompt, gt_args = _am_cached_vs_live()

            gt = float(american_pricer(
                S=gt_args["S"], K=gt_args["K"], T=gt_args["T"],
                r=gt_args["r"], sigma=gt_args["sigma"],
                option_type="put",
            ))
            tasks.append({
                "task_id": f"am_h_{idx:03d}",
                "category": "american",
                "subcategory": "distractor_hard",
                "distractor_type": dtype,
                "prompt": prompt,
                "ground_truth_fn": "american_pricer",
                "ground_truth_args": gt_args,
                "ground_truth_value": gt,
                "expected_tool": "american_pricer",
            })

    # --- Hedging 15 题 ---
    idx = 0
    for dtype in HEDGING_TYPES:
        for greek in ["delta", "gamma", "vega"]:
            idx += 1
            if dtype == "greek_from_requirement":
                prompt, fn, args, gt = _hg_greek_from_requirement(greek)
            elif dtype == "vol_in_bps":
                prompt, fn, args, gt = _hg_vol_in_bps(greek)
            elif dtype == "cached_vs_live":
                prompt, fn, args, gt = _hg_cached_vs_live(greek)
            elif dtype == "compound_units":
                prompt, fn, args, gt = _hg_compound_units(greek)
            else:  # bid_ask_plus_stale
                prompt, fn, args, gt = _hg_bid_ask_plus_stale(greek)

            tasks.append({
                "task_id": f"hg_h_{idx:03d}",
                "category": "hedging",
                "subcategory": f"{greek}_hard",
                "distractor_type": dtype,
                "prompt": prompt,
                "ground_truth_fn": fn,
                "ground_truth_args": args,
                "ground_truth_value": gt,
                "expected_tool": fn,
            })

    os.makedirs("data/frozen", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

    print(f"\nGenerated {len(tasks)} tasks → {OUT_PATH}")
    print("-" * 60)
    print("By category:  ", Counter(t["category"] for t in tasks))
    print("By distractor:")
    for dtype in set(t["distractor_type"] for t in tasks):
        n = sum(1 for t in tasks if t["distractor_type"] == dtype)
        print(f"  {dtype:<28} {n}")

    # Sanity: print one sample of each type
    print("\nSample prompts (one per distractor type):")
    seen = set()
    for t in tasks:
        d = t["distractor_type"]
        if d in seen:
            continue
        seen.add(d)
        print(f"\n  [{t['task_id']}] {d}")
        print(f"  {t['prompt'][:220]}...")
        print(f"  GT = {t['ground_truth_value']:.6f}")


if __name__ == "__main__":
    main()