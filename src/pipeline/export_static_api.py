import json
import os
import shutil

# Project Root setup
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
OUTPUT_DIR = os.path.join(ROOT_DIR, "docs/api/dtc")

def get_input_file():
    # Prefer the latest pipeline output, but fallback to v2 if it's much larger/exists
    p1 = os.path.join(ROOT_DIR, "data/processed/merged_total.json")
    p2 = os.path.join(ROOT_DIR, "data/processed/merged_total_v2.json")
    
    if os.path.exists(p2) and (not os.path.exists(p1) or os.path.getsize(p2) > os.path.getsize(p1)):
        return p2
    return p1

def export_static_api():
    """
    Exports the DTC database into a static file structure suitable for GitHub Pages.
    Structure: docs/api/dtc/<CODE>.json
    And groupings: docs/api/dtc/<PREFIX>xx.json
    """
    input_file = get_input_file()
    print(f"Loading data from: {input_file}")
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Total entries to export: {len(data)}")

    # Clean and create output directory
    if os.path.exists(OUTPUT_DIR):
        print(f"Cleaning existing directory: {OUTPUT_DIR}")
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Dictionary to deduplicate and store for groupings
    unique_data = {}
    for entry in data:
        code = entry.get('code', '').upper()
        if not code:
            continue
        # In case of duplicates, the last one wins (or we could merge, but overwriting is simpler for now)
        unique_data[code] = entry

    print(f"Unique entries after deduplication: {len(unique_data)}")

    # Dictionary for groupings (e.g., 'P03' -> [entries])
    groupings = {}

    for code, entry in unique_data.items():
        # 1. Save individual file
        file_path = os.path.join(OUTPUT_DIR, f"{code}.json")
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(entry, f, indent=2, ensure_ascii=False)

        # 2. Add to grouping
        if len(code) >= 3:
            prefix = code[:3] # e.g., P03
            if prefix not in groupings:
                groupings[prefix] = []
            groupings[prefix].append(entry)

    # 3. Save groupings
    print(f"Saving {len(groupings)} prefix groupings...")
    for prefix, entries in groupings.items():
        group_path = os.path.join(OUTPUT_DIR, f"{prefix}xx.json")
        with open(group_path, 'w', encoding='utf-8') as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)

    # 4. Create a main index of all codes (optional but useful)
    all_codes = sorted(unique_data.keys())
    index_path = os.path.join(OUTPUT_DIR, "index.json")
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump({"total": len(all_codes), "codes": all_codes}, f, indent=2)

    # 5. Create .nojekyll to ensure GitHub Pages doesn't ignore anything
    with open(os.path.join(ROOT_DIR, "docs/.nojekyll"), 'w') as f:
        f.write("")

    print(f"Static API export complete. Files saved to: {OUTPUT_DIR}")

if __name__ == "__main__":
    export_static_api()
