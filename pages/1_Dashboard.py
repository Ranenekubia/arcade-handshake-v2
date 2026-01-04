# pages/1_📊_Dashboard.py
"""
Dashboard - Overview of all data
"""
import streamlit as st
import pandas as pd
from database import init_db, load_bank_transactions, load_invoices, load_handshakes
from utils import calculate_reconciliation_summary

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")

# Initialize
init_db()

st.title("📊 Dashboard")
st.caption("Overview of your reconciliation data")

# Load data
bank_df = load_bank_transactions()
invoice_df = load_invoices()
handshake_df = load_handshakes()

# Quick Stats
st.write("### 📈 Quick Stats")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="💳 Bank Transactions",
        value=len(bank_df),
        help="Total bank transactions imported"
    )

with col2:
    st.metric(
        label="📄 Invoices",
        value=len(invoice_df),
        help="Total invoices imported"
    )

with col3:
    st.metric(
        label="🤝 Handshakes",
        value=len(handshake_df),
        help="Total matches created"
    )

with col4:
    if len(invoice_df) > 0 and len(handshake_df) > 0:
        summary = calculate_reconciliation_summary(invoice_df, handshake_df)
        paid_count = len(summary[summary['status'] == 'PAID'])
        st.metric(
            label="✅ Fully Paid",
            value=f"{paid_count}/{len(invoice_df)}",
            delta=f"{(paid_count/len(invoice_df)*100):.0f}%",
            help="Percentage of invoices fully paid"
        )
    else:
        st.metric(label="✅ Fully Paid", value="0/0")

# Payment Status Overview
if len(invoice_df) > 0 and len(handshake_df) > 0:
    st.write("---")
    st.write("### 📊 Payment Status Overview")
    
    summary = calculate_reconciliation_summary(invoice_df, handshake_df)
    status_counts = summary['status'].value_counts()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        unpaid = status_counts.get('UNPAID', 0)
        st.metric("⚠️ UNPAID", unpaid, delta=None if unpaid == 0 else f"-{unpaid}", delta_color="inverse")
    
    with col2:
        part_paid = status_counts.get('PART PAID', 0)
        st.metric("🟡 PART PAID", part_paid)
    
    with col3:
        paid = status_counts.get('PAID', 0)
        st.metric("✅ PAID", paid, delta=None if paid == 0 else f"+{paid}", delta_color="normal")
    
    with col4:
        overpaid = status_counts.get('OVERPAID', 0)
        st.metric("🔴 OVERPAID", overpaid)
    
    # Progress bars
    total = len(summary)
    if total > 0:
        st.write("### Progress")
        
        paid_pct = (status_counts.get('PAID', 0) / total) * 100
        part_pct = (status_counts.get('PART PAID', 0) / total) * 100
        unpaid_pct = (status_counts.get('UNPAID', 0) / total) * 100
        
        st.progress(paid_pct / 100, text=f"✅ Paid: {paid_pct:.0f}%")
        st.progress(part_pct / 100, text=f"🟡 Partially Paid: {part_pct:.0f}%")
        st.progress(unpaid_pct / 100, text=f"⚠️ Unpaid: {unpaid_pct:.0f}%")

# Action Required
st.write("---")
st.write("### ⚠️ Action Required")

if len(invoice_df) > 0 and len(handshake_df) > 0:
    summary = calculate_reconciliation_summary(invoice_df, handshake_df)
    unpaid = summary[summary['status'] == 'UNPAID']
    
    if len(unpaid) > 0:
        total_outstanding = unpaid['total_gross'].sum()
        st.warning(f"💰 {len(unpaid)} invoices unpaid (£{total_outstanding:,.2f} outstanding)")
    
    # Currency mismatches
    mismatches = handshake_df[handshake_df['bank_currency'] != handshake_df['invoice_currency']]
    if len(mismatches) > 0:
        st.warning(f"⚠️ {len(mismatches)} currency mismatches need review")
    
    if len(unpaid) == 0 and len(mismatches) == 0:
        st.success("🎉 All invoices are paid and no issues found!")
else:
    st.info("📥 Import bank transactions and invoices to see action items")

# Recent Activity
st.write("---")
st.write("### 🕒 Recent Activity")

if len(handshake_df) > 0:
    recent = handshake_df.head(5)
    for idx, row in recent.iterrows():
        with st.container():
            col1, col2 = st.columns([5, 1])
            with col1:
                st.write(f"🤝 Matched Bank #{row['bank_id']} → Invoice {row['invoice_number']}")
                st.caption(f"Amount: {row['bank_currency']} {row['bank_amount_applied']:,.2f} | {row['created_at']}")
            with col2:
                if row['proxy_amount'] != 0:
                    st.write(f"Proxy: {row['proxy_amount']:,.2f}")
else:
    st.info("No handshakes created yet. Go to Match page to create matches.")

# Quick Navigation
st.write("---")
st.write("### 🚀 Quick Actions")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("📥 Import Data", use_container_width=True):
        st.switch_page("pages/2_📥_Import.py")

with col2:
    if st.button("🔗 Match Transactions", use_container_width=True):
        st.switch_page("pages/3_🔗_Match.py")

with col3:
    if st.button("📊 View Summary", use_container_width=True):
        st.switch_page("pages/5_📊_Summary.py")