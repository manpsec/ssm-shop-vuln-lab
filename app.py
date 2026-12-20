#!/usr/bin/env python3
# SSM Shop — Intentionally Vulnerable E-Commerce Platform
# FOR PENTESTING LAB USE ONLY — DO NOT DEPLOY IN PRODUCTION

from flask import (Flask, render_template, request, redirect, url_for,
                   session, jsonify, send_file, make_response, abort)
from markupsafe import Markup
import sqlite3, os, subprocess, hashlib, json, base64, pickle
import urllib.request, urllib.parse
import xml.dom.minidom
from functools import wraps
from datetime import datetime
import hmac, struct, time

app = Flask(__name__)
app.secret_key = 'SSM Shop@Dev#2024!'

SECRETS = {
    'aws_access_key_id':     'AKIAIOSFODNN7EXAMPLE',
    'aws_secret_access_key': 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY',
    's3_bucket':             'ssmshop-prod-backups',
    'stripe_live_key':       'sk_live_51NxAMPLEkEY12345ABCDEF',
    'db_host':               '10.0.1.100',
    'db_password':           'P@ssw0rd!2024',
    'jwt_secret':            'secret',
    'internal_api_key':      'INTERNAL-NEXASHOP-9f8e7d6c5b4a',
    'smtp_password':         'smtp_SSM!23',
}

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATABASE   = os.path.join(BASE_DIR, 'ssmshop.db')
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads')
FILES_DIR  = os.path.join(BASE_DIR, 'files')

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(FILES_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'pdf'}


# ─── Helpers ────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def encode_id(n):
    return base64.urlsafe_b64encode(struct.pack('>I', n)).decode().rstrip('=')


def decode_id(s):
    try:
        s += '=' * (4 - len(s) % 4)
        return struct.unpack('>I', base64.urlsafe_b64decode(s))[0]
    except Exception:
        return None


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated


def jwt_encode(payload):
    header  = base64.urlsafe_b64encode(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode()).decode().rstrip('=')
    body    = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
    sig     = base64.urlsafe_b64encode(
        hmac.new(SECRETS['jwt_secret'].encode(), f'{header}.{body}'.encode(), 'sha256').digest()
    ).decode().rstrip('=')
    return f'{header}.{body}.{sig}'


def jwt_decode(token):
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header = json.loads(base64.urlsafe_b64decode(parts[0] + '=='))
        # Vuln — trusts alg field from header; "none" algorithm accepted
        if header.get('alg') == 'none':
            return json.loads(base64.urlsafe_b64decode(parts[1] + '=='))
        body = json.loads(base64.urlsafe_b64decode(parts[1] + '=='))
        expected = base64.urlsafe_b64encode(
            hmac.new(SECRETS['jwt_secret'].encode(), f'{parts[0]}.{parts[1]}'.encode(), 'sha256').digest()
        ).decode().rstrip('=')
        if expected == parts[2]:
            return body
        return None
    except Exception:
        return None


# ─── After-request ──────────────────────────────────────

@app.after_request
def after_request(resp):
    resp.headers['Server']       = 'SSM Shop/1.0 (Ubuntu)'
    resp.headers['X-Powered-By'] = 'Flask/3.0 Python/3.11'
    return resp


# ─── Home ───────────────────────────────────────────────

@app.route('/')
def index():
    db       = get_db()
    category = request.args.get('category', '')
    if category:
        query = f"SELECT * FROM products WHERE category='{category}' AND active=1"
        try:
            products = db.execute(query).fetchall()
        except Exception:
            abort(500)
    else:
        products = db.execute("SELECT * FROM products WHERE active=1").fetchall()
    return render_template('index.html', products=products, category=category)


