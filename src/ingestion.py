import requests
from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin, urlparse
import zipfile
# project path
project_root = Path(__file__).resolve().parent.parent

raw_folder = project_root / "data" / "raw"

raw_folder.mkdir(
    parents=True,
    exist_ok=True
)
# AEMO current public prices
base_url = (
    "https://www.nemweb.com.au/"
    "Reports/CURRENT/Public_Prices/"
)
# get directory page
response = requests.get(
    base_url,
    timeout=30
)
response.raise_for_status()
# find zip files
soup = BeautifulSoup(
    response.text,
    "html.parser"
)
zip_files = []

for link in soup.find_all("a"):

    href = link.get("href")

    if not href:
        continue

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

        zip_files.append(
            {
                "filename": filename,
                "url": urljoin(
                    base_url,
                    href
                )
            }
        )
# remove duplicates
unique_files = {}

for item in zip_files:

    unique_files[
        item["filename"]
    ] = item

zip_files = list(
    unique_files.values()
)

zip_files.sort(
    key=lambda x: x["filename"]
)
#  validation
if not zip_files:

    raise RuntimeError(
        "No AEMO Public Prices ZIP files found."
    )

print(
    f"ZIP files currently available: "
    f"{len(zip_files)}"
)

print("\nDate/file range:")

print(
    zip_files[0]["filename"]
)
print("→")

print(
    zip_files[-1]["filename"]
)
# download available files
downloaded = 0
skipped = 0

for number, item in enumerate(
    zip_files,
    start=1
):
    filename = item["filename"]

    download_url = item["url"]

    output_path = (
        raw_folder
        / filename
    )

    print(
        f"\n[{number}/{len(zip_files)}] "
        f"{filename}"
    )
    # file already exists
    if output_path.exists():

        if zipfile.is_zipfile(
            output_path
        ):
            print(
                "Already exists. Skipping."
            )

            skipped += 1

            continue
        else:

            print(
                "Existing file is invalid. "
                "Downloading again."
            )

            output_path.unlink()
    # downlaod
    file_response = requests.get(
        download_url,
        timeout=120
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
# final summary
print(
    f"\nFiles available from AEMO: "
    f"{len(zip_files)}"
)

print(
    f"New files downloaded: "
    f"{downloaded}"
)

print(
    f"Existing files skipped: "
    f"{skipped}"
)

print("\nRaw data folder:")

print(
    raw_folder
)