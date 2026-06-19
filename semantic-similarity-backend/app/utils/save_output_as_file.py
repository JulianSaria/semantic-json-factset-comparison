import os
import json


def save_output_as_file(result, resp, config):
    transformed_name = result.get("name", {}).get("name", "unknown")
    detail = config.detail
    run_mode = config.run_mode
    model = config.model

    base_filename = f"{transformed_name}_{detail}_{run_mode}_{model}".replace(" ", "_")
    file_index = 1
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)

    filename = f"{base_filename}_{file_index}.json"
    while os.path.exists(os.path.join(output_dir, filename)):
        file_index += 1
        filename = f"{base_filename}_{file_index}.json"

    full_path = os.path.join(output_dir, filename)
    with open(full_path, "w", encoding="utf-8") as f:
        json.dump(resp, f, ensure_ascii=False, indent=2)
    print(f"Saved result to {full_path}")