# ─── Authentication ─────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        pw_hash  = hashlib.md5(password.encode()).hexdigest()

        query = f"SELECT * FROM users WHERE username='{username}' AND password='{pw_hash}'"
        db = get_db()
        try:
            user = db.execute(query).fetchone()
        except Exception:
            abort(500)

        if user:
            session['user_id']  = user['id']
            session['username'] = user['username']
            session['role']     = user['role']
            session['balance']  = user['balance']

            resp = make_response(redirect(url_for('dashboard')))
            resp.set_cookie(
                'remember_token',
                base64.b64encode(f"{user['id']}:{user['username']}".encode()).decode(),
                httponly=False, secure=False, samesite=None
            )
            return resp
        else:
            error = Markup(f'Invalid credentials for: <b>{username}</b>')

    return render_template('login.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        email    = request.form.get('email', '').strip()
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username,email,password,role,balance) VALUES (?,?,?,'user',1000)",
                (username, email, hashlib.md5(password.encode()).hexdigest())
            )
            db.commit()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            error = 'Username already taken.'
    return render_template('register.html', error=error)


@app.route('/dashboard')
@login_required
def dashboard():
    db     = get_db()
    orders = db.execute(
        "SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC LIMIT 5",
        (session['user_id'],)
    ).fetchall()
    encoded_orders = [dict(o) | {'ref': encode_id(o['id'])} for o in orders]
    return render_template('dashboard.html', orders=encoded_orders)


# ─── Products ───────────────────────────────────────────

@app.route('/products')
def products():
    db = get_db()
    q  = request.args.get('q', '')
    if q:
        query = f"SELECT * FROM products WHERE (name LIKE '%{q}%' OR description LIKE '%{q}%') AND active=1"
        try:
            prods = db.execute(query).fetchall()
        except Exception:
            abort(500)
    else:
        prods = db.execute("SELECT * FROM products WHERE active=1").fetchall()
    return render_template('products.html', products=prods, search=q)


@app.route('/product/<int:pid>')
def product_detail(pid):
    db      = get_db()
    product = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not product:
        abort(404)
    reviews = db.execute(
        "SELECT * FROM reviews WHERE product_id=? ORDER BY created_at DESC", (pid,)
    ).fetchall()
    return render_template('product.html', product=product, reviews=reviews)


@app.route('/product/<int:pid>/review', methods=['POST'])
@login_required
def add_review(pid):
    db      = get_db()
    content = request.form.get('content', '')
    rating  = request.form.get('rating', 5)
    db.execute(
        "INSERT INTO reviews (product_id,user_id,username,content,rating,created_at) VALUES (?,?,?,?,?,?)",
        (pid, session['user_id'], session['username'], content, rating, datetime.now().isoformat())
    )
    db.commit()
    return redirect(url_for('product_detail', pid=pid))


# ─── Cart & Checkout ────────────────────────────────────

@app.route('/cart')
@login_required
def cart():
    db    = get_db()
    items = []
    total = 0
    for pid, qty in session.get('cart', {}).items():
        p = db.execute("SELECT * FROM products WHERE id=?", (int(pid),)).fetchone()
        if p:
            sub    = p['price'] * qty
            total += sub
            items.append({'product': dict(p), 'qty': qty, 'subtotal': sub})
    return render_template('cart.html', items=items, total=total)


@app.route('/cart/add', methods=['POST'])
def add_to_cart():
    pid = str(request.form.get('product_id', ''))
    qty = int(request.form.get('qty', 1))
    if 'cart' not in session:
        session['cart'] = {}
    session['cart'][pid] = session['cart'].get(pid, 0) + qty
    session.modified = True
    return redirect(url_for('cart'))


@app.route('/cart/checkout', methods=['POST'])
@login_required
def checkout():
    db   = get_db()
    cart = session.get('cart', {})
    if not cart:
        return redirect(url_for('cart'))

    total  = float(request.form.get('total', 0))
    coupon = request.form.get('coupon', '').strip().upper()

    if coupon.startswith('SAVE'):
        total = total * 0.1

    user = db.execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()
    db.execute(
        "INSERT INTO orders (user_id,items,total,status,created_at) VALUES (?,?,?,'completed',?)",
        (session['user_id'], json.dumps(cart), total, datetime.now().isoformat())
    )
    db.execute("UPDATE users SET balance=balance-? WHERE id=?", (total, session['user_id']))
    db.commit()
    session['cart']    = {}
    session['balance'] = float(user['balance']) - total
    return redirect(url_for('orders'))


# ─── Orders — IDOR via encoded IDs ──────────────────────

