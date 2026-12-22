
from pathlib import Path

# Project root: C:\supply_chain
ROOT = Path(__file__).resolve().parent

# Folders to create
folders = [
    "backend/app/core",
    "backend/app/database",
    "backend/app/models",
    "backend/app/schemas",

    "backend/app/ingestion/connectors/gleif",
    "backend/app/ingestion/connectors/comtrade",
    "backend/app/ingestion/connectors/opensupplyhub",
    "backend/app/ingestion/pipelines",

    "backend/app/normalization",
    "backend/app/engine",
    "backend/app/adapters",
    "backend/app/services",
    "backend/app/api",

    "backend/tests",
    "backend/data/development",

    "docs",
    "old_project_backup",
]

# Create folders
for folder in folders:
    (ROOT / folder).mkdir(parents=True, exist_ok=True)

# Python packages
packages = [
    "backend/app",
    "backend/app/core",
    "backend/app/database",
    "backend/app/models",
    "backend/app/schemas",
    "backend/app/ingestion",
    "backend/app/ingestion/connectors",
    "backend/app/ingestion/connectors/gleif",
    "backend/app/ingestion/connectors/comtrade",
    "backend/app/ingestion/connectors/opensupplyhub",
    "backend/app/ingestion/pipelines",
    "backend/app/normalization",
    "backend/app/engine",
    "backend/app/adapters",
    "backend/app/services",
    "backend/app/api",
    "backend/tests",
]

for folder in packages:
    init_file = ROOT / folder / "__init__.py"
    init_file.touch(exist_ok=True)

# Project files
files = [
    "README.md",
    ".gitignore",
    "docs/architecture.md",
    "docs/data_dictionary.md",
    "docs/data_contract.md",
    "docs/data_sources.md",
    "backend/main.py",
    "backend/requirements.txt",
    "backend/.env.example",
]

for file in files:
    file_path = ROOT / file
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.touch(exist_ok=True)

print("\nSUCCESS! Project structure created.")
print(f"Project location: {ROOT}")
