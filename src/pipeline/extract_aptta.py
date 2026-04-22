import pdfplumber
import os
import re
import json

pdf_path = "data/raw/aptta_br.pdf"
txt_output = "data/raw/aptta_br_extracted.txt"
json_output = "data/raw/ext_batch_aptta_pt_BR.json"

if not os.path.exists(pdf_path):
    print(f"File not found: {pdf_path}")
    exit(1)

# 1. Extract text if not already done
if not os.path.exists(txt_output):
    print(f"Extracting text from {pdf_path}...")
    with pdfplumber.open(pdf_path) as pdf:
        with open(txt_output, "w", encoding="utf-8") as out:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text:
                    out.write(f"--- Page {i+1} ---\n")
                    out.write(text)
                    out.write("\n\n")

# 2. Parse text to JSON
print(f"Parsing extracted text from {txt_output}...")
with open(txt_output, "r", encoding="utf-8") as f:
    text = f.read()

results = []
for line in text.splitlines():
    line = line.strip()
    match = re.match(r'^([PBCUJ][0-9A-F]{4})\s+(.*)$', line)
    if match:
        code = match.group(1)
        rest = match.group(2)
        
        # Mnemonic cleanup (heuristic)
        # If 'rest' starts with a word and then another word, the first might be a mnemonic
        # Example: "BombaHidraulABS Bomba hidraulica ABS"
        # We'll split and check if the first part looks like a merged mnemonic
        parts = rest.split(None, 1)
        if len(parts) > 1:
            mnemonic, actual_desc = parts
            # If mnemonic is long and has no spaces, and actual_desc is descriptive
            if len(mnemonic) > 3 and " " not in mnemonic:
                desc = actual_desc
            else:
                desc = rest
        else:
            desc = rest

        results.append({
            "code": code,
            "description": desc,
            "locale": "pt-BR",
            "metadata": {
                "sources": ["aptta_br_pdf"],
                "confidence": 0.8
            }
        })

with open(json_output, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print(f"Saved {len(results)} codes to {json_output}")
