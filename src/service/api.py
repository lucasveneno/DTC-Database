# platform/api.py
from fastapi import FastAPI, HTTPException, Query, Header, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import redis
import json

app = FastAPI(title="DTC Canonical Platform API")

# Enable CORS for the dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
DB_URL = os.getenv("DATABASE_URL", "postgresql://dtc_admin:password123@localhost:5433/dtc_platform")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6380/0")

@app.get("/")
async def get_dashboard():
    return FileResponse("dashboard.html")

# Security Dependency
async def verify_api_key(x_api_key: str = Header(...)):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute("SELECT id, plan_tier FROM api_keys WHERE key_value = %s AND is_active = TRUE", (x_api_key,))
    res = cur.fetchone()
    cur.close()
    conn.close()
    
    if not res:
        raise HTTPException(status_code=403, detail="Invalid or inactive API Key")
    return {"id": res[0], "tier": res[1]}

# Analytics Logic
def log_analytics(code_id: Optional[int], query_text: Optional[str], api_key_id: int, locale: Optional[str]):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO search_analytics (code_id, query_text, locale, api_key_id) VALUES (%s, %s, %s, %s)",
        (code_id, query_text, locale, api_key_id)
    )
    conn.commit()
    cur.close()
    conn.close()

# Connection Pools (Simple for now)
def get_db():
    conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
    try:
        yield conn
    finally:
        conn.close()

cache = redis.from_url(REDIS_URL)

# Models
class DTCCause(BaseModel):
    name: str

class DTCDefinition(BaseModel):
    manufacturer: Optional[str]
    description: str
    source: str
    priority: int
    is_preferred: bool
    locale: str
    causes: List[DTCCause] = []
    symptoms: List[str] = []
    fixes: List[str] = []

class DTCResponse(BaseModel):
    code: str
    standard: str
    type: str
    system: str
    severity: str
    definitions: List[DTCDefinition]
    suggestion: Optional[str] = None

# Hybrid Search Query
HYBRID_SEARCH_QUERY = """
WITH search_results AS (
    SELECT 
        d.id as def_id,
        c.code,
        c.standard,
        d.description,
        m.name as manufacturer,
        d.locale,
        ts_rank(d.search_vector, plainto_tsquery('english', %s)) AS rank,
        similarity(d.description, %s) AS sim
    FROM dtc_definitions d
    JOIN dtc_codes c ON d.code_id = c.id
    LEFT JOIN manufacturers m ON d.manufacturer_id = m.id
    WHERE 
        (d.search_vector @@ plainto_tsquery('english', %s) OR d.description %% %s)
        AND (%s IS NULL OR d.locale = %s)
)
SELECT * FROM search_results
ORDER BY (rank * 0.7 + sim * 0.3) DESC
LIMIT %s OFFSET %s;
"""

@app.get("/dtc/{code}", response_model=DTCResponse)
def get_dtc(code: str, background_tasks: BackgroundTasks, locale: Optional[str] = None, auth: dict = Depends(verify_api_key)):
    code = code.upper()
    
    # Check cache
    cache_key = f"dtc:{code}:{locale}"
    cached = cache.get(cache_key)
    if cached:
        # Note: We still want to log analytics even on cache hit
        # But we need the code_id. In production, we'd cache the code_id too.
        return json.loads(cached)

    conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()
    
    cur.execute("""
        SELECT 
            c.code, c.standard, c.code_type as type, 
            s.name as system, sev.level as severity,
            c.id as code_id
        FROM dtc_codes c
        JOIN systems s ON c.system_id = s.id
        JOIN severities sev ON c.severity_id = sev.id
        WHERE c.code = %s
    """, (code,))
    
    base_info = cur.fetchone()
    if not base_info:
        raise HTTPException(status_code=404, detail="Code not found")

    # Log analytics in background
    background_tasks.add_task(log_analytics, base_info['code_id'], None, auth['id'], locale)

    # Fetch Definitions with their Causes
    query = """
        SELECT 
            d.id as def_id,
            m.name as manufacturer, d.description, d.source, 
            d.priority, d.is_preferred, d.locale
        FROM dtc_definitions d
        LEFT JOIN manufacturers m ON d.manufacturer_id = m.id
        WHERE d.code_id = %s
    """
    params = [base_info['code_id']]
    
    if locale:
        query += " AND d.locale = %s"
        params.append(locale)
        
    query += " ORDER BY d.priority DESC, d.is_preferred DESC"
    
    cur.execute(query, tuple(params))
    definitions_raw = cur.fetchall()
    
    definitions = []
    for d_raw in definitions_raw:
        # Fetch Causes for each definition
        cur.execute("""
            SELECT c.name FROM dtc_causes c
            JOIN definition_causes dc ON c.id = dc.cause_id
            WHERE dc.definition_id = %s
        """, (d_raw['def_id'],))
        causes = cur.fetchall()
        
        # Fetch Symptoms
        cur.execute("""
            SELECT s.name FROM dtc_symptoms s 
            JOIN definition_symptoms ds ON s.id = ds.symptom_id 
            WHERE ds.definition_id = %s
        """, (d_raw['def_id'],))
        symptoms = [s['name'] for s in cur.fetchall()]

        # Fetch Fixes
        cur.execute("""
            SELECT f.name FROM dtc_fixes f 
            JOIN definition_fixes df ON f.id = df.fix_id 
            WHERE df.definition_id = %s
        """, (d_raw['def_id'],))
        fixes = [f['name'] for f in cur.fetchall()]
        
        definitions.append({
            **d_raw,
            "causes": causes,
            "symptoms": symptoms,
            "fixes": fixes
        })
    
    response = {
        **base_info,
        "definitions": definitions
    }
    
    # Store in cache for 1 hour
    cache.setex(cache_key, 3600, json.dumps(response))
    
    cur.close()
    conn.close()
    return response

