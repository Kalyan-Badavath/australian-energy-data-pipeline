import csv
import zipfile
from pathlib import Path
import pandas as pd
# path

project_root = Path(__file__).resolve().parent.parent
raw_folder = project_root / "data" / "raw"
processed_folder = project_root / "data" / "processed"
processed_folder.mkdir(
    parents=True,
    exist_ok=True
)

output_file = (
    processed_folder
    / "regional_prices.csv"
)
# find all current zip files

zip_files = sorted(
    raw_folder.glob("PUBLIC_PRICES_*.zip")
)

if not zip_files:
    raise FileNotFoundError(
        f"No Public Prices ZIP files found in: "
        f"{raw_folder}"
    )

print(
    f"\nZIP files found: "
    f"{len(zip_files)}"
)
# required columns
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
# process all files
all_records = []
for file_number, zip_path in enumerate(
    zip_files,
    start=1
):

    print(
        f"\n[{file_number}/{len(zip_files)}] "
        f"{zip_path.name}"
    )

    file_records = 0

    with zipfile.ZipFile(
        zip_path,
        "r"
    ) as archive:

        csv_files = [
            name
            for name in archive.namelist()
            if name.lower().endswith(".csv")
        ]

        if not csv_files:

            print(
                "No CSV found. Skipping."
            )

            continue

        for csv_name in csv_files:

            with archive.open(
                csv_name
            ) as file:

                text_file = (
                    line.decode(
                        "utf-8",
                        errors="replace"
                    )
                    for line in file
                )

                reader = csv.reader(
                    text_file
                )

                header = None
                positions = None


                for row in reader:

                    if not row:
                        continue


                    # ==================================
                    # DREGION HEADER
                    # ==================================

                    if (
                        len(row) > 1
                        and row[0] == "I"
                        and row[1] == "DREGION"
                    ):

                        header = row

                        positions = {}


                        for column in required_columns:

                            if column in header:

                                positions[column] = (
                                    header.index(
                                        column
                                    )
                                )

                            else:

                                positions[column] = None


                        continue

                    # Dregion record

                    if (
                        len(row) > 1
                        and row[0] == "D"
                        and row[1] == "DREGION"
                        and header is not None
                    ):

                        record = {}


                        for column in required_columns:

                            position = (
                                positions[column]
                            )

                            if (
                                position is not None
                                and position < len(row)
                            ):

                                record[column] = (
                                    row[position]
                                )

                            else:

                                record[column] = None


                        all_records.append(
                            record
                        )

                        file_records += 1


    print(
        f"DREGION records: "
        f"{file_records:,}"
    )

# validate extraction
if not all_records:

    raise RuntimeError(
        "No DREGION records were extracted."
    )

print(
    f"\nRaw records collected: "
    f"{len(all_records):,}"
)

# dataframe

df = pd.DataFrame(
    all_records
)
# rename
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
# data types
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
# exact duplicates
exact_duplicates = (
    df.duplicated().sum()
)

print(
    f"Exact duplicate records found: "
    f"{exact_duplicates:,}"
)

df = df.drop_duplicates().copy()

print(
    f"Records after exact deduplication: "
    f"{len(df):,}"
)
# interention
print("\nIntervention values:")
print(
    df["intervention"]
    .value_counts(
        dropna=False
    )
)

df = df[
    df["intervention"] == 0
].copy()
# critical missing values

before = len(df)

df = df.dropna(
    subset=[
        "settlement_date",
        "region_id",
        "rrp",
        "total_demand",
    ]
)

removed_missing = (
    before - len(df)
)

print(
    f"\nCritical missing rows removed: "
    f"{removed_missing:,}"
)
# valid Dregion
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


invalid_regions = (
    before - len(df)
)

print(
    f"Invalid region rows removed: "
    f"{invalid_regions:,}"
)
# business key deduplication
business_key = [
    "settlement_date",
    "region_id",
]

business_duplicates = (
    df.duplicated(
        subset=business_key
    ).sum()
)

print(
    f"Duplicate timestamp/region records: "
    f"{business_duplicates:,}"
)

df = df.drop_duplicates(
    subset=business_key,
    keep="last"
).copy()
# quality checks
negative_demand = (
    df["total_demand"] < 0
).sum()

if negative_demand > 0:

    raise ValueError(
        f"Negative demand records detected: "
        f"{negative_demand}"
    )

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
# sort
df = df.sort_values(
    [
        "settlement_date",
        "region_id",
    ]
).reset_index(
    drop=True
)
# save
df.to_csv(
    output_file,
    index=False
)
# summary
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

print("\nPrice summary:")

print(
    df["rrp"].describe()
)

print("\nSaved to:")

print(
    output_file
)
