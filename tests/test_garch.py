"""Unit tests for GARCH volatility forecasting tool."""

import numpy as np
import pandas as pd
import pytest
from tools.garch_forecast import garch_forecast


class TestGARCHForecast:

    def setup_method(self):
        try:
            df = pd.read_csv('data/frozen/s-and-p-500_gspc.csv')
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
            df['return'] = df['price'].pct_change()
            self.returns = df['return'].dropna().values
        except FileNotFoundError:
            np.random.seed(42)
            self.returns = np.random.normal(0.0005, 0.01, 1000)

    def test_forecast_returns_dict(self):
        result = garch_forecast(self.returns, horizon=1)
        assert 'forecast' in result
        assert 'model_params' in result

    def test_forecast_shape(self):
        result = garch_forecast(self.returns, horizon=5)
        assert len(result['forecast']) == 5

    def test_forecast_positive(self):
        result = garch_forecast(self.returns, horizon=1)
        assert np.all(result['forecast'] > 0)

    def test_model_params(self):
        result = garch_forecast(self.returns)
        params = result['model_params']
        assert params['omega'] > 0
        assert params['alpha'] + params['beta'] < 1

    def test_insufficient_data(self):
        with pytest.raises(ValueError):
            garch_forecast(np.random.normal(0, 0.01, 30))
