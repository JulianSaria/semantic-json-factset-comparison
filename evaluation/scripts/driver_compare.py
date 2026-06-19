import os
import json
import questionary
from run_semantic_compare import run_semantic_compare
import time

# --- CONFIG ---
EVALUATION_SET_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "evaluation_set"))
# --------------

def list_available_folders():
    return sorted([
        f for f in os.listdir(EVALUATION_SET_DIR)
        if os.path.isdir(os.path.join(EVALUATION_SET_DIR, f))
    ])

def choose_folders_ui(folders):
    # Add "ALL" option to the top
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

def process_folder(folder_name):
    eval_root = os.path.join(EVALUATION_SET_DIR, folder_name)
    config_path = os.path.join(eval_root, "config.json")

    if not os.path.isfile(config_path):
        print(f"⚠️ Skipping '{folder_name}': No config.json found.")
        return

    print(f"\n🚀 Running semantic compare in: {eval_root}")

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            all_configs = json.load(f)

        if isinstance(all_configs, dict):
            all_configs = [all_configs]

        for idx, config in enumerate(all_configs, start=1):
            print(f"🔄 Running config {idx}/{len(all_configs)} in folder '{folder_name}'")
            config["folder_path"] = os.path.join(eval_root, "facts")
            config["output_dir"] = os.path.join(eval_root, "semantic_comparisons")


            try:
                run_semantic_compare(**config)
            except Exception as e:
                print(f"❌ Failed to run config {idx} in '{folder_name}': {e}")
            if idx < len(all_configs):
                time.sleep(45)

    except Exception as e:
        print(f"❌ Error reading config in '{folder_name}': {e}")

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    folders = list_available_folders()
    selected_folders = choose_folders_ui(folders)

    for folder in selected_folders:
        process_folder(folder)



