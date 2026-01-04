# pages/3_🔗_Match.py
"""
Match Transactions - Create handshakes (Supports One-to-Many Matching)
"""
import streamlit as st
import pandas as pd
from datetime import datetime
from database import (
    init_db, 
    load_bank_transactions, 
    load_invoices,
    load_handshakes,
    create_handshake,
    check_handshake_exists
)

st.set_page_config(page_title="Match Transactions", page_icon="🔗", layout="wide")

# Initialize
init_db()

st.title("🔗 Match Transactions")
st.caption("Select ONE bank payment and MULTIPLE invoices to match.")

# --- Load Data ---
bank_df = load_bank_transactions()
invoice_df = load_invoices()
handshake_df = load_handshakes()

# Filter out already matched items
if len(handshake_df) > 0:
    # Filter Bank Txs: Hide if ID is in any handshake
    matched_bank_ids = handshake_df['bank_id'].unique().tolist()
    bank_df = bank_df[~bank_df['bank_id'].isin(matched_bank_ids)]
    
    # Filter Invoices: Hide if ID is in any handshake
    matched_invoice_ids = handshake_df['invoice_id'].unique().tolist()
    invoice_df = invoice_df[~invoice_df['invoice_id'].isin(matched_invoice_ids)]

if len(bank_df) == 0:
    st.info("🎉 All bank transactions are matched!")
    st.stop()

if len(invoice_df) == 0:
    st.info("🎉 All invoices are matched!")
    st.stop()

# --- Layout: 3 Columns ---
col1, col2, col3 = st.columns([2, 3, 2])

# --- LEFT COLUMN: Bank Transactions (Select One) ---
with col1:
    st.write("### 1. Select Bank Payment")
    
    # Search
    bank_search = st.text_input("🔍 Search Bank", key="bank_search")
    
    # Filter
    if bank_search:
        filtered_bank = bank_df[
            bank_df['description'].str.contains(bank_search, case=False, na=False)
        ]
    else:
        filtered_bank = bank_df
    
    selected_bank = None
    
    if len(filtered_bank) > 0:
        # Create friendly labels
        bank_labels = {
            row['bank_id']: f"#{row['bank_id']} | {row['currency']} {row['amount']:,.2f} | {row['description']}"
            for _, row in filtered_bank.iterrows()
        }
        
        # Radio button for Single Selection
        selected_bank_id = st.radio(
            "Select transaction:",
            options=filtered_bank['bank_id'].tolist(),
            format_func=lambda x: bank_labels[x],
            key="bank_radio"
        )
        
        # Get the full row object
        selected_bank = filtered_bank[filtered_bank['bank_id'] == selected_bank_id].iloc[0]
        
        st.info(f"Selected: **{selected_bank['currency']} {selected_bank['amount']:,.2f}**")
    else:
        st.warning("No bank transactions match search.")


# --- RIGHT COLUMN: Invoices (Select Multiple) ---
with col3:
    st.write("### 2. Select Invoices")
    
    # Search
    inv_search = st.text_input("🔍 Search Invoices", key="inv_search")
    
    # Filter
    if inv_search:
        # Handle variations in column names safely
        promoter_col = 'promoter_name' if 'promoter_name' in invoice_df.columns else 'contact_name'
        
        if promoter_col in invoice_df.columns:
            filtered_inv = invoice_df[
                invoice_df['invoice_number'].str.contains(inv_search, case=False, na=False) | 
                invoice_df[promoter_col].str.contains(inv_search, case=False, na=False)
            ]
        else:
            filtered_inv = invoice_df[
                invoice_df['invoice_number'].str.contains(inv_search, case=False, na=False)
            ]
    else:
        filtered_inv = invoice_df
        
    selected_invoices = []
    
    if len(filtered_inv) > 0:
        # Create friendly labels for multiselect
        inv_map = {
            row['invoice_id']: row 
            for _, row in filtered_inv.iterrows()
        }
        
        inv_options = filtered_inv['invoice_id'].tolist()
        
        def format_inv(inv_id):
            row = inv_map[inv_id]
            # Handle variations in column names safely
            p_name = row.get('promoter_name', row.get('contact_name', 'Unknown'))
            curr = row.get('currency', 'GBP')
            total = row.get('total_gross', 0)
            return f"{row['invoice_number']} | {curr} {total:,.2f} | {p_name}"
            
        # MULTI-SELECT WIDGET
        selected_inv_ids = st.multiselect(
            "Choose invoices to pay with this payment:",
            options=inv_options,
            format_func=format_inv,
            key="inv_multiselect"
        )
        
        # Retrieve full rows for selected IDs
        for i_id in selected_inv_ids:
            selected_invoices.append(inv_map[i_id])
            
    else:
        st.warning("No invoices match search.")

