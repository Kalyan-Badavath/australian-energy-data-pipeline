import subprocess
import sys
from pathlib import Path
from datetime import datetime
# project path
src_folder = Path(__file__).resolve().parent

ingestion_script = (
    src_folder / "ingestion.py"
)
transform_script = (
    src_folder / "transform.py"
)
load_script = (
    src_folder / "load.py"
)
# run pipeline step
def run_step(name, script):
    print("\n")
    print("=" * 50)
    print(name)
    print("=" * 50)
    result = subprocess.run(
        [
            sys.executable,
            str(script)
        ]
    )
    if result.returncode != 0:

        print("\n")
        print("=" * 50)
        print("PIPELINE FAILED")
        print("=" * 50)

        print(
            f"\nFailed step: {name}"
        )
        sys.exit(
            result.returncode
        )
# pipeline start
start_time = datetime.now()

print("\n")
print("=" * 50)
print("AUSTRALIAN ENERGY DATA PIPELINE")
print("=" * 50)

print(
    f"\nStarted: "
    f"{start_time.strftime('%Y-%m-%d %H:%M:%S')}"
)
# extract
run_step(
    "STEP 1 — INGESTION",
    ingestion_script
)
# transform
run_step(
    "STEP 2 — TRANSFORMATION",
    transform_script
)
# load
run_step(
    "STEP 3 — DATABASE LOAD",
    load_script
)
# pipeline complete
end_time = datetime.now()

duration = (
    end_time - start_time
).total_seconds()

print("\n")
print("=" * 50)
print("PIPELINE COMPLETE")
print("=" * 50)

print(
    f"\nFinished: "
    f"{end_time.strftime('%Y-%m-%d %H:%M:%S')}"
)

print(
    f"Duration: {duration:.2f} seconds"
)

print(
    "\nAll ETL stages completed successfully."
)