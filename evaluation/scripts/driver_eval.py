import os
import json
import pandas as pd
import questionary
from evaluate_output import evaluate_detailed

# Root of all evaluation sets (same as your compare driver)
EVALUATION_SET_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "evaluation_set"))

def list_available_folders():
    return sorted([
        f for f in os.listdir(EVALUATION_SET_DIR)
        if os.path.isdir(os.path.join(EVALUATION_SET_DIR, f))
    ])

def choose_folders_ui(folders):
    """Select one folder or ALL."""
    options = ["ALL"] + folders
    selected = questionary.select(
        "📂 Select an evaluation folder to run:",
        choices=options
    ).ask()

    if selected == "ALL":
        return folders
    elif selected:
        return [selected]
    else:
        print("❌ No selection made. Exiting.")
        return []

def list_json_files(semantic_dir):
    if not os.path.isdir(semantic_dir):
        return []
    return sorted([f for f in os.listdir(semantic_dir) if f.endswith(".json")])

def choose_files_ui(files, folder_name):
    """Select one file or ALL for a given folder."""
    if not files:
        return []
    options = ["ALL"] + files
    selected = questionary.select(
        f"📄 Select a result file to evaluate in '{folder_name}':",
        choices=options
    ).ask()

    if selected == "ALL":
        return files
    elif selected:
        return [selected]
    else:
        print("❌ No file selected. Skipping.")
        return []

def evaluate_folder(folder_name, selected_files=None):
    """
    Run evaluation for the given folder.
    If selected_files is None, user will be prompted.
    """
    movie_folder = os.path.join(EVALUATION_SET_DIR, folder_name)
    semantic_dir = os.path.join(movie_folder, "semantic_comparisons")
    ground_truth_path = os.path.join(movie_folder, "ground_truth.json")
    output_eval_folder = os.path.join(movie_folder, "evaluation_results")
    os.makedirs(output_eval_folder, exist_ok=True)

    if not os.path.isfile(ground_truth_path):
        print(f"⚠️  Skipping '{folder_name}': ground_truth.json not found.")
        return

    try:
        with open(ground_truth_path, encoding="utf-8") as f:
            ground_truth = json.load(f, object_pairs_hook=list)
    except Exception as e:
        print(f"❌ Failed to load ground truth for '{folder_name}': {e}")
        return

    files = list_json_files(semantic_dir)
    if not files:
        print(f"⚠️  No JSON files found in '{semantic_dir}'.")
        return

    # If not provided (e.g., when folder chosen individually), ask the user
    if selected_files is None:
        selected_files = choose_files_ui(files, folder_name)

    if not selected_files:
        # user skipped
        return

    print(f"\n🚀 Evaluating in: {movie_folder}")
    overall_rows, special_rows = [], []

    for filename in selected_files:
        prediction_path = os.path.join(semantic_dir, filename)
        print(f"🔎 Evaluating: {filename}")

        try:
            with open(prediction_path, encoding="utf-8") as f:
                data = json.load(f)
                prediction = data["transformed"]
                metrics = data.get("metrics", {})  # tolerate missing metrics

            detailed_results, overall, special = evaluate_detailed(ground_truth, prediction, metrics)

            df_detailed = pd.DataFrame(detailed_results)
            df_overall = pd.DataFrame([overall])
            df_special = pd.DataFrame([special])

            base_name = os.path.splitext(filename)[0]
            df_detailed.to_csv(os.path.join(output_eval_folder, f"{base_name}_keywise.csv"), index=False)
            df_overall.to_csv(os.path.join(output_eval_folder, f"{base_name}_overall.csv"), index=False)
            df_special.to_csv(os.path.join(output_eval_folder, f"{base_name}_invariants.csv"), index=False)

            overall["file"] = filename
            special["file"] = filename
            overall_rows.append(overall)
            special_rows.append(special)

            print(f"✅ Done: {filename}")
        except Exception as e:
            print(f"❌ Failed to evaluate {filename}: {e}")

    print(f"🎉 Evaluation complete for '{folder_name}'.")

if __name__ == "__main__":
    folders = list_available_folders()
    selected_folders = choose_folders_ui(folders)

    # If the user chose ALL folders, just evaluate all files in each (no per-folder prompt).
    if selected_folders == folders:
        for folder in selected_folders:
            evaluate_folder(folder, selected_files=list_json_files(os.path.join(
                EVALUATION_SET_DIR, folder, "semantic_comparisons"
            )))
    else:
        # Single folder: ask which file (or ALL) to evaluate
        for folder in selected_folders:
            evaluate_folder(folder)