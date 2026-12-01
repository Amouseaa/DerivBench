import json
import os
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from docx import Document
from docx.shared import Inches


ROOT = Path('/Users/huangliangshuang/Desktop/derivbench')
OUT = ROOT / 'research_package'
FIG = OUT / 'figures'
FIG.mkdir(parents=True, exist_ok=True)

HOSTED = {'DeepSeek-V3': 'deepseek', 'Doubao-2.1-lite': 'doubao'}


def get_log(model, task_id, run_index):
    path = ROOT / 'eval_results' / HOSTED[model] / f'{task_id}_run{run_index}.json'
    if not path.exists():
        return None
    with path.open('r', encoding='utf-8'):
        pass
    return json.loads(path.read_text(encoding='utf-8'))


def _number_matches(actual, expected, tolerance=1e-6):
    try:
        return abs(float(actual) - float(expected)) <= tolerance
    except (TypeError, ValueError):
        return False


def tool_metrics(data, gt_args):
    calls = []
    expected_states = {}
    rate_shock = 'r_old' in gt_args and 'r_new' in gt_args
    vol_shock = 'sigma_old' in gt_args and 'sigma_new' in gt_args
    if rate_shock:
        expected_states = {'old': ('r', gt_args['r_old']), 'new': ('r', gt_args['r_new'])}
    elif vol_shock:
        expected_states = {'old': ('sigma', gt_args['sigma_old']), 'new': ('sigma', gt_args['sigma_new'])}

    for turn in data.get('turns', []):
        calls.extend(turn.get('tool_calls', []))

    tool_errors = 0
    invalid_argument_calls = 0
    correct_states = []
    call_states = []
    for call in calls:
        result = call.get('result')
        is_error = isinstance(result, str) and ('ERROR' in result or 'Could not parse' in result)
        if is_error:
            tool_errors += 1
        if call.get('name') != 'bs_price':
            call_states.append(None)
            continue

        args = call.get('arguments') or {}
        core_ok = all(_number_matches(args.get(key), gt_args.get(key)) for key in ('S', 'K', 'T'))
        core_ok = core_ok and args.get('option_type') == gt_args.get('option_type')
        if rate_shock:
            fixed_ok = _number_matches(args.get('sigma'), gt_args.get('sigma'))
        elif vol_shock:
            fixed_ok = _number_matches(args.get('r'), gt_args.get('r'))
        else:
            fixed_ok = False

        state = None
        if core_ok and fixed_ok and not is_error:
            for label, (parameter, expected) in expected_states.items():
                if _number_matches(args.get(parameter), expected):
                    state = label
                    correct_states.append(label)
                    break
        call_states.append(state)
        if not is_error and state is None:
            invalid_argument_calls += 1

    # A retry is only counted when an invalid/error call is followed by a valid
    # old/new state call; the two expected price calls are not retries.
    recovered_invalid_calls = 0
    for index, call in enumerate(calls):
        result = call.get('result')
        is_error = isinstance(result, str) and ('ERROR' in result or 'Could not parse' in result)
        invalid = is_error or (call.get('name') == 'bs_price' and call_states[index] is None)
        if invalid and call_states[index] is None and any(state is not None for state in call_states[index + 1:]):
            recovered_invalid_calls += 1

    return calls, tool_errors, invalid_argument_calls, sorted(set(correct_states)), recovered_invalid_calls


