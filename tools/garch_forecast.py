"""
GARCH(1,1) volatility forecasting tool.
Fits a GARCH(1,1) model to historical returns and forecasts future volatility.
"""

import numpy as np
import pandas as pd
from arch import arch_model


def garch_forecast(returns, horizon=1, rescale=True):
    """
    Fit GARCH(1,1) model and forecast volatility.

    Parameters
    ----------
    returns : array-like
        Historical daily returns (as decimals, e.g., 0.01 for 1%)
    horizon : int
        Number of days ahead to forecast
    rescale : bool
        If True, rescale returns to percentage points for numerical stability

    Returns
    -------
    dict
        {
            'forecast': np.array of predicted volatility (annualized),
            'model_params': dict of fitted parameters,
            'conditional_volatility': np.array of in-sample volatility
        }
    """
    returns = np.asarray(returns).flatten()
    returns = returns[~np.isnan(returns)]  # Remove NaN

    if len(returns) < 50:
        raise ValueError("Need at least 50 observations to fit GARCH.")

    # Rescale to percentage points for numerical stability
    if rescale:
        returns_scaled = returns * 100
    else:
        returns_scaled = returns

    # Fit GARCH(1,1)
    model = arch_model(returns_scaled, vol='Garch', p=1, q=1, dist='normal')
    res = model.fit(disp='off')

    # Forecast
    forecast = res.forecast(horizon=horizon)
    variance_forecast = forecast.variance.values[-1, :]
    vol_forecast = np.sqrt(variance_forecast)

    # Convert back to decimal scale
    if rescale:
        vol_forecast = vol_forecast / 100

    # Annualize (assuming 252 trading days)
    vol_forecast_annualized = vol_forecast * np.sqrt(252)

    return {
        'forecast': vol_forecast_annualized,
        'model_params': {
            'omega': res.params['omega'],
            'alpha': res.params['alpha[1]'],
            'beta': res.params['beta[1]'],
        },
        'conditional_volatility': res.conditional_volatility / 100 * np.sqrt(252),
    }