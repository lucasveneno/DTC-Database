import pytest
import sys
import os

# Add src/pipeline to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../src/pipeline")))

from normalize import normalize_entry, normalize_manufacturer, is_generic

def test_normalize_manufacturer():
    assert normalize_manufacturer("vw") == "Volkswagen"
    assert normalize_manufacturer("mb") == "Mercedes-Benz"
    assert normalize_manufacturer("Generic") == "Generic"
    assert normalize_manufacturer(None) is None

def test_is_generic():
    assert is_generic("P0101") is True
    assert is_generic("P1101") is False
    assert is_generic("P2101") is True
    assert is_generic("B0101") is True
    assert is_generic("U0101") is True

def test_normalize_entry_basic():
    raw = {
        "code": "p0101",
        "description": "Mass Air Flow Sensor Circuit Range/Performance",
        "locale": "en-US"
    }
    entry = normalize_entry(raw)
    assert entry["code"] == "P0101"
    assert entry["system"] == "powertrain"
    assert entry["code_type"] == "generic"
    assert entry["locale"] == "en-US"

def test_normalize_entry_portuguese():
    raw = {
        "code": "P0300",
        "description": "Falsa explosão detectada",
        "locale": "pt-BR",
        "metadata": {
            "sources": ["test_source"],
            "confidence": 0.9
        }
    }
    entry = normalize_entry(raw)
    assert entry["code"] == "P0300"
    assert entry["locale"] == "pt-BR"
    assert "test_source" in entry["metadata"]["source_attribution"]
    assert entry["metadata"]["confidence_score"] == 0.9

def test_normalize_entry_missing_fields():
    raw = {"code": "C0110"}
    entry = normalize_entry(raw)
    assert entry["code"] == "C0110"
    assert entry["description"] == "No Title"
    assert entry["system"] == "chassis"
