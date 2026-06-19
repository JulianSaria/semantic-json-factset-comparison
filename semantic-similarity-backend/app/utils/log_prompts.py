import os


def log_prompts(matched_obj, run_mode, developer_message, user_message):
    if run_mode == "prompt_single":
        with open(os.path.join("logs", f"full_prompt_prompt_single.txt"), "w", encoding="utf-8") as f:
            f.write("=== Developer Message ===\n")
            f.write(developer_message + "\n\n")

            f.write("=== User Message ===\n")
            f.write(user_message + "\n\n")
    else:
        os.makedirs("logs", exist_ok=True)
        with open(os.path.join("logs", f"{matched_obj.base_entity.key}_{run_mode}.txt"), "w",
                  encoding="utf-8") as f:
            f.write("=== Developer Message ===\n")
            f.write(developer_message + "\n\n")

            f.write("=== User Message ===\n")
            f.write(user_message + "\n\n")



