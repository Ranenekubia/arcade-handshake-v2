# app.py
"""
Arcade Handshake V2 - Main Streamlit Application
"""
import streamlit as st
import pandas as pd
from datetime import datetime

# Import modules
from config import PAGE_TITLE, PAGE_ICON, LAYOUT
from database import (
    init_db,
    load_bank_transactions,
    load_invoices,
    load_invoice_items,
    load_handshakes,
    check_handshake_exists,
    create_handshake,
    delete_handshake
)
from importers import BankImporter, InvoiceImporter
from utils import calculate_reconciliation_summary

# ============================================================
# PAGE SETUP
# ============================================================

st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout=LAYOUT
)

st.title(f"{PAGE_ICON} {PAGE_TITLE}")
st.caption("Match bank transactions to invoices with persistent storage")

# Initialize database
init_db()

# ============================================================
# SECTION 1: IMPORT DATA
# ============================================================

st.write("---")
st.write("## 1. Import Data")

col_bank, col_inv = st.columns(2)

# Bank import
with col_bank:
    st.subheader("📥 Upload Bank Transactions")
    bank_file = st.file_uploader("Select HSBC CSV", type=['csv'], key='bank_upload')
    
    if bank_file:
        if st.button("Import Bank Transactions", key='import_bank_btn'):
            importer = BankImporter(bank_file)
            success, message, count = importer.import_transactions()
            
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

# Invoice import
with col_inv:
    st.subheader("📥 Upload Invoices")
    invoice_file = st.file_uploader("Select Invoice CSV", type=['csv'], key='invoice_upload')
    
    if invoice_file:
        if st.button("Import Invoices", key='import_inv_btn'):
            importer = InvoiceImporter(invoice_file)
            success, message, count = importer.import_invoices()
            
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

# ============================================================
# SECTION 2: DATA OVERVIEW
# ============================================================

st.write("---")
st.write("## 2. Data Overview")

# Load data
bank_df = load_bank_transactions()
invoice_df = load_invoices()
handshake_df = load_handshakes()

# Quick stats
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Bank Transactions", len(bank_df))

with col2:
    st.metric("Invoices", len(invoice_df))

with col3:
    st.metric("Handshakes", len(handshake_df))

with col4:
    if len(invoice_df) > 0 and len(handshake_df) > 0:
        summary = calculate_reconciliation_summary(invoice_df, handshake_df)
        paid_count = len(summary[summary['status'] == 'PAID'])
        st.metric("Fully Paid", f"{paid_count}/{len(invoice_df)}")
    else:
        st.metric("Fully Paid", "0/0")

# Display tables
col_b, col_i = st.columns(2)

with col_b:
    st.subheader("Bank Transactions")
    if len(bank_df) > 0:
        st.dataframe(
            bank_df[['bank_id', 'date', 'description', 'amount', 'currency']],
            use_container_width=True,
            height=300
        )
    else:
        st.info("No bank transactions. Upload CSV above.")

with col_i:
    st.subheader("Invoices")
    if len(invoice_df) > 0:
        st.dataframe(
            invoice_df[['invoice_id', 'invoice_number', 'contract_number', 'contact_name', 'total_gross', 'currency']],
            use_container_width=True,
            height=300
        )
    else:
        st.info("No invoices. Upload CSV above.")

# ============================================================
# SECTION 3: CREATE HANDSHAKE
# ============================================================

st.write("---")
st.write("## 3. Create Handshake (Match Bank → Invoice)")

if len(bank_df) == 0 or len(invoice_df) == 0:
    st.warning("⚠️ Upload both bank transactions and invoices first.")
