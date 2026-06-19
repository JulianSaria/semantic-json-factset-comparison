import mimetypes
import os
import requests
from urllib.parse import urlencode
import json


def save_json_as_file(data, output_dir, detail, run_mode, model):
    transformed_name = data.get("transformed", {}).get("name", {}).get("name", "unknown")

    base_filename = f"{transformed_name}_{detail}_{run_mode}_{model}".replace(" ", "_")
    file_index = 1
    os.makedirs(output_dir, exist_ok=True)

    filename = f"{base_filename}_{file_index}.json"
    while os.path.exists(os.path.join(output_dir, filename)):
        file_index += 1
        filename = f"{base_filename}_{file_index}.json"

    full_path = os.path.join(output_dir, filename)
    with open(full_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved result to {full_path} again")


# Set correct content type for all JSON files
def prepare_file_tuple(file_path):
    return os.path.basename(file_path), open(file_path, "rb"), "application/json"


def run_semantic_compare(
    folder_path,
    output_dir,
    domain="movie",
    detail="moderate",
    method="chatgpt",
    metrics=True,
    run_mode="func",
    model="gpt-4o",
    reasoning_effort="low",
    temperature=0,
    filter="*",
    max_tokens=2000,
    base_url="http://localhost:5000"
):
    # 1. Collect file paths
    files = sorted([
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.startswith("data_") and f.endswith(".json")
    ])

    if not files:
        raise ValueError("No data_*.json files found in the folder.")

    base_file = files[0]
    secondary_files = files[1:]

    # 2. Upload files
    upload_url = f"{base_url}/api/upload"

    upload_files = [("base_file", prepare_file_tuple(base_file))] + \
                   [("secondary_files", prepare_file_tuple(f)) for f in secondary_files]

    with requests.Session() as session:
        response = session.post(upload_url, files=upload_files)
        response.raise_for_status()
        print("✅ Upload complete")

        # 3. Prepare query params for comparison
        query_params = {
            "domain": domain,
            "detail": detail,
            "method": method,
            "metrics": str(metrics).lower(),
            "run_mode": run_mode,
            "model": model,
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "filter": filter
        }

        compare_url = f"{base_url}/api/compare?" + urlencode(query_params)

        # 4. Run comparison
        compare_response = session.get(compare_url)
        compare_response.raise_for_status()

        print("✅ Comparison complete")
        save_json_as_file(compare_response.json(), output_dir, detail, run_mode, model)
        print("✅ Saving complete")
