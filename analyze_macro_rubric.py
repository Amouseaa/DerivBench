import argparse

import pandas as pd

from sklearn.metrics import cohen_kappa_score


DIMENSIONS = {
    "tool_selection": ("ToolSelection", 0, 1),
    "argument_correctness": ("ArgumentCorrectness", 0, 1),
    "final_answer": ("FinalAnswer", 0, 1),
    "economic_reasoning": ("EconomicReasoning", 0, 3),
    "tool_invocation": ("ToolInvocation", 0, 3),
    "risk_communication": ("RiskCommunication", 0, 3),
}


def read_rater(path, rater):
    workbook = pd.read_excel(path, sheet_name=0)
    key_columns = ["Model", "Task_ID"]

    output = workbook[key_columns].copy()
    for name, (column_name, minimum, maximum) in DIMENSIONS.items():
        exact = f"R{rater}_{column_name} (0-{maximum if maximum > 1 else 1})"
        candidates = [column for column in workbook.columns if column.startswith(f"R{rater}_") and column_name.lower() in column.lower()]
        if exact in workbook.columns:
            source = exact
        elif candidates:
            source = candidates[0]
        else:
            raise ValueError(f"Missing R{rater} column for {name} in {path}")

        output[name] = pd.to_numeric(workbook[source], errors="coerce")

        invalid = output[name].dropna()
        invalid = invalid[(invalid < minimum) | (invalid > maximum)]
        if not invalid.empty:
            raise ValueError(f"Invalid R{rater} scores for {name}: {sorted(set(invalid))}")

    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("r1", help="Rater 1 XLSX file")
    parser.add_argument("r2", help="Rater 2 XLSX file")
    parser.add_argument("--output-prefix", default="macro_rubric_agreement")
    args = parser.parse_args()

    r1 = read_rater(args.r1, 1)
    r2 = read_rater(args.r2, 2)

    merged = r1.merge(r2, on=["Model", "Task_ID"], suffixes=("_r1", "_r2"))

    missing = merged[["economic_reasoning_r1", "economic_reasoning_r2", "tool_invocation_r1", "tool_invocation_r2", "risk_communication_r1", "risk_communication_r2"]].isna().any(axis=1)
    if missing.any():
        task_ids = merged.loc[missing, "Task_ID"].tolist()
        raise ValueError(f"Missing qualitative scores for: {task_ids}")

    summary = []
    disagreements = []

    for name, (_, minimum, maximum) in DIMENSIONS.items():
        r1_scores = merged[f"{name}_r1"]
        r2_scores = merged[f"{name}_r2"]

        weights = "linear" if maximum > 1 else None
        kappa = cohen_kappa_score(r1_scores, r2_scores, weights=weights)
        exact = int((r1_scores == r2_scores).sum())
        total = len(merged)

        summary.append({
            "dimension": name,
            "n_cases": total,
            "exact_agreement_n": exact,
            "exact_agreement_pct": round(exact / total * 100, 2),
            "cohen_kappa": round(kappa, 3),
            "kappa_weight": "linear" if weights else "unweighted",
        })

        for (_, row) in merged[r1_scores != r2_scores].iterrows():
            disagreements.append({
                "dimension": name,
                "Model": row["Model"],
                "Task_ID": row["Task_ID"],
                "R1": row[f"{name}_r1"],
                "R2": row[f"{name}_r2"],
            })

    pd.DataFrame(summary).to_csv(f"{args.output_prefix}_summary.csv", index=False)
    pd.DataFrame(disagreements).to_csv(f"{args.output_prefix}_disagreements.csv", index=False)

    print(pd.DataFrame(summary).to_string(index=False))
    print(f"\nDisagreements: {len(disagreements)}")


if __name__ == "__main__":
    main()
