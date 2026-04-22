-- Production Schema for DTC Canonical Platform

-- Enable extensions for search
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Clean slate for setup
DROP TABLE IF EXISTS definition_fixes CASCADE;
DROP TABLE IF EXISTS definition_causes CASCADE;
DROP TABLE IF EXISTS definition_symptoms CASCADE;
DROP TABLE IF EXISTS dtc_fixes CASCADE;
DROP TABLE IF EXISTS dtc_causes CASCADE;
DROP TABLE IF EXISTS dtc_symptoms CASCADE;
DROP TABLE IF EXISTS dtc_definitions CASCADE;
DROP TABLE IF EXISTS dtc_codes CASCADE;
DROP TABLE IF EXISTS manufacturers CASCADE;
DROP TABLE IF EXISTS severities CASCADE;
DROP TABLE IF EXISTS systems CASCADE;

-- 1. Normalized Entities
CREATE TABLE IF NOT EXISTS manufacturers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS systems (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    slug VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS severities (
    id SERIAL PRIMARY KEY,
    level VARCHAR(20) UNIQUE NOT NULL,
    slug VARCHAR(20) UNIQUE NOT NULL,
    score INTEGER DEFAULT 0 -- Severity weight
);

-- 2. Core Diagnostic Layer
CREATE TABLE IF NOT EXISTS dtc_codes (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    standard VARCHAR(50) NOT NULL, -- 'obd2', 'j1939', 'uds'
    code_type VARCHAR(20) NOT NULL, -- 'generic', 'manufacturer'
    code_family VARCHAR(10), -- 'P', 'B', 'C', 'U', 'numeric'
    system_id INTEGER REFERENCES systems(id),
    severity_id INTEGER REFERENCES severities(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Unique constraint for codes within a standard
CREATE UNIQUE INDEX IF NOT EXISTS uniq_code_standard ON dtc_codes(code, standard);

-- 3. Context & Authority Layer
CREATE TABLE IF NOT EXISTS dtc_definitions (
    id SERIAL PRIMARY KEY,
    code_id INTEGER REFERENCES dtc_codes(id) ON DELETE CASCADE,
    manufacturer_id INTEGER REFERENCES manufacturers(id), -- NULL if generic
    description TEXT NOT NULL,
    source VARCHAR(100),
    priority INTEGER DEFAULT 0, -- Higher = More Authoritative
    is_preferred BOOLEAN DEFAULT FALSE,
    locale VARCHAR(10) DEFAULT 'en-US',
    -- Automated FTS Column
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('simple', coalesce(description, ''))
    ) STORED
);

-- Unique constraint for definitions (handling NULL manufacturer_id and source)
CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_definition ON dtc_definitions (code_id, COALESCE(manufacturer_id, 0), locale, COALESCE(source, 'unknown'));

CREATE INDEX IF NOT EXISTS idx_fts_gin ON dtc_definitions USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_trgm_gin ON dtc_definitions USING GIN(description gin_trgm_ops);

-- 4. Normalized Enrichment Layer (The Moat)
CREATE TABLE IF NOT EXISTS dtc_symptoms (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS dtc_causes (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS dtc_fixes (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL
);

-- Junction Tables
CREATE TABLE IF NOT EXISTS definition_symptoms (
    definition_id INTEGER REFERENCES dtc_definitions(id) ON DELETE CASCADE,
    symptom_id INTEGER REFERENCES dtc_symptoms(id) ON DELETE CASCADE,
    PRIMARY KEY (definition_id, symptom_id)
);

CREATE TABLE IF NOT EXISTS definition_causes (
    definition_id INTEGER REFERENCES dtc_definitions(id) ON DELETE CASCADE,
    cause_id INTEGER REFERENCES dtc_causes(id) ON DELETE CASCADE,
    PRIMARY KEY (definition_id, cause_id)
);

CREATE TABLE IF NOT EXISTS definition_fixes (
    definition_id INTEGER REFERENCES dtc_definitions(id) ON DELETE CASCADE,
    fix_id INTEGER REFERENCES dtc_fixes(id) ON DELETE CASCADE,
    PRIMARY KEY (definition_id, fix_id)
);

-- 5. Analytics & Usage Layer
CREATE TABLE IF NOT EXISTS api_keys (
    id SERIAL PRIMARY KEY,
    key_value VARCHAR(100) UNIQUE NOT NULL,
    owner_name VARCHAR(100),
    plan_tier VARCHAR(20) DEFAULT 'free', -- 'free', 'pro', 'enterprise'
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS search_analytics (
    id SERIAL PRIMARY KEY,
    code_id INTEGER REFERENCES dtc_codes(id) ON DELETE SET NULL,
    query_text TEXT,
    api_key_id INTEGER REFERENCES api_keys(id) ON DELETE SET NULL,
    locale VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed an initial dev key
INSERT INTO api_keys (key_value, owner_name, plan_tier) 
VALUES ('dev_key_2026', 'Platform Developer', 'enterprise')
ON CONFLICT (key_value) DO NOTHING;