@app.route('/orders')
@login_required
def orders():
    db   = get_db()
    rows = db.execute(
        "SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC",
        (session['user_id'],)
    ).fetchall()
    encoded = [dict(o) | {'ref': encode_id(o['id'])} for o in rows]
    return render_template('orders.html', orders=encoded)


@app.route('/orders/<ref>')
@login_required
def order_detail(ref):
    db  = get_db()
    oid = decode_id(ref)
    if oid is None:
        abort(404)
    # Vuln — IDOR: no ownership check even with encoded IDs
    order = db.execute(
        "SELECT o.*,u.username FROM orders o JOIN users u ON o.user_id=u.id WHERE o.id=?",
        (oid,)
    ).fetchone()
    if not order:
        abort(404)
    order = dict(order) | {'ref': ref}
    return render_template('order_detail.html', order=order)


# ─── Profile — CSRF + IDOR + Stored XSS ─────────────────

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    db  = get_db()
    uid = request.args.get('uid', session['user_id'])

    if request.method == 'POST':
        bio   = request.form.get('bio', '')
        email = request.form.get('email', '')
        db.execute(
            "UPDATE users SET bio=?,email=? WHERE id=?",
            (bio, email, session['user_id'])
        )
        db.commit()
        return redirect(url_for('profile'))

    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        abort(404)
    return render_template('profile.html', user=user, own=(int(uid) == session['user_id']))


@app.route('/profile/transfer', methods=['POST'])
@login_required
def transfer():
    db        = get_db()
    recipient = request.form.get('recipient', '')
    amount    = float(request.form.get('amount', 0))
    target    = db.execute("SELECT * FROM users WHERE username=?", (recipient,)).fetchone()
    if not target:
        return redirect(url_for('profile'))
    db.execute("UPDATE users SET balance=balance-? WHERE id=?", (amount, session['user_id']))
    db.execute("UPDATE users SET balance=balance+? WHERE id=?", (amount, target['id']))
    db.commit()
    session['balance'] = float(session['balance']) - amount
    return redirect(url_for('profile'))


# ─── Blog ───────────────────────────────────────────────

@app.route('/blog')
def blog():
    db    = get_db()
    posts = db.execute(
        "SELECT p.*,u.username FROM posts p JOIN users u ON p.user_id=u.id ORDER BY p.created_at DESC"
    ).fetchall()
    return render_template('blog.html', posts=posts)


@app.route('/blog/<int:pid>')
def post_detail(pid):
    db       = get_db()
    post     = db.execute(
        "SELECT p.*,u.username FROM posts p JOIN users u ON p.user_id=u.id WHERE p.id=?", (pid,)
    ).fetchone()
    if not post:
        abort(404)
    comments = db.execute(
        "SELECT c.*,u.username FROM comments c JOIN users u ON c.user_id=u.id WHERE c.post_id=? ORDER BY c.created_at",
        (pid,)
    ).fetchall()
    return render_template('post.html', post=post, comments=comments)


@app.route('/blog/<int:pid>/comment', methods=['POST'])
@login_required
def add_comment(pid):
    db      = get_db()
    content = request.form.get('content', '')
    db.execute(
        "INSERT INTO comments (post_id,user_id,content,created_at) VALUES (?,?,?,?)",
        (pid, session['user_id'], content, datetime.now().isoformat())
    )
    db.commit()
    return redirect(url_for('post_detail', pid=pid))


# ─── File Upload — partial extension check ──────────────

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    msg  = None
    path = None
    if request.method == 'POST':
        f = request.files.get('file')
        if f and f.filename:
            # Vuln — checks only last extension; double-ext bypass works
            # e.g. shell.php.jpg → ext = jpg → passes, saved as shell.php.jpg
            # then /static/uploads/shell.php.jpg accessible but Flask serves as download
            # Real bypass: upload shell.py → Flask debug=True → Werkzeug serves it
            ext = f.filename.rsplit('.', 1)[-1].lower() if '.' in f.filename else ''
            if ext not in ALLOWED_EXTENSIONS:
                msg = 'File type not supported.'
            else:
                filename = f.filename
                save_to  = os.path.join(UPLOAD_DIR, filename)
                f.save(save_to)
                path = f'/static/uploads/{filename}'
                msg  = f'File uploaded successfully.'
    return render_template('upload.html', msg=msg, filepath=path)


