import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(page_title="DeFi Business Command Center", layout="wide")
st.title("🏦 6 ETH to 100 ETH: Business Dashboard")

# --- GLOBAL STYLING ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    stMetric { background-color: #161b22; border-radius: 10px; padding: 15px; }
    </style>
    """, unsafe_allow_html=True)

# --- SHARED SIDEBAR INPUTS ---
with st.sidebar:
    st.header("📍 Current Market State")
    eth_price = st.number_input("Current ETH Price ($)", value=2010.0, step=10.0)
    
    st.header("📦 Aave 'Warehouse' (Collateral)")
    collateral_eth = st.number_input("Total ETH Collateral", value=6.0, step=0.1)
    debt_usdc = st.number_input("Total USDC Borrowed", value=4221.0, step=100.0)
    liq_threshold = st.slider("Aave Liq. Threshold (%)", 80.0, 85.0, 82.5)

    st.header("🏪 Uniswap 'Storefront' (Yield)")
    lp_min = st.number_input("LP Min Range ($)", value=1850.0)
    lp_max = st.number_input("LP Max Range ($)", value=2250.0)
    apr_est = st.number_input("Expected Fee APR (%)", value=28.5)

# --- CALCULATIONS ---
collateral_val = collateral_eth * eth_price
health_factor = (collateral_val * (liq_threshold / 100)) / debt_usdc if debt_usdc > 0 else 999
liquidation_price = (debt_usdc / (collateral_eth * (liq_threshold / 100)))

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["📊 Performance & Payoff", "🛡️ Debt & Health Factor", "🔄 Rebalance Simulator"])

# --- TAB 1: PERFORMANCE ---
with tab1:
    st.subheader("Business Profitability")
    col1, col2, col3 = st.columns(3)
    
    annual_fees = debt_usdc * (apr_est / 100)
    monthly_fees = annual_fees / 12
    
    col1.metric("Net Monthly Cashflow", f"${monthly_fees:,.2f}")
    col2.metric("Warehouse Value", f"${collateral_val:,.2f}")
    col3.metric("Current LTV", f"{(debt_usdc / collateral_val)*100:.1f}%")

    # Payoff Graph (Simplified for this tab)
    p_range = np.linspace(eth_price * 0.5, eth_price * 1.5, 100)
    # LP PnL Math (Constant Product)
    def get_val(p):
        L = debt_usdc / (np.sqrt(eth_price) - np.sqrt(lp_min) + eth_price*(1/np.sqrt(eth_price) - 1/np.sqrt(lp_max)))
        if p <= lp_min: return L * (1/np.sqrt(lp_min) - 1/np.sqrt(lp_max)) * p
        if p >= lp_max: return L * (np.sqrt(lp_max) - np.sqrt(lp_min))
        return L * (np.sqrt(p) - np.sqrt(lp_min)) + L * (1/np.sqrt(p) - 1/np.sqrt(lp_max)) * p

    pnl = [get_val(p) - debt_usdc for p in p_range]
    fig = go.Figure(go.Scatter(x=p_range, y=pnl, name="Storefront PnL", line=dict(color='#00FFA3')))
    fig.add_vline(x=eth_price, line_dash="dash")
    fig.update_layout(template="plotly_dark", title="Inventory Profit/Loss vs ETH Price")
    st.plotly_chart(fig, use_container_width=True)

# --- TAB 2: DEBT & HEALTH ---
with tab2:
    st.subheader("Aave Safety Monitor")
    
    s1, s2, s3 = st.columns(3)
    s1.metric("Health Factor", f"{health_factor:.2f}", delta=f"{health_factor - 1.0:.2f} to Liquidation", delta_color="normal" if health_factor > 1.5 else "inverse")
    s2.metric("Liquidation Price", f"${liquidation_price:,.2f}")
    s3.metric("Safety Buffer", f"{((eth_price - liquidation_price)/eth_price)*100:.1f}% Drop")

    st.write("### 📉 Stress Test (What if ETH drops?)")
    drops = [0, -10, -15, -20, -30, -50]
    stress_data = []
    for d in drops:
        sim_p = eth_price * (1 + d/100)
        sim_hf = ((collateral_eth * sim_p) * (liq_threshold / 100)) / debt_usdc
        status = "✅ Safe" if sim_hf > 1.2 else "⚠️ Warning" if sim_hf > 1.05 else "🚨 LIQUIDATION"
        stress_data.append({"Price Change": f"{d}%", "ETH Price": f"${sim_p:,.2f}", "Health Factor": round(sim_hf, 2), "Status": status})
    
    st.table(pd.DataFrame(stress_data))
    
    st.info(f"💡 **Action Plan:** In your 12-year plan, if the Health Factor drops below **1.5**, use your **$500/month injection** to pay down the USDC debt instead of adding to the LP. This increases safety immediately.")

# --- TAB 3: REBALANCE ---
with tab3:
    st.subheader("Rebalance Cost vs. Time")
    st.write("Use this when the 'Storefront' is out of range.")
    
    new_min = st.number_input("Target Min", value=eth_price*0.9)
    new_max = st.number_input("Target Max", value=eth_price*1.1)
    gas = st.number_input("Gas Cost ($)", value=1.50) # Assuming L2
    
    # Simple estimate: swap half the debt size
    swap_fee = (debt_usdc / 2) * 0.0005 # 0.05% fee
    total_cost = gas + swap_fee
    days_to_be = total_cost / (monthly_fees / 30)
    
    st.write(f"**Total Rebalance Cost:** ${total_cost:.2f}")
    st.write(f"**Breakeven Time:** {days_to_be:.2f} Days")
    
    if days_to_be > 3:
        st.error("Too expensive! Wait for price to return or gas to drop.")
    else:
        st.success("Rebalance is efficient. Proceed with management.")
