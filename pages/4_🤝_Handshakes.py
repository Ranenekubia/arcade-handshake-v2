# pages/4_🤝_Handshakes.py
"""
View and manage handshakes
"""
import streamlit as st
from database import init_db, load_handshakes, delete_handshake

st.set_page_config(page_title="Handshakes", page_icon="🤝", layout="wide")

# Initialize
init_db()

st.title("🤝 Handshakes")
st.caption("View and manage all matches")

# Load handshakes
handshake_df = load_handshakes()

if len(handshake_df) == 0:
    st.info("📭 No handshakes created yet")
    if st.button("🔗 Go to Match Page"):
        st.switch_page("pages/3_🔗_Match.py")
    st.stop()

# Search and filter
st.write("### 🔍 Search & Filter")
col1, col2 = st.columns([3, 1])

with col1:
    search = st.text_input(
        "Search handshakes",
        placeholder="Search by invoice number, description, note...",
        label_visibility="collapsed"
    )

with col2:
    filter_option = st.selectbox(
        "Filter by",
        ["All", "With Proxy", "No Proxy", "With Notes"],
        label_visibility="collapsed"
    )

# Apply filters
filtered_df = handshake_df.copy()

if search:
    filtered_df = filtered_df[
        (filtered_df['invoice_number'].str.contains(search, case=False, na=False)) |
        (filtered_df['bank_desc'].str.contains(search, case=False, na=False)) |
        (filtered_df['note'].fillna('').str.contains(search, case=False, na=False))
    ]

if filter_option == "With Proxy":
    filtered_df = filtered_df[filtered_df['proxy_amount'] != 0]
elif filter_option == "No Proxy":
    filtered_df = filtered_df[filtered_df['proxy_amount'] == 0]
elif filter_option == "With Notes":
    filtered_df = filtered_df[filtered_df['note'].notna() & (filtered_df['note'] != '')]

st.write("---")

# Display handshakes
st.write(f"### 📋 Handshakes ({len(filtered_df)})")

if len(filtered_df) == 0:
    st.info("No handshakes match your filters")
else:
    for idx, row in filtered_df.iterrows():
        with st.container():
            col1, col2 = st.columns([10, 1])
            
            with col1:
                # Header
                st.write(f"**#{row['handshake_id']}** | Bank #{row['bank_id']} → Invoice {row['invoice_number']}")
                
                # Details
                col_a, col_b, col_c = st.columns(3)
                
                with col_a:
                    st.caption(f"💳 Bank: {row['bank_currency']} {row['bank_amount_applied']:,.2f}")
                    st.caption(f"📄 Invoice: {row['invoice_currency']} {row['invoice_total']:,.2f}")
                
                with col_b:
                    if row['proxy_amount'] != 0:
                        st.caption(f"🔧 Proxy: {row['proxy_amount']:,.2f}")
                    applied = row['bank_amount_applied'] + row['proxy_amount']
                    st.caption(f"✅ Applied: {row['bank_currency']} {applied:,.2f}")
                
                with col_c:
                    st.caption(f"📅 Created: {row['created_at']}")
                    if row['note']:
                        st.caption(f"📝 Note: {row['note']}")
            
            with col2:
                # Delete button
                if st.button("🗑️", key=f"delete_{row['handshake_id']}", help="Delete this handshake"):
                    try:
                        delete_handshake(row['handshake_id'])
                        st.success("Deleted!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
            
            st.write("---")

# Summary stats
st.write("### 📊 Summary")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Handshakes", len(handshake_df))

with col2:
    with_proxy = len(handshake_df[handshake_df['proxy_amount'] != 0])
    st.metric("With Proxy", with_proxy)

with col3:
    total_banked = handshake_df['bank_amount_applied'].sum()
    st.metric("Total Banked", f"£{total_banked:,.2f}")

with col4:
    total_proxy = handshake_df['proxy_amount'].sum()
    st.metric("Total Proxy", f"£{total_proxy:,.2f}")