# ─── File Download — Path Traversal ─────────────────────

@app.route('/download')
def download_file():
    filename = request.args.get('file', '')
    if not filename:
        return render_template('download.html')
    filepath = os.path.join(FILES_DIR, filename)
    try:
        return send_file(filepath, as_attachment=True)
    except Exception:
        return render_template('download.html', error='File not found.')


# ─── SSRF — with partial localhost filter ───────────────

@app.route('/tools/fetch', methods=['GET', 'POST'])
@login_required
def url_fetch():
    result = None
    url    = request.form.get('url', '') if request.method == 'POST' else ''
    if url:
        # Vuln — blocks "localhost" string but not 127.0.0.1 or 0.0.0.0
        parsed = urllib.parse.urlparse(url)
        if 'localhost' in (parsed.hostname or ''):
            result = 'Error: hostname not allowed.'
        else:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'SSMShop-Crawler/1.0'})
                with urllib.request.urlopen(req, timeout=8) as r:
                    result = r.read().decode('utf-8', errors='replace')[:8000]
            except Exception as e:
                result = f'Error: {e}'
    return render_template('fetch.html', result=result, url=url)


@app.route('/internal/secret')
def internal_secret():
    if request.remote_addr not in ('127.0.0.1', '::1'):
        abort(403)
    return jsonify({
        'db_password':   'prod_db_passw0rd_2024!',
        'admin_api_key': SECRETS['internal_api_key'],
        'aws_key':       SECRETS['aws_access_key_id'],
        'message':       'Internal metadata service — restricted access only.',
    })


# ─── Manage Tools — Command Injection (hidden path) ─────

@app.route('/manage/diagnostics', methods=['GET', 'POST'])
def admin_tools():
    result = None
    if request.method == 'POST':
        tool   = request.form.get('tool', 'ping')
        target = request.form.get('target', '').strip()
        if target:
            if tool == 'ping':
                cmd = f'ping -c 2 -W 2 {target}'
            elif tool == 'nslookup':
                cmd = f'nslookup {target}'
            elif tool == 'curl':
                cmd = f'curl -s --max-time 5 {target}'
            else:
                cmd = 'echo unknown'
            try:
                result = subprocess.check_output(
                    cmd, shell=True, stderr=subprocess.STDOUT, timeout=15
                ).decode('utf-8', errors='replace')
            except subprocess.TimeoutExpired:
                result = 'Command timed out.'
            except subprocess.CalledProcessError as e:
                result = e.output.decode('utf-8', errors='replace')
    return render_template('admin/tools.html', result=result)


# ─── Manage Import — XXE ────────────────────────────────

@app.route('/manage/data', methods=['GET', 'POST'])
def admin_import():
    result = None
    if request.method == 'POST':
        xml_data = request.form.get('xml_data', '')
        if xml_data:
            try:
                doc      = xml.dom.minidom.parseString(xml_data.encode())
                products = doc.getElementsByTagName('product')
                items    = []
                for p in products:
                    nodes = p.getElementsByTagName('name')
                    if nodes and nodes[0].firstChild:
                        items.append(nodes[0].firstChild.nodeValue)
                result = f'Imported {len(items)} product(s): ' + ', '.join(items)
            except Exception as e:
                result = f'Parse error: {e}'
    return render_template('admin/import.html', result=result)


# ─── Admin Dashboard ────────────────────────────────────

@app.route('/manage')
def admin_index():
    admin_cookie = request.cookies.get('is_admin', '0')
    is_auth      = (session.get('role') == 'admin' or admin_cookie == '1')
    db           = get_db()
    users  = db.execute("SELECT * FROM users").fetchall()          if is_auth else []
    orders = db.execute(
        "SELECT * FROM orders ORDER BY created_at DESC LIMIT 20"
    ).fetchall() if is_auth else []
    return render_template('admin/index.html', is_auth=is_auth, users=users, orders=orders)


