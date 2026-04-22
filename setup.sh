#!/bin/bash
# DTC Platform Setup Script

echo "--- Starting DTC Platform Setup ---"

# 1. Start Infrastructure
echo "Starting containers (PostgreSQL, Redis)..."
docker-compose -f src/service/docker-compose.yml up -d

# 2. Wait for Database
echo "Waiting for database to initialize..."
sleep 5

# 3. Initialize Schema
echo "Initializing relational schema..."
docker exec -i dtc_db psql -U dtc_admin -d dtc_platform < schema/schema.sql

# 4. Activate Environment
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
else
    echo "Warning: venv not found. Please run 'python3 -m venv venv && pip install -r requirements.txt' if needed."
fi

# 5. Run Pipeline
echo "Running ingestion pipeline..."
export DATABASE_URL="postgresql://dtc_admin:password123@localhost:5433/dtc_platform"

# Extract data (Portuguese)
python3 src/pipeline/extract_dicas.py data/raw/dicas_raw.txt
python3 src/pipeline/extract_aptta.py

# Merge raw data
python3 src/pipeline/mega_merge.py

# Export Static API for GitHub Pages
python3 src/pipeline/export_static_api.py

# Ingest into DB
python3 src/service/ingest.py

echo "--- Platform setup complete ---"
echo "API: http://localhost:8000"
echo "Dashboard: http://localhost:8000/dashboard"
echo "CLI: python3 src/service/cli.py lookup P0101"