else:
    left_col, mid_col, right_col = st.columns([1.4, 1.2, 1.4])
    
    # LEFT: Bank selector
    with left_col:
        st.subheader("Select Bank Transaction")
        
        # Search
        bank_search = st.text_input("🔍 Filter bank", key='bank_search')
        bank_df_filtered = load_bank_transactions(bank_search) if bank_search else bank_df
        
        # Display
        if len(bank_df_filtered) > 0:
            st.dataframe(
                bank_df_filtered[['bank_id', 'date', 'description', 'amount', 'currency']],
                use_container_width=True,
                height=300
            )
            
            # Selector
            selected_bank_id = st.radio(
                "Choose:",
                options=bank_df_filtered['bank_id'].tolist(),
                format_func=lambda bid: f"#{bid} - {bank_df_filtered[bank_df_filtered['bank_id']==bid]['date'].iloc[0]} - "
                                         f"{bank_df_filtered[bank_df_filtered['bank_id']==bid]['description'].iloc[0][:30]} - "
                                         f"{bank_df_filtered[bank_df_filtered['bank_id']==bid]['currency'].iloc[0]} "
                                         f"{bank_df_filtered[bank_df_filtered['bank_id']==bid]['amount'].iloc[0]:,.2f}",
                label_visibility='collapsed'
            )
        else:
            st.warning("No transactions match search")
            st.stop()
    
    # RIGHT: Invoice selector
    with right_col:
        st.subheader("Select Invoice")
        
        # Search
        inv_search = st.text_input("🔍 Filter invoices", key='inv_search')
        invoice_df_filtered = load_invoices(inv_search) if inv_search else invoice_df
        
        # Display
        if len(invoice_df_filtered) > 0:
            st.dataframe(
                invoice_df_filtered[['invoice_id', 'invoice_number', 'contract_number', 'total_gross', 'currency']],
                use_container_width=True,
                height=300
            )
            
            # Selector
            selected_invoice_id = st.radio(
                "Choose:",
                options=invoice_df_filtered['invoice_id'].tolist(),
                format_func=lambda iid: f"#{iid} - {invoice_df_filtered[invoice_df_filtered['invoice_id']==iid]['invoice_number'].iloc[0]} - "
                                         f"{invoice_df_filtered[invoice_df_filtered['invoice_id']==iid]['currency'].iloc[0]} "
                                         f"{invoice_df_filtered[invoice_df_filtered['invoice_id']==iid]['total_gross'].iloc[0]:,.2f}",
                label_visibility='collapsed'
            )
        else:
            st.warning("No invoices match search")
            st.stop()
    
    # MIDDLE: Match preview & approval
    with mid_col:
        st.subheader("Match Preview")
        
        # Get selected rows
        bank_row = bank_df[bank_df['bank_id'] == selected_bank_id].iloc[0]
        inv_row = invoice_df[invoice_df['invoice_id'] == selected_invoice_id].iloc[0]
        
        bank_amount = float(bank_row['amount'])
        bank_currency = bank_row['currency']
        inv_total = float(inv_row['total_gross'])
        inv_currency = inv_row['currency']
        
        # Display
        st.write(f"**Bank:** {bank_currency} {bank_amount:,.2f}")
        st.write(f"**Invoice:** {inv_currency} {inv_total:,.2f}")
        
        # Currency check
        if bank_currency != inv_currency:
            st.warning(f"⚠️ Currency mismatch: {bank_currency} ≠ {inv_currency}")
        
        # Difference
        diff = inv_total - bank_amount
        st.write(f"**Difference:** {inv_currency} {diff:,.2f}")
        
        # Proxy amount
        if abs(diff) > 0.01:
            st.info("Amounts don't match - add proxy to explain difference")
        
        proxy_amount = st.number_input(
            "Proxy amount (FX/fees)",
            value=float(diff) if diff > 0 else 0.0,
            step=10.0,
            format="%.2f"
        )
        
        note = st.text_input("Note (optional)", "")
        
        # Validation
        already_exists = check_handshake_exists(selected_bank_id, selected_invoice_id)
        
        if already_exists:
            st.error("❌ This match already exists!")
            approve_disabled = True
        else:
            approve_disabled = False
        
        # Approve button
        if st.button("✅ Approve Handshake", disabled=approve_disabled):
            success = create_handshake(
                bank_id=selected_bank_id,
                invoice_id=selected_invoice_id,
                bank_amount_applied=bank_amount,
                proxy_amount=proxy_amount,
                note=note,
                created_at=datetime.now().isoformat()
            )
            
            if success:
                st.success("✅ Handshake created!")
                st.rerun()
            else:
                st.error("Failed to create handshake")

# ============================================================
# SECTION 4: VIEW HANDSHAKES
# ============================================================

st.write("---")
st.write("## 4. Handshakes")

handshake_df = load_handshakes()

if len(handshake_df) > 0:
    for idx, row in handshake_df.iterrows():
        col1, col2 = st.columns([5, 1])
        
        with col1:
            st.write(
                f"**#{row['handshake_id']}** - "
                f"Bank #{row['bank_id']} ({row['bank_currency']} {row['bank_amount']:,.2f}) → "
                f"Invoice {row['invoice_number']} ({row['invoice_currency']} {row['invoice_total']:,.2f}) - "
                f"Applied: {row['bank_amount_applied']:,.2f}, Proxy: {row['proxy_amount']:,.2f}"
            )
            if row['note']:
                st.caption(f"Note: {row['note']}")
        
        with col2:
            if st.button("🗑️", key=f"del_{row['handshake_id']}"):
                success = delete_handshake(row['handshake_id'])
                if success:
                    st.rerun()
    
    st.caption(f"Total: {len(handshake_df)} handshakes")
else:
    st.info("No handshakes yet. Create one above.")

# ============================================================
# SECTION 5: RECONCILIATION SUMMARY
# ============================================================

st.write("---")
st.write("## 5. Reconciliation Summary")

if len(handshake_df) > 0:
    summary = calculate_reconciliation_summary(invoice_df, handshake_df)
    
    # Status breakdown
    st.write("### Status Breakdown")
    status_counts = summary['status'].value_counts()
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("UNPAID", status_counts.get('UNPAID', 0))
    with col2:
        st.metric("PART PAID", status_counts.get('PART PAID', 0))
    with col3:
        st.metric("PAID", status_counts.get('PAID', 0))
    with col4:
        st.metric("OVERPAID", status_counts.get('OVERPAID', 0))
    
    # Summary table
    st.dataframe(
        summary[[
            'invoice_number',
            'contact_name',
            'currency',
            'total_gross',
            'banked_amount',
            'proxy_amount',
            'applied_amount',
            'balance',
            'status'
        ]],
        use_container_width=True
    )
    
    # Download
    csv = summary.to_csv(index=False)
    st.download_button(
        "📥 Download Summary as CSV",
        data=csv,
        file_name=f"reconciliation_summary_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
else:
    st.info("No handshakes yet - summary will appear once you create matches.")