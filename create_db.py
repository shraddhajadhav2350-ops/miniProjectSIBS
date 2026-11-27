import sqlite3

# Connects to (or creates) the inventory.db file in your folder
conn = sqlite3.connect("inventory.db")
cursor = conn.cursor()

# 1. Users Table
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT DEFAULT 'staff' NOT NULL
)
''')

# 2. Products Table
cursor.execute('''
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    sub_style TEXT NOT NULL,
    colors TEXT NOT NULL,
    sizes TEXT NOT NULL,
    price REAL NOT NULL,
    quantity INTEGER NOT NULL,
    image_url TEXT NOT NULL,
    total_sold INTEGER DEFAULT 0 NOT NULL
)
''')

# 3. Receipts Table
cursor.execute('''
CREATE TABLE IF NOT EXISTS receipts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT,
    customer_phone TEXT,
    items_summary TEXT,
    subtotal REAL,
    cgst REAL,
    sgst REAL,
    grand_total REAL,
    created_at TEXT
)
''')

conn.commit()
conn.close()

print("inventory.db has been created successfully!")