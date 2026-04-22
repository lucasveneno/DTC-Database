import json
import os
import re
import uuid
from datetime import datetime

def normalize_system(code, system_hint=None):
    if system_hint: return system_hint.lower()
    letter = code[0].upper()
    mapping = {
        'P': 'powertrain',
        'B': 'body',
        'C': 'chassis',
        'U': 'network',
        'J': 'heavy_duty'
    }
    return mapping.get(letter, 'uds')

def get_code_family(code):
    letter = code[0].upper()
    if letter in ['P', 'B', 'C', 'U']:
        return letter
    return 'numeric'

def is_generic(code):
    if not code or len(code) < 5: return False
    letter = code[0].upper()
    digit = code[1]
    
    # Generic codes start with 0 (P0, B0, C0, U0)
    # Also P2xxx and P34xx-P39xx are generic
    if digit == '0': return True
    
    if letter == 'P':
        if digit == '2': return True
        if digit == '3':
            rest = code[2:]
            try:
                val = int(rest)
                if 400 <= val <= 999: return True
            except: pass
    return False

def normalize_severity(title, description):
    text = (title + " " + description).lower()
    if any(word in text for word in ['stop', 'critical', 'danger', 'fire', 'catastrophic']):
        return 'critical'
    if any(word in text for word in ['severe', 'major', 'high']):
        return 'high'
    if any(word in text for word in ['warning', 'medium', 'moderate']):
        return 'medium'
    if any(word in text for word in ['low', 'minor', 'notice']):
        return 'low'
    return 'unknown'

def normalize_manufacturer(name):
    if not name: return None
    name = str(name).strip()
    mapping = {
        'vw': 'Volkswagen',
        'vag': 'Volkswagen Group',
        'mb': 'Mercedes-Benz',
        'merc': 'Mercedes-Benz',
        'bmw': 'BMW',
        'audi': 'Audi',
        'ford': 'Ford',
        'fiat': 'Fiat',
        'gm': 'General Motors'
    }
    return mapping.get(name.lower(), name)

def normalize_standard(std):
    if not std: return 'obd2'
    std = str(std).lower().replace('-', '').replace(' ', '')
    if 'obd' in std: return 'obd2'
    if 'j1939' in std: return 'j1939'
    if 'uds' in std: return 'uds'
    return 'proprietary'

def normalize_entry(raw_data):
    code = raw_data.get('code')
    if not code: return None
    code = str(code).strip().upper()
    if not code: return None
    
    title = raw_data.get('title', raw_data.get('description', 'No Title')[:50]).strip()
    description = raw_data.get('description', title).strip()
    
    mfr = normalize_manufacturer(raw_data.get('manufacturer'))
    locale = raw_data.get('locale', 'en-US')
    now = datetime.now().isoformat()
    
    generic_flag = raw_data.get('generic', is_generic(code))
    
    entry = {
        "id": str(uuid.uuid4()),
        "code": code,
        "code_type": "generic" if generic_flag else "manufacturer",
        "code_family": get_code_family(code),
        "standard": normalize_standard(raw_data.get('standard')),
        "system": normalize_system(code, raw_data.get('system')),
        "manufacturer": mfr,
        "locale": locale,
        "title": title,
        "description": description,
        "severity": normalize_severity(title, description),
        "symptoms": raw_data.get('symptoms', []),
        "possible_causes": raw_data.get('possible_causes', []),
        "possible_fixes": raw_data.get('possible_fixes', []),
        "metadata": {
            "confidence_score": float(raw_data.get('metadata', {}).get('confidence', raw_data.get('confidence', 0.5))),
            "source_attribution": raw_data.get('metadata', {}).get('sources', raw_data.get('sources', [])),
            "is_reviewed": raw_data.get('metadata', {}).get('reviewed', False)
        },
        "created_at": now,
        "updated_at": now
    }
    return entry
