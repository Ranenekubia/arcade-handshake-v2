# database/connection.py
"""
Database connection utilities.
"""
import sqlite3
from config import DB_PATH


def get_db_connection():
    """
    Get SQLite database connection.
    
    Returns:
        sqlite3.Connection: Database connection with row_factory
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # Return dict-like rows
        return conn
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        raise