# --- MIDDLE COLUMN: Matching Logic ---
with col2:
    st.write("### 3. Match & Approve")
    st.write("---")

    if selected_bank is not None and len(selected_invoices) > 0:
        
        # 1. Calculate Totals
        bank_total = float(selected_bank['amount'])
        bank_curr = selected_bank['currency']
        
        # Sum up selected invoices
        inv_total = sum([float(inv['total_gross']) for inv in selected_invoices])
        # Assume all invoices have same currency
        inv_curr = selected_invoices[0].get('currency', 'GBP')
        
        # 2. Display Preview
        c_a, c_b = st.columns(2)
        with c_a:
            st.metric("Bank Amount", f"{bank_curr} {bank_total:,.2f}")
        with c_b:
            st.metric(f"Invoices Total ({len(selected_invoices)})", f"{inv_curr} {inv_total:,.2f}")
            
        # 3. Calculate Difference
        diff = inv_total - bank_total
        
        if abs(diff) < 0.01:
            st.success("✅ Perfect Match!")
        elif diff > 0:
            st.warning(f"⚠️ Short by {inv_curr} {diff:,.2f} (Invoices > Bank)")
        else:
            st.info(f"ℹ️ Overpaying by {inv_curr} {abs(diff):,.2f} (Bank > Invoices)")

        # 4. Proxy / Notes
        st.write("---")
        proxy_input = st.number_input(
            "Total Proxy Adjustment", 
            value=float(diff) if abs(diff) > 0.01 else 0.0,
            step=0.01,
            help="Adjustment amount applied to balance the transaction."
        )
        
        note_input = st.text_input("Note for these matches", placeholder="e.g. Split payment for 3 events")

        # 5. Approve Button
        if st.button("✅ Approve Matches", type="primary", use_container_width=True):
            success_count = 0
            
            try:
                # We have a bucket of money (Bank Total)
                remaining_bank_funds = bank_total
                
                # We loop through invoices and pay them off one by one
                for idx, inv in enumerate(selected_invoices):
                    inv_id = int(inv['invoice_id'])
                    inv_amt = float(inv['total_gross'])
                    b_id = int(selected_bank['bank_id'])
                    
                    # LOGIC: How much of the bank money applies to THIS invoice?
                    amount_to_apply = min(remaining_bank_funds, inv_amt)
                    
                    # LOGIC: Proxy handling - assign to FIRST match only
                    this_proxy = float(proxy_input) if idx == 0 else 0.0
                    
                    # Create Handshake
                    create_handshake(
                        bank_id=b_id,
                        invoice_id=inv_id,
                        bank_amount_applied=amount_to_apply,
                        proxy_amount=this_proxy, 
                        note=note_input,
                        created_at=datetime.now().isoformat()
                    )
                    
                    # Deduct what we just spent
                    remaining_bank_funds -= amount_to_apply
                    success_count += 1

                st.balloons()
                st.success(f"🎉 Created {success_count} handshakes successfully!")
                
                # Clear session state
                if 'selected_bank' in st.session_state: del st.session_state['selected_bank']
                
                # Rerun to refresh lists
                st.rerun()
                
            except Exception as e:
                st.error(f"Error creating matches: {e}")
                
    else:
        st.info("👈 Select a Bank Payment and at least one Invoice.")