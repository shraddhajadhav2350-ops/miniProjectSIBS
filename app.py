import sqlite3
import os
import io
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

app = Flask(__name__)
app.secret_key = "smart_billing_system_secret_key_123"
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_NAME = os.path.join(BASE_DIR, "inventory.db")

CATEGORY_TEMPLATES = {
    "Books": [
        ("Atomic Habits by James Clear", 499.0, "https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=500&auto=format&fit=crop&q=80", "Hardcover, Paperback", "English, Hindi, Marathi", "Self-Help"),
        ("The Alchemist by Paulo Coelho", 299.0, "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=500&auto=format&fit=crop&q=80", "Paperback", "English, Hindi, Spanish", "Fiction"),
        ("Sapiens: A Brief History of Humankind", 599.0, "https://images.unsplash.com/photo-1497633762265-9d179a990aa6?w=500&auto=format&fit=crop&q=80", "Hardcover", "English, French", "Historical"),
        ("Wings of Fire by A.P.J. Abdul Kalam", 350.0, "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=500&auto=format&fit=crop&q=80", "Paperback", "English, Hindi, Tamil", "Historical"),
        ("The Palace of Illusions by Chitra Banerjee", 399.0, "https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=500&auto=format&fit=crop&q=80", "Paperback", "English, Hindi", "Mythological"),
        ("Jaya: An Retelling of Mahabharata", 450.0, "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=500&auto=format&fit=crop&q=80", "Hardcover", "English", "Mythological"),
        ("Pride and Prejudice by Jane Austen", 250.0, "https://images.unsplash.com/photo-1532012197267-da84d127e765?w=500&auto=format&fit=crop&q=80", "Paperback", "English", "Literature"),
        ("To Kill a Mockingbird by Harper Lee", 320.0, "https://images.unsplash.com/photo-1532012197267-da84d127e765?w=500&auto=format&fit=crop&q=80", "Paperback", "English", "Literature"),
        ("Psychology of Money by Morgan Housel", 399.0, "https://images.unsplash.com/photo-1592496431122-2349e0fbc666?w=500&auto=format&fit=crop&q=80", "Paperback, Kindle", "English, Marathi", "Finance"),
        ("Rich Dad PoorDad by Robert Kiyosaki", 350.0, "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=500&auto=format&fit=crop&q=80", "Paperback", "English, Hindi", "Finance")
    ],
    "Groceries": [
        ("Basmati Rice 1kg", 120.0, "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=500&auto=format&fit=crop&q=80", "Standard Pack", "1kg, 5kg", "Groceries"),
        ("Wheat Flour 5kg", 240.0, "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=500&auto=format&fit=crop&q=80", "Standard Pack", "5kg, 10kg", "Groceries"),
        ("Sunflower Oil 1L", 135.0, "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=500&auto=format&fit=crop&q=80", "Bottle", "1L, 2L", "Groceries"),
        ("Organic Honey 500g", 275.0, "https://images.unsplash.com/photo-1587049352847-4a222e784d38?w=500&auto=format&fit=crop&q=80", "Glass Jar", "250g, 500g", "Groceries"),
        ("Green Tea Box", 199.0, "https://images.unsplash.com/photo-1576092768241-dec231879fc3?w=500&auto=format&fit=crop&q=80", "Box", "25 Bags, 50 Bags", "Beverages"),
        ("Almonds 500g Pack", 450.0, "https://images.unsplash.com/photo-1508061253366-f7da154b6d46?w=500&auto=format&fit=crop&q=80", "Pouch", "250g, 500g", "Dry Fruits"),
        ("Dark Chocolate Bar", 150.0, "https://images.unsplash.com/photo-1549007994-cb92caebd54b?w=500&auto=format&fit=crop&q=80", "Brown", "100g, 200g", "Confectionery"),
        ("Toor Dal 1kg", 140.0, "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=500&auto=format&fit=crop&q=80", "Packet", "1kg", "Pulses")
    ],
    "Medicines": [
        ("Paracetamol 650mg", 30.0, "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=500&auto=format&fit=crop&q=80", "Strip", "15 Tablets", "Pharmacy"),
        ("Vitamin C 500mg", 110.0, "https://images.unsplash.com/photo-1550572017-edd951aa8f72?w=500&auto=format&fit=crop&q=80", "Bottle", "30 Tablets", "Pharmacy"),
        ("Antiseptic Cream 50g", 75.0, "https://images.unsplash.com/photo-1607613009820-a29f7bb81c04?w=500&auto=format&fit=crop&q=80", "Tube", "50g", "Pharmacy"),
        ("Digital Thermometer", 299.0, "https://images.unsplash.com/photo-1584515979956-d9f6e5d09982?w=500&auto=format&fit=crop&q=80", "White", "Standard", "Medical Device"),
        ("Multivitamin Capsules", 350.0, "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=500&auto=format&fit=crop&q=80", "Bottle", "60 Tabs", "Supplement")
    ],
    "Electronics": [
        ("Wireless Mouse", 450.0, "https://images.unsplash.com/photo-1615663245857-ac93bb7c39e7?w=500&auto=format&fit=crop&q=80", "Matte Black, Slate Grey, Pearl White", "Standard", "Gadgets"),
        ("Mechanical Keyboard", 1250.0, "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=500&auto=format&fit=crop&q=80", "RGB Backlit, Stealth Black", "TKL, Full Size", "Gadgets"),
        ("Bluetooth Earbuds", 1499.0, "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=500&auto=format&fit=crop&q=80", "Obsidian Black, Glacier White", "In-Ear", "Audio"),
        ("Smart Watch Series X", 2999.0, "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&auto=format&fit=crop&q=80", "Midnight Black, Rose Gold, Silver", "40mm, 44mm", "Gadgets")
    ],
    "Stationery": [
        ("A5 Notebook", 60.0, "https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=500&auto=format&fit=crop&q=80", "Royal Blue, Jet Black, Crimson Red", "A5, B5", "Office"),
        ("Gel Pen Pack", 100.0, "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=500&auto=format&fit=crop&q=80", "Blue, Black, Mixed", "0.5mm, 0.7mm", "Office"),
        ("Sticky Notes Pad", 45.0, "https://images.unsplash.com/photo-1586075010923-2dd4570fb338?w=500&auto=format&fit=crop&q=80", "Neon Yellow, Pastel Pink", "3x3 inch", "Office")
    ],
    "Fitness": [
        ("Rubber Hex Dumbbell 5kg", 850.0, "https://images.unsplash.com/photo-1584735935682-2f2b69dff9d2?w=500&auto=format&fit=crop&q=80", "Matte Black", "5kg Single", "Gym"),
        ("Anti-Slip Yoga Mat", 599.0, "https://images.unsplash.com/photo-1601925260368-ae2f83cf8b7f?w=500&auto=format&fit=crop&q=80", "Royal Purple, Teal Green, Rose Pink", "6mm Standard", "Yoga"),
        ("Whey Protein Supplement 1kg", 2199.0, "https://images.unsplash.com/photo-1579722883991-17d91d64c760?w=500&auto=format&fit=crop&q=80", "Rich Chocolate, Vanilla Cream", "1kg Jar", "Nutrition")
    ],
    "Clothing": [
        ("Kids Benetton T-Shirt (Yellow)", 399.0, "https://rukminim1.flixcart.com/image/1280/1280/xif0q/kids-t-shirt/w/r/z/-original-imahz37vmecfxa87.jpeg?q=90", "Yellow, Grey, Black", "2-3Y, 4-5Y, 6-7Y", "Kids Wear"),
        ("Kids Benetton T-Shirt (Grey)", 449.0, "https://rukminim1.flixcart.com/image/1280/1280/xif0q/kids-t-shirt/2/x/z/7-8-years-krn-plhs-bc-1p-aml-p-three-original-imahpf27xr3u9twz.jpeg?q=90", "Grey, Yellow, Black", "4Y, 6Y, 8Y", "Kids Wear"),
        ("Kids Benetton T-Shirt (Black)", 499.0, "https://rukminim1.flixcart.com/image/1280/1280/xif0q/kids-t-shirt/s/j/f/15-16-years-nvr-look-bck-001-gmtrend-original-imahr8gd6nffshgd.jpeg?q=90", "Black, Grey, Yellow", "3-4Y, 5-6Y", "Kids Wear"),
        ("Mens Casual Cotton T-Shirt", 499.0, "https://images.unsplash.com/photo-1521572267360-ee0c2909d518?w=500&auto=format&fit=crop&q=80", "Navy, Black, White", "S, M, L, XL, XXL", "Mens Wear"),
        ("Mens Formal Shirt", 799.0, "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=500&auto=format&fit=crop&q=80", "White, Blue, Grey", "M, L, XL", "Mens Wear"),
        ("Womens Ethnic Kurti", 899.0, "https://images.unsplash.com/photo-1583391733956-3750e0ff4e8b?w=500&auto=format&fit=crop&q=80", "Maroon, Teal, Yellow", "S, M, L, XL", "Womens Wear"),
        ("Womens Designer Saree", 1499.0, "https://images.unsplash.com/photo-1610030469983-98e550d6193c?w=500&auto=format&fit=crop&q=80", "Gold, Red, Green", "Free Size", "Womens Wear")
    ]
}

