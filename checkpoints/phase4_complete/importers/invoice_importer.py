# importers/invoice_importer.py
"""
Invoice importer with line items (long format).
"""
import pandas as pd
from datetime import datetime
from database import get_db_connection


class InvoiceImporter:
    """Imports invoice CSVs with line items."""
    
    def __init__(self, uploaded_file):
        """
        Initialize importer.
        
        Args:
            uploaded_file: Streamlit UploadedFile object
        """
        self.uploaded_file = uploaded_file
        self.batch_id = datetime.now().strftime("batch_%Y%m%d_%H%M%S")
        self.errors = []
    
    def import_invoices(self):
        """
        Parse CSV and import invoices with line items.
        
        Returns:
            tuple: (success: bool, message: str, invoice_count: int)
        """
        try:
            # Read CSV
            df = pd.read_csv(self.uploaded_file)
            
            # Group by invoice number
            grouped = self._group_by_invoice(df)
            
            if self.errors:
                return False, "\n".join(self.errors), 0
            
            if not grouped:
                return False, "No valid invoices found in CSV", 0
            
            # Insert invoices and line items
            invoice_count, item_count = self._insert_to_database(grouped)
            
            return True, f"Imported {invoice_count} invoices with {item_count} line items", invoice_count
            
        except Exception as e:
            return False, f"Import error: {str(e)}", 0
    
    def _group_by_invoice(self, df):
        """
        Group rows by invoice number and parse.
        
        Args:
            df (pd.DataFrame): Raw CSV data
            
        Returns:
            list: List of invoice dictionaries with line items
        """
        # Detect columns
        inv_num_col = self._find_column(df, ['invoice number', 'invoice', 'inv'])
        contract_col = self._find_column(df, ['contract number', 'booking id'])
        from_entity_col = self._find_column(df, ['from entity'])
        pay_to_col = self._find_column(df, ['payment bank details', 'pay to'])
        contact_col = self._find_column(df, ['contact', 'promoter', 'client'])
        reference_col = self._find_column(df, ['reference', 'event', 'description'])
        currency_col = self._find_column(df, ['currency', 'ccy'])
        account_code_col = self._find_column(df, ['accountcode', 'account code', 'item type', 'account_code'])
        net_col = self._find_column(df, ['net amount', 'net'])
        vat_col = self._find_column(df, ['vat amount', 'vat'])
        gross_col = self._find_column(df, ['gross amount', 'gross', 'total'])
        invoice_date_col = self._find_column(df, ['invoice date'])
        show_date_col = self._find_column(df, ['show date', 'event date'])
        
        # Validate required columns
        if not inv_num_col:
            self.errors.append("❌ Missing required column: Invoice Number")
            return []
        if not account_code_col:
            self.errors.append("❌ Missing required column: Account Code")
            return []
        if not gross_col:
            self.errors.append("❌ Missing required column: Gross Amount")
            return []
        
        # Group by invoice number
        invoices = {}
        
        for idx, row in df.iterrows():
            row_num = idx + 2
            
            # Get invoice number
            inv_num = str(row[inv_num_col]).strip()
            if not inv_num or inv_num == 'nan':
                continue
            
            # Initialize invoice if first time seeing it
            if inv_num not in invoices:
                invoices[inv_num] = {
                    'invoice_number': inv_num,
                    'contract_number': self._get_value(row, contract_col),
                    'from_entity': self._get_value(row, from_entity_col),
                    'payment_bank_details': self._get_value(row, pay_to_col),
                    'contact_name': self._get_value(row, contact_col),
                    'reference': self._get_value(row, reference_col),
                    'currency': self._get_value(row, currency_col, default='GBP').upper(),
                    'invoice_date': self._get_value(row, invoice_date_col),
                    'show_date': self._get_value(row, show_date_col),
                    'line_items': []
                }
            
            # Parse line item
            account_code = self._get_value(row, account_code_col)
            if not account_code:
                self.errors.append(f"Row {row_num}: Missing account code")
                continue
            
            # Parse amounts
            try:
                gross = float(row[gross_col]) if pd.notna(row[gross_col]) else 0
            except:
                self.errors.append(f"Row {row_num}: Invalid gross amount")
                continue
            
            net = None
            vat = None
            
            if net_col and pd.notna(row.get(net_col)):
                try:
                    net = float(row[net_col])
                except:
                    pass
            
            if vat_col and pd.notna(row.get(vat_col)):
                try:
                    vat = float(row[vat_col])
                except:
                    pass
            
            # Add line item
            invoices[inv_num]['line_items'].append({
                'account_code': account_code,
                'net': net,
                'vat': vat,
                'gross': gross
            })
        
        # Calculate totals for each invoice
        invoice_list = []
        for inv_num, invoice in invoices.items():
            if not invoice['line_items']:
                continue
            
            invoice['total_gross'] = sum(item['gross'] for item in invoice['line_items'])
            invoice['total_net'] = sum(item['net'] for item in invoice['line_items'] if item['net'] is not None)
            invoice['total_vat'] = sum(item['vat'] for item in invoice['line_items'] if item['vat'] is not None)
            
            invoice_list.append(invoice)
        
        return invoice_list
    
    def _find_column(self, df, possible_names):
        """Find column by name (case-insensitive)."""
        for col in df.columns:
            col_lower = col.lower().strip()
            for name in possible_names:
                if name.lower() in col_lower:
                    return col
        return None
    
    def _get_value(self, row, col_name, default=None):
        """Safely get value from row."""
        if col_name and col_name in row and pd.notna(row[col_name]):
            val = str(row[col_name]).strip()
            if val and val != 'nan':
                return val
        return default
    
    def _insert_to_database(self, invoices):
        """
        Insert invoices and line items to database.
        
        Args:
            invoices (list): List of invoice dictionaries
            
        Returns:
            tuple: (invoice_count, item_count)
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            invoice_count = 0
            item_count = 0
            
            for invoice in invoices:
                # Insert invoice header
                cursor.execute("""
                    INSERT INTO invoices (
                        invoice_number, contract_number, from_entity, payment_bank_details,
                        contact_name, reference, currency, total_net, total_vat, total_gross,
                        invoice_date, show_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    invoice['invoice_number'],
                    invoice['contract_number'],
                    invoice['from_entity'],
                    invoice['payment_bank_details'],
                    invoice['contact_name'],
                    invoice['reference'],
                    invoice['currency'],
                    invoice['total_net'] if invoice['total_net'] else None,
                    invoice['total_vat'] if invoice['total_vat'] else None,
                    invoice['total_gross'],
                    invoice['invoice_date'],
                    invoice['show_date']
                ))
                
                invoice_id = cursor.lastrowid
                invoice_count += 1
                
                # Insert line items
                for item in invoice['line_items']:
                    cursor.execute("""
                        INSERT INTO invoice_items (invoice_id, account_code, net, vat, gross)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        invoice_id,
                        item['account_code'],
                        item['net'],
                        item['vat'],
                        item['gross']
                    ))
                    item_count += 1
            
            conn.commit()
            conn.close()
            
            return invoice_count, item_count
            
        except Exception as e:
            print(f"❌ Database insert error: {e}")
            raise