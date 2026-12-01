# run_pilot.py
"""
Pilot test runner.
Reads from data/frozen/tasks_full.json and runs a small subset for testing.
Provides an interactive CLI for model selection and API key input.
"""
import json
import os
import sys
import getpass
from harness import run_task
from run_eval import MODEL_CONFIGS, extract_number

def run_pilot(model_name, limit=10):
    if model_name not in MODEL_CONFIGS:
        raise ValueError(f"Unknown model: {model_name}.")
    
    cfg = MODEL_CONFIGS[model_name].copy()
    
    # Handle API Key securely
    if cfg.get("api_key_env"):
        api_key = os.environ.get(cfg["api_key_env"])
        if not api_key:
            print(f"\n[!] Environment variable {cfg['api_key_env']} is not set.")
            api_key = getpass.getpass(f"Please enter your {model_name.upper()} API Key (input will be hidden): ")
            if not api_key:
                raise ValueError("API Key is required to proceed.")
        cfg["api_key"] = api_key
    else:
        cfg["api_key"] = "ollama"

    # Load tasks
    with open("data/frozen/tasks_full.json", "r") as f:
        all_tasks = json.load(f)
        
    tasks = []
    categories = ["european", "american", "hedging", "macro"]
    for cat in categories:
        cat_tasks = [t for t in all_tasks if t["category"] == cat]
        tasks.extend(cat_tasks[:limit]) 

    for i, task in enumerate(tasks, 1):
        print(f"\n[{i}/{len(tasks)}] {task['task_id']} ({task['category']})")
        
        transcript = run_task(
            task_prompt=task["prompt"],
            model=cfg["model"],
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            task_id=task["task_id"],
        )
        
        # 获取完整文本回答
        final_text = transcript.get("final_answer") or ""
        parsed = extract_number(final_text)
        gt_value = task["ground_truth_value"]
        mape = abs(parsed - gt_value) / abs(gt_value) * 100.0 if (parsed is not None and gt_value != 0) else None
        
        if task["category"] == "macro":
            print(f"  [完整回答] {final_text}")
        else:
            print(f"  Agent Answer: {parsed}")
            
        print(f"  Ground Truth: {gt_value:.4f}")
        print(f"  MAPE: {mape:.4f}%" if mape is not None else "  MAPE: N/A")
        print(f"  Turns: {transcript['total_turns']}, Time: {transcript['elapsed_seconds']}s")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        model_choice = sys.argv[1]
    else:
        available_models = list(MODEL_CONFIGS.keys())
        print("Please select a model to run the pilot test:")
        for idx, m in enumerate(available_models, 1):
            print(f"  {idx}. {m}")
        while True:
            try:
                choice = input("\nEnter the number of your choice: ")
                model_choice = available_models[int(choice) - 1]
                break
            except (ValueError, IndexError):
                print("Invalid input. Please enter a valid number.")

    run_pilot(model_name=model_choice, limit=2)