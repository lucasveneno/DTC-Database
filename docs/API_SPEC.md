# DTC Canonical Platform API Specification

## Overview
The DTC Canonical Platform API provides a high-performance, locale-aware interface for diagnostic trouble codes. It supports generic and manufacturer-specific definitions, hybrid search (trigram + full-text), and diagnostic trends.

## Authentication
All requests require a valid API key passed in the `X-API-Key` header.
- **Default Dev Key**: `dev_key_2026`

## Endpoints

### 1. Lookup DTC
Returns full diagnostic information for a specific code.

- **URL**: `/dtc/{code}`
- **Method**: `GET`
- **Parameters**:
  - `code` (path, required): The DTC code (e.g., `P0101`, `C0110`).
  - `locale` (query, optional): Filter definitions by locale (e.g., `pt-BR`, `en-US`).
- **Response**: `DTCResponse` object containing system, severity, and a list of definitions.

### 2. Search
Performs a hybrid fuzzy search across descriptions.

- **URL**: `/search`
- **Method**: `GET`
- **Parameters**:
  - `q` (query, required): Search query (min 2 characters).
  - `locale` (query, optional): Filter by locale.
  - `limit` (query, optional): Number of results (default 20).
  - `offset` (query, optional): Pagination offset.
- **Response**: 
```json
{
  "results": [
    {
      "def_id": 123,
      "code": "P0300",
      "description": "...",
      "manufacturer": null,
      "locale": "en-US",
      "rank": 0.8,
      "sim": 0.9
    }
  ],
  "suggestion": "P0301"
}
```

### 3. Diagnostic Trends
Returns the most searched codes in the last 7 days.

- **URL**: `/trends`
- **Method**: `GET`
- **Parameters**:
  - `limit` (query, optional): Number of trends to return (default 10).
- **Response**: List of codes and their hit counts.

### 4. System Stats
Returns high-level platform metrics.

- **URL**: `/stats`
- **Method**: `GET`
- **Response**: Object containing total codes, definitions, and locale coverage.

### 5. Health Check
- **URL**: `/health`
- **Method**: `GET`

## Data Models

### DTCResponse
```json
{
  "code": "P0300",
  "standard": "OBD-II",
  "type": "generic",
  "system": "Powertrain",
  "severity": "UNKNOWN",
  "definitions": [
    {
      "manufacturer": null,
      "description": "Uno ou vários cilindros – falsa explosão detectada",
      "source": "dicas_auto_br",
      "priority": 50,
      "is_preferred": true,
      "locale": "pt-BR",
      "causes": []
    }
  ]
}
```

## Locale Support
The platform currently supports:
- `en-US` (English, United States) - Primary
- `pt-BR` (Portuguese, Brazil) - Fully Ingested

## Performance
- **Database**: PostgreSQL 16 with `pg_trgm` and `gin` indexes.
- **Caching**: Redis 7.x (Default TTL: 1 hour).
- **Avg Latency**: < 5ms for cached lookups.
