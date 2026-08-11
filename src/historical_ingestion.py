import requests
from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin, urlparse
import zipfile

# project path
project_root = Path(__file__).resolve().parent.parent

historical_folder = (
    project_root
    / "data"
    / "historical_raw"
)

historical_folder.mkdir(
    parents=True,
    exist_ok=True
)
# aemo archive

archive_url = (
    "https://nemweb.com.au/"
    "Reports/Archive/Public_Prices/"
)

# download archive page

response = requests.get(
    archive_url,
    timeout=30
)

response.raise_for_status()

# parse html

soup = BeautifulSoup(
    response.text,
    "html.parser"
)

archive_files = []

for link in soup.find_all("a"):

    href = link.get("href")

    if not href:
        continue

    # Extract filename even when href contains
    # the full archive path.
    filename = Path(
        urlparse(href).path
    ).name

    if (
        filename.upper().startswith(
            "PUBLIC_PRICES_"
        )
        and filename.lower().endswith(
            ".zip"
        )
    ):

        archive_files.append(
            {
                "filename": filename,
                "url": urljoin(
                    archive_url,
                    href
                )
            }
        )
# remove duplicates

unique_files = {}

for item in archive_files:

    unique_files[
        item["filename"]
    ] = item
archive_files = list(
    unique_files.values()
)

archive_files.sort(
    key=lambda item: item["filename"]
)

# validate

if not archive_files:

    raise RuntimeError(
        "No historical Public Prices "
        "ZIP files found."
    )

print(
    f"Historical monthly files available: "
    f"{len(archive_files)}"
)

print("\nAvailable archive files:")

for item in archive_files:
    print(item["filename"])

# last three monthly files

months_to_download = 3

selected_files = archive_files[
    -months_to_download:
]

for item in selected_files:
    print(item["filename"])

# download

downloaded = 0
skipped = 0


for item in selected_files:

    filename = item["filename"]

    download_url = item["url"]

    output_path = (
        historical_folder
        / filename
    )

    # skip existing valid file

    if output_path.exists():

        if zipfile.is_zipfile(
            output_path
        ):

            print(
                "Already downloaded. "
                "Skipping."
            )

            skipped += 1

            continue

        else:

            print(
                "Existing file is invalid. "
                "Downloading again."
            )

            output_path.unlink()
    # download file
    
    print("Downloading...")
    file_response = requests.get(
        download_url,
        timeout=180
    )

    file_response.raise_for_status()
    # save
    with open(
        output_path,
        "wb"
    ) as file:

        file.write(
            file_response.content
        )
    # verify zip
    if not zipfile.is_zipfile(
        output_path
    ):

        output_path.unlink(
            missing_ok=True
        )

        raise RuntimeError(
            f"Invalid ZIP downloaded: "
            f"{filename}"
        )

    size_mb = (
        output_path.stat().st_size
        / 1024
        / 1024
    )

    print(
        f"Downloaded successfully "
        f"({size_mb:.2f} MB)"
    )

    downloaded += 1
# summary
print(
    f"Downloaded: {downloaded}"
)
print(
    f"Skipped: {skipped}"
)
print(
    f"Selected: {len(selected_files)}"
)