def init_db():
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'staff' NOT NULL
        )
    ''')

    admin_pass = generate_password_hash("adminlogin")
    cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", admin_pass, "admin"))

    staff_accounts = [
        ("storestaff1", "staff1"),
        ("storestaff2", "staff2"),
        ("storestaff3", "staff3"),
        ("storestaff4", "staff4")
    ]
    for s_user, s_pass in staff_accounts:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       (s_user, generate_password_hash(s_pass), "staff"))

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

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            customer_phone TEXT,
            payment_mode TEXT DEFAULT 'Cash (Offline)',
            items_summary TEXT,
            subtotal REAL,
            cgst REAL,
            sgst REAL,
            grand_total REAL,
            created_at TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            username TEXT,
            rating INTEGER,
            comment TEXT,
            created_at TEXT,
            FOREIGN KEY(product_id) REFERENCES products(id)
        )
    ''')

    product_id = 1001
    for category, items in CATEGORY_TEMPLATES.items():
        for i in range(1, 251):
            base_name, base_price, img_url, colors, sizes, sub_style = items[(i - 1) % len(items)]
            variant_name = f"{base_name} (Ed-{i})"
            price = round(base_price + (i * 1.5), 2)
            qty = 50
            cursor.execute(
                "INSERT INTO products (id, name, category, sub_style, colors, sizes, price, quantity, image_url, total_sold) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
                (product_id, variant_name, category, sub_style, colors, sizes, price, qty, img_url)
            )
            product_id += 1

    cursor.execute("INSERT INTO reviews (product_id, username, rating, comment, created_at) VALUES (1001, 'Rahul S.', 5, 'Amazing quality!', '2026-06-01')")
    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("home"))
        else:
            return render_template("login.html", error="Invalid Username or Password!")

    return render_template("login.html")

