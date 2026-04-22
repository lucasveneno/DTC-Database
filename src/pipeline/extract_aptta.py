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

# 1. Extract text
if not os.path.exists(txt_output):
    print(f"Extracting text from {pdf_path}...")
    with pdfplumber.open(pdf_path) as pdf:
        with open(txt_output, "w", encoding="utf-8") as out:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                
                # OCR Fallback if text extraction fails
                if not text or len(text.strip()) < 50:
                    try:
                        import pytesseract
                        from pdf2image import convert_from_path
                        print(f"Page {i+1}: Text extraction failed. Attempting OCR...")
                        images = convert_from_path(pdf_path, first_page=i+1, last_page=i+1)
                        if images:
                            text = pytesseract.image_to_string(images[0], lang='por')
                    except ImportError:
                        pass # System does not have OCR tools installed
                    except Exception as e:
                        print(f"OCR Error on page {i+1}: {e}")

                if text:
                    out.write(f"--- Page {i+1} ---\n")
                    out.write(text)
                    out.write("\n\n")

# 2. Parse text to JSON
print(f"Parsing extracted text from {txt_output}...")
with open(txt_output, "r", encoding="utf-8") as f:
    text = f.read()

results = []
# Match Code (P/B/C/U + 4 hex digits) followed by description
pattern = re.compile(r'^([PBCUJ][0-9A-F]{4})\s+(.*)$', re.MULTILINE)

for match in pattern.finditer(text):
    code = match.group(1)
    rest = match.group(2).strip()
    
    if not rest: continue

    # Mnemonic cleanup (heuristic)
    parts = rest.split(None, 1)
    if len(parts) > 1:
        mnemonic, actual_desc = parts
        if len(mnemonic) > 3 and " " not in mnemonic and mnemonic.isupper():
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
