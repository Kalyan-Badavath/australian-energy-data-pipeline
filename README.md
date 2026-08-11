# Australian Energy Data Pipeline

An end-to-end data engineering and analytics project that collects Australian electricity market data from AEMO, transforms and validates the data, stores it in PostgreSQL, and presents market insights through an interactive Streamlit dashboard.

## Project Overview

The project processes regional electricity market data for the five National Electricity Market regions:

- NSW1
- QLD1
- SA1
- TAS1
- VIC1

The pipeline handles both current and historical AEMO Public Prices data and creates a structured dataset containing electricity prices, demand, generation, load, and net interchange information.

## Architecture

```text
AEMO Public Prices
        |
        v
Python Ingestion
        |
        v
Data Transformation
        |
        v
Data Quality & Deduplication
        |
        v
PostgreSQL
        |
        v
SQL Analytics
        |
        v
Streamlit Dashboard
```

## Features

- Downloads current AEMO Public Prices data
- Supports historical monthly data ingestion
- Handles ZIP and nested ZIP archives
- Extracts DREGION market records
- Cleans and validates market data
- Removes duplicate records
- Filters non-standard intervention records
- Loads data incrementally into PostgreSQL
- Prevents duplicate database inserts
- Provides SQL-based market analysis
- Interactive Streamlit dashboard
- Region and date filtering
- Electricity price and demand trends
- Regional market comparisons
- Extreme price event analysis

## Technology Stack

- Python
- pandas
- PostgreSQL
- SQLAlchemy
- Streamlit
- Plotly
- Requests
- BeautifulSoup

## Project Structure

```text
Australian Energy Data Pipeline/
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   ├── historical_raw/
│   └── processed/
├── sql/
│   └── analytics.sql
├── src/
│   ├── ingestion.py
│   ├── historical_ingestion.py
│   ├── transform.py
│   ├── historical_transform.py
│   ├── load.py
│   └── pipeline.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Setup

Install the required Python packages:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` and provide your PostgreSQL configuration.

Run the ETL pipeline:

```bash
python src/pipeline.py
```

Start the dashboard:

```bash
python -m streamlit run dashboard/app.py
```

## Data Source

Data is sourced from AEMO's publicly available National Electricity Market Public Prices reports.

## Dashboard

The Streamlit dashboard provides:

- Market overview KPIs
- Electricity price trends
- Electricity demand trends
- Regional price and demand comparisons
- Extreme price event detection
- Price distribution analysis
- Regional statistics
- Filtered market data exploration

## Data Coverage

The project was tested with 5-minute regional market data across NSW, Queensland, South Australia, Tasmania, and Victoria.

## Author

Kalyan Badavath

## Dashboard Preview

### Market Overview
![Market Overview](screenshots/market-overview.png)

### Regional Comparison
![Regional Comparison](screenshots/regional-comparison.png)

### High-Price Intervals
![High-Price Intervals](screenshots/high-price-intervals.png)

### Price Distribution and Regional Statistics
![Price Distribution](screenshots/price-distribution.png)
