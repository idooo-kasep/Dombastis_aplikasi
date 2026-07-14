import os

# =========================================================
# KONFIGURASI DATABASE DOMBASTIS
# =========================================================

# Development Environment
MYSQL_HOST     = os.environ.get('MYSQL_HOST',     'localhost')
MYSQL_USER     = os.environ.get('MYSQL_USER',     'root')
MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
MYSQL_DB       = os.environ.get('MYSQL_DB',       'dombastis')

# Debug Mode
DEBUG = os.environ.get('DEBUG', 'True').lower() in ('true', '1', 'yes')

# Server Configuration
HOST = '0.0.0.0'
PORT = int(os.environ.get('PORT', 8001))

print(f"[CONFIG] Database: {MYSQL_HOST} | User: {MYSQL_USER} | DB: {MYSQL_DB}")
print(f"[CONFIG] Server: {HOST}:{PORT}")