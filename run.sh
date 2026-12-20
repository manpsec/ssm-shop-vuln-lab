#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

# Create venv and install deps if needed
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q flask

# Reinitialise DB
.venv/bin/python init_db.py

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║           SSM Shop Vulnerable Lab                    ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║  URL:    http://localhost:5000                        ║"
echo "║  Admin:  admin / admin                               ║"
echo "║  Users:  john_doe / password123  |  alice / secret   ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

.venv/bin/python app.py
