# database/__init__.py
"""Database package - exports connection and schema functions."""
from .connection import get_db_connection
from .schema import init_db, get_table_info

__all__ = ['get_db_connection', 'init_db', 'get_table_info']