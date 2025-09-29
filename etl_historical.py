import os
import json
import gzip
import pandas as pd
from io import BytesIO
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
def list_s3_json_files(bucket: str, prefix: str):
    resp = s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)
    return [obj["Key"] for obj in resp.get("Contents", []) if obj["Key"].endswith(".json.gz")]

def read_json_from_s3(bucket: str, key: str):
    obj = s3_client.get_object(Bucket=bucket, Key=key)
    with gzip.GzipFile(fileobj=BytesIO(obj["Body"].read())) as f:
        return json.load(f)

def transform_nvd_json(data: dict):
    records = []
    for item in data.get("vulnerabilities", []):
        cve = item.get("cve", {})
        published = pd.to_datetime(cve.get("published"), utc=True) if cve.get("published") else None
        last_modified = pd.to_datetime(cve.get("lastModified"), utc=True) if cve.get("lastModified") else None

        # Format timestamps to ISO 8601 with Z
        published_str = published.strftime('%Y-%m-%dT%H:%M:%S.%fZ') if published else None
        last_modified_str = last_modified.strftime('%Y-%m-%dT%H:%M:%S.%fZ') if last_modified else None

        records.append({
            "id": cve.get("id"),
            "published": published_str,
            "lastModified": last_modified_str,
            "descriptions": " | ".join(
                [d["value"] for d in cve.get("descriptions", []) if d.get("lang")=="en"]
            )
        })
    return pd.DataFrame(records)

def save_df_to_s3_csv(df: pd.DataFrame, year: str):
    # Replace newlines in descriptions
    df["descriptions"] = df["descriptions"].str.replace("\n", " ", regex=False)
    
    # Save to CSV with quoting all fields
    csv_buffer = df.to_csv(index=False, quoting=1, sep=",").encode("utf-8")  # quoting=1 -> csv.QUOTE_ALL
    s3_key = f"{S3_PREFIX}/{year}.csv"
    s3_client.put_object(Bucket=S3_BUCKET, Key=s3_key, Body=csv_buffer)
    print(f"Saved CSV to S3: {s3_key}")
    return s3_key

def load_csv_to_snowflake(s3_key: str, table: str):
    conn = get_snowflake_conn()
    cur = conn.cursor()
    
    # Create table if not exists
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {table} (
            id STRING,
            published STRING,
            lastModified STRING,
            descriptions STRING
        )
    """)
    
    # Copy CSV from S3 into Snowflake
    cur.execute(f"""
        COPY INTO {table}
        FROM 's3://{S3_BUCKET}/{s3_key}'
        CREDENTIALS=(AWS_KEY_ID='{AWS_ACCESS_KEY}' AWS_SECRET_KEY='{AWS_SECRET_KEY}')
        FILE_FORMAT=(TYPE=CSV FIELD_OPTIONALLY_ENCLOSED_BY='"' SKIP_HEADER=1)
    """)
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"Loaded CSV {s3_key} into Snowflake table {table}")

# ------------------ Main ETL ------------------
if __name__ == "__main__":
    print("Listing historical NVD JSON files from S3...")
    files = list_s3_json_files(S3_BUCKET, S3_PREFIX)
    
    if not files:
        print("No historical JSON files found in S3. Exiting.")
        exit(0)

    for key in files:
        print(f"Processing file: {key}")
        year = key.split("-")[-1].replace(".json.gz", "")
        data = read_json_from_s3(S3_BUCKET, key)
        df = transform_nvd_json(data)
        if not df.empty:
            csv_key = save_df_to_s3_csv(df, year)
            load_csv_to_snowflake(csv_key, SNOWFLAKE_TABLE)
        else:
            print(f"No CVE records found in {key}")
