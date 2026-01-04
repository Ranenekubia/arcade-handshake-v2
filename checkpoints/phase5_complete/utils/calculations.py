# utils/calculations.py
"""
Reconciliation calculation utilities.
"""
from config import AMOUNT_TOLERANCE


def calculate_status(applied_amount, total_amount):
    """
    Calculate payment status for an invoice.
    
    Args:
        applied_amount (float): Total applied to invoice
        total_amount (float): Invoice total
        
    Returns:
        str: UNPAID, PART PAID, PAID, or OVERPAID
    """
    if abs(applied_amount) < AMOUNT_TOLERANCE:
        return "UNPAID"
    elif applied_amount + AMOUNT_TOLERANCE < total_amount:
        return "PART PAID"
    elif abs(applied_amount - total_amount) <= AMOUNT_TOLERANCE:
        return "PAID"
    else:
        return "OVERPAID"


def calculate_reconciliation_summary(invoice_df, handshake_df):
    """
    Calculate full reconciliation summary.
    
    Args:
        invoice_df (pd.DataFrame): All invoices
        handshake_df (pd.DataFrame): All handshakes
        
    Returns:
        pd.DataFrame: Summary with status per invoice
    """
    import pandas as pd
    
    if len(invoice_df) == 0:
        return pd.DataFrame()
    
    summary = invoice_df.copy()
    
    # Add calculated columns
    summary['banked_amount'] = 0.0
    summary['proxy_amount'] = 0.0
    
    # Sum handshakes per invoice
    if len(handshake_df) > 0:
        for invoice_id in summary['invoice_id']:
            matches = handshake_df[handshake_df['invoice_id'] == invoice_id]
            if len(matches) > 0:
                summary.loc[summary['invoice_id'] == invoice_id, 'banked_amount'] = matches['bank_amount_applied'].sum()
                summary.loc[summary['invoice_id'] == invoice_id, 'proxy_amount'] = matches['proxy_amount'].sum()
    
    summary['applied_amount'] = summary['banked_amount'] + summary['proxy_amount']
    summary['balance'] = summary['total_gross'] - summary['applied_amount']
    summary['status'] = summary.apply(
        lambda row: calculate_status(row['applied_amount'], row['total_gross']),
        axis=1
    )
    
    return summary