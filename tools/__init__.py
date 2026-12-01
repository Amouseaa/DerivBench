from .bs_pricing import bs_price, bs_delta, bs_gamma, bs_vega, bs_theta
from .garch_forecast import garch_forecast
from .american_pricer import american_pricer, crr_american_option
from .hedging_sim import simulate_dynamic_hedging  # 新增

__all__ = [
    'bs_price', 'bs_delta', 'bs_gamma', 'bs_vega', 'bs_theta',
    'garch_forecast', 'american_pricer', 'crr_american_option',
    'simulate_dynamic_hedging', # 新增
]