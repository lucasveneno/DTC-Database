import json
import os
import psycopg2
from psycopg2.extras import execute_values
import re

# Configuration
DB_URL = os.getenv("DATABASE_URL", "postgresql://dtc_admin:password123@localhost:5433/dtc_platform")
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
PROCESSED_FILE = os.path.join(ROOT_DIR, "data/processed/merged_total.json")

def get_db_connection():
    return psycopg2.connect(DB_URL)

def slugify(text):
    if not text: return "unknown"
    return re.sub(r'[\s_]+', '-', str(text).lower().strip())

def ingest():
    if not os.path.exists(PROCESSED_FILE):
        print(f"Error: Processed file not found at {PROCESSED_FILE}")
        return

    print(f"Starting Ingestion from {PROCESSED_FILE}")
    
    with open(PROCESSED_FILE, 'r') as f:
        data = json.load(f)

    conn = get_db_connection()
    cur = conn.cursor()

    # 1. Pre-populate Systems and Severities (if not already there)
    systems = ['Powertrain', 'Body', 'Chassis', 'Network', 'Heavy Duty', 'UDS']
    for s in systems:
        cur.execute("INSERT INTO systems (name, slug) VALUES (%s, %s) ON CONFLICT (name) DO NOTHING", (s, slugify(s)))
    
    severities = ['low', 'medium', 'high', 'critical', 'unknown']
    for s in severities:
        cur.execute("INSERT INTO severities (level, slug, score) VALUES (%s, %s, %s) ON CONFLICT (level) DO NOTHING", (s, s, 1 if s=='low' else 5))

    # Load mappings
    cur.execute("SELECT id, name FROM systems")
    system_map = {name.lower(): id for id, name in cur.fetchall()}
    cur.execute("SELECT id, level FROM severities")
    severity_map = {level.lower(): id for id, level in cur.fetchall()}

    # 2. Extract and insert Manufacturers
    print("Phase 1: Manufacturers")
    mfr_names = {item['manufacturer'] for item in data if item.get('manufacturer')}
    mfr_map = {}
    for mfr in mfr_names:
        cur.execute(
            """INSERT INTO manufacturers (name, slug) 
               VALUES (%s, %s) 
               ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name 
               RETURNING id""",
            (mfr, slugify(mfr))
        )
        res = cur.fetchone()
        if res:
            mfr_map[mfr] = res[0]
        else:
            cur.execute("SELECT id FROM manufacturers WHERE slug = %s", (slugify(mfr),))
            mfr_map[mfr] = cur.fetchone()[0]
    print(f"Loaded {len(mfr_map)} Manufacturers")

    # 3. Insert Codes and Definitions
    print("Phase 2: Codes and Definitions")
    
    seen_codes = set()
    
    for item in data:
        code = item['code']
        standard = item.get('standard', 'obd2')
        
        if (code, standard) in seen_codes: continue
        seen_codes.add((code, standard))
        
        code_type = item.get('code_type', 'generic')
        code_family = item.get('code_family')
        system_id = system_map.get(item.get('system', 'powertrain').lower(), system_map['powertrain'])
        severity_id = severity_map.get(item.get('severity', 'unknown').lower(), severity_map['unknown'])

        cur.execute(
            """INSERT INTO dtc_codes (code, standard, code_type, code_family, system_id, severity_id) 
               VALUES (%s, %s, %s, %s, %s, %s) 
               ON CONFLICT (code, standard) DO UPDATE SET code_type = EXCLUDED.code_type, code_family = EXCLUDED.code_family RETURNING id""",
            (code, standard, code_type, code_family, system_id, severity_id)
        )
        code_id = cur.fetchone()[0]

        # Definitions
        mfr_id = mfr_map.get(item.get('manufacturer'))
        sources = ",".join(item['metadata'].get('source_attribution', []))
        priority = 50
        locale = item.get('locale', 'en-US')
        
        cur.execute(
            """INSERT INTO dtc_definitions (code_id, manufacturer_id, description, source, priority, is_preferred, locale)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (code_id, (COALESCE(manufacturer_id, 0)), locale, (COALESCE(source, 'unknown'))) 
               DO UPDATE SET description = EXCLUDED.description
               RETURNING id""",
            (code_id, mfr_id, item['description'], sources, priority, True, locale)
        )
        res = cur.fetchone()
        if not res:
             # If no RETURNING (because update didn't change anything?), fetch id
             cur.execute(
                 "SELECT id FROM dtc_definitions WHERE code_id = %s AND locale = %s AND COALESCE(source, 'unknown') = %s",
                 (code_id, locale, sources or 'unknown')
             )
             definition_id = cur.fetchone()[0]
        else:
            definition_id = res[0]

        # 4. Ingest Metadata Items (Causes, Symptoms, Fixes)
        for meta_key, table, junction, junction_col in [
            ('possible_causes', 'dtc_causes', 'definition_causes', 'cause_id'),
            ('symptoms', 'dtc_symptoms', 'definition_symptoms', 'symptom_id'),
            ('possible_fixes', 'dtc_fixes', 'definition_fixes', 'fix_id')
        ]:
            items = item.get(meta_key, [])
            if isinstance(items, str): items = [items]
            
            for val in items:
                if not val: continue
                val_slug = slugify(val)
                # Upsert into item table
                cur.execute(
                    f"INSERT INTO {table} (name, slug) VALUES (%s, %s) ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name RETURNING id",
                    (val, val_slug)
                )
                item_id = cur.fetchone()[0]
                
                # Link in junction table
                cur.execute(
                    f"INSERT INTO {junction} (definition_id, {junction_col}) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (definition_id, item_id)
                )

    conn.commit()
    cur.close()
    conn.close()
    print("Ingestion Complete!")

if __name__ == "__main__":
    ingest()