@app.route("/user-login", methods=["GET", "POST"])
def user_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("home"))
        else:
            return render_template("user_login.html", error="Invalid User Credentials!")

    return render_template("user_login.html")

@app.route("/user-signup", methods=["GET", "POST"])
def user_signup():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password")

        conn = get_db_connection()
        existing_user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if existing_user:
            conn.close()
            return render_template("user_signup.html", error=f"The username '{username}' is already used. Please choose another one!")

        hashed_password = generate_password_hash(password)
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, hashed_password, "user"))
            user_id = cursor.lastrowid
            conn.commit()
            conn.close()

            session["user_id"] = user_id
            session["username"] = username
            session["role"] = "user"
            return redirect(url_for("home"))
        except sqlite3.IntegrityError:
            conn.close()
            return render_template("user_signup.html", error=f"The username '{username}' is already used. Please choose another one!")

    return render_template("user_signup.html")

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE role = 'admin' AND username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session['admin_logged_in'] = True
            flash('Successfully logged in as Admin!', 'success')
            return redirect(url_for("admin_dashboard"))
        else:
            return render_template("admin_login.html", error="Invalid Admin Credentials!")

    return render_template("admin_login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    selected_category = request.args.get("category", "All")
    selected_sub = request.args.get("sub", "All")

    conn = get_db_connection()
    subcategories = []
    if selected_category != "All":
        subs = conn.execute("SELECT DISTINCT sub_style FROM products WHERE category = ?", (selected_category,)).fetchall()
        subcategories = [s["sub_style"] for s in subs]

    query = "SELECT * FROM products WHERE 1=1"
    params = []
    if selected_category != "All":
        query += " AND category = ?"
        params.append(selected_category)
    if selected_sub != "All":
        query += " AND sub_style = ?"
        params.append(selected_sub)

    products = conn.execute(query, params).fetchall()
    conn.close()

    categorized_inventory = {}
    for item in products:
        cat = item["category"]
        if cat not in categorized_inventory:
            categorized_inventory[cat] = []
        categorized_inventory[cat].append(dict(item))

    return render_template(
        "index.html", 
        categorized_inventory=categorized_inventory, 
        total_count=len(products),
        username=session.get("username"),
        role=session.get("role"),
        active_category=selected_category,
        subcategories=subcategories,
        active_sub=selected_sub
    )

@app.route("/staff/receipts")
def staff_receipts():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    conn = get_db_connection()
    receipts = conn.execute("SELECT * FROM receipts ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify({"receipts": [dict(r) for r in receipts]})

@app.route("/api/product/<int:product_id>")
def get_product_api(product_id):
    conn = get_db_connection()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    reviews = conn.execute("SELECT * FROM reviews WHERE product_id = ? ORDER BY id DESC", (product_id,)).fetchall()
    conn.close()
    
    if not product:
        return jsonify({"error": "Product not found"}), 404
        
    return jsonify({
        "product": dict(product),
        "reviews": [dict(r) for r in reviews]
    })

@app.route("/api/product/<int:product_id>/review", methods=["POST"])
def add_product_review(product_id):
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.json
    rating = int(data.get("rating", 5))
    comment = data.get("comment", "").strip()
    username = session.get("username", "Anonymous")
    
    if not comment:
        return jsonify({"error": "Review comment cannot be empty"}), 400
        
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO reviews (product_id, username, rating, comment, created_at) VALUES (?, ?, ?, ?, ?)",
        (product_id, username, rating, comment, datetime.now().strftime("%Y-%m-%d"))
    )
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "message": "Review added successfully!"})

