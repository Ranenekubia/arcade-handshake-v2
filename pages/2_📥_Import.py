# pages/2_📥_Import.py
"""
Import Data - Upload bank statements and invoices
"""
import streamlit as st
from database import init_db, load_bank_transactions, load_invoices
from importers import BankImporter, InvoiceImporter

st.set_page_config(page_title="Import Data", page_icon="📥", layout="wide")

# Initialize
init_db()

st.title("📥 Import Data")
st.caption("Upload your bank statements and invoices")

# Upload Bank Statement
st.write("### 💳 Upload Bank Statement")
st.write("Upload your HSBC bank statement as a CSV file")

with st.expander("ℹ️ Expected Format", expanded=False):
    st.code("""
Date,Type,Description,Paid Out,Paid In,Currency
2025-07-18,CR,F&B OPERATING ACC ATA INV-16496,,6500,GBP
2025-10-03,,St Martins Place,800,,GBP
2025-11-27,CR,Payment for ARC/I25-000002 - Booking Fee,,2000,GBP
    """, language="csv")
    st.caption("⚠️ Make sure to add the 'Currency' column (GBP/EUR/USD) before importing!")

bank_file = st.file_uploader(
    "Choose bank CSV file",
    type=['csv'],
    key="bank_upload",
    help="Upload your HSBC bank statement"
)

if bank_file is not None:
    if st.button("🚀 Import Bank Transactions", type="primary", use_container_width=True):
        with st.spinner("Importing bank transactions..."):
            try:
                # Create importer with uploaded file
                class FakeUpload:
                    def __init__(self, file_obj):
                        self.file = file_obj
                        self.name = file_obj.name
                    def read(self, *args, **kwargs):
                        return self.file.read(*args, **kwargs)
                    def seek(self, *args, **kwargs):
                        return self.file.seek(*args, **kwargs)
                    def getvalue(self):
                        return self.file.getvalue()
                
                fake_upload = FakeUpload(bank_file)
                importer = BankImporter(fake_upload)
                success, message, count = importer.import_transactions()
                
                if success:
                    st.success(f"✅ {message}")
                    st.info(f"📊 Imported {count} transactions")
                    st.balloons()
                else:
                    st.error(f"❌ {message}")
            except Exception as e:
                st.error(f"❌ Import error: {str(e)}")

st.write("---")

# Upload Invoice CSV
st.write("### 📄 Upload Invoices")
st.write("Upload your invoice export as a CSV file (long format - multiple rows per invoice)")

with st.expander("ℹ️ Expected Format", expanded=False):
    st.code("""
InvoiceNumber,Contract Number,From Entity,AccountCode,Net Amount,VAT Amount,Gross Amount,Payment Bank Details,Currency
ARC/I25-000002,BKG-2025-001,Arcade Talent Agency Ltd,Booking Fee,2000,0,2000,Arcade Account,GBP
ARC/I25-000003,BKG-2025-002,Arcade Talent Agency Ltd,Artist Fee,4000,0,4000,Arcade Account,GBP
    """, language="csv")
    st.caption("⚠️ Make sure to add the 'Currency' column before importing!")
    st.caption("📝 Multiple rows with same InvoiceNumber will be grouped together")

invoice_file = st.file_uploader(
    "Choose invoice CSV file",
    type=['csv'],
    key="invoice_upload",
    help="Upload your invoice export"
)

if invoice_file is not None:
    if st.button("🚀 Import Invoices", type="primary", use_container_width=True):
        with st.spinner("Importing invoices..."):
            try:
                class FakeUpload:
                    def __init__(self, file_obj):
                        self.file = file_obj
                        self.name = file_obj.name
                    def read(self, *args, **kwargs):
                        return self.file.read(*args, **kwargs)
                    def seek(self, *args, **kwargs):
                        return self.file.seek(*args, **kwargs)
                    def getvalue(self):
                        return self.file.getvalue()
                
                fake_upload = FakeUpload(invoice_file)
                importer = InvoiceImporter(fake_upload)
                success, message, count = importer.import_invoices()
                
                if success:
                    st.success(f"✅ {message}")
                    st.info(f"📊 Imported {count} invoices with line items")
                    st.balloons()
                else:
                    st.error(f"❌ {message}")
            except Exception as e:
                st.error(f"❌ Import error: {str(e)}")

st.write("---")

# Import History
st.write("### 📋 Import History")

bank_df = load_bank_transactions()
invoice_df = load_invoices()

col1, col2 = st.columns(2)

with col1:
    st.metric(
        label="💳 Bank Transactions",
        value=len(bank_df),
        help="Total bank transactions in database"
    )
    if len(bank_df) > 0:
        # Show available columns
        st.dataframe(
            bank_df.head(5),
            use_container_width=True,
            hide_index=True
        )

with col2:
    st.metric(
        label="📄 Invoices",
        value=len(invoice_df),
        help="Total invoices in database"
    )
    if len(invoice_df) > 0:
        # Show available columns
        st.dataframe(
            invoice_df.head(5),
            use_container_width=True,
            hide_index=True
        )

# Clear Data Option
st.write("---")
st.write("### 🗑️ Data Management")

st.warning("⚠️ These actions cannot be undone!")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🗑️ Clear Bank Data", type="secondary", use_container_width=True):
        if st.session_state.get('confirm_clear_bank', False):
            import sqlite3
            from config import DB_PATH
            conn = sqlite3.connect(DB_PATH)
            conn.execute("DELETE FROM bank_transactions")
            conn.commit()
            conn.close()
            st.success("✅ Bank transactions cleared!")
            st.session_state['confirm_clear_bank'] = False
            st.rerun()
        else:
            st.session_state['confirm_clear_bank'] = True
            st.warning("⚠️ Click again to confirm")

with col2:
    if st.button("🗑️ Clear Invoice Data", type="secondary", use_container_width=True):
        if st.session_state.get('confirm_clear_invoices', False):
            import sqlite3
            from config import DB_PATH
            conn = sqlite3.connect(DB_PATH)
            conn.execute("DELETE FROM invoice_items")
            conn.execute("DELETE FROM invoices")
            conn.commit()
            conn.close()
            st.success("✅ Invoices cleared!")
            st.session_state['confirm_clear_invoices'] = False
            st.rerun()
        else:
            st.session_state['confirm_clear_invoices'] = True
            st.warning("⚠️ Click again to confirm")

with col3:
    if st.button("🗑️ Clear ALL Data", type="secondary", use_container_width=True):
        if st.session_state.get('confirm_clear_all', False):
            import sqlite3
            from config import DB_PATH
            conn = sqlite3.connect(DB_PATH)
            conn.execute("DELETE FROM handshakes")
            conn.execute("DELETE FROM invoice_items")
            conn.execute("DELETE FROM invoices")
            conn.execute("DELETE FROM bank_transactions")
            conn.commit()
            conn.close()
            st.success("✅ All data cleared!")
            st.session_state['confirm_clear_all'] = False
            st.rerun()
        else:
            st.session_state['confirm_clear_all'] = True
            st.warning("⚠️ Click again to confirm")