# pages/5_📊_Summary.py
"""
Reconciliation Summary - Final payment status report
"""
import streamlit as st
import pandas as pd
from datetime import datetime
from database import init_db, load_invoices, load_handshakes
from utils import calculate_reconciliation_summary

st.set_page_config(page_title="Summary", page_icon="📊", layout="wide")

# Initialize
init_db()

st.title("📊 Reconciliation Summary")
st.caption("Complete payment status overview")

# Load data
try:
    invoice_df = load_invoices()
    handshake_df = load_handshakes()
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

if len(invoice_df) == 0:
    st.warning("⚠️ No invoices imported yet")
    if st.button("📥 Go to Import Page"):
        st.switch_page("pages/2_📥_Import.py")
    st.stop()

# --- Calculate Summary ---
try:
    summary = calculate_reconciliation_summary(invoice_df, handshake_df)
except Exception as e:
    st.error(f"Error calculating summary: {e}")
    st.stop()

# --- Handle Column Names (Schema Compatibility) ---
# Your DB uses 'contact_name', but sometimes we refer to it as 'promoter_name'
if 'contact_name' in summary.columns and 'promoter_name' not in summary.columns:
    summary['promoter_name'] = summary['contact_name']
elif 'promoter_name' not in summary.columns:
    summary['promoter_name'] = "Unknown"

# --- Status Overview ---
st.write("### 📈 Status Overview")

if len(summary) > 0:
    status_counts = summary['status'].value_counts()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        paid = status_counts.get('PAID', 0)
        st.metric(
            "✅ PAID", 
            paid, 
            delta=f"{(paid/len(summary)*100):.0f}%",
            delta_color="normal"
        )
        
    with col2:
        part = status_counts.get('PART PAID', 0)
        st.metric(
            "🟡 PART PAID", 
            part,
            delta=f"{(part/len(summary)*100):.0f}%",
            delta_color="off"
        )
        
    with col3:
        unpaid = status_counts.get('UNPAID', 0)
        st.metric(
            "⚠️ UNPAID", 
            unpaid,
            delta=f"-{(unpaid/len(summary)*100):.0f}%",
            delta_color="inverse"
        )

    with col4:
        over = status_counts.get('OVERPAID', 0)
        st.metric("🔴 OVERPAID", over)

st.write("---")

# --- Filters ---
st.write("### 🔍 Filter Report")
c1, c2, c3 = st.columns(3)

with c1:
    status_opts = ['PAID', 'PART PAID', 'UNPAID', 'OVERPAID']
    status_filter = st.multiselect("Status", options=status_opts, default=status_opts)

with c2:
    promoters = summary['promoter_name'].unique().tolist()
    promoter_filter = st.multiselect("Promoter", options=promoters, default=promoters)

with c3:
    if 'currency' in summary.columns:
        currencies = summary['currency'].unique().tolist()
        curr_filter = st.multiselect("Currency", options=currencies, default=currencies)
    else:
        curr_filter = []

# --- Apply Filters ---
filtered_summary = summary.copy()

if status_filter:
    filtered_summary = filtered_summary[filtered_summary['status'].isin(status_filter)]

if promoter_filter:
    filtered_summary = filtered_summary[filtered_summary['promoter_name'].isin(promoter_filter)]

if curr_filter and 'currency' in filtered_summary.columns:
    filtered_summary = filtered_summary[filtered_summary['currency'].isin(curr_filter)]

# --- Display Table ---
st.write(f"### 📋 Report ({len(filtered_summary)} invoices)")

# styling function
def color_status(val):
    if val == 'PAID': return 'background-color: #d4edda; color: #155724'
    if val == 'UNPAID': return 'background-color: #f8d7da; color: #721c24'
    if val == 'PART PAID': return 'background-color: #fff3cd; color: #856404'
    return ''

# Prepare display columns
display_cols = {
    'invoice_number': 'Invoice',
    'promoter_name': 'Promoter',
    'total_gross': 'Total',
    'banked_amount': 'Banked',
    'proxy_amount': 'Proxy',
    'applied_amount': 'Applied',
    'balance': 'Balance',
    'status': 'Status'
}

# Only include columns that actually exist
actual_cols = [c for c in display_cols.keys() if c in filtered_summary.columns]
final_df = filtered_summary[actual_cols].rename(columns=display_cols)

# Format numbers
for col in ['Total', 'Banked', 'Proxy', 'Applied', 'Balance']:
    if col in final_df.columns:
        final_df[col] = final_df[col].apply(lambda x: f"{x:,.2f}" if pd.notnull(x) else "0.00")

st.dataframe(
    final_df.style.applymap(color_status, subset=['Status'] if 'Status' in final_df.columns else None),
    use_container_width=True,
    hide_index=True
)

st.write("---")

# --- Export ---
st.write("### 📥 Export")
csv = filtered_summary.to_csv(index=False)
tstamp = datetime.now().strftime("%Y%m%d_%H%M%S")

st.download_button(
    label="📥 Download CSV Report",
    data=csv,
    file_name=f"reconciliation_summary_{tstamp}.csv",
    mime="text/csv"
)