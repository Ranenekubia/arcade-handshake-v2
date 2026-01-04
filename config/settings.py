# config/settings.py
"""
Application configuration and constants.
"""

# Database
DB_PATH = "handshake.db"

# Business rules
ALLOWED_CURRENCIES = ["GBP", "EUR", "USD"]
AMOUNT_TOLERANCE = 0.01

# Invoice line item types (Account Codes)
ACCOUNT_CODES = [
    "Booking Fee",
    "Artist Fee",
    "Production",
    "Buyouts",
    "Withholding Tax",
    "Work Permits"
]

# Entities
FROM_ENTITIES = [
    "Arcade Talent Agency Ltd",
    "SHUBOSTAR Ltd",
    "Kerri Chandler Management"
]

# Payment destinations
PAYMENT_DESTINATIONS = [
    "Arcade Account",
    "Direct to Artist"
]

# UI Configuration
PAGE_TITLE = "Arcade Handshake V2"
PAGE_ICON = "💰"
LAYOUT = "wide"