# Automotive DTC Codes Platform

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python: 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Docker: Ready](https://img.shields.io/badge/Docker-Ready-blue.svg)
![API: FastAPI](https://img.shields.io/badge/API-FastAPI-emerald.svg)

This project provides a professional database and service architecture for managing automotive Diagnostic Trouble Codes (DTCs). It consolidates disparate datasets into a normalized relational schema, offering low-latency search and enriched diagnostic metadata.

![Dashboard Preview](docs/assets/dashboard_preview.png)

The platform is designed for automotive service providers, diagnostic tool developers, and fleet management systems requiring a reliable source for fault code interpretations.

- **Canonical Data Model**: Strict JSON schema enforcement for diagnostic accuracy across diverse datasets.
- **Intelligent Search**: Native hybrid search (FTS + Trigram) with "Did you mean?" suggestions and fuzzy matching.
- **Real-time Analytics**: Built-in tracking for search trends, throughput, and system health.
- **High-Performance API**: Redis-backed caching and server-side pagination for low-latency responses.
- **Diagnostic Metadata**: Structured mapping for symptoms, probable causes, and fixes across multiple locales (EN-US, PT-BR).
- **Flexible Pipeline**: Support for JSON, CSV, and PDF extraction with integrated OCR fallback for legacy manuals.
- **Static API & GitHub Pages**: Automated generation of a zero-cost, high-availability JSON API served directly via GitHub Pages.
- **Portable Export**: Utility to generate lightweight SQLite versions for offline or mobile diagnostic tools.

## Project Structure

- `data/`: Raw source files and processed datasets.
- `docs/`: API specifications and technical documentation.
- `schema/`: Database migrations and JSON validation schemas.
- `src/pipeline/`: Extraction, normalization, and export utilities.
- `src/service/`: API implementation (FastAPI), CLI tools, and monitoring dashboard.

## Installation

The environment is containerized using Docker to ensure consistency.

### Prerequisites

- Docker and Docker Compose
- Python 3.10 or higher

### Initialization

Run the setup script to provision the infrastructure and ingest the data:

```bash
./setup.sh
```

The script initializes the PostgreSQL and Redis instances, applies the database schema, and executes the ingestion pipeline.

## Usage

### Command-Line Interface

The CLI supports direct lookups and fuzzy searches:

```bash
# Detailed diagnostic lookup
python src/service/cli.py lookup P0300

# Search by symptom or description
python src/service/cli.py search "misfire" --locale pt-BR
```

### REST API

The API is accessible at `http://localhost:8000`. Authenticate requests using the `X-API-Key` header.

Interactive documentation is available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

```bash
curl -H "X-API-Key: dev_key_2026" "http://localhost:8000/search?q=P010"
```

## Static API (GitHub Pages)

For zero-cost, serverless integration, the platform exports a static version of the database. This is ideal for lightweight frontends or public-facing documentation.

- **Landing Page & Search**: Accessible via `https://lucasveneno.github.io/dtc/`
- **Lookup Endpoint**: `https://lucasveneno.github.io/dtc/api/dtc/{CODE}.json`
- **Batch Grouping**: `https://lucasveneno.github.io/dtc/api/dtc/{PREFIX}xx.json`

Files are automatically generated into the `docs/` directory during the pipeline execution.

## Data Pipeline

The platform follows a four-stage data lifecycle:

1. **Extraction**: Automated parsing of manufacturer manuals (PDF) with optional OCR fallback for scanned legacy documents.
2. **Normalization**: Standardizing data against the project's canonical JSON schema (standardized enums, UUIDs).
3. **Ingestion**: Transactional loading into PostgreSQL with optimized search indexing and analytics logging.
4. **Export**: Generation of portable SQLite databases for edge-computing and mobile scanner applications.

## License

This project is licensed under the MIT License.

## Author

Developed by [Lucas Veneno](https://lucasveneno.com).
