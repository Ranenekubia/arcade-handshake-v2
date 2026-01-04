# database/schema.py
"""
Database schema - all table definitions.
"""
from .connection import get_db_connection


def init_db():
    """
    Create all tables if they don't exist.
    Safe to call multiple times.
    
    Returns:
        bool: True if successful
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Table 1: Bank Transactions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bank_transactions (
                bank_id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT NOT NULL
            )
        """)
        
        # Table 2: Invoices (Header)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT NOT NULL,
                contract_number TEXT,
                from_entity TEXT,
                payment_bank_details TEXT,
                contact_name TEXT,
                reference TEXT,
                currency TEXT NOT NULL,
                total_net REAL,
                total_vat REAL,
                total_gross REAL NOT NULL,
                invoice_date TEXT,
                show_date TEXT
            )
        """)
        
        # Table 3: Invoice Line Items
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoice_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                account_code TEXT NOT NULL,
                description TEXT,
                net REAL,
                vat REAL,
                gross REAL,
                FOREIGN KEY(invoice_id) REFERENCES invoices(invoice_id)
            )
        """)
        
        # Table 4: Handshakes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS handshakes (
                handshake_id INTEGER PRIMARY KEY AUTOINCREMENT,
                bank_id INTEGER NOT NULL,
                invoice_id INTEGER NOT NULL,
                bank_amount_applied REAL NOT NULL,
                proxy_amount REAL DEFAULT 0,
                note TEXT,
                created_at TEXT,
                FOREIGN KEY(bank_id) REFERENCES bank_transactions(bank_id),
                FOREIGN KEY(invoice_id) REFERENCES invoices(invoice_id)
            )
        """)
        
        # Indexes for performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice_id ON invoice_items(invoice_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_handshakes_bank_id ON handshakes(bank_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_handshakes_invoice_id ON handshakes(invoice_id)")
        
        conn.commit()
        conn.close()
        
        print("✅ Database initialized successfully")
        return True
        
    except Exception as e:
        print(f"❌ Database initialization error: {e}")
        return False


def get_table_info():
    """
    Get information about all tables (for debugging).
    
    Returns:
        dict: Table names and their column info
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = [row[0] for row in cursor.fetchall()]
        
        table_info = {}
        for table in tables:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = cursor.fetchall()
            table_info[table] = columns
        
        conn.close()
        return table_info
        
    except Exception as e:
        print(f"❌ Error getting table info: {e}")
        return {}