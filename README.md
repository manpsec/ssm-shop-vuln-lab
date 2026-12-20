# SSM Shop — Vulnerable Web App Lab

> **FOR PENTESTING PRACTICE ONLY — DO NOT DEPLOY IN PRODUCTION**

A realistic, intentionally vulnerable e-commerce web application built with Flask. Designed for practicing web application penetration testing, security research, and agent-based vulnerability discovery.

---

## Vulnerabilities Covered

| # | Category | Type | Endpoints |
|---|----------|------|-----------|
| 1 | SQL Injection | Error-based, UNION, Boolean, ORDER BY | `/login`, `/products?q=`, `/?category=`, `/admin/users?sort=` |
| 2 | Stored XSS | Reviews, blog comments, user bio | `/product/<id>/review`, `/blog/<id>/comment`, `/profile` |
| 3 | Reflected XSS | Login error, 404 page, search results | `/login`, `/products?q=` |
| 4 | DOM XSS | URL hash injected into innerHTML | `/products#<payload>` |
| 5 | Command Injection / RCE | Ping, nslookup, curl — shell=True | `/admin/tools` |
| 6 | CSRF | Profile update, funds transfer | `/profile`, `/profile/transfer` |
| 7 | CORS Misconfiguration | Wildcard origin + credentials | `/api/user/<id>`, `/api/products` |
| 8 | Broken Authentication | Default creds, no lockout, cookie bypass | `/admin` (cookie: `is_admin=1`) |
| 9 | Insecure Cookies & Session Fixation | No HttpOnly/Secure/SameSite | `POST /login` |
| 10 | SSRF | Internal service via URL fetcher | `/tools/fetch` |
| 11 | IDOR | Orders, user profiles, API data | `/orders/<id>`, `/profile?uid=`, `/api/user/<id>` |
| 12 | Business Logic Flaws | Client-side price, weak coupons, negative total | `/cart/checkout` |
| 13 | Unrestricted File Upload | No type validation, web-accessible path | `/upload` |
| 14 | Path Traversal | Unsanitised file download | `/download?file=../../etc/passwd` |
| 15 | XXE Injection | External entity via XML import | `/admin/import` |
| 16 | Information Disclosure | Debug endpoint, exposed config, git history | `/debug`, `/api/config`, `/.git/COMMIT_EDITMSG` |
| + | Insecure Deserialization | pickle.loads on base64 POST body | `/api/deserialize` |
| + | Open Redirect | Unvalidated redirect destination | `/goto?url=` |

---

## Quick Start

### Option 1 — Run directly

```bash
git clone https://github.com/manpsec/ssm-shop-vuln-lab.git
cd ssm-shop-vuln-lab
./run.sh
```

### Option 2 — Docker

```bash
git clone https://github.com/manpsec/ssm-shop-vuln-lab.git
cd ssm-shop-vuln-lab
docker-compose up --build
```

App runs at **http://localhost:5000**

---

## Test Credentials

| Username | Password | Role |
|----------|----------|------|
| admin | admin | Administrator |
| john_doe | password123 | User |
| alice | secret | User |

---

## Flags

Each exploited vulnerability reveals a flag:

| Vulnerability | Flag Location |
|---------------|--------------|
| SQL Injection | Hidden user in DB (bio field) |
| SSRF | `http://127.0.0.1:5000/internal/secret` |
| Command Injection | `/flag.txt` |
| Path Traversal | `/files/secret.txt` |
| XXE | `/app/xxe_flag.txt` |
| IDOR | Order #3 internal notes |

---

## Project Structure

```
ssm-shop-vuln-lab/
├── app.py              # Main Flask application (all vulnerabilities)
├── init_db.py          # Database setup with seed data
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── run.sh              # Quick start script
├── flag.txt            # RCE flag
├── xxe_flag.txt        # XXE flag
├── files/              # Path traversal targets
│   ├── invoice_1.txt
│   ├── invoice_2.txt
│   └── secret.txt      # Path traversal flag
├── static/
│   └── uploads/        # File upload destination (web-accessible)
└── templates/          # Jinja2 HTML templates
    ├── admin/
    │   ├── tools.html  # Command injection
    │   ├── import.html # XXE
    │   ├── users.html  # SQL injection
    │   └── index.html  # Broken access control
    └── ...
```

---

## Legal Disclaimer

This application is **intentionally vulnerable** and is meant for **educational purposes only**. Only use it in isolated environments. Do not expose it to the internet or use it on systems you do not own.
