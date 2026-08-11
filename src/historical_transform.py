import csv
import io
import zipfile
from pathlib import Path
import pandas as pd
# path
project_root = Path(__file__).resolve().parent.parent

historical_folder = (
    project_root
    / "data"
    / "historical_raw"
)
processed_folder = (
    project_root
    / "data"
    / "processed"
)
processed_folder.mkdir(
    parents=True,
    exist_ok=True
)
# configuration

required_columns = [
    "SETTLEMENTDATE",
    "REGIONID",
    "INTERVENTION",
    "RRP",
    "TOTALDEMAND",
    "DISPATCHABLEGENERATION",
    "DISPATCHABLELOAD",
    "NETINTERCHANGE",
]
# function - read Dregion from csv bytes

def read_dregion_from_csv(csv_bytes):

    records = []

    text_stream = io.TextIOWrapper(
        io.BytesIO(csv_bytes),
        encoding="utf-8",
        errors="replace",
        newline=""
    )

    reader = csv.reader(text_stream)

    header = None
    column_positions = None

    for row in reader:

        if not row:
            continue

        # Dregion header
        if (
            len(row) > 1
            and row[0] == "I"
            and row[1] == "DREGION"
        ):

            header = row

            column_positions = {}

            for column in required_columns:

                if column in header:

                    column_positions[column] = (
                        header.index(column)
                    )

                else:

                    column_positions[column] = None

            continue

        # Dregion data
        if (
            len(row) > 1
            and row[0] == "D"
            and row[1] == "DREGION"
            and header is not None
        ):

            record = {}

            for column in required_columns:

                position = (
                    column_positions[column]
                )

                if (
                    position is not None
                    and position < len(row)
                ):

                    record[column] = row[position]

                else:

                    record[column] = None


            records.append(record)

    return records
# function - process inner zip
def process_inner_zip(zip_bytes):

    records = []

    with zipfile.ZipFile(
        io.BytesIO(zip_bytes),
        "r"
    ) as inner_zip:

        csv_files = [
            name
            for name in inner_zip.namelist()
            if name.lower().endswith(".csv")
        ]


        for csv_name in csv_files:

            csv_bytes = inner_zip.read(
                csv_name
            )

            csv_records = (
                read_dregion_from_csv(
                    csv_bytes
                )
            )

            records.extend(
                csv_records
            )

    return records

# find monthly archives
monthly_archives = sorted(
    historical_folder.glob("*.zip")
)

if not monthly_archives:

    raise FileNotFoundError(
        f"No historical ZIP files found in: "
        f"{historical_folder}"
    )

# process monthly archives
all_records = []
for monthly_zip_path in monthly_archives:

    print(
        f"Processing: "
        f"{monthly_zip_path.name}"
    )

    month_records = 0

    with zipfile.ZipFile(
        monthly_zip_path,
        "r"
    ) as monthly_zip:

        contents = (
            monthly_zip.namelist()
        )

        inner_zip_files = [
            name
            for name in contents
            if name.lower().endswith(".zip")
        ]

        direct_csv_files = [
            name
            for name in contents
            if name.lower().endswith(".csv")
        ]

        print(
            f"Nested ZIP files: "
            f"{len(inner_zip_files)}"
        )

        print(
            f"Direct CSV files: "
            f"{len(direct_csv_files)}"
        )
        # case-1 monthly zip contains daily zips
        for inner_zip_name in inner_zip_files:

            try:

                inner_zip_bytes = (
                    monthly_zip.read(
                        inner_zip_name
                    )
                )

                records = (
                    process_inner_zip(
                        inner_zip_bytes
                    )
                )

                all_records.extend(
                    records
                )

                month_records += (
                    len(records)
                )

            except zipfile.BadZipFile:

                print(
                    f"Skipping invalid nested ZIP: "
                    f"{inner_zip_name}"
                )
        # case-2 monthly zip contans csv directly
        for csv_name in direct_csv_files:

            csv_bytes = monthly_zip.read(
                csv_name
            )

            records = (
                read_dregion_from_csv(
                    csv_bytes
                )
            )

            all_records.extend(
                records
            )

            month_records += (
                len(records)
            )

    print(
        f"DREGION records collected: "
        f"{month_records:,}"
    )
# validate extraction
if not all_records:

    raise RuntimeError(
        "No DREGION records were extracted "
        "from the historical archives."
    )

