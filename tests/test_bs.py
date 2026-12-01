"""Unit tests for Black-Scholes pricing tools."""

import numpy as np
import pytest
from tools.bs_pricing import bs_price, bs_delta, bs_gamma, bs_vega


class TestBSPrice:
    def test_standard_call(self):
        price = bs_price(S=100, K=100, T=1, r=0.05, sigma=0.2, option_type='call')
        assert abs(price - 10.4506) < 0.01, f"Expected ~10.45, got {price}"

    def test_standard_put(self):
        price = bs_price(S=100, K=100, T=1, r=0.05, sigma=0.2, option_type='put')
        assert abs(price - 5.5735) < 0.01, f"Expected ~5.57, got {price}"

    def test_put_call_parity(self):
        S, K, T, r, sigma = 100, 105, 0.5, 0.03, 0.25
        call = bs_price(S, K, T, r, sigma, 'call')
        put = bs_price(S, K, T, r, sigma, 'put')
        lhs = call - put
        rhs = S - K * np.exp(-r * T)
        assert abs(lhs - rhs) < 1e-6

    def test_invalid_inputs(self):
        with pytest.raises(ValueError):
            bs_price(S=-100, K=100, T=1, r=0.05, sigma=0.2)


class TestBSGreeks:
    def test_call_delta_range(self):
        delta = bs_delta(S=100, K=100, T=1, r=0.05, sigma=0.2, option_type='call')
        assert 0 <= delta <= 1

    def test_put_delta_range(self):
        delta = bs_delta(S=100, K=100, T=1, r=0.05, sigma=0.2, option_type='put')
        assert -1 <= delta <= 0

    def test_gamma_positive(self):
        gamma = bs_gamma(S=100, K=100, T=1, r=0.05, sigma=0.2)
        assert gamma > 0

    def test_vega_positive(self):
        vega = bs_vega(S=100, K=100, T=1, r=0.05, sigma=0.2)
        assert vega > 0
