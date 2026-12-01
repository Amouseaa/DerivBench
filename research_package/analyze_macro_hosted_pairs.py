import json
from pathlib import Path

import pandas as pd

ROOT = Path('/Users/huangliangshuang/Desktop/derivbench')
MODELS = {'DeepSeek-V3': 'deepseek', 'Doubao-2.1-lite': 'doubao'}
TASKS = {t['task_id']: t for t in json.loads((ROOT / 'data/frozen/tasks_full.json').read_text(encoding='utf-8'))}


def number_matches(actual, expected, tolerance=1e-6):
    try:
        return abs(float(actual) - float(expected)) <= tolerance
    except (TypeError, ValueError):
        return False


def inspect_log(model_name, task_id, run_index):
    path = ROOT / 'eval_results' / MODELS[model_name] / f'{task_id}_run{run_index}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    task = TASKS[task_id]
    gt = task['ground_truth_args']
    rate_shock = 'r_old' in gt
    shock_key = 'r' if rate_shock else 'sigma'
    fixed_key = 'sigma' if rate_shock else 'r'
    old_value = gt['r_old'] if rate_shock else gt['sigma_old']
    new_value = gt['r_new'] if rate_shock else gt['sigma_new']

    calls = []
    for turn in data.get('turns', []):
        for call in turn.get('tool_calls', []):
            calls.append(call)

    states = []
    error_calls = 0
    invalid_arg_calls = 0
    for call in calls:
        result = call.get('result')
        is_error = isinstance(result, str) and ('ERROR' in result or 'Could not parse' in result)
        error_calls += int(is_error)
        state = None
        if call.get('name') == 'bs_price' and not is_error:
            args = call.get('arguments') or {}
            fixed_ok = number_matches(args.get(fixed_key), gt[fixed_key])
            core_ok = all(number_matches(args.get(k), gt[k]) for k in ('S', 'K', 'T'))
            core_ok = core_ok and args.get('option_type') == gt['option_type']
            if core_ok and fixed_ok:
                if number_matches(args.get(shock_key), old_value):
                    state = 'old'
                elif number_matches(args.get(shock_key), new_value):
                    state = 'new'
            if state is None:
                invalid_arg_calls += 1
        states.append(state)

    recovered = 0
    for index, call in enumerate(calls):
        result = call.get('result')
        is_error = isinstance(result, str) and ('ERROR' in result or 'Could not parse' in result)
        failed = is_error or (call.get('name') == 'bs_price' and states[index] is None)
        if failed and any(state is not None for state in states[index + 1:]):
            recovered += 1

    valid_states = set(s for s in states if s is not None)
    try:
        parsed = float(data['parsed_answer'])
        gt_value = float(data['ground_truth'])
        answer_correct = abs(parsed - gt_value) <= 0.01 and ((parsed >= 0) == (gt_value >= 0) or abs(gt_value) <= 1e-12)
    except (KeyError, TypeError, ValueError):
        parsed = data.get('parsed_answer')
        answer_correct = False

    return {
        'Model': model_name,
        'Task_ID': task_id,
        'Run_Index': run_index,
        'Difficulty': task.get('difficulty'),
        'Subcategory': task.get('subcategory'),
        'Parsed_Answer': parsed,
        'Ground_Truth': data.get('ground_truth'),
        'Answer_Correct': int(answer_correct),
        'Tool_Error_Calls': error_calls,
        'Invalid_Argument_Calls': invalid_arg_calls,
        'Valid_Old_State': int('old' in valid_states),
        'Valid_New_State': int('new' in valid_states),
        'Both_Shock_States_Valid': int({'old', 'new'}.issubset(valid_states)),
        'Recovered_Invalid_Calls': recovered,
        'Tool_Call_Count': len(calls),
        'Elapsed_Seconds': data.get('elapsed_seconds'),
    }


def main():
    rows = []
    for task_id, task in TASKS.items():
        if task.get('category') != 'macro':
            continue
        for run_index in range(5):
            pair = {}
            for model in MODELS:
                pair[model] = inspect_log(model, task_id, run_index)
            deep = pair['DeepSeek-V3']
            dou = pair['Doubao-2.1-lite']
            rows.append({
                'Task_ID': task_id,
                'Run_Index': run_index,
                'Difficulty': task.get('difficulty'),
                'Subcategory': task.get('subcategory'),
                **{f'DeepSeek_{k}': v for k, v in deep.items() if k not in ('Model', 'Task_ID', 'Run_Index', 'Difficulty', 'Subcategory')},
                **{f'Doubao_{k}': v for k, v in dou.items() if k not in ('Model', 'Task_ID', 'Run_Index', 'Difficulty', 'Subcategory')},
            })

    detail = pd.DataFrame(rows)
    detail['DeepSeek_Faster'] = detail['DeepSeek_Elapsed_Seconds'] < detail['Doubao_Elapsed_Seconds']
    detail['Latency_Ratio_Doubao_over_DeepSeek'] = detail['Doubao_Elapsed_Seconds'] / detail['DeepSeek_Elapsed_Seconds']
    detail.to_csv(ROOT / 'research_package' / 'deepseek_doubao_macro_all_paired_runs.csv', index=False)

    summary = []
    for model in MODELS:
        prefix = 'DeepSeek' if model == 'DeepSeek-V3' else 'Doubao'
        summary.append({
            'Model': model,
            'N_Paired_Runs': len(detail),
            'Correct_Final_Answer_Rate_pct': round(100 * detail[f'{prefix}_Answer_Correct'].mean(), 2),
            'Both_Shock_States_Valid_Rate_pct': round(100 * detail[f'{prefix}_Both_Shock_States_Valid'].mean(), 2),
            'Tool_Error_Calls': int(detail[f'{prefix}_Tool_Error_Calls'].sum()),
            'Invalid_Argument_Calls': int(detail[f'{prefix}_Invalid_Argument_Calls'].sum()),
            'Recovered_Invalid_Calls': int(detail[f'{prefix}_Recovered_Invalid_Calls'].sum()),
            'Median_Latency_s': round(detail[f'{prefix}_Elapsed_Seconds'].median(), 3),
            'P90_Latency_s': round(detail[f'{prefix}_Elapsed_Seconds'].quantile(.9), 3),
        })
    summary_df = pd.DataFrame(summary)
    paired_latency = pd.DataFrame([{
        'N_Paired_Runs': len(detail),
        'DeepSeek_Faster_Count': int(detail.DeepSeek_Faster.sum()),
        'DeepSeek_Faster_Rate_pct': round(100 * detail.DeepSeek_Faster.mean(), 2),
        'Median_Doubao_to_DeepSeek_Latency_Ratio': round(detail.Latency_Ratio_Doubao_over_DeepSeek.median(), 3),
        'P90_Doubao_to_DeepSeek_Latency_Ratio': round(detail.Latency_Ratio_Doubao_over_DeepSeek.quantile(.9), 3),
    }])
    summary_df.to_csv(ROOT / 'research_package' / 'deepseek_doubao_macro_pair_summary.csv', index=False)
    paired_latency.to_csv(ROOT / 'research_package' / 'deepseek_doubao_macro_latency_summary.csv', index=False)
    print(summary_df.to_string(index=False))
    print(paired_latency.to_string(index=False))


if __name__ == '__main__':
    main()
