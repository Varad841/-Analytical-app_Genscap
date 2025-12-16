import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime, timedelta
from database import load_trades
from analytics import (
    calculate_spread, 
    calculate_hedge_ratio, 
    calculate_zscore, 
    perform_adf_test, 
    resample_data,
    backtest_mean_reversion
)

st.set_page_config(layout="wide", page_title="Quant Analytics Dashboard")

# --- Sidebar Controls ---
st.sidebar.title("Configuration")

# Symbol Selection
available_symbols = ['btcusdt', 'ethusdt', 'solusdt', 'bnbusdt']
sym_a = st.sidebar.selectbox("Symbol A (Y)", available_symbols, index=0)
sym_b = st.sidebar.selectbox("Symbol B (X)", available_symbols, index=1)

# Timeframe
timeframe = st.sidebar.selectbox("Timeframe", ['1s', '1Min', '5Min'], index=1)
tf_map = {'1s': '1s', '1Min': '1min', '5Min': '5min'}
resample_tf = tf_map[timeframe]

# Parameters
window_size = st.sidebar.slider("Rolling Window", 10, 100, 30)
z_thresh = st.sidebar.number_input("Z-Score Threshold", 1.0, 5.0, 2.0, step=0.1)

# Data Refresh
refresh_rate = st.sidebar.slider("Refresh Rate (sec)", 1, 10, 2)

st.sidebar.markdown("---")
st.sidebar.info("Data is ingested in real-time. Ensure `ingestion.py` is running.")

# --- Main Dashboard ---
st.title("Real-time Statistical Arbitrage Dashboard")

# Placeholder for auto-refresh
placeholder = st.empty()

while True:
    with placeholder.container():
        # 1. Load Data
        # Fetch last N minutes/hours to keep it responsive
        lookback = 60 # minutes
        start_time = datetime.now() - timedelta(minutes=lookback)
        
        df_a = load_trades(sym_a, start_time)
        df_b = load_trades(sym_b, start_time)
        
        if df_a.empty or df_b.empty:
            st.warning(f"Waiting for data... (Ensure ingestion is running). buffer: {len(df_a)}/{len(df_b)}")
            time.sleep(refresh_rate)
            continue
            
        # 2. Resample and Align
        df_a = df_a.set_index('timestamp')
        df_b = df_b.set_index('timestamp')
        
        ts_a = resample_data(df_a, resample_tf)
        ts_b = resample_data(df_b, resample_tf)
        
        # Align: forward fill to match timestamps
        aligned = pd.concat([ts_a['close'], ts_b['close']], axis=1).dropna()
        aligned.columns = [sym_a, sym_b]
        
        if len(aligned) < window_size:
             st.warning(f"Collecting enough data points for window {window_size}... ({len(aligned)} so far)")
             time.sleep(refresh_rate)
             continue

        # 3. Analytics
        # Dynamic Hedge Ratio (Rolling OLS would be better, but static for window is faster for demo)
        hedge_ratio = calculate_hedge_ratio(aligned[sym_a], aligned[sym_b])
        
        spread = calculate_spread(aligned[sym_a], aligned[sym_b], hedge_ratio)
        zscore = calculate_zscore(spread, window=window_size)
        
        # ADF Test
        adf_p = perform_adf_test(spread)
        
        # Backtest
        cum_pnl, positions = backtest_mean_reversion(spread, zscore, entry_threshold=z_thresh)

        # 4. Visualizations
        
        # KPI Row
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        last_price_a = aligned[sym_a].iloc[-1]
        last_price_b = aligned[sym_b].iloc[-1]
        last_z = zscore.iloc[-1]
        
        kpi1.metric(f"{sym_a} Price", f"{last_price_a:.2f}")
        kpi2.metric(f"{sym_b} Price", f"{last_price_b:.2f}")
        kpi3.metric("Hedge Ratio", f"{hedge_ratio:.4f}")
        kpi4.metric("Last Z-Score", f"{last_z:.2f}", delta_color="inverse" if abs(last_z) > z_thresh else "normal")

        # Alert Check
        if abs(last_z) > z_thresh:
            st.error(f"ALERT: Z-Score Threshold Breached! ({last_z:.2f})")
        
        # Charts
        tab1, tab2, tab3, tab4 = st.tabs(["Price Action", "Spread & Z-Score", "Stats", "Backtest Strategy"])
        
        with tab1:
            fig_price = make_subplots(specs=[[{"secondary_y": True}]])
            fig_price.add_trace(go.Scatter(x=aligned.index, y=aligned[sym_a], name=sym_a), secondary_y=False)
            fig_price.add_trace(go.Scatter(x=aligned.index, y=aligned[sym_b], name=sym_b, line=dict(dash='dot')), secondary_y=True)
            fig_price.update_layout(title="Normalized Price History", height=400)
            st.plotly_chart(fig_price, use_container_width=True)
            
        with tab2:
            fig_spread = make_subplots(rows=2, cols=1, shared_xaxes=True, subplot_titles=("Spread", "Z-Score"))
            
            # Spread
            fig_spread.add_trace(go.Scatter(x=spread.index, y=spread, name="Spread"), row=1, col=1)
            fig_spread.add_hline(y=spread.mean(), line_dash="dash", row=1, col=1)
            
            # Z-Score
            fig_spread.add_trace(go.Scatter(x=zscore.index, y=zscore, name="Z-Score"), row=2, col=1)
            fig_spread.add_hline(y=z_thresh, line_color="red", line_dash="dash", row=2, col=1)
            fig_spread.add_hline(y=-z_thresh, line_color="red", line_dash="dash", row=2, col=1)
            fig_spread.add_hline(y=0, line_color="gray", row=2, col=1)
            
            fig_spread.update_layout(height=500)
            st.plotly_chart(fig_spread, use_container_width=True)
            
        with tab3:
            st.write("### Statistical Tests")
            st.write(f"**ADF P-Value:** {adf_p if adf_p is not None else 'N/A'}")
            if adf_p and adf_p < 0.05:
                st.success("Spread is Stationary (Reject Null)")
            else:
                st.warning("Spread is Non-Stationary (Fail to Reject Null)")
                
            st.write("### Raw Data (Last 5)")
            st.dataframe(aligned.tail())
            
            # Download Button
            csv = aligned.to_csv().encode('utf-8')
            st.download_button(
                label="Download Data as CSV",
                data=csv,
                file_name=f'{sym_a}_{sym_b}_data.csv',
                mime='text/csv',
                key=f"download_{int(time.time())}"
            )

        with tab4:
             st.write("### Mean Reversion Backtest (In-Sample)")
             st.markdown(f"**Strategy:** Enter at Z > {z_thresh}, Exit at Z cross 0.")
             
             fig_pnl = go.Figure()
             fig_pnl.add_trace(go.Scatter(x=cum_pnl.index, y=cum_pnl, name="Cumulative PnL", fill='tozeroy'))
             fig_pnl.update_layout(title="Strategy Equity Curve (Spread Units)", height=400)
             st.plotly_chart(fig_pnl, use_container_width=True)
             
             if not cum_pnl.empty:
                 total_ret = cum_pnl.iloc[-1]
                 st.metric("Total Return (Spread Units)", f"{total_ret:.4f}")

    time.sleep(refresh_rate)
