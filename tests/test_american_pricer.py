# tests/test_american_pricer.py
import pytest
from tools.american_pricer import american_pricer
from tools.bs_pricing import bs_price


def test_american_put_price():
    """American put should be worth more than European put (early exercise premium)."""
    S, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.2
    american_put = american_pricer(S, K, T, r, sigma, option_type='put')
    european_put = bs_price(S, K, T, r, sigma, option_type='put')
    # American put must be >= European put
    assert american_put >= european_put - 1e-6
    # Known approximate value is ~6.09; give a loose but meaningful range
    assert 5.5 < american_put < 7.0, f"Unexpected American put price: {american_put}"
    print(f"\nAmerican Put: {american_put:.4f} | European Put: {european_put:.4f}")


def test_american_call_equals_european_call():
    """Without dividends, American call == European call."""
    S, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.2
    american_call = american_pricer(S, K, T, r, sigma, option_type='call')
    european_call = bs_price(S, K, T, r, sigma, option_type='call')
    # They should match within numerical tolerance
    assert abs(american_call - european_call) < 0.05, (
        f"American call {american_call:.4f} != European call {european_call:.4f}"
    )
    print(f"\nAmerican Call: {american_call:.4f} | European Call: {european_call:.4f}")


def test_invalid_inputs():
    with pytest.raises(ValueError):
        american_pricer(S=-100, K=100, T=1.0, r=0.05, sigma=0.2)
    with pytest.raises(ValueError):
        american_pricer(S=100, K=100, T=1.0, r=0.05, sigma=0.2, option_type='invalid')