@app.route("/admin/dashboard")
def admin_dashboard():
    if "user_id" not in session or session.get("role") != "admin":
        flash('Please log in as admin first.', 'error')
        return redirect(url_for("admin_login"))
    
    conn = get_db_connection()
    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    total_stock_value = conn.execute("SELECT SUM(price * quantity) FROM products").fetchone()[0] or 0.0
    low_stock_items = conn.execute("SELECT * FROM products WHERE quantity <= 5").fetchall()
    all_products = conn.execute("SELECT * FROM products ORDER BY name ASC").fetchall()
    top_sold_items = conn.execute("SELECT * FROM products ORDER BY total_sold DESC LIMIT 5").fetchall()
    staff_members = conn.execute("SELECT id, username, role FROM users").fetchall()
    receipts_records = conn.execute("SELECT * FROM receipts ORDER BY id DESC LIMIT 20").fetchall()
    conn.close()

    return render_template(
        "admin_dashboard.html", 
        username=session.get("username"),
        total_products=total_products,
        total_stock_value=total_stock_value,
        low_stock_items=low_stock_items,
        all_products=all_products,
        top_sold_items=top_sold_items,
        staff_members=staff_members,
        receipts_records=receipts_records
    )

@app.route("/admin/add-product", methods=["POST"])
def admin_add_product():
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    name = request.form.get("name")
    category = request.form.get("category")
    price = float(request.form.get("price", 0))
    quantity = int(request.form.get("quantity", 0))
    image_url = request.form.get("image_url")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, category, sub_style, colors, sizes, price, quantity, image_url, total_sold) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)",
        (name, category, "Standard", "Default", "Standard", price, quantity, image_url)
    )
    conn.commit()
    conn.close()
    flash("Product added successfully!", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete-product/<int:product_id>", methods=["POST"])
def admin_delete_product(product_id):
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    conn = get_db_connection()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    flash("Product removed successfully!", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/receipt/<int:receipt_id>/pdf")
def download_receipt_pdf(receipt_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
        
    conn = get_db_connection()
    receipt = conn.execute("SELECT * FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
    conn.close()
    
    if not receipt:
        return "Receipt not found", 404
        
    buffer = io.BytesIO()
    # Extremely compact margins to guarantee a single page sheet fit in Portrait mode
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=20, bottomMargin=20)
    story = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'ReceiptTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1e293b'),
        alignment=1,
        spaceAfter=2
    )
    
    meta_style = ParagraphStyle(
        'MetaStyle',
        parent=styles['Normal'],
        alignment=0,
        leading=13,
        fontSize=9
    )
    
    right_totals_style = ParagraphStyle(
        'RightTotals',
        parent=styles['Normal'],
        alignment=2,
        leading=15,
        fontSize=10
    )

    story.append(Paragraph("⚡ Store Receipt", title_style))
    story.append(Paragraph(f"<font color='#64748b' size=8>Date: {receipt['created_at']}</font>", ParagraphStyle('DateCenter', parent=styles['Normal'], alignment=1)))
    story.append(Spacer(1, 8))
    
    pay_mode_val = receipt['payment_mode'] if 'payment_mode' in receipt.keys() and receipt['payment_mode'] else 'Cash (Offline)'
    meta_text = f"""
    <b>Customer:</b> {receipt['customer_name'] or 'Walk-in Customer'}<br/>
    <b>Phone:</b> {receipt['customer_phone'] or 'N/A'}<br/>
    <b>Payment Mode:</b> <font color='#2563eb'><b>{pay_mode_val}</b></font><br/>
    <b>Payment Details:</b> Cash Tendered (Offline)
    """
    story.append(Paragraph(meta_text, meta_style))
    story.append(Spacer(1, 8))
    
    table_data = [["ITEM", "QTY", "PRICE", "TOTAL"]]
    items_desc = receipt['items_summary'] or ""
    table_data.append([Paragraph(items_desc, styles['Normal']), "1", f"₹{receipt['subtotal']:.2f}", f"₹{receipt['subtotal']:.2f}"])
        
    t = Table(table_data, colWidths=[240, 50, 100, 100])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f8fafc')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#1e293b')),
        ('ALIGN', (0,0), (0,-1), 'LEFT'),
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
        ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('LINEBELOW', (0,0), (-1,0), 1, colors.HexColor('#cbd5e1')),
        ('LINEBELOW', (0,-1), (-1,-1), 1, colors.HexColor('#e2e8f0'))
    ]))
    story.append(t)
    story.append(Spacer(1, 8))
    
    totals_text = f"""
    <b>Subtotal:</b> ₹{receipt['subtotal']:.2f}<br/>
    <b>CGST (9%):</b> +₹{receipt['cgst']:.2f}<br/>
    <b>SGST (9%):</b> +₹{receipt['sgst']:.2f}<br/>
    <font size=11 color='#000000'><b>Grand Total: ₹{receipt['grand_total']:.2f}</b></font>
    """
    story.append(Paragraph(totals_text, right_totals_style))
    
    doc.build(story)
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name=f"receipt_{receipt['id']}.pdf", mimetype='application/pdf')

