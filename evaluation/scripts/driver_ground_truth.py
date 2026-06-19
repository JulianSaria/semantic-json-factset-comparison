import json
import os
import numbers
import questionary
from typing import Any, Dict

# Paths
EVALUATION_SET_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "evaluation_set"))

# -----------------------------------------------------------------------------
# Template Generation
# -----------------------------------------------------------------------------

def get_analysis_template(detail: str) -> Dict[str, Any]:
    if detail == "moderate":
        return {
            "matched": {"count": 0, "sources": []},
            "semiMatched": {"count": 0, "sources": []},
            "mismatched": {"count": 0, "sources": []},
            "rating": "",
            "remoteMissing": {"count": 0, "sources": []},
        }
    else:
        raise ValueError("Only 'moderate' is supported.")

def generate_ground_truth_structure(base_json, detail: str = "moderate") -> Dict[str, Any]:
    response_json = {}

    for key, value in base_json.items():
        if isinstance(value, (str, numbers.Number)):
            response_json[key] = {key: value, "analysis": get_analysis_template(detail)}
        elif isinstance(value, dict):
            out = {**value, "analysis": get_analysis_template(detail)}
            response_json[key] = out
        elif isinstance(value, list):
            out_list = []
            for element in value:
                if isinstance(element, dict):
                    new_elem = {**element, "analysis": get_analysis_template(detail)}
                else:
                    new_elem = {key: element, "analysis": get_analysis_template(detail)}
                out_list.append(new_elem)
            response_json[key] = out_list
        else:
            response_json[key] = {key: value, "analysis": get_analysis_template(detail)}
    return response_json

# -----------------------------------------------------------------------------
# I/O and Interaction
# -----------------------------------------------------------------------------

def list_available_folders():
    return sorted([
        f for f in os.listdir(EVALUATION_SET_DIR)
        if os.path.isdir(os.path.join(EVALUATION_SET_DIR, f))
    ])

def choose_folder_ui(folders):
    selected = questionary.select(
        "📂 Select a folder to generate the ground truth for:",
        choices=folders
    ).ask()

    return selected

def write_ground_truth(base_json, output_path, overwrite=False):
    if os.path.exists(output_path) and not overwrite:
        print(f"⚠️ File already exists: {output_path}")
        return

    data = generate_ground_truth_structure(base_json)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"✅ Ground truth written to: {output_path}")

# -----------------------------------------------------------------------------
# Main logic
# -----------------------------------------------------------------------------

def main():
    folders = list_available_folders()
    if not folders:
        print("❌ No folders found in evaluation set.")
        return

    selected_folder = choose_folder_ui(folders)
    if not selected_folder:
        print("❌ No folder selected. Exiting.")
        return

    folder_path = os.path.join(EVALUATION_SET_DIR, selected_folder)
    input_file = os.path.join(folder_path, "facts", "data_1.json")
    output_file = os.path.join(folder_path, "ground_truth.json")

    if not os.path.exists(input_file):
        print(f"❌ Input file not found: {input_file}")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        base_json = json.load(f).get("data", {})

    if os.path.exists(output_file):
        overwrite = questionary.confirm(
            f"⚠️ Ground truth already exists in '{selected_folder}'. Overwrite?"
        ).ask()
    else:
        overwrite = True

    write_ground_truth(base_json, output_file, overwrite=overwrite)


if __name__ == "__main__":
    main()
