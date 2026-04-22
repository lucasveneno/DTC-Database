import json

def deduplicate_codes(entries):
    """
    Deduplicates a list of DTC entries based on code, manufacturer, and description.
    This preserves different meanings for the same code across different contexts.
    """
    unique_entries = {}
    
    for entry in entries:
        # Normalize description for the key to avoid trivial duplicates
        clean_desc = entry['description'].strip().lower().replace('.', '')
        # Use a composite key
        key = (entry['code'], entry.get('manufacturer'), clean_desc)
        
        if key not in unique_entries:
            unique_entries[key] = entry
        else:
            existing = unique_entries[key]
            # Merge metadata
            existing['metadata']['sources'] = list(set(existing['metadata'].get('sources', []) + entry['metadata'].get('sources', [])))
            existing['metadata']['confidence'] = max(existing['metadata'].get('confidence', 0), entry['metadata'].get('confidence', 0))
            # Merge search terms
            existing['search_terms'] = list(set(existing.get('search_terms', []) + entry.get('search_terms', [])))

    return list(unique_entries.values())
