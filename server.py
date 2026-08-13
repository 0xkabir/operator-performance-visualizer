import os
import duckdb
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="PIB Dashboard API")

# Configure CORS to allow your Cloudflare Pages frontend to fetch data
app.add_middleware(
    CORSMiddleware,
    # For production security, replace "*" with ["https://sol-pib-deduction.pages.dev"]
    allow_origins=["*"], 
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# Render will securely inject this environment variable at runtime
MOTHERDUCK_TOKEN = os.getenv("MOTHERDUCK_TOKEN")
DATABASE = "operator_performance"
TABLE = "pib_data"

@app.get("/api/data")
def get_dashboard_data():
    if not MOTHERDUCK_TOKEN:
        raise HTTPException(status_code=500, detail="Server misconfiguration: Missing MotherDuck token.")
        
    try:
        # Connect to MotherDuck
        con = duckdb.connect(f"md:?motherduck_token={MOTHERDUCK_TOKEN}")
        
        # Fetch all records. MotherDuck executes this rapidly in the cloud.
        query = f"SELECT * FROM {DATABASE}.main.{TABLE}"
        df = con.sql(query).df()
        
        # Convert date objects to strings so FastAPI can serialize them to JSON
        if 'date' in df.columns:
            df['date'] = df['date'].astype(str)
            
        # Convert DataFrame to a list of dictionaries 
        # (This perfectly matches the RAW_DATA structure your frontend expects)
        records = df.to_dict(orient="records")
        
        con.close()
        return records
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
