import json
import os
import glob
from normalize import normalize_entry
from deduplicate import deduplicate_codes

# Project Root setup
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
RAW_DIR = os.path.join(ROOT_DIR, "data/raw")
PROCESSED_DIR = os.path.join(ROOT_DIR, "data/processed")

def merge_production():
    """
    Production-grade merge script that discovers raw data and produces a consolidated dataset.
    """
    print(f"Starting Production Merge in: {ROOT_DIR}")
    all_entries = []
    
    # 1. Discover JSON files in data/raw
    json_files = glob.glob(os.path.join(RAW_DIR, "*.json"))
    json_files += glob.glob(os.path.join(RAW_DIR, "batches/*.json"))
    
    for path in json_files:
        print(f"Processing: {os.path.basename(path)}")
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read().strip()
                if not content: continue
                
                # Try standard JSON
                try:
                    data = json.loads(content)
                    entries = data if isinstance(data, list) else [data]
                except json.JSONDecodeError:
                    # Try NDJSON or concatenated JSON
                    entries = []
                    for line in content.splitlines():
                        line = line.strip()
                        if not line: continue
                        try:
                            entries.append(json.loads(line))
                        except: continue
                
                source_name = os.path.basename(path)
                
                # Locale detection
                file_locale = 'en-US'
                if any(x in source_name.lower() for x in ['_br', '_pt', 'dicas', 'brazil']):
                    file_locale = 'pt-BR'
                
                for item in entries:
                    # Inject source metadata if missing or empty
                    if not item.get('metadata', {}).get('sources'):
                        if 'metadata' not in item: item['metadata'] = {}
                        item['metadata']['sources'] = [source_name]
                    
                    if 'locale' not in item:
                        item['locale'] = file_locale
                    
                    n = normalize_entry(item)
                    if n: all_entries.append(n)
        except Exception as e:
            print(f"Error processing {path}: {e}")

    # 2. Discover CSV files
    csv_files = glob.glob(os.path.join(RAW_DIR, "csv/*.csv"))
    for path in csv_files:
        print(f"Processing CSV: {os.path.basename(path)}")
        import csv
        try:
            with open(path, 'r') as f:
                reader = csv.DictReader(f)
                source_name = os.path.splitext(os.path.basename(path))[0]
                for row in reader:
                    # Map CSV columns to normalization schema
                    raw_item = {
                        'code': row.get('code') or row.get('DTC'),
                        'description': row.get('description') or row.get('Definition'),
                        'metadata': {'sources': [source_name]}
                    }
                    n = normalize_entry(raw_item)
                    if n: all_entries.append(n)
        except Exception as e:
            print(f"Error processing CSV {path}: {e}")

    print(f"Total raw entries collected: {len(all_entries)}")
    unique = deduplicate_codes(all_entries)
    print(f"FINAL UNIQUE COUNT: {len(unique)}")
    
    # Ensure processed directory exists
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    
    output_path = os.path.join(PROCESSED_DIR, "merged_total.json")
    with open(output_path, 'w') as f:
        json.dump(unique, f, indent=2)
        
    print(f"Saved consolidated dataset to: {output_path}")

if __name__ == "__main__":
    merge_production()