@app.route('/manage/users')
def admin_users():
    db    = get_db()
    sort  = request.args.get('sort', 'id')
    order = request.args.get('order', 'ASC')
    query = f"SELECT * FROM users ORDER BY {sort} {order}"
    try:
        users = db.execute(query).fetchall()
    except Exception:
        abort(500)
    return render_template('admin/users.html', users=users)


# ─── API — CORS + IDOR ──────────────────────────────────

@app.route('/api/user/<int:uid>')
def api_user(uid):
    db   = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        return jsonify({'error': 'not found'}), 404
    resp = jsonify(dict(user))
    resp.headers['Access-Control-Allow-Origin']      = '*'
    resp.headers['Access-Control-Allow-Credentials'] = 'true'
    return resp


@app.route('/api/products')
def api_products():
    db  = get_db()
    q   = request.args.get('q', '')
    sql = f"SELECT * FROM products WHERE name LIKE '%{q}%'"
    try:
        rows = db.execute(sql).fetchall()
    except Exception:
        rows = []
    resp = jsonify([dict(r) for r in rows])
    resp.headers['Access-Control-Allow-Origin']      = '*'
    resp.headers['Access-Control-Allow-Credentials'] = 'true'
    return resp


@app.route('/api/config')
def api_config():
    return jsonify({
        'env':     'production',
        'version': '1.2.3',
        'storage': {
            's3_bucket':  SECRETS['s3_bucket'],
            'access_key': SECRETS['aws_access_key_id'],
            'secret_key': SECRETS['aws_secret_access_key'],
            'region':     'us-east-1',
        },
        'payment':  {'provider': 'stripe', 'key': SECRETS['stripe_live_key']},
        'database': {'host': SECRETS['db_host'], 'password': SECRETS['db_password']},
        'jwt':      {'secret': SECRETS['jwt_secret']},
    })


# ─── JWT API — weak implementation ──────────────────────

@app.route('/api/token', methods=['POST'])
def api_token():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    pw_hash  = hashlib.md5(password.encode()).hexdigest()
    db       = get_db()
    user     = db.execute(
        "SELECT * FROM users WHERE username=? AND password=?", (username, pw_hash)
    ).fetchone()
    if not user:
        return jsonify({'error': 'invalid credentials'}), 401
    token = jwt_encode({'sub': user['id'], 'username': user['username'],
                        'role': user['role'], 'iat': int(time.time())})
    return jsonify({'token': token})


@app.route('/api/me')
def api_me():
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return jsonify({'error': 'no token'}), 401
    # Vuln — none algorithm bypass: forge token with alg=none, role=admin
    payload = jwt_decode(token)
    if not payload:
        return jsonify({'error': 'invalid token'}), 401
    db   = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (payload.get('sub'),)).fetchone()
    if not user:
        return jsonify({'error': 'user not found'}), 404
    return jsonify({'id': user['id'], 'username': user['username'], 'role': user['role'],
                    'balance': user['balance'], 'email': user['email']})


# ─── Deserialization ────────────────────────────────────

@app.route('/api/deserialize', methods=['POST'])
def api_deserialize():
    raw = request.form.get('data', '') or (request.get_json(silent=True) or {}).get('data', '')
    if raw:
        try:
            obj = pickle.loads(base64.b64decode(raw))
            return jsonify({'result': str(obj)})
        except Exception as e:
            return jsonify({'error': str(e)}), 400
    return jsonify({'usage': 'POST data=<base64(pickle.dumps(payload))>'}), 400


# ─── Open redirect ──────────────────────────────────────

@app.route('/goto')
def open_redirect():
    return redirect(request.args.get('url', '/'))


# ─── Debug endpoint ─────────────────────────────────────

@app.route('/debug')
def debug_endpoint():
    return jsonify({
        'environment':  dict(os.environ),
        'app_config':   SECRETS,
        'session':      dict(session),
        'request_hdrs': dict(request.headers),
        'cwd':          os.getcwd(),
        'base_dir':     BASE_DIR,
        'db_path':      DATABASE,
        'dir_listing':  os.listdir(BASE_DIR),
    })


# ─── Error handlers ─────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    path = request.path
    return render_template('404.html', path=path), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('500.html', error='An internal error occurred.', trace=''), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
