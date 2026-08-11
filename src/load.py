from pathlib import Path
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# project path

project_root = Path(__file__).resolve().parent.parent
processed_folder = (
    project_root
    / "data"
    / "processed"
)

env_path = project_root / ".env"

# load environmental variables

load_dotenv(env_path)
db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")

required_variables = {
    "DB_HOST": db_host,
    "DB_PORT": db_port,
    "DB_NAME": db_name,
    "DB_USER": db_user,
    "DB_PASSWORD": db_password,
}

missing_variables = [
    name
    for name, value in required_variables.items()
    if not value
]

if missing_variables:
    raise RuntimeError(
        f"Missing environment variables: "
        f"{missing_variables}"
    )

print(
    "Environment variables loaded successfully."
)

# database connection

database_url = (
    f"postgresql+psycopg2://"
    f"{db_user}:{db_password}"
    f"@{db_host}:{db_port}/{db_name}"
)

engine = create_engine(
    database_url
)

with engine.connect() as connection:

    connection.execute(
        text("SELECT 1")
    )

print(
    "Connected to PostgreSQL successfully."
)
# files to load

files_to_load = [
    processed_folder
    / "historical_regional_prices.csv",

    processed_folder
    / "regional_prices.csv",
]

# insert query

insert_query = text(
    """
    INSERT INTO regional_prices (
        settlement_date,
        region_id,
        intervention,
        rrp,
        total_demand,
        dispatchable_generation,
        dispatchable_load,
        net_interchange
    )

    VALUES (
        :settlement_date,
        :region_id,
        :intervention,
        :rrp,
        :total_demand,
        :dispatchable_generation,
        :dispatchable_load,
        :net_interchange
    )

    ON CONFLICT (
        settlement_date,
        region_id
    )

    DO NOTHING;
    """
)

# load each dataset

total_processed = 0
total_inserted = 0

for csv_path in files_to_load:

    print("\n================================")
    print(f"PROCESSING: {csv_path.name}")
    print("================================")

    if not csv_path.exists():

        print(
            "File not found. Skipping."
        )

        continue

    df = pd.read_csv(
        csv_path,
        parse_dates=[
            "settlement_date"
        ]
    )

    print(
        f"Records available: "
        f"{len(df):,}"
    )

    total_processed += len(df)
    # load in chunks

    chunk_size = 5000

    file_inserted = 0

    for start in range(
        0,
        len(df),
        chunk_size
    ):

        chunk = df.iloc[
            start:start + chunk_size
        ]

        records = chunk.to_dict(
            orient="records"
        )

        with engine.begin() as connection:

            result = connection.execute(
                insert_query,
                records
            )

            inserted = (
                result.rowcount
                if result.rowcount > 0
                else 0
            )

            file_inserted += inserted

    total_inserted += file_inserted

    print(
        f"New records inserted: "
        f"{file_inserted:,}"
    )
# database summary

with engine.connect() as connection:

    total_records = connection.execute(
        text(
            """
            SELECT COUNT(*)
            FROM regional_prices;
            """
        )
    ).scalar()

    minimum_date = connection.execute(
        text(
            """
            SELECT MIN(settlement_date)
            FROM regional_prices;
            """
        )
    ).scalar()

    maximum_date = connection.execute(
        text(
            """
            SELECT MAX(settlement_date)
            FROM regional_prices;
            """
        )
    ).scalar()
# final summary

print(
    f"\nRecords processed: "
    f"{total_processed:,}"
)

print(
    f"New records inserted: "
    f"{total_inserted:,}"
)

print(
    f"Total database records: "
    f"{total_records:,}"
)

print("\nDatabase date range:")

print(
    minimum_date,
    "→",
    maximum_date
)
