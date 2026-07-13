#!/usr/bin/env bash
# One-click(ish) deploy of the Streamlit hub to a Hugging Face Space.
# Requires: huggingface_hub CLI (`pip install huggingface_hub`) and `huggingface-cli login` done once.
set -euo pipefail

SPACE_NAME="${1:?Usage: ./deploy_hf_spaces.sh <your-username>/<space-name>}"

echo "=== Deploying CATERYA Tech Enterprise Hub to Hugging Face Space: $SPACE_NAME ==="

pip install -q huggingface_hub

python - <<PYEOF
from huggingface_hub import HfApi, create_repo

api = HfApi()
create_repo(repo_id="${SPACE_NAME}", repo_type="space", space_sdk="streamlit", exist_ok=True)
api.upload_folder(
    folder_path=".",
    repo_id="${SPACE_NAME}",
    repo_type="space",
    ignore_patterns=["data/*", ".git*", "__pycache__/*", "*.sqlite"],
)
print("Uploaded. Set your API keys as Space secrets in the HF UI (Settings -> Repository secrets).")
PYEOF

echo "Note: create a file named 'app.py' at the repo root pointing to examples/enterprise_hub.py,"
echo "or set the Space's 'App file' setting to examples/enterprise_hub.py in the HF UI."
