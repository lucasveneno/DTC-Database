import re
import json
import sys
import os
import html

def extract_dicas(text):
    # Pattern: Pxxxx\nDescription\n(Optional Causes)
    # The text often has Pxxxx at the start of a line, then description, then details.
    pattern = r'(P[0-9A-F]{4})\s*\n([^\n]+)'
    matches = re.finditer(pattern, text)
    results = []
    for m in matches:
        desc = html.unescape(m.group(2).strip())
        # The source has a double-encoding/mangling issue.
        # It has things like &atilatilde; which should be ã
        desc = re.sub(r'&[a-z]+tilde;', 'ã', desc)
        desc = desc.replace('&ccedil;', 'ç').replace('&eacute;', 'é')
        desc = desc.replace('&iacute;', 'í').replace('&oacute;', 'ó')
        desc = desc.replace('&uacute;', 'ú').replace('&Aacute;', 'Á')
        desc = desc.replace('&Otilde;', 'Õ').replace('&Ccedil;', 'Ç')
        # Catch remaining mangled ones
        desc = desc.replace('&atilatilde;', 'ã').replace('&etil', 'ã')
        
        results.append({
            "code": m.group(1),
            "description": desc,
            "manufacturer": None,
            "locale": "pt-BR",
            "metadata": {
                "sources": ["dicas_auto_br"],
                "confidence": 0.8
            }
        })
    return results

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_dicas.py <path_to_raw_txt>")
        sys.exit(1)

    with open(sys.argv[1], 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    codes = extract_dicas(content)
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(script_dir, "../../data/raw/ext_batch_dicas_pt_BR.json")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(codes, f, indent=2, ensure_ascii=False)
    print(f"Extracted {len(codes)} codes to {output_path}")
