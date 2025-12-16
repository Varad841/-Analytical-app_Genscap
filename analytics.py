import pandas as pd
import numpy as np
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller

def calculate_spread(df_a, df_b, hedge_ratio):
    """
    Calculate spread = Price_A - Hedge_Ratio * Price_B
    Assumes df_a and df_b are aligned by time (or we align them).
    """
    return df_a - hedge_ratio * df_b

def calculate_hedge_ratio(y, x):
    """
    Calculate OLS hedge ratio: y = beta * x + alpha
    Return beta.
    """
    if len(x) != len(y) or len(x) < 2:
        return 1.0 # Fallback
    
    x_const = sm.add_constant(x)
    model = sm.OLS(y, x_const)
    results = model.fit()
    return results.params.iloc[1] # Return slope (beta)

def calculate_zscore(series, window=30):
    if len(series) < window:
        return pd.Series(np.nan, index=series.index)
    
    roll_mean = series.rolling(window=window).mean()
    roll_std = series.rolling(window=window).std()
    zscore = (series - roll_mean) / roll_std
    return zscore

def perform_adf_test(series):
    """
    Returns p-value of ADF test. < 0.05 implies stationary.
    """
    if len(series) < 10: # Min samples
        return None
    
    # Drop NAs
    clean_series = series.dropna()
    if clean_series.empty:
        return None
        
    try:
        result = adfuller(clean_series)
        return result[1] # p-value
    except:
        return None

def resample_data(df, timeframe='1min'):
    """
    Resample tick data to candles/bars.
    """
    if df.empty:
        return pd.DataFrame()
    
    resampled = df['price'].resample(timeframe).ohlc()
    resampled.ffill(inplace=True) 
    return resampled

def backtest_mean_reversion(spread, zscore, entry_threshold=2.0, exit_threshold=0.0):
    """
    Simple backtest:
    - Short Spread when Z > entry_threshold
    - Long Spread when Z < -entry_threshold
    - Exit when Z crosses exit_threshold (mean reversion)
    """
    signals = pd.Series(0, index=spread.index)
    positions = pd.Series(0, index=spread.index)
    
    # 0 = Flat, 1 = Long, -1 = Short
    current_pos = 0
    
    for i in range(1, len(zscore)):
        z = zscore.iloc[i]
        
        if np.isnan(z):
            continue
            
        if current_pos == 0:
            if z > entry_threshold:
                current_pos = -1 # Short the spread
            elif z < -entry_threshold:
                current_pos = 1 # Long the spread
        elif current_pos == 1: # Long
            if z >= exit_threshold:
                current_pos = 0 # Exit
        elif current_pos == -1: # Short
            if z <= -exit_threshold: # Check logic: usually exit at mean (0)
                # Wait, if we short at +2, we want to buy back at 0. So z <= 0.
                if z <= exit_threshold:
                    current_pos = 0
                    
        positions.iloc[i] = current_pos

    # Calculate PnL
    # Strategy Return = Position * Change in Spread
    # Note: Spread PnL is simplified. Real PnL depends on A and B prices, but trading 'the spread' implies this proxy.
    spread_diff = spread.diff()
    # Shift position by 1 because position determined at t acts on t+1 change
    strategy_returns = positions.shift(1) * spread_diff
    cumulative_returns = strategy_returns.cumsum()
    
    return cumulative_returns, positions
