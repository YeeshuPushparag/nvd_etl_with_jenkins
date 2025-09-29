# Use official Python slim image
FROM python:3.9-slim

# Set a working directory inside the container
WORKDIR /app

# Copy requirements file first (helps caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Copy the rest of your ETL scripts into the container
COPY . .

# Set environment variables defaults (can be overridden by Jenkins)
ENV AWS_REGION=ap-south-1 \
    S3_BUCKET=nvd-bucket-pushparag \
    S3_PREFIX=etl/nvd \
    SNOWFLAKE_ACCOUNT=xn28036.ap-southeast-1 \
    SNOWFLAKE_WAREHOUSE=MY_WH \
    SNOWFLAKE_DATABASE=NVD_DB \
    SNOWFLAKE_SCHEMA=NVD_SCHEMA \
    SNOWFLAKE_TABLE=NVD_TABLE

# Default command: keep container alive (override in Jenkins)
CMD ["sleep", "infinity"]