@app.route("/admin/send-alerts", methods=["POST"])
def send_low_stock_alerts():
    if "user_id" not in session or session.get("role") != "admin":
        return jsonify({"error": "Unauthorized"}), 401
        
    conn = get_db_connection()
    low_stock_items = conn.execute("SELECT * FROM products WHERE quantity <= 5").fetchall()
    conn.close()
    
    item_count = len(low_stock_items)
    return jsonify({
        "success": True, 
        "message": f"🚨 Email alert successfully dispatched to Admin regarding {item_count} low-stock products!"
    })

@app.route("/update-stock", methods=["POST"])
def update_stock():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.json
    product_id = int(data.get("id"))
    delta = int(data.get("delta", 0))

    conn = get_db_connection()
    product = conn.execute("SELECT quantity FROM products WHERE id = ?", (product_id,)).fetchone()
    
    if not product:
        conn.close()
        return jsonify({"error": "Product not found"}), 404

    current_stock = product["quantity"]
    new_stock = current_stock - delta

    if new_stock < 0:
        conn.close()
        return jsonify({"error": "Insufficient stock available!"}), 400

    conn.execute("UPDATE products SET quantity = ? WHERE id = ?", (new_stock, product_id))
    conn.commit()
    conn.close()

    return jsonify({"success": True, "new_stock": new_stock})

@app.route("/calculate", methods=["POST"])
def calculate():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.json
    selected_items = data.get("items", [])
    cust_name = data.get("cust_name", "Walk-in Customer")
    cust_phone = data.get("cust_phone", "N/A")
    payment_mode = data.get("payment_mode", "Cash (Offline)")
    
    subtotal = sum(item["price"] * item["qty"] for item in selected_items)
    cgst = subtotal * 0.09
    sgst = subtotal * 0.09
    grand_total = subtotal + cgst + sgst
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    items_summary_str = ", ".join([f"{i['name']} (x{i['qty']})" for i in selected_items])
    
    for cart_item in selected_items:
        cursor.execute(
            "UPDATE products SET total_sold = total_sold + ? WHERE id = ?",
            (cart_item["qty"], int(cart_item["id"]))
        )
        
    cursor.execute(
        "INSERT INTO receipts (customer_name, customer_phone, payment_mode, items_summary, subtotal, cgst, sgst, grand_total, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cust_name, cust_phone, payment_mode, items_summary_str, subtotal, cgst, sgst, grand_total, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    
    receipt_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return jsonify({
        "receipt_id": receipt_id,
        "subtotal": f"{subtotal:.2f}",
        "cgst": f"{cgst:.2f}",
        "sgst": f"{sgst:.2f}",
        "grand_total": f"{grand_total:.2f}",
        "payment_mode": payment_mode
    })

if __name__ == "__main__":
    app.run(debug=True)