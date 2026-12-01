# tools/american_pricer.py
"""
American option pricing tool using the Cox-Ross-Rubinstein (CRR) binomial tree.
Provides a reliable, deterministic approximation for American-style options.
"""

import numpy as np


def crr_american_option(S, K, T, r, sigma, option_type='put', N=200):
    """
    Compute the American option price using the CRR binomial tree.

    Parameters
    ----------
    S : float
        Current stock price
    K : float
        Strike price
    T : float
        Time to expiry (in years)
    r : float
        Risk-free interest rate (annualized)
    sigma : float
        Volatility (annualized)
    option_type : str
        'call' or 'put'
    N : int
        Number of time steps in the binomial tree (default 200).
        Higher N means higher accuracy but slower computation.

    Returns
    -------
    float
        American option price
    """
    # Validate inputs
    if S <= 0 or K <= 0 or T <= 0 or sigma <= 0:
        raise ValueError("S, K, T, and sigma must be positive.")
    if option_type not in ('call', 'put'):
        raise ValueError("option_type must be 'call' or 'put'.")

    # CRR parameters
    dt = T / N
    u = np.exp(sigma * np.sqrt(dt))
    d = 1.0 / u
    p = (np.exp(r * dt) - d) / (u - d)
    disc = np.exp(-r * dt)

    # Terminal asset prices
    ST = S * (u ** np.arange(N, -1, -1)) * (d ** np.arange(0, N + 1))

    # Terminal option values
    if option_type == 'call':
        V = np.maximum(ST - K, 0.0)
    else:
        V = np.maximum(K - ST, 0.0)

    # Backward induction
    for i in range(N - 1, -1, -1):
        # Asset prices at step i
        ST = ST[:-1] / u  # roll back one step
        # Continuation value
        V_cont = disc * (p * V[:-1] + (1.0 - p) * V[1:])
        # Exercise value
        if option_type == 'call':
            V_exercise = np.maximum(ST - K, 0.0)
        else:
            V_exercise = np.maximum(K - ST, 0.0)
        # American option: take max of continuation and exercise
        V = np.maximum(V_cont, V_exercise)

    return float(V[0])


def american_pricer(S, K, T, r, sigma, option_type='put'):
    """
    Standard wrapper for the American option pricer.
    This is the function that will be exposed to the LLM Agent.

    Parameters
    ----------
    S : float
        Current stock price
    K : float
        Strike price
    T : float
        Time to expiry (in years)
    r : float
        Risk-free interest rate (annualized)
    sigma : float
        Volatility (annualized)
    option_type : str
        'call' or 'put'

    Returns
    -------
    float
        American option price
    """
    return crr_american_option(S, K, T, r, sigma, option_type, N=200)