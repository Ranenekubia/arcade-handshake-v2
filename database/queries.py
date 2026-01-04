# database/queries.py
"""
Database queries for loading and saving data.
"""
import pandas as pd
from datetime import datetime
from .connection import get_db_connection


# ============================================================
# BANK TRANSACTIONS
# ============================================================

def load_bank_transactions(search=None):
    """
    Load all bank transactions.
    
    Args:
        search (str, optional): Filter by description
        
    Returns:
        pd.DataFrame: Bank transactions
    """
    try:
        conn = get_db_connection()
        
        if search:
            query = """
                SELECT * FROM bank_transactions 
                WHERE description LIKE ? 
                ORDER BY date DESC
            """
            df = pd.read_sql_query(query, conn, params=(f"%{search}%",))
        else:
            query = "SELECT * FROM bank_transactions ORDER BY date DESC"
            df = pd.read_sql_query(query, conn)
        
        conn.close()
        return df
        
    except Exception as e:
        print(f"❌ Error loading bank transactions: {e}")
        return pd.DataFrame()


# ============================================================
# INVOICES
# ============================================================

def load_invoices(search=None):
    """
    Load all invoices.
    
    Args:
        search (str, optional): Filter by invoice number or promoter
        
    Returns:
        pd.DataFrame: Invoices
    """
    try:
        conn = get_db_connection()
        
        if search:
            query = """
                SELECT * FROM invoices 
                WHERE invoice_number LIKE ? OR contact_name LIKE ?
                ORDER BY invoice_number
            """
            df = pd.read_sql_query(query, conn, params=(f"%{search}%", f"%{search}%"))
        else:
            query = "SELECT * FROM invoices ORDER BY invoice_number"
            df = pd.read_sql_query(query, conn)
        
        conn.close()
        return df
        
    except Exception as e:
        print(f"❌ Error loading invoices: {e}")
        return pd.DataFrame()


def load_invoice_items(invoice_id):
    """
    Load all line items for a specific invoice.
    
    Args:
        invoice_id (int): Invoice ID
        
    Returns:
        pd.DataFrame: Invoice line items
    """
    try:
        conn = get_db_connection()
        query = """
            SELECT * FROM invoice_items 
            WHERE invoice_id = ?
            ORDER BY item_id
        """
        df = pd.read_sql_query(query, conn, params=(invoice_id,))
        conn.close()
        return df
        
    except Exception as e:
        print(f"❌ Error loading invoice items: {e}")
        return pd.DataFrame()


# ============================================================
# HANDSHAKES
# ============================================================

def load_handshakes():
    """
    Load all handshakes with bank and invoice details.
    
    Returns:
        pd.DataFrame: Handshakes with joined data
    """
    try:
        conn = get_db_connection()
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
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
        
    except Exception as e:
        print(f"❌ Error loading handshakes: {e}")
        return pd.DataFrame()


def check_handshake_exists(bank_id, invoice_id):
    """
    Check if a handshake already exists.
    
    Args:
        bank_id (int): Bank transaction ID
        invoice_id (int): Invoice ID
        
    Returns:
        bool: True if exists
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM handshakes 
            WHERE bank_id = ? AND invoice_id = ?
        """, (bank_id, invoice_id))
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
        
    except Exception as e:
        print(f"❌ Error checking handshake: {e}")
        return False


def create_handshake(bank_id, invoice_id, bank_amount_applied, proxy_amount, note, created_at):
    """
    Create a new handshake.
    
    Args:
        bank_id (int): Bank transaction ID
        invoice_id (int): Invoice ID
        bank_amount_applied (float): Amount from bank
        proxy_amount (float): Proxy adjustment
        note (str): Note/reason
        created_at (str): Timestamp
        
    Returns:
        bool: True if successful
    """
    try:
        # Force correct data types - handle numpy types from pandas
        if hasattr(bank_id, 'item'):  # numpy type
            bank_id = bank_id.item()
        else:
            bank_id = int(bank_id)
            
        if hasattr(invoice_id, 'item'):  # numpy type
            invoice_id = invoice_id.item()
        else:
            invoice_id = int(invoice_id)
            
        if hasattr(bank_amount_applied, 'item'):  # numpy type
            bank_amount_applied = bank_amount_applied.item()
        else:
            bank_amount_applied = float(bank_amount_applied)
            
        if hasattr(proxy_amount, 'item'):  # numpy type
            proxy_amount = proxy_amount.item()
        else:
            proxy_amount = float(proxy_amount)
        
        note = str(note) if note else None
        created_at = str(created_at)
        
        # Verify types
        print(f"🔍 Creating handshake with types:")
        print(f"  bank_id: {bank_id} (type: {type(bank_id).__name__})")
        print(f"  invoice_id: {invoice_id} (type: {type(invoice_id).__name__})")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO handshakes (bank_id, invoice_id, bank_amount_applied, proxy_amount, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (bank_id, invoice_id, bank_amount_applied, proxy_amount, note, created_at))
        conn.commit()
        conn.close()
        
        print(f"✅ Handshake created: bank_id={bank_id}, invoice_id={invoice_id}")
        return True
        
    except Exception as e:
        print(f"❌ Error creating handshake: {e}")
        import traceback
        traceback.print_exc()
        return False

def delete_handshake(handshake_id):
    """
    Delete a handshake.
    
    Args:
        handshake_id (int): Handshake ID to delete
        
    Returns:
        bool: True if successful
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM handshakes WHERE handshake_id = ?", (handshake_id,))
        conn.commit()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error deleting handshake: {e}")
        return False