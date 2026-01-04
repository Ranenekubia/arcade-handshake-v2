# importers/bank_importer.py
"""
Bank transaction importer (HSBC format).
"""
import pandas as pd
from datetime import datetime
from database import get_db_connection


class BankImporter:
    """Imports HSBC bank statement CSVs."""
    
    def __init__(self, uploaded_file):
        """
        Initialize importer.
        
        Args:
            uploaded_file: Streamlit UploadedFile object
        """
        self.uploaded_file = uploaded_file
        self.batch_id = datetime.now().strftime("batch_%Y%m%d_%H%M%S")
        self.errors = []
    
    def import_transactions(self):
        """
        Parse CSV and import bank transactions.
        
        Returns:
            tuple: (success: bool, message: str, row_count: int)
        """
        try:
            # Read CSV
            df = pd.read_csv(self.uploaded_file)
            
            # Parse rows
            rows_to_insert = self._parse_rows(df)
            
            # Check for errors
            if self.errors:
                return False, "\n".join(self.errors), 0
            
            if not rows_to_insert:
                return False, "No valid transactions found in CSV", 0
            
            # Insert to database
            count = self._insert_to_database(rows_to_insert)
            
            return True, f"Imported {count} transactions", count
            
        except Exception as e:
            return False, f"Import error: {str(e)}", 0
    
    def _parse_rows(self, df):
        """
        Parse CSV rows into structured data.
        
        Args:
            df (pd.DataFrame): Raw CSV data
            
        Returns:
            list: Parsed rows ready for insertion
        """
        rows_to_insert = []
        
        # Detect columns (flexible matching)
        date_col = self._find_column(df, ['date', 'transaction date'])
        desc_col = self._find_column(df, ['description', 'narrative'])
        credit_col = self._find_column(df, ['paid in', 'credit'])
        debit_col = self._find_column(df, ['paid out', 'debit'])
        currency_col = self._find_column(df, ['currency', 'ccy'])
        
        # Validate required columns
        if not date_col:
            self.errors.append("❌ Missing required column: Date")
            return []
        if not desc_col:
            self.errors.append("❌ Missing required column: Description")
            return []
        
        # Process each row
        for idx, row in df.iterrows():
            row_num = idx + 2  # +2 for header and 1-indexed
            
            # Parse date
            date_val = str(row[date_col]).strip()
            if not date_val or date_val == 'nan':
                continue  # Skip empty rows
            
            # Parse description
            desc_val = str(row[desc_col]).strip()
            if not desc_val or desc_val == 'nan':
                self.errors.append(f"Row {row_num}: Empty description")
                continue
            
            # Calculate amount (credit - debit)
            credit = 0
            debit = 0
            
            if credit_col and credit_col in row and pd.notna(row[credit_col]):
                try:
                    credit = float(row[credit_col])
                except:
                    credit = 0
            
            if debit_col and debit_col in row and pd.notna(row[debit_col]):
                try:
                    debit = float(row[debit_col])
                except:
                    debit = 0
            
            amount = credit - debit
            
            # Skip zero amounts
            if abs(amount) < 0.01:
                continue
            
            # Parse currency
            currency = "GBP"  # Default
            if currency_col and currency_col in row and pd.notna(row[currency_col]):
                currency_val = str(row[currency_col]).strip().upper()
                if currency_val in ['GBP', 'EUR', 'USD']:
                    currency = currency_val
            
            # Add to insert list
            rows_to_insert.append({
                'date': date_val,
                'description': desc_val,
                'amount': amount,
                'currency': currency
            })
        
        return rows_to_insert
    
    def _find_column(self, df, possible_names):
        """
        Find column by matching against possible names (case-insensitive).
        
        Args:
            df (pd.DataFrame): Dataframe to search
            possible_names (list): List of possible column names
            
        Returns:
            str or None: Matched column name or None
        """
        for col in df.columns:
            col_lower = col.lower().strip()
            for name in possible_names:
                if name.lower() in col_lower:
                    return col
        return None
    
    def _insert_to_database(self, rows):
        """
        Insert parsed rows into database.
        
        Args:
            rows (list): Parsed rows
            
        Returns:
            int: Number of rows inserted
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            for row in rows:
                cursor.execute("""
                    INSERT INTO bank_transactions (date, description, amount, currency)
                    VALUES (?, ?, ?, ?)
                """, (row['date'], row['description'], row['amount'], row['currency']))
            
            conn.commit()
            conn.close()
            
            return len(rows)
            
        except Exception as e:
            print(f"❌ Database insert error: {e}")
            raise