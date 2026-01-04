# test_phase5.py
from database import init_db, load_invoices, load_handshakes, create_handshake
from utils import calculate_reconciliation_summary
from datetime import datetime

init_db()

invs = load_invoices()
print(f'Invoices: {len(invs)}')

if len(invs) > 0:
    # Create a test handshake: bank #1 -> invoice #1, £2000
    create_handshake(1, 1, 2000.0, 0.0, 'Test match', datetime.now().isoformat())
    
    hs = load_handshakes()
    print(f'Handshakes: {len(hs)}')
    
    summary = calculate_reconciliation_summary(invs, hs)
    print('\nReconciliation Summary:')
    print(summary[['invoice_number', 'total_gross', 'banked_amount', 'applied_amount', 'balance', 'status']].to_string())
else:
    print('No invoices found. Run invoice import first.')