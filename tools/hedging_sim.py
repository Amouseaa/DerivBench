# tools/hedging_sim.py
import numpy as np
from .bs_pricing import bs_delta, bs_price

def simulate_dynamic_hedging(S, K, T, r, sigma, rebalance_freq=21, n_paths=500):
    
    """
    Simulate GBM paths and dynamically rebalance a delta-hedge portfolio.
    Returns a dictionary with the standard deviation of the residual P&L (pnl_std) 
    and the mean P&L (mean_pnl).
    """
    rng = np.random.default_rng(42)          # ← 局部 RNG，线程安全
    dt = T / 252  # Assuming 252 trading days per year
    steps = int(T * 252)
    
    if steps <= 0:
        return {"pnl_std": 0.0, "mean_pnl": 0.0}

    # Generate GBM paths
    Z = rng.standard_normal((n_paths, steps))
    S_paths = np.zeros((n_paths, steps + 1))
    S_paths[:, 0] = S
    
    for t in range(1, steps + 1):
        S_paths[:, t] = S_paths[:, t-1] * np.exp((r - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * Z[:, t-1])
        
    # Record P&L for each path
    pnl = np.zeros(n_paths)
    
    for path in range(n_paths):
        # Initial position: Buy 1 Call, short delta shares of stock
        option_price = bs_price(S, K, T, r, sigma, 'call')
        delta = bs_delta(S, K, T, r, sigma, 'call')
        cash = -option_price + delta * S
        
        current_delta = delta
        current_S = S
        
        for t in range(1, steps + 1):
            current_S = S_paths[path, t]
            time_left = T - (t * dt)
            if time_left <= 0:
                break
                
            # Rebalance
            if t % rebalance_freq == 0:
                new_delta = bs_delta(current_S, K, time_left, r, sigma, 'call')
                cash -= (new_delta - current_delta) * current_S
                current_delta = new_delta
                
        # Settlement at expiry
        final_option_payoff = max(current_S - K, 0)
        final_pnl = cash + current_delta * current_S - final_option_payoff
        pnl[path] = final_pnl
        
    return {
        "pnl_std": float(np.std(pnl)), 
        "mean_pnl": float(np.mean(pnl))
    }