def paired_hosted_evidence():
    cases = [
        ('mac_0002', 2), ('mac_0002', 3), ('mac_0012', 0), ('mac_0012', 1),
        ('mac_0024', 4), ('mac_0020', 0), ('mac_0020', 3), ('mac_0021', 4),
    ]
    rows = []
    for task_id, run_index in cases:
        deep = get_log('DeepSeek-V3', task_id, run_index)
        dou = get_log('Doubao-2.1-lite', task_id, run_index)
        if not deep or not dou:
            continue

        tasks = json.loads((ROOT / 'data/frozen/tasks_full.json').read_text(encoding='utf-8'))
        task = next((t for t in tasks if t['task_id'] == task_id), {})
        gt_args = task.get('ground_truth_args', {})
        deep_calls, deep_errors, deep_invalid, deep_states, deep_recoveries = tool_metrics(deep, gt_args)
        dou_calls, dou_errors, dou_invalid, dou_states, dou_recoveries = tool_metrics(dou, gt_args)

        rows.append({
            'Task_ID': task_id,
            'Run_Index': run_index,
            'DeepSeek_Parsed_Answer': deep.get('parsed_answer'),
            'Doubao_Parsed_Answer': dou.get('parsed_answer'),
            'Ground_Truth': deep.get('ground_truth'),
            'DeepSeek_Elapsed_s': deep.get('elapsed_seconds'),
            'Doubao_Elapsed_s': dou.get('elapsed_seconds'),
            'DeepSeek_Tool_Error_Calls': deep_errors,
            'Doubao_Tool_Error_Calls': dou_errors,
            'DeepSeek_Invalid_Argument_Calls': deep_invalid,
            'Doubao_Invalid_Argument_Calls': dou_invalid,
            'DeepSeek_Valid_Shock_States': '|'.join(deep_states),
            'Doubao_Valid_Shock_States': '|'.join(dou_states),
            'DeepSeek_Recovered_Invalid_Calls': deep_recoveries,
            'Doubao_Recovered_Invalid_Calls': dou_recoveries,
            'DeepSeek_Tool_Calls': '|'.join(c.get('name', '') for c in deep_calls),
            'Doubao_Tool_Calls': '|'.join(c.get('name', '') for c in dou_calls),
        })

    df = pd.DataFrame(rows)
    df.to_csv(OUT / 'deepseek_doubao_paired_evidence.csv', index=False)
    return df


def baseline_and_distraction():
    baseline = pd.read_csv(ROOT / 'eval_results' / 'summary_report.csv')
    distraction = pd.read_csv(ROOT / 'eval_results' / 'hosted_model_performance_with_distraction' / 'summary_distraction.csv')

    base_hosted = baseline[baseline['Model'].isin(['DeepSeek-V3', 'Doubao-2.1-lite'])].copy()
    base_hosted = base_hosted[base_hosted['Category'].isin(['European', 'American', 'Hedging'])]

    by_category = []
    for model in ['DeepSeek-V3', 'Doubao-2.1-lite']:
        for category in ['European', 'American', 'Hedging']:
            b = base_hosted[(base_hosted['Model'] == model) & (base_hosted['Category'] == category)]
            d = distraction[(distraction['Model'] == model) & (distraction['Category'] == category)]
            if b.empty or d.empty:
                continue
            base_row = b.iloc[0]
            dist_row = d.iloc[0]
            by_category.append({
                'Model': model,
                'Category': category,
                'Baseline_N_Tasks': int(base_row['N Tasks']),
                'Distractor_N_Tasks': int(dist_row['N Tasks']),
                'Baseline_MAPE_Median_pct': base_row['MAPE Median (%)'],
                'Distractor_MAPE_Median_pct': dist_row['MAPE Median (%)'],
                'Baseline_MAE': base_row['MAE'],
                'Distractor_MAE': dist_row['MAE'],
                'Baseline_Tool_Acc_pct': base_row['Tool Acc (%)'],
                'Distractor_Tool_Acc_pct': dist_row['Tool Acc (%)'],
                'Baseline_Latency_s': base_row['Latency (s)'],
                'Distractor_Latency_s': dist_row['Latency (s)'],
                'Baseline_Valid_Runs': base_row['Valid Runs'],
                'Distractor_Valid_Runs': dist_row['Valid Runs'],
                'Pairing': 'Suite-level category comparison; no base_task_id in distractor tasks',
            })

    df = pd.DataFrame(by_category)
    df.to_csv(OUT / 'hard_distractor_suite_comparison.csv', index=False)

    by_type = pd.read_csv(ROOT / 'eval_results' / 'hosted_model_performance_with_distraction' / 'summary_distraction_by_type.csv')
    by_type.to_csv(OUT / 'hard_distractor_by_type.csv', index=False)
    return df, by_type


