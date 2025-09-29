import os
import json
import gzip
import pandas as pd
from io import BytesIO
import requests
import boto3
import snowflake.connector
from dotenv import load_dotenv

# ------------------ Load Environment Variables ------------------
load_dotenv()

# AWS Config
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION")
S3_BUCKET = os.getenv("S3_BUCKET")
S3_PREFIX = os.getenv("S3_PREFIX")

# Snowflake Config
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD")
SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE")
SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE")
SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA")
SNOWFLAKE_TABLE = os.getenv("SNOWFLAKE_TABLE")

# NVD API Key
NVD_API_KEY = os.getenv("NVD_API_KEY")

# ------------------ AWS S3 Client ------------------
s3_client = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY,
    region_name=AWS_REGION
)

# ------------------ Snowflake Connection ------------------
def get_snowflake_conn():
    return snowflake.connector.connect(
        user=SNOWFLAKE_USER,
        password=SNOWFLAKE_PASSWORD,
        account=SNOWFLAKE_ACCOUNT,
        warehouse=SNOWFLAKE_WAREHOUSE,
        database=SNOWFLAKE_DATABASE,
        schema=SNOWFLAKE_SCHEMA
    )

# ------------------ ETL Functions ------------------
def get_latest_last_modified():
    """Get the latest lastModified timestamp from Snowflake as UTC datetime."""
    conn = get_snowflake_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT MAX(lastModified) FROM {SNOWFLAKE_TABLE}")
    latest = cur.fetchone()[0]
    cur.close()
    conn.close()
    
    if latest is not None:
        # Convert to pandas Timestamp with UTC
        latest = pd.to_datetime(latest, utc=True)
    return latest

def fetch_nvd_incremental(latest_ts, api_key=None):
    """Fetch CVEs from NVD modified since latest_ts."""
    headers = {"apiKey": api_key} if api_key else {}
    start = latest_ts.isoformat(timespec="milliseconds") + "Z" if latest_ts else None
    url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?lastModStartDate={start}" if start else "https://services.nvd.nist.gov/rest/json/cves/2.0"
    
    print(f"Fetching incremental CVEs since {start}...")
    resp = requests.get(url, headers=headers)
    
    if resp.status_code == 404:
        print("No new CVEs found.")
        return pd.DataFrame()
    
    data = resp.json()
    if not data.get("vulnerabilities"):
        print("No new CVEs found.")
        return pd.DataFrame()
    
    return transform_nvd_json(data)

def transform_nvd_json(data: dict):
    """Transform NVD JSON to DataFrame with proper UTC timestamps."""
    records = []
    for item in data.get("vulnerabilities", []):
        cve = item.get("cve", {})
        published = pd.to_datetime(cve.get("published"), utc=True) if cve.get("published") else None
        last_modified = pd.to_datetime(cve.get("lastModified"), utc=True) if cve.get("lastModified") else None
        records.append({
            "id": cve.get("id"),
            "published": published,
            "lastModified": last_modified,
            "descriptions": " | ".join([d["value"] for d in cve.get("descriptions", []) if d.get("lang")=="en"])
        })
    return pd.DataFrame(records)

def save_df_to_s3_csv(df: pd.DataFrame):
    """Save DataFrame to S3 as CSV and return the S3 key."""
    df["descriptions"] = df["descriptions"].str.replace("\n", " ", regex=False)
    csv_buffer = df.to_csv(index=False, quoting=1, sep=",").encode("utf-8")  # quoting=1 -> csv.QUOTE_ALL
    s3_key = f"{S3_PREFIX}/incremental_{pd.Timestamp.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    s3_client.put_object(Bucket=S3_BUCKET, Key=s3_key, Body=csv_buffer)
    print(f"Saved CSV to S3: {s3_key}")
    return s3_key

def upsert_snowflake(df: pd.DataFrame, table: str):
    """Upsert the incremental CVEs into Snowflake based on id."""
    if df.empty:
        print("No new or updated CVEs to upsert.")
        return
    
    csv_key = save_df_to_s3_csv(df)
    conn = get_snowflake_conn()
    cur = conn.cursor()
    
    # Create table if not exists
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {table} (
            id STRING,
            published TIMESTAMP,
            lastModified TIMESTAMP,
            descriptions STRING
        )
    """)
    
    # Stage CSV in Snowflake using COPY INTO temp table
    temp_table = f"{table}_TEMP"
    cur.execute(f"CREATE OR REPLACE TEMPORARY TABLE {temp_table} LIKE {table}")
    
    cur.execute(f"""
        COPY INTO {temp_table}
        FROM 's3://{S3_BUCKET}/{csv_key}'
        CREDENTIALS=(AWS_KEY_ID='{AWS_ACCESS_KEY}' AWS_SECRET_KEY='{AWS_SECRET_KEY}')
        FILE_FORMAT=(TYPE=CSV FIELD_OPTIONALLY_ENCLOSED_BY='"' SKIP_HEADER=1)
    """)
    
    # Upsert into main table
    cur.execute(f"""
        MERGE INTO {table} AS target
        USING {temp_table} AS src
        ON target.id = src.id
        WHEN MATCHED AND src.lastModified > target.lastModified THEN
            UPDATE SET
                published = src.published,
                lastModified = src.lastModified,
                descriptions = src.descriptions
        WHEN NOT MATCHED THEN
            INSERT (id, published, lastModified, descriptions)
            VALUES (src.id, src.published, src.lastModified, src.descriptions)
    """)
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"Upserted {len(df)} rows into Snowflake table {table}")

# ------------------ Main ------------------
if __name__ == "__main__":
    latest_ts = get_latest_last_modified()
    df_new = fetch_nvd_incremental(latest_ts, api_key=NVD_API_KEY)
    upsert_snowflake(df_new, SNOWFLAKE_TABLE)
