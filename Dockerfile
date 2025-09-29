# Use Python slim image
FROM python:3.9-slim

# Set working directory inside container
WORKDIR /app

# Copy only requirements first for caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy all code (assumes Jenkins workspace has cloned repo)
COPY . .

# Set default command to run both ETL scripts sequentially
CMD ["sh", "-c", "python etl_historical.py && python etl_daily.py"]