@app.get("/search")
def search(q: str = Query(..., min_length=2), background_tasks: BackgroundTasks = BackgroundTasks(), locale: Optional[str] = None, limit: int = 20, offset: int = 0, auth: dict = Depends(verify_api_key)):
    background_tasks.add_task(log_analytics, None, q, auth['id'], locale)
    
    cache_key = f"search:{q}:{locale}:{limit}:{offset}"
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)

    conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()
    
    cur.execute(HYBRID_SEARCH_QUERY, (q, q, q, q, locale, locale, limit, offset))
    results = cur.fetchall()
    
    # Get total count for pagination
    COUNT_QUERY = """
    SELECT count(*) 
    FROM dtc_definitions d
    JOIN dtc_codes c ON d.code_id = c.id
    WHERE 
        (d.search_vector @@ plainto_tsquery('english', %s) OR d.description % %s)
        AND (%s IS NULL OR d.locale = %s)
    """
    cur.execute(COUNT_QUERY, (q, q, locale, locale))
    total = cur.fetchone()['count']

    suggestion = None
    if not results or (results and results[0].get('sim', 0) < 0.3):
        # Try to find a suggestion
        cur.execute("SELECT code FROM dtc_codes WHERE similarity(code, %s) > 0.4 ORDER BY similarity(code, %s) DESC LIMIT 1", (q.upper(), q.upper()))
        s_res = cur.fetchone()
        if s_res:
            suggestion = s_res['code']

    response = {
        "results": results,
        "suggestion": suggestion,
        "total": total,
        "limit": limit,
        "offset": offset
    }
    
    cache.setex(cache_key, 3600, json.dumps(response))
    
    cur.close()
    conn.close()
    return response

@app.get("/stats")
def get_stats():
    cache_key = "stats:global"
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)

    conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()
    
    cur.execute("SELECT count(*) FROM dtc_codes")
    total_codes = cur.fetchone()['count']
    
    cur.execute("SELECT count(*) FROM dtc_definitions")
    total_definitions = cur.fetchone()['count']
    
    cur.execute("SELECT count(*) FROM dtc_causes")
    total_causes = cur.fetchone()['count']
    
    cur.execute("SELECT count(DISTINCT code_id) FROM dtc_definitions WHERE locale = 'pt-BR'")
    pt_coverage = cur.fetchone()['count']
    
    cur.execute("SELECT count(*) FROM search_analytics")
    total_searches = cur.fetchone()['count']

    cur.execute("SELECT count(*) FROM search_analytics WHERE created_at > NOW() - INTERVAL '24 hours'")
    searches_24h = cur.fetchone()['count']
    
    cur.execute("SELECT name, count(*) as count FROM systems s JOIN dtc_codes c ON s.id = c.system_id GROUP BY name")
    system_distribution = cur.fetchall()
    
    cur.close()
    conn.close()
    
    response = {
        "total_unique_codes": total_codes,
        "total_definitions": total_definitions,
        "enriched_causes": total_causes,
        "portuguese_coverage": pt_coverage,
        "total_searches": total_searches,
        "searches_24h": searches_24h,
        "system_distribution": system_distribution
    }
    
    cache.setex(cache_key, 300, json.dumps(response)) # 5 min cache
    return response

@app.get("/trends")
def get_trends(limit: int = 10, auth: dict = Depends(verify_api_key)):
    """Returns the most searched codes in the last 7 days"""
    cache_key = f"trends:{limit}"
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)

    conn = psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()
    
    cur.execute("""
        SELECT c.code, count(*) as hit_count
        FROM search_analytics a
        JOIN dtc_codes c ON a.code_id = c.id
        WHERE a.timestamp > NOW() - INTERVAL '7 days'
        GROUP BY c.code
        ORDER BY hit_count DESC
        LIMIT %s
    """, (limit,))
    
    trends = cur.fetchall()
    cur.close()
    conn.close()
    
    cache.setex(cache_key, 60, json.dumps(trends)) # 1 min cache
    return trends

@app.get("/health")
def health():
    return {"status": "ok"}
