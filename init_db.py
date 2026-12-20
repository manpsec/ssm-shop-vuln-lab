#!/usr/bin/env python3
"""Initialise the SSM Shop SQLite database with seed data."""
import sqlite3, hashlib, json, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'ssmshop.db')


def md5(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()


def init():
    if os.path.exists(DATABASE):
        os.remove(DATABASE)

    conn = sqlite3.connect(DATABASE)
    c    = conn.cursor()

    c.executescript("""
        CREATE TABLE users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT UNIQUE NOT NULL,
            email      TEXT,
            password   TEXT NOT NULL,
            role       TEXT DEFAULT 'user',
            balance    REAL DEFAULT 1000.0,
            bio        TEXT DEFAULT ''
        );

        CREATE TABLE products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            description TEXT,
            price       REAL NOT NULL,
            category    TEXT,
            stock       INTEGER DEFAULT 100,
            active      INTEGER DEFAULT 1,
            icon        TEXT DEFAULT 'bi-box-seam',
            gradient    TEXT DEFAULT 'linear-gradient(135deg,#667eea,#764ba2)'
        );

        CREATE TABLE orders (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            items      TEXT,
            total      REAL,
            status     TEXT DEFAULT 'pending',
            notes      TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE reviews (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            user_id    INTEGER,
            username   TEXT,
            content    TEXT,
            rating     INTEGER DEFAULT 5,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE posts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER,
            title      TEXT,
            content    TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE comments (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id    INTEGER,
            user_id    INTEGER,
            content    TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Users
    users = [
        (1, 'admin',      'admin@ssmshop.local',      md5('admin'),       'admin', 99999.0,
         'Hi, I manage the SSM Shop platform. Feel free to reach out for support.'),
        (2, 'john_doe',   'john.doe@gmail.com',        md5('password123'), 'user',  1500.0,
         'Tech enthusiast. Love gadgets and home automation.'),
        (3, 'alice',      'alice.sharma@outlook.com',  md5('secret'),      'user',  850.0,
         'Working in finance. Occasional shopper.'),
        # Deactivated ex-employee service account — never cleaned up
        (4, 'dev.mike',   'mike.torres@ssmshop.local', md5('Sup3rS3cur3!2022'), 'user', 0.0,
         'Former backend developer. Account deactivated 2023-03-15.'),
    ]
    c.executemany(
        "INSERT INTO users (id,username,email,password,role,balance,bio) VALUES (?,?,?,?,?,?,?)",
        users
    )

    # Products  (name, description, price, category, stock, active, icon, gradient)
    products = [
        ('Laptop Pro 15"',      'High-performance 16 GB RAM, Intel i9, 512 GB SSD',
         1299.99, 'electronics', 50, 1,
         'bi-laptop',       'linear-gradient(135deg,#667eea,#764ba2)'),

        ('Wireless Headphones', 'Noise-cancelling Bluetooth 5.3, 40 hr battery',
         299.99,  'electronics', 100, 1,
         'bi-headphones',   'linear-gradient(135deg,#f093fb,#f5576c)'),

        ('Security Camera HD',  '1080p indoor/outdoor, night vision, motion alerts',
         149.99,  'security',    75, 1,
         'bi-camera-video', 'linear-gradient(135deg,#4facfe,#00f2fe)'),

        ('Smart Lock',          'Bluetooth-enabled, fingerprint + PIN + app control',
         199.99,  'security',    30, 1,
         'bi-shield-lock',  'linear-gradient(135deg,#43e97b,#38f9d7)'),

        ('USB-C Hub',           '7-in-1: HDMI 4K, 3x USB-A, SD card, 100W PD',
         79.99,   'accessories', 200, 1,
         'bi-usb-plug',     'linear-gradient(135deg,#fa709a,#fee140)'),

        ('Mechanical Keyboard', 'TKL RGB, Cherry MX Red switches, aluminium frame',
         189.99,  'accessories', 60, 1,
         'bi-keyboard',     'linear-gradient(135deg,#a18cd1,#fbc2eb)'),

        ('Monitor 4K 27"',      '27" IPS, 144 Hz, HDR400, USB-C 65W charging',
         549.99,  'electronics', 25, 1,
         'bi-display',      'linear-gradient(135deg,#fda085,#f6d365)'),

        ('WiFi 6 Router',       'Tri-band AX5400, 8 streams, WPA3, parental controls',
         249.99,  'networking',  40, 1,
         'bi-wifi',         'linear-gradient(135deg,#0ba360,#3cba92)'),
    ]
    c.executemany(
        "INSERT INTO products (name,description,price,category,stock,active,icon,gradient) VALUES (?,?,?,?,?,?,?,?)",
        products
    )

    # Orders
    orders = [
        (1, json.dumps({'1': 1}), 1299.99, 'completed',
         'Verified by ops team. Shipped via DHL. Tracking: DHL928374610DE.'),
        (2, json.dumps({'2': 1}), 299.99,  'completed',
         ''),
        (3, json.dumps({'3': 2}), 299.98,  'completed',
         'Customer requested gift wrap. Delivery address: 12 Rose Ave, Manchester.'),
        (1, json.dumps({'5': 3}), 239.97,  'pending',
         'Payment pending confirmation. Finance ref: INV-2024-00891.'),
        (4, json.dumps({'7': 1}), 249.99,  'completed',
         'Staff purchase — 15% discount applied per HR policy. Approved by: admin.'),
    ]
    c.executemany(
        "INSERT INTO orders (user_id,items,total,status,notes) VALUES (?,?,?,?,?)",
        orders
    )

    # Blog posts
    posts = [
        (1, 'Welcome to SSM Shop!',
         'We are excited to launch our new platform. '
         'Stay tuned for updates and new products.'),
        (1, 'Security Update Q4 2024',
         'We have deployed TLS 1.3 and updated our dependencies. '
         'Our team takes security seriously.'),
        (2, 'Laptop Pro 15" — First Impressions',
         'I recently received the Laptop Pro 15" and I am very impressed. '
         'Build quality and performance are top-notch.'),
    ]
    c.executemany(
        "INSERT INTO posts (user_id,title,content) VALUES (?,?,?)",
        posts
    )

    conn.commit()
    conn.close()

    print("[+] Database initialised:", DATABASE)
    print("[+] Credentials —  admin:admin  |  john_doe:password123  |  alice:secret")


if __name__ == '__main__':
    init()