def completeness_table():
    base = pd.read_csv(ROOT / 'eval_results' / 'summary_report.csv')
    rows = []
    for model in ['DeepSeek-V3', 'Doubao-2.1-lite', 'Qwen3-1.7B', 'Llama-3.2-3B']:
        k = 5 if model in ['DeepSeek-V3', 'Doubao-2.1-lite'] else 3
        subset = base[base['Model'] == model]
        for _, r in subset.iterrows():
            rows.append({
                'Model': model,
                'Category': r['Category'],
                'K': k,
                'N_Tasks': r['N Tasks'],
                'Valid_Runs': r['Valid Runs'],
                'Failure_Rate_pct': r['Failure Rate (%)'],
                'Invalid_MAPE_Rate_pct': r['Invalid MAPE Rate (%)'],
                'MAPE_Median_pct': r['MAPE Median (%)'],
                'MAPE_P90_pct': r['MAPE P90 (%)'],
                'MAE': r['MAE'],
                'Tool_Acc_pct': r['Tool Acc (%)'],
                'Latency_s': r['Latency (s)'],
            })
    df = pd.DataFrame(rows)
    df.to_csv(OUT / 'evaluation_completeness_k3_k5.csv', index=False)
    return df


def make_figures(paired, suite):
    # Hosted latency and malformed/retry comparison
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.bar(['DeepSeek-V3', 'Doubao-2.1-lite'], [paired['DeepSeek_Elapsed_s'].median(), paired['Doubao_Elapsed_s'].median()])
    ax.set_ylabel('Median elapsed seconds in paired Macro logs')
    ax.set_title('Paired hosted latency contrast')
    ax.grid(axis='y', alpha=.25)
    fig.tight_layout()
    fig.savefig(FIG / 'deepseek_doubao_paired_latency.png', dpi=180, bbox_inches='tight')

    # Hard distractor latency by category
    if not suite.empty:
        fig, ax = plt.subplots(figsize=(8, 4.8))
        for model in ['DeepSeek-V3', 'Doubao-2.1-lite']:
            sub = suite[suite['Model'] == model]
            ax.plot(sub['Category'], sub['Distractor_Latency_s'], marker='o', label=model)
        ax.set_ylabel('Latency (seconds)')
        ax.set_title('Hosted hard-distractor latency')
        ax.grid(alpha=.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(FIG / 'hard_distractor_latency.png', dpi=180, bbox_inches='tight')


def write_txt(paired, suite, completeness):
    text = '''DerivBench Report Package: DeepSeek vs Doubao and Hard Distractors

1. Research objective
The benchmark is designed to distinguish models not only by final MAPE, but also by parameter extraction, tool-call integrity, failure/retry behavior, latency and performance under hard distractors.

2. Paired DeepSeek/Doubao Macro evidence
'''
    text += paired.to_string(index=False) + '\n\n'
    pair_summary = pd.read_csv(OUT / 'deepseek_doubao_macro_pair_summary.csv')
    latency_summary = pd.read_csv(OUT / 'deepseek_doubao_macro_latency_summary.csv')
    text += 'Full paired-run summary (all 150 matching task/run pairs)\n'
    text += pair_summary.to_string(index=False) + '\n\n'
    text += 'Paired latency summary\n'
    text += latency_summary.to_string(index=False) + '\n\n'

    text += '''3. Hard distractor main comparison
The category-level table below compares the 280-task baseline category aggregates with the 45-task hard distractor suite. The distractor file does not provide an explicit base_task_id, so this is a suite-level matched-category comparison, not exact task-pair matching.
'''
    text += suite.to_string(index=False) + '\n\n'

    text += '''4. Evaluation completeness
'''
    text += completeness.to_string(index=False) + '\n\n'

    text += '''5. Main conclusions
- DeepSeek and Doubao are close on final Macro accuracy. Across all 150 paired runs, Doubao has 100.00% final-answer correctness versus DeepSeek's 98.67%; DeepSeek is faster in all 150 pairs, with a median Doubao/DeepSeek latency ratio of 4.433.
- Tool-call integrity is mixed rather than uniformly favoring DeepSeek: DeepSeek has two invalid-argument calls and no recovery; Doubao has one tool error, one invalid-argument call and two recoveries.
- The Macro suite is not strongly discriminative between these hosted models because all 30 cases use ATM European options and a single rate or volatility shock, and both models are near ceiling. Present Macro as evidence of high hosted-model competence, not as the primary DeepSeek/Doubao separator.
- Qwen and Llama provide the larger capability separation.
- Hard distractors should be the primary hosted-model robustness comparison rather than Macro aggregate alone.
- Tool Invocation is not fully validated by the pilot; it should be reported together with mechanical argument and final-answer correctness.
'''

    (OUT / 'report_part1_to3.txt').write_text(text, encoding='utf-8')


def docx_report(paired, suite, completeness):
    doc = Document()
    doc.add_heading('DerivBench: DeepSeek, Doubao and Hard Distractors', 0)
    doc.add_paragraph('Research Package for Liangshuang')

    doc.add_heading('1. Paired DeepSeek/Doubao Evidence', 1)
    doc.add_paragraph('Eight paired Macro cases are listed below. The table is restricted to matching task_id and run_index. It does not claim statistical significance from eight cases.')
    table = doc.add_table(rows=1, cols=4)
    table.style = 'Table Grid'
    heads = ['Task/run', 'Answers', 'Latency', 'Tool errors / invalid args / recovered calls']
    for i, h in enumerate(heads): table.rows[0].cells[i].text = h
    for _, r in paired.iterrows():
        cells = table.add_row().cells
        cells[0].text = f"{r.Task_ID} run {r.Run_Index}"
        cells[1].text = f"DS={r.DeepSeek_Parsed_Answer}; DB={r.Doubao_Parsed_Answer}; GT={r.Ground_Truth}"
        cells[2].text = f"DS={r.DeepSeek_Elapsed_s}s; DB={r.Doubao_Elapsed_s}s"
        cells[3].text = (f"DS error/invalid/recovered={r.DeepSeek_Tool_Error_Calls}/"
                 f"{r.DeepSeek_Invalid_Argument_Calls}/{r.DeepSeek_Recovered_Invalid_Calls}; "
                 f"DB={r.Doubao_Tool_Error_Calls}/{r.Doubao_Invalid_Argument_Calls}/"
                 f"{r.Doubao_Recovered_Invalid_Calls}")

    if (FIG / 'deepseek_doubao_paired_latency.png').exists():
        doc.add_picture(str(FIG / 'deepseek_doubao_paired_latency.png'), width=Inches(6.2))

    doc.add_heading('2. Hard Distractor Main Comparison', 1)
    doc.add_paragraph('Paired at category level only. The 45-task distractor suite does not include explicit base_task_id mapping; therefore exact task-pair degradation is not claimed.')
    table = doc.add_table(rows=1, cols=7)
    table.style = 'Table Grid'
    heads = ['Model','Category','Base tasks','Dist tasks','MAPE median D/B','Latency D/B','Tool acc D/B']
    for i,h in enumerate(heads): table.rows[0].cells[i].text=h
    for _,r in suite.iterrows():
        cells=table.add_row().cells
        cells[0].text=str(r.Model); cells[1].text=str(r.Category)
        cells[2].text=str(r.Baseline_N_Tasks); cells[3].text=str(r.Distractor_N_Tasks)
        cells[4].text=f"{r.Distractor_MAPE_Median_pct:.4f}/{r.Baseline_MAPE_Median_pct:.4f}"
        cells[5].text=f"{r.Distractor_Latency_s:.2f}/{r.Baseline_Latency_s:.2f}"
        cells[6].text=f"{r.Distractor_Tool_Acc_pct:.2f}/{r.Baseline_Tool_Acc_pct:.2f}"

    if (FIG / 'hard_distractor_latency.png').exists():
        doc.add_picture(str(FIG / 'hard_distractor_latency.png'), width=Inches(6.2))

    doc.add_heading('3. Evaluation Completeness and K', 1)
    doc.add_paragraph('Hosted models use k=5; local models use k=3, in line with the hardware-adjusted design. This table records category size and valid/failure coverage.')
    table=doc.add_table(rows=1, cols=6)
    table.style='Table Grid'
    heads=['Model','Category','k','N tasks','Valid Runs','Failure/Invalid metrics']
    for i,h in enumerate(heads): table.rows[0].cells[i].text=h
    for _,r in completeness.iterrows():
        cells=table.add_row().cells
        cells[0].text=str(r.Model); cells[1].text=str(r.Category); cells[2].text=str(r.K)
        cells[3].text=str(r.N_Tasks); cells[4].text=str(r.Valid_Runs)
        cells[5].text=f"failure={r.Failure_Rate_pct:.2f}; invalid MAPE={r.Invalid_MAPE_Rate_pct:.2f}"

    doc.save(OUT / 'DerivBench_Report_Parts_1_to_3.docx')


def pdf_report(paired, suite, completeness):
    path = OUT / 'DerivBench_Report_Parts_1_to_3.pdf'
    doc=SimpleDocTemplate(str(path), pagesize=A4, rightMargin=.55*inch,leftMargin=.55*inch,topMargin=.55*inch,bottomMargin=.55*inch)
    styles=getSampleStyleSheet(); story=[Paragraph('DerivBench: DeepSeek, Doubao and Hard Distractors',styles['Title']),Spacer(1,12)]

    story.append(Paragraph('1. Paired DeepSeek/Doubao Evidence',styles['Heading1']))
    story.append(Paragraph('Restricted to matching task_id and run_index. Eight illustrative cases are not statistically representative and should not be treated as a significance test.',styles['BodyText']))

    data=[['Task/run','DeepSeek answer','Doubao answer','GT','Latency D/B','Errors / invalid args / recoveries D/B']]
    for _,r in paired.iterrows():
        data.append([f"{r.Task_ID} r{r.Run_Index}",str(r.DeepSeek_Parsed_Answer),str(r.Doubao_Parsed_Answer),str(r.Ground_Truth),f"{r.DeepSeek_Elapsed_s}/{r.Doubao_Elapsed_s}",f"{r.DeepSeek_Tool_Error_Calls}/{r.DeepSeek_Invalid_Argument_Calls}/{r.DeepSeek_Recovered_Invalid_Calls}; {r.Doubao_Tool_Error_Calls}/{r.Doubao_Invalid_Argument_Calls}/{r.Doubao_Recovered_Invalid_Calls}"])
    table=Table(data,repeatRows=1)
    table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.25,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),7)]))
    story.extend([table,Spacer(1,12)])

    story.append(Paragraph('2. Hard Distractor Main Comparison',styles['Heading1']))
    story.append(Paragraph('Category-level comparison only. The distractor tasks have no explicit base_task_id linkage to baseline tasks.',styles['BodyText']))
    data=[['Model','Category','Base N','Dist N','MAPE median D/B','Latency D/B','Tool acc D/B']]
    for _,r in suite.iterrows():
        data.append([r.Model,r.Category,str(r.Baseline_N_Tasks),str(r.Distractor_N_Tasks),f"{r.Distractor_MAPE_Median_pct:.4f}/{r.Baseline_MAPE_Median_pct:.4f}",f"{r.Distractor_Latency_s:.2f}/{r.Baseline_Latency_s:.2f}",f"{r.Distractor_Tool_Acc_pct:.1f}/{r.Baseline_Tool_Acc_pct:.1f}"])
    table=Table(data,repeatRows=1)
    table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.25,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),7)]))
    story.extend([table,Spacer(1,12)])

    story.append(Paragraph('3. Evaluation Completeness',styles['Heading1']))
    story.append(Paragraph('Hosted models use k=5 and local models use k=3. The table records category size and run coverage.',styles['BodyText']))
    data=[['Model','Category','k','N','Valid runs','Failure','Invalid MAPE']]
    for _,r in completeness.iterrows():
        data.append([r.Model,r.Category,str(r.K),str(r.N_Tasks),str(r.Valid_Runs),f"{r.Failure_Rate_pct:.2f}%",f"{r.Invalid_MAPE_Rate_pct:.2f}%"])
    table=Table(data,repeatRows=1)
    table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.25,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),6)]))
    story.append(table)

    doc.build(story)


def main():
    paired = paired_hosted_evidence()
    suite, by_type = baseline_and_distraction()
    completeness = completeness_table()
    make_figures(paired, suite)
    write_txt(paired, suite, completeness)
    docx_report(paired, suite, completeness)
    pdf_report(paired, suite, completeness)
    print('Generated research_package outputs')


if __name__ == '__main__':
    main()