print(
    f"\nRaw historical records: "
    f"{len(all_records):,}"
)
# create dataframe
df = pd.DataFrame(
    all_records
)
# rename columns
df = df.rename(
    columns={
        "SETTLEMENTDATE":
            "settlement_date",

        "REGIONID":
            "region_id",

        "INTERVENTION":
            "intervention",

        "RRP":
            "rrp",

        "TOTALDEMAND":
            "total_demand",

        "DISPATCHABLEGENERATION":
            "dispatchable_generation",

        "DISPATCHABLELOAD":
            "dispatchable_load",

        "NETINTERCHANGE":
            "net_interchange",
    }
)

# convert data types
df["settlement_date"] = pd.to_datetime(
    df["settlement_date"],
    errors="coerce"
)

numeric_columns = [
    "intervention",
    "rrp",
    "total_demand",
    "dispatchable_generation",
    "dispatchable_load",
    "net_interchange",
]

for column in numeric_columns:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

# raw quality information
print(
    f"Records before cleaning: "
    f"{len(df):,}"
)

exact_duplicates = (
    df.duplicated().sum()
)

print(
    f"Exact duplicates found: "
    f"{exact_duplicates:,}"
)
# remove wxact duplicates
df = df.drop_duplicates().copy()


print(
    f"After exact deduplication: "
    f"{len(df):,}"
)
# keep normal market dispatch
intervention_counts = (
    df["intervention"]
    .value_counts(
        dropna=False
    )
)

print("\nIntervention values:")

print(
    intervention_counts
)

df = df[
    df["intervention"] == 0
].copy()

print(
    f"\nAfter intervention filter: "
    f"{len(df):,}"
)
# removal invalid critical rows
critical_columns = [
    "settlement_date",
    "region_id",
    "rrp",
    "total_demand",
]

before = len(df)


df = df.dropna(
    subset=critical_columns
)

removed = (
    before - len(df)
)

print(
    f"Rows removed for missing "
    f"critical values: {removed:,}"
)

# valid rehions
valid_regions = {
    "NSW1",
    "QLD1",
    "SA1",
    "TAS1",
    "VIC1",
}

before = len(df)

df = df[
    df["region_id"].isin(
        valid_regions
    )
].copy()

removed_regions = (
    before - len(df)
)

print(
    f"Invalid region rows removed: "
    f"{removed_regions:,}"
)
# duplicate business keys
business_key = [
    "settlement_date",
    "region_id",
]

duplicate_business_keys = (
    df.duplicated(
        subset=business_key
    ).sum()
)

print(
    f"Duplicate timestamp/region "
    f"records: "
    f"{duplicate_business_keys:,}"
)

df = df.drop_duplicates(
    subset=business_key,
    keep="last"
).copy()
# validate demand
negative_demand = (
    df["total_demand"] < 0
).sum()

if negative_demand > 0:

    raise ValueError(
        f"Negative demand records detected: "
        f"{negative_demand}"
    )

# sort data
df = df.sort_values(
    by=[
        "settlement_date",
        "region_id",
    ]
)

df = df.reset_index(
    drop=True
)
# final qualit checks
remaining_duplicates = (
    df.duplicated(
        subset=business_key
    ).sum()
)

if remaining_duplicates > 0:

    raise ValueError(
        f"{remaining_duplicates} duplicate "
        f"business keys remain."
    )

if df.empty:

    raise RuntimeError(
        "Historical dataframe is empty "
        "after cleaning."
    )
# save processed historical data
output_file = (
    processed_folder
    / "historical_regional_prices.csv"
)

df.to_csv(
    output_file,
    index=False
)
# final summary

print(
    f"\nFinal records: "
    f"{len(df):,}"
)

print("\nDate range:")

print(
    df["settlement_date"].min(),
    "→",
    df["settlement_date"].max()
)

print("\nRecords by region:")

print(
    df["region_id"]
    .value_counts()
    .sort_index()
)

print("\nMissing values:")

print(
    df.isna().sum()
)

print("\nElectricity price summary:")
print(
    df["rrp"].describe()
)

print("\nSample:")

print(
    df[
        [
            "settlement_date",
            "region_id",
            "rrp",
            "total_demand",
        ]
    ].head(10)
)

print("\nSaved to:")

print(
    output_file
)
