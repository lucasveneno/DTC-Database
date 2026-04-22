import sqlite3
import psycopg2
from psycopg2.extras import RealDictCursor
import os

DB_URL = os.getenv("DATABASE_URL", "postgresql://dtc_admin:password123@localhost:5433/dtc_platform")
SQLITE_PATH = "data/processed/dtc_portable.db"

def export():
    print(f"Exporting to SQLite: {SQLITE_PATH}")
    
    # 1. Connect to Source (Postgres)
    pg_conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
    pg_cur = pg_conn.cursor()
    
    # 2. Connect to Target (SQLite)
    if os.path.exists(SQLITE_PATH):
        os.remove(SQLITE_PATH)
    
    sl_conn = sqlite3.connect(SQLITE_PATH)
    sl_cur = sl_conn.cursor()
    
    # 3. Create Schema
    sl_cur.execute("""
    CREATE TABLE dtc_index (
        code TEXT PRIMARY KEY,
        system TEXT,
        severity TEXT,
        standard TEXT,
        code_type TEXT,
        code_family TEXT
    )""")
    
    sl_cur.execute("""
    CREATE TABLE definitions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT,
        manufacturer TEXT,
        description TEXT,
        locale TEXT,
        source TEXT,
        FOREIGN KEY(code) REFERENCES dtc_index(code)
    )""")

    sl_cur.execute("CREATE INDEX idx_definitions_code ON definitions(code)")
    sl_cur.execute("CREATE INDEX idx_definitions_locale ON definitions(locale)")

    # 4. Fetch and Insert Codes
    print("Exporting Codes...")
    pg_cur.execute("""
        SELECT c.code, s.name as system, sev.level as severity, c.standard, c.code_type, c.code_family
        FROM dtc_codes c
        JOIN systems s ON c.system_id = s.id
        JOIN severities sev ON c.severity_id = sev.id
    """)
    codes = pg_cur.fetchall()
    
    sl_cur.executemany(
        "INSERT INTO dtc_index (code, system, severity, standard, code_type, code_family) VALUES (?, ?, ?, ?, ?, ?)",
        [(c['code'], c['system'], c['severity'], c['standard'], c['code_type'], c['code_family']) for c in codes]
    )

    # 5. Fetch and Insert Definitions
    print("Exporting Definitions...")
    pg_cur.execute("""
        SELECT c.code, m.name as manufacturer, d.description, d.locale, d.source
        FROM dtc_definitions d
        JOIN dtc_codes c ON d.code_id = c.id
        LEFT JOIN manufacturers m ON d.manufacturer_id = m.id
    """)
    defs = pg_cur.fetchall()
    
    sl_cur.executemany(
        "INSERT INTO definitions (code, manufacturer, description, locale, source) VALUES (?, ?, ?, ?, ?)",
        [(d['code'], d['manufacturer'], d['description'], d['locale'], d['source']) for d in defs]
    )

    sl_conn.commit()
    sl_conn.close()
    pg_conn.close()
    
    print(f"Export Complete! Size: {os.path.getsize(SQLITE_PATH) // 1024} KB")

if __name__ == "__main__":
    export()
