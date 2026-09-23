import os
import duckdb
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="PIB Dashboard API")

# Production CORS Configuration
# Locks down API access strictly to your Cloudflare Pages frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://sol-pib-deduction.pages.dev"], 
    allow_credentials=False,
    allow_methods=["GET", "HEAD"], 
    allow_headers=["*"],
)

MOTHERDUCK_TOKEN = os.getenv("MOTHERDUCK_TOKEN")
DATABASE = "operator_performance"
TABLE = "pib_data"

# Health Check endpoint required for Render to mark the deployment as "Live"
@app.get("/")
@app.head("/")
def health_check():
    return {"status": "healthy"}

@app.api_route("/api/data", methods=["GET", "HEAD"])
def get_dashboard_data():
    if not MOTHERDUCK_TOKEN:
        raise HTTPException(status_code=500, detail="Server misconfiguration: Missing MotherDuck token.")
        
    try:
        # Connect to MotherDuck
        con = duckdb.connect(f"md:?motherduck_token={MOTHERDUCK_TOKEN}")
        
        # 1. Protect Render instance by capping DuckDB's memory footprint
        con.execute("SET max_memory = '256MB';")
        
        # 2. Let DuckDB format the data as a JSON string directly in C++
        # This completely bypasses Pandas, saving hundreds of megabytes of RAM
        query = f"SELECT to_json(list(t)) FROM {DATABASE}.main.{TABLE} t"
        json_result = con.sql(query).fetchone()[0]
        
        con.close()
        
        # 3. Handle edge case for an empty table
        if json_result is None:
            json_result = "[]"
            
        # 4. Return the raw string directly
        # The frontend receives the exact same array of objects it expects, requiring 0 frontend changes
        return Response(content=json_result, media_type="application/json")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
