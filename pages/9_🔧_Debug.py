# pages/9_🔧_Debug.py
"""
DEBUG PAGE - Check database contents
"""
import streamlit as st
import sqlite3
import pandas as pd
from config import DB_PATH

st.set_page_config(page_title="Debug", page_icon="🔧", layout="wide")

st.title("🔧 Debug Database")

st.write(f"**Database Path:** `{DB_PATH}`")

# Connect to database
conn = sqlite3.connect(DB_PATH)

# Check handshakes table (RAW - no JOIN)
st.write("### 🔍 Raw Handshakes Table")
try:
    raw_handshakes = pd.read_sql_query("SELECT * FROM handshakes", conn)
    st.write(f"**Rows found:** {len(raw_handshakes)}")
    if len(raw_handshakes) > 0:
        st.dataframe(raw_handshakes, use_container_width=True)
    else:
        st.warning("No rows in handshakes table")
except Exception as e:
    st.error(f"Error: {e}")

st.write("---")

# Check with JOIN (like load_handshakes does)
st.write("### 🔍 Handshakes with JOIN")
try:
    query = """
        SELECT 
            h.handshake_id,
            h.bank_id,
            b.date as bank_date,
            b.description as bank_desc,
            b.amount as bank_amount,
            b.currency as bank_currency,
            h.invoice_id,
            i.invoice_number,
            i.contact_name as promoter_name,
            i.total_gross as invoice_total,
            i.currency as invoice_currency,
            h.bank_amount_applied,
            h.proxy_amount,
            h.note,
            h.created_at
        FROM handshakes h
        JOIN bank_transactions b ON h.bank_id = b.bank_id
        JOIN invoices i ON h.invoice_id = i.invoice_id
        ORDER BY h.created_at DESC
    """
    joined_handshakes = pd.read_sql_query(query, conn)
    st.write(f"**Rows found:** {len(joined_handshakes)}")
    if len(joined_handshakes) > 0:
        st.dataframe(joined_handshakes, use_container_width=True)
    else:
        st.warning("No rows returned from JOIN query")
except Exception as e:
    st.error(f"JOIN Error: {e}")

st.write("---")

# Check bank_transactions
st.write("### 💳 Bank Transactions")
try:
    banks = pd.read_sql_query("SELECT * FROM bank_transactions", conn)
    st.write(f"**Rows:** {len(banks)}")
    st.dataframe(banks.head(10), use_container_width=True)
except Exception as e:
    st.error(f"Error: {e}")

st.write("---")

# Check invoices
st.write("### 📄 Invoices")
try:
    invoices = pd.read_sql_query("SELECT * FROM invoices", conn)
    st.write(f"**Rows:** {len(invoices)}")
    st.dataframe(invoices.head(10), use_container_width=True)
except Exception as e:
    st.error(f"Error: {e}")

conn.close()

st.write("---")
st.write("### 🗑️ Clear Bad Data")
if st.button("🗑️ DELETE ALL HANDSHAKES", type="secondary"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM handshakes")
    conn.commit()
    conn.close()
    st.success("✅ All handshakes deleted!")
    st.rerun()