#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DerivBench final presentation (v1) - styled after the EMIA4991 reference deck.
Generates two wide slide-specific charts from summary_report.csv, then the 15-page deck."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path("/Users/huangliangshuang/Desktop/derivbench")
FIG = ROOT / "figures"
CH = Path("/tmp/deck_build")
CH.mkdir(parents=True, exist_ok=True)
TARGET = Path("/Users/huangliangshuang/Desktop/EMIA4991/DerivBench_Presentation_v1.pptx")

MAROON = RGBColor(0x7E, 0x10, 0x13)
INK = RGBColor(0x1F, 0x1F, 0x1F)
GRAY = RGBColor(0x6B, 0x6B, 0x6B)
BOX = RGBColor(0xF7, 0xF7, 0xF7)
BOX2 = RGBColor(0xF2, 0xF2, 0xF2)
TINT = RGBColor(0xF6, 0xEC, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xD9, 0xD9, 0xD9)
FONT = "Georgia"
W, H = 13.333, 7.5
ML = 0.85
CW = W - 2 * ML

# ------------------------------------------------------------------ charts
MODEL_ORDER = ["DeepSeek-V3", "Doubao-2.1-lite", "Qwen3-1.7B", "Llama-3.2-3B"]
CATS = ["European", "American", "Hedging", "Macro"]
COLORS = {"DeepSeek-V3": "#2ecc71", "Doubao-2.1-lite": "#3498db",
          "Qwen3-1.7B": "#e74c3c", "Llama-3.2-3B": "#f1c40f"}

df = pd.read_csv(ROOT / "eval_results" / "summary_report.csv")
for c in ["MAPE Median (%)", "Tool Acc (%)"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

plt.rcParams["font.family"] = "DejaVu Sans"


def wide_bars(metric, outfile, log=False, fmt="{:.4f}", suffix="", ylim=None, label_max=None):
    fig, ax = plt.subplots(figsize=(13.4, 4.55))
    n = len(MODEL_ORDER)
    bw = 0.78 / n
    x = np.arange(len(CATS))
    for i, m in enumerate(MODEL_ORDER):
        vals = []
        for c in CATS:
            v = df[(df["Model"] == m) & (df["Category"] == c)][metric]
            vals.append(float(v.iloc[0]) if len(v) else np.nan)
        vals = np.array(vals, dtype=float)
        plot_vals = np.where((vals <= 0) & log, np.nan, vals)
        bars = ax.bar(x + (i - (n - 1) / 2) * bw, plot_vals, bw, label=m,
                      color=COLORS[m], edgecolor="black", linewidth=0.6, zorder=3)
        for b, v in zip(bars, vals):
            if not np.isfinite(v):
                continue
            h = b.get_height()
            if not np.isfinite(h):
                continue
            if label_max is not None and v < label_max:
                continue
            ax.annotate(fmt.format(v) + suffix,
                        (b.get_x() + b.get_width() / 2, h * 1.10 if log else h + 1.5),
                        ha="center", va="bottom", fontsize=11,
                        rotation=0 if (not log and v < 20) else 90, zorder=4)
    if log:
        ax.set_yscale("log")
        ax.set_ylim(1e-5, 4e3)
    if ylim:
        ax.set_ylim(*ylim)
    ax.set_xticks(x)
    ax.set_xticklabels(CATS, fontsize=13)
    ax.tick_params(axis="y", labelsize=11)
    ax.set_ylabel({"MAPE Median (%)": "Median MAPE (%, log scale)",
                   "Tool Acc (%)": "Tool accuracy (%)"}[metric], fontsize=12.5)
    ax.grid(axis="y", alpha=0.3, zorder=0)
    ax.set_axisbelow(True)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, title="Model", ncol=4, loc="upper center",
               bbox_to_anchor=(0.5, 0.985), frameon=False, fontsize=12.5,
               title_fontsize=12.5)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.845, bottom=0.115)
    fig.savefig(CH / outfile, dpi=250, facecolor="white")
    plt.close(fig)
    print("chart:", outfile)


wide_bars("MAPE Median (%)", "fig_mape_wide.png", log=True, fmt="{:.2f}",
          label_max=1.0)
wide_bars("Tool Acc (%)", "fig_tool_wide.png", fmt="{:.1f}", suffix="%",
          ylim=(0, 138))

# ------------------------------------------------------------------ deck
prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]
CHECKS = []


def slide():
    return prs.slides.add_slide(BLANK)


def tb(s, x, y, w, h, text, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT,
       line=1.15, anchor=MSO_ANCHOR.TOP):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for attr in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, attr, 0)
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = FONT
    r.font.color.rgb = color
    CHECKS.append((len(prs.slides), h, text, size, w))
    return box


def rich(s, x, y, w, h, parts, size=16, color=INK, line=1.15):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for attr in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, attr, 0)
    p = tf.paragraphs[0]
    p.line_spacing = line
    total = ""
    for text, bold in parts:
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.name = FONT
        r.font.color.rgb = color
        total += text
    CHECKS.append((len(prs.slides), h, total, size, w))


def rec(s, x, y, w, h, fill=BOX, line=None, bar=False):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(0.75)
    if bar:
        b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.085), Inches(h))
        b.shadow.inherit = False
        b.fill.solid()
        b.fill.fore_color.rgb = MAROON
        b.line.fill.background()
    return sh


def circle(s, x, y, d, n, fill=MAROON, fcolor=WHITE, size=12):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.shadow.inherit = False
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    tf = sh.text_frame
    for attr in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, attr, 0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(n)
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = fcolor


def head(s, kicker, title, tsize=30):
    if kicker:
        tb(s, ML, 0.40, CW, 0.32, kicker, size=12, bold=True, color=MAROON)
    tb(s, ML, 0.68, CW, 0.85, title, size=tsize)


def row_item(s, y, h, n, bold_head, body, headsize=17, bodysize=15, x=ML, w=CW):
    rec(s, x, y, w, h, fill=BOX, bar=True)
    circle(s, x + 0.40, y + (h - 0.52) / 2, 0.52, n, size=13)
    ty = y + (0.22 if h >= 1.2 else 0.14)
    if body:
        tb(s, x + 1.15, ty + 0.05, w - 1.55, 0.34, bold_head, size=headsize)
        tb(s, x + 1.15, ty + 0.44, w - 1.55, h - 0.62, body, size=bodysize, color=GRAY)
    else:
        tb(s, x + 1.15, y, w - 1.55, h, bold_head, size=headsize, anchor=MSO_ANCHOR.MIDDLE)


def picture_fit(s, img_path, x, y, maxw, maxh):
    iw, ih = Image.open(img_path).size
    scale = min(maxw / iw, maxh / ih)
    w, h = iw * scale, ih * scale
    s.shapes.add_picture(str(img_path), Inches(x + (maxw - w) / 2), Inches(y + (maxh - h) / 2),
                         Inches(w), Inches(h))


def make_table(s, x, y, w, rows, col_w, fs=14, row_h=0.42, header=True):
    shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                               Inches(row_h * len(rows)))
    tbl = shape.table
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Inches(cw)
    for ri, row in enumerate(rows):
        tbl.rows[ri].height = Inches(row_h)
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.margin_left = Inches(0.09)
            cell.margin_right = Inches(0.09)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = MAROON if (header and ri == 0) else (
                WHITE if ri % 2 == 1 else BOX2)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(fs)
            r.font.name = FONT
            r.font.bold = (header and ri == 0) or (ci == 0 and ri > 0)
            r.font.color.rgb = WHITE if (header and ri == 0) else INK


# 1 cover
s = slide()
tb(s, ML, 2.05, 10.8, 0.35, "EMIA 4991 - Interdisciplinary Capstone Project", size=13,
   bold=True, color=MAROON)
tb(s, ML, 2.45, 11.4, 1.9,
   "DerivBench: Evaluating LLM Agents on Derivatives Pricing, Hedging and Risk Communication",
   size=34, line=1.12)
tb(s, ML, 4.65, 8.0, 0.4, "HUANG Liangshuang (21035747)", size=18, bold=True)
tb(s, ML, 5.05, 8.0, 0.35, "The Hong Kong University of Science and Technology", size=15, color=GRAY)

# 2 background
s = slide()
head(s, "Section 1", "Introduction & Background")
tb(s, ML, 1.62, 6.4, 0.3, "Current Situation:", size=17, bold=True)
for i, t in enumerate([
        "LLM agents are now deployed on quantitative finance work - pricing, hedging, risk reporting",
        "Derivatives tasks carry closed-form ground truth: every answer can be checked to the cent",
        "Existing benchmarks grade the final answer, not the tool calls that produce it"]):
    y = 2.02 + i * 1.13
    rec(s, ML, y, 6.45, 0.92, fill=BOX, bar=True)
    tb(s, ML + 0.35, y, 5.9, 0.92, t, size=16.5, anchor=MSO_ANCHOR.MIDDLE)

arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(7.45), Inches(3.42),
                           Inches(1.0), Inches(0.30))
arrow.shadow.inherit = False
arrow.fill.solid()
arrow.fill.fore_color.rgb = RGBColor(0x5E, 0x69, 0x74)
arrow.line.fill.background()

rec(s, 8.65, 2.02, 3.83, 2.86, fill=BOX, bar=True)
tb(s, 8.98, 2.16, 3.3, 0.32, "Critical Need", size=17, bold=True)
for j, t in enumerate(["Task-level, verifiable evaluation of how agents call tools",
                       "Metrics that still rank models once headline accuracy saturates"]):
    y = 2.62 + j * 1.02
    rec(s, 8.98, y + 0.03, 0.07, 0.07, fill=MAROON)
    tb(s, 9.22, y, 3.10, 0.92, t, size=15.5, line=1.2)

# 3 objectives
s = slide()
head(s, "Section 1.1", "Objectives")
objs = [
    ("Build a task suite",
     "280 derivatives tasks across four families, with programmatic ground truth and a frozen market snapshot."),
    ("Evaluate a model ladder",
     "Qwen3-1.7B and Llama-3.2-3B run locally; DeepSeek-V3 and Doubao-2.1-lite hosted, under one harness."),
    ("Measure robustness, not only accuracy",
     "Tolerance sensitivity, repeated-run stability, judge calibration and call-level fingerprints."),
    ("Deliver a reusable instrument",
     "Frozen dataset, structured logs, scoring code, Streamlit demo and a documented audit trail."),
]
for i, (h1, b1) in enumerate(objs):
    row_item(s, 1.62 + i * 1.08, 0.95, i + 1, h1, b1)

rec(s, ML, 6.05, CW, 0.95, fill=TINT, bar=True)
rich(s, ML + 0.35, 6.17, CW - 0.7, 0.72,
     [("Primary Objective: ", True),
      ("determine what a derivatives benchmark can and cannot separate - and build the evaluation system that separates what accuracy alone misses.", False)],
     size=15, line=1.3)

# 4 methodology overview
s = slide()
head(s, "Section 2", "Methodology Overview")
tb(s, ML, 1.62, 6.0, 0.32, "Three-Phase Approach", size=17, bold=True)
phases = [
    ("Task suite construction",
     "Parametric generator, closed-form ground truth, frozen 14,242-day market snapshot"),
    ("Harness and evaluation",
     "One prompt and tool schema, structured logs, three-layer scoring, calibrated rubric"),
    ("Analysis and separation",
     "Tolerance sweeps, repeat runs, paired latency, behavioural fingerprints"),
]
for i, (t1, t2) in enumerate(phases):
    row_item(s, 2.02 + i * 1.62, 1.35, i + 1, t1, t2, headsize=19, bodysize=15.5)

# 5 task suite
s = slide()
head(s, "Section 2", "Task Suite Construction")
rec(s, ML, 1.62, 6.55, 2.0, fill=None, line=LINE)
tb(s, ML + 0.22, 1.74, 5.0, 0.3, "Experimental Workflow", size=17, bold=True)
for i, st in enumerate(["Task\ngeneration", "Ground\ntruth", "Agent\nexecution", "Score &\ncompare"]):
    cx = ML + 0.42 + i * 1.56
    circle(s, cx, 2.28, 0.62, i + 1, size=12)
    tb(s, cx - 0.24, 3.02, 1.10, 0.5, st, size=12.5, color=GRAY,
       align=PP_ALIGN.CENTER, line=1.1)
    if i < 3:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(cx + 0.78), Inches(2.51),
                                Inches(0.34), Inches(0.16))
        ar.shadow.inherit = False
        ar.fill.solid()
        ar.fill.fore_color.rgb = RGBColor(0x8C, 0x8C, 0x8C)
        ar.line.fill.background()

rec(s, 7.62, 1.62, 4.86, 2.0, fill=BOX, bar=True)
tb(s, 7.95, 1.74, 4.3, 0.3, "Task Suite Composition", size=17, bold=True)
tb(s, 7.95, 2.16, 1.7, 0.3, "280 tasks", size=18, bold=True)
tb(s, 7.95, 2.47, 1.7, 0.26, "4 families", size=13, color=GRAY)
tb(s, 9.78, 2.16, 2.5, 0.3, "Hedging 100", size=15, bold=True)
tb(s, 9.78, 2.47, 2.55, 0.6, "Delta 40, Gamma 15, Vega 15, Theta 15, Dynamic 15",
   size=12.5, color=GRAY, line=1.15)
tb(s, 9.78, 3.08, 2.5, 0.3, "Macro 30", size=15, bold=True)
tb(s, 9.78, 3.36, 2.55, 0.3, "ATM European, single shock", size=12.5, color=GRAY)

cards = [
    ("European", "120 tasks", "Black-Scholes closed form; ground truth error-free by construction"),
    ("American", "30 tasks", "CRR binomial tree over 1,000 steps; discretisation error 0.0039"),
    ("Hedging & Risk", "100 + 30 tasks", "Finite-difference Greeks and scenario P&L narratives"),
]
for i, (t1, t2, t3) in enumerate(cards):
    x = ML + i * 3.93
    rec(s, x, 4.02, 3.70, 2.05, fill=None, line=LINE)
    rec(s, x, 4.02, 3.70, 0.07, fill=MAROON)
    tb(s, x + 0.24, 4.24, 3.2, 0.32, t1, size=17, bold=True)
    tb(s, x + 0.24, 4.63, 3.2, 0.26, t2, size=13, color=MAROON, bold=True)
    tb(s, x + 0.24, 4.98, 3.2, 0.95, t3, size=14, color=GRAY, line=1.2)

# 6 ground truth & harness
s = slide()
head(s, "Section 2", "Ground Truth and the Harness")
tb(s, ML, 1.60, 5.6, 0.3, "Ground Truth", size=17, bold=True)
left = [
    ("European options", "Black-Scholes closed form, so no ground-truth error enters the score"),
    ("American options", "CRR binomial at 1,000 steps: discretisation error 0.0039 against more than 1.0 for one wrong parameter"),
    ("Hedging and risk", "Finite-difference Greeks on the same closed form; 15 dynamic tasks replayed on seeded paths"),
]
for i, (t1, t2) in enumerate(left):
    y = 1.98 + i * 1.55
    rec(s, ML, y, 5.80, 1.35, fill=BOX, bar=True)
    tb(s, ML + 0.32, y + 0.17, 5.15, 0.3, t1, size=15.5, bold=True)
    tb(s, ML + 0.32, y + 0.52, 5.15, 0.72, t2, size=14, color=GRAY, line=1.18)

tb(s, 7.05, 1.60, 5.4, 0.3, "Harness and Run Plan", size=17, bold=True)
right = [
    ("Identical conditions", "Same prompt, tool schema and call budget for every model in the ladder"),
    ("Structured logs", "Every run records tool calls, arguments, raw responses, latency and retries"),
    ("4,480 planned runs", "Hosted models 5 runs each (1,400), local models 3 runs each (840)"),
]
for i, (t1, t2) in enumerate(right):
    y = 1.98 + i * 1.55
    rec(s, 7.05, y, 5.40, 1.35, fill=BOX, bar=True)
    tb(s, 7.37, y + 0.17, 4.85, 0.3, t1, size=15.5, bold=True)
    tb(s, 7.37, y + 0.52, 4.85, 0.72, t2, size=14, color=GRAY, line=1.18)

# 7 evaluation design
s = slide()
head(s, "Section 2", "Evaluation Design")
tb(s, ML, 1.60, 6.4, 0.3, "Three Scoring Layers", size=17, bold=True)
layers = [
    ("Mechanical", "Format validity, tool selection and argument correctness, scored per run"),
    ("Numerical", "Relative error against ground truth, swept from 10\u207b\u00b2 down to 10\u207b\u2076"),
    ("Qualitative", "Rubric v3 across economics, tool invocation and risk communication; three blind human rounds"),
]
for i, (t1, t2) in enumerate(layers):
    y = 1.98 + i * 1.30
    rec(s, ML, y, 6.55, 1.12, fill=BOX, bar=True)
    circle(s, ML + 0.34, y + 0.31, 0.50, i + 1, size=12)
    tb(s, ML + 1.05, y + 0.15, 5.3, 0.3, t1, size=16, bold=True)
    tb(s, ML + 1.05, y + 0.48, 5.25, 0.58, t2, size=13.5, color=GRAY, line=1.18)

tb(s, 8.05, 1.60, 4.6, 0.3, "Judge Calibration (kappa against human)", size=15, bold=True)
make_table(s, 8.05, 2.02, 4.42, [
    ["Dimension", "Agreement", "kappa"],
    ["Economics", "90%", "0.926"],
    ["Tool invocation", "60%", "0.689"],
    ["Risk comm.", "80%", "0.819"],
], [1.92, 1.45, 1.05], fs=13, row_h=0.46)
tb(s, 8.05, 3.98, 4.42, 1.5,
   "Judge agreement is not the same quantity as human inter-rater kappa: it measures the model against adjudicated labels, not rater against rater.",
   size=13, color=GRAY, line=1.25)

# 8 results table
s = slide()
head(s, "Section 3", "Results: One Ceiling, One Collapse")
make_table(s, ML, 1.66, CW, [
    ["Model", "Median MAPE % (Eur / Am / Hdg / Macro)", "Invalid MAPE %", "Tool accuracy %"],
    ["DeepSeek-V3", "0.0004 / 0.0003 / 0.0056 / 0.0006", "0 / 0 / 0 / 1.3", "100 / 100 / 100 / 98.7"],
    ["Doubao-2.1-lite", "0.0004 / 0.0003 / 0.0056 / 0.0001", "0 / 0 / 0 / 0", "100 / 100 / 100 / 100"],
    ["Qwen3-1.7B", "0.0004 / 0.0003 / 0.0043 / 0.0705", "0 / 0 / 13.7 / 31.1", "100 / 98.9 / 91.3 / 65.6"],
    ["Llama-3.2-3B", "96.09 / 100.0 / 81.39 / 93.68", "9.4 / 10.0 / 52.3 / 43.3", "10.6 / 1.1 / 9.0 / 0.0"],
], [2.55, 4.35, 2.35, 2.38], fs=13.5, row_h=0.55)
rec(s, ML, 5.05, CW, 0.95, fill=BOX, bar=True)
tb(s, ML + 0.32, 5.18, CW - 0.65, 0.7,
   "Three of four models sit at the ceiling: median error below one hundredth of a percent. MAPE cannot rank them.",
   size=15)
rec(s, ML, 6.12, CW, 0.95, fill=BOX, bar=True)
tb(s, ML + 0.32, 6.25, CW - 0.65, 0.7,
   "Llama does not sit near the ceiling - it collapses, and the collapse is a tool-use failure rather than a maths failure.",
   size=15)

# 9 pricing accuracy chart
s = slide()
head(s, "Section 3", "Results: Pricing Accuracy")
picture_fit(s, CH / "fig_mape_wide.png", 0.70, 1.60, 11.95, 4.05)
tb(s, ML, 5.80, CW, 0.4,
   "Median relative error by task family on a log scale. Only Llama leaves the ceiling.",
   size=13.5, color=GRAY)
tb(s, ML, 6.30, CW, 0.4,
   "For the other three, pricing is solved - which is why the benchmark has to score the call, not the answer.",
   size=14.5, bold=True)

# 10 tool accuracy chart
s = slide()
head(s, "Section 3", "Results: Tool Accuracy")
picture_fit(s, CH / "fig_tool_wide.png", 0.70, 1.60, 11.95, 4.05)
tb(s, ML, 5.80, CW, 0.4,
   "Strict tool accuracy: Llama 0-10.6%, Qwen 65.6-100%, hosted 98.7-100%.",
   size=13.5, color=GRAY)
tb(s, ML, 6.30, CW, 0.4,
   "This is the first dimension that separates the two hosted models at all - by 1.3 points on Macro.",
   size=14.5, bold=True)

# 11 discussion
s = slide()
head(s, "Section 3", "Discussion")
blocks = [
    ("Why does Llama collapse?",
     "Parameter hallucination, not arithmetic error",
     "Rate, maturity and volatility are passed as zero, option type as a string. Answers degenerate to 0.0 (am_0021: 0.0 against 5.2080) or land orders of magnitude away (eu_0079: 8.4933 against 0.0917). Thirteen Macro runs answered exactly zero."),
    ("Why do the other three reach the ceiling?",
     "The ceiling is structural, not accidental",
     "Each task needs one correct library call plus arithmetic. Once the call is right the number is right - which is precisely why the benchmark has to score the call."),
    ("Why does latency diverge fourfold?",
     "Different serving behaviour",
     "Across 150 paired Macro runs DeepSeek is faster in all 150, median 4.24 s against 18.76 s. Doubao's American latency varies with a standard deviation of 21.5 s, against 0.13 s for DeepSeek."),
]
for i, (q, claim, body) in enumerate(blocks):
    y = 1.58 + i * 1.80
    tb(s, ML, y, 6.0, 0.3, q, size=15, bold=True)
    rec(s, ML, y + 0.38, CW, 1.28, fill=BOX, bar=True)
    tb(s, ML + 0.35, y + 0.50, CW - 0.7, 0.3, claim, size=14, bold=True)
    tb(s, ML + 0.35, y + 0.84, CW - 0.7, 0.72, body, size=13, color=GRAY, line=1.18)

# 12 separation
s = slide()
head(s, "Section 3.1", "Separating Models at the Ceiling")
cards2 = [
    ("Repeat stability", "Macro reruns disagree for DeepSeek in 12 of 30 tasks (worst 857.7%), for Doubao in 13 of 30 (worst 0.062%)."),
    ("Tolerance tightening", "At 10-6 both hosted models keep only 66.67% of Macro parameter checks - the plateau has depth."),
    ("Latency pairing", "150 of 150 paired Macro runs: DeepSeek median 4.24 s against Doubao 18.76 s, a ratio of 4.43."),
    ("Call fingerprint", "Malformed-call rate 1.0% in hedging against 0.67% in macro; American latency std 21.5 s against 0.13 s."),
]
for i, (t1, t2) in enumerate(cards2):
    x = ML + (i % 2) * 5.95
    y = 1.62 + (i // 2) * 1.80
    rec(s, x, y, 5.68, 1.62, fill=BOX, bar=True)
    circle(s, x + 0.32, y + 0.20, 0.45, i + 1, size=11)
    tb(s, x + 1.00, y + 0.18, 4.4, 0.3, t1, size=15.5, bold=True)
    tb(s, x + 1.00, y + 0.55, 4.45, 0.95, t2, size=13, color=GRAY, line=1.18)

rec(s, ML, 5.28, CW, 1.50, fill=TINT, bar=True)
tb(s, ML + 0.35, 5.40, CW - 0.7, 0.3, "Audit: task mac_0002", size=14, bold=True)
tb(s, ML + 0.35, 5.70, CW - 0.7, 0.98,
   "The model priced with the wrong rate (0.0799 against 0.0349) in runs 2 and 3, returning -1.0665 against a true -0.1114, and was correct in runs 0, 1 and 4. One task, run three times, exposes an execution defect that median MAPE hides.",
   size=13, line=1.2)

# 13 limitations
s = slide()
head(s, "Section 4.1", "Limitations and Future Work")
tb(s, ML, 1.58, 5.6, 0.3, "Current Limitations", size=16.5, bold=True)
tb(s, 7.05, 1.58, 5.4, 0.3, "Future Directions", size=16.5, bold=True)
lims = ["Judge validation covers 20 items per dimension - agreement, not proof",
        "Distractor suite is unpaired, so task-level latency comparison is unavailable",
        "Macro is 30 ATM European tasks with one shock: little power to separate the hosted pair by mean",
        "Stability measured at k = 5; intervals around 12/30 and 13/30 remain wide",
        "Ladder confounds size, family, quantisation and runtime; dynamic-hedging truth is seeded"]
futs = ["Paired distractor design with base task identifiers",
        "Deepen Macro: skew, barriers, term structure, multi-shock",
        "Larger k with bootstrap intervals and significance tests",
        "Live market data and multi-turn risk dialogue",
        "Open release of harness, tasks and run logs"]
for i, t in enumerate(lims):
    y = 1.98 + i * 0.95
    rec(s, ML, y, 5.68, 0.80, fill=BOX, line=LINE)
    circle(s, ML + 0.24, y + 0.21, 0.38, i + 1, fill=RGBColor(0xF0, 0xDC, 0xDC),
           fcolor=MAROON, size=10)
    tb(s, ML + 0.82, y, 4.68, 0.80, t, size=12.5, line=1.15, anchor=MSO_ANCHOR.MIDDLE)
for i, t in enumerate(futs):
    y = 1.98 + i * 0.95
    rec(s, 7.05, y, 5.42, 0.80, fill=BOX, line=LINE)
    circle(s, 7.29, y + 0.21, 0.38, i + 1, size=10)
    tb(s, 7.87, y, 4.45, 0.80, t, size=12.5, line=1.15, anchor=MSO_ANCHOR.MIDDLE)

# 14 conclusion
s = slide()
head(s, "Section 5", "Conclusion")
concl = [
    "Built a 280-task, tool-using derivatives benchmark with programmatic ground truth, frozen market data and 4,480 planned runs across four models.",
    "Found that accuracy saturates for three of the four models, then built the separation layer - stability, tolerance, latency and call fingerprints - that still ranks the two hosted models.",
    "The contribution is the evaluation system, not a winning model: a benchmark designed to keep measuring after the numbers stop moving.",
]
for i, t in enumerate(concl):
    y = 1.75 + i * 1.62
    rec(s, ML, y, CW, 1.32, fill=BOX, bar=True)
    tb(s, ML + 0.35, y, CW - 0.7, 1.32, t, size=15.5, line=1.25, anchor=MSO_ANCHOR.MIDDLE)

# 15 closing
s = slide()
tb(s, ML, 3.05, CW, 1.0, "Questions", size=54, align=PP_ALIGN.CENTER)
tb(s, ML, 4.55, CW, 0.35, "Thank you", size=16, color=GRAY, align=PP_ALIGN.CENTER)
tb(s, ML, 6.55, CW, 0.3, "HUANG Liangshuang - 21035747 - EMIA 4991", size=12,
   color=GRAY, align=PP_ALIGN.CENTER)


# ------------------------------------------------------------------ speaker notes
NOTES = [
 "This project asks what a derivatives benchmark can still measure once headline accuracy converges. The deck follows the report: task suite, harness, results, then the separation layer. Spend the opening 90 seconds on the gap, not on the literature.",
 "Three forces meet here: agents are already doing pricing work, derivatives give us exact ground truth, and existing benchmarks score the answer rather than the calls. The pivot on the right is the claim the rest of the deck defends.",
 "Four objectives, one instrument. Note the third one - robustness - because that is where the rubric's reflection marks are earned. The primary objective is deliberately framed as a limit question, not a leaderboard.",
 "Three phases, each with an artifact: a frozen task suite, a logging harness with calibrated scoring, then an analysis layer that treats model behaviour as data. Keep this page short; it is a map, not an argument.",
 "280 tasks, four families. Hedging is the largest block because Greek-level tasks expose argument handling; Macro is small and deliberately homogeneous, which I return to in limitations. The bottom row states the ground truth used for each family.",
 "Ground truth is the spine of the benchmark: closed form for European, a converged tree for American, finite differences for Greeks. The harness fixes prompt, schema and budget, and logs every call. The run plan is 4,480 planned runs, with hosted models sampled five times and local models three.",
 "Three scoring layers move from mechanical to qualitative. The judge calibration panel matters because it shows the GLM judge is usable but not interchangeable with human raters. Flag that distinction before anyone asks.",
 "Read the table by column, not by row: three models sit at the ceiling on MAPE, while tool accuracy already splits Llama from everyone else. The two strips are the page's argument. If asked about Qwen, note that it is accurate but slow and format-fragile.",
 "This chart is the ceiling made visible: hosted and Qwen bars are near 10 to the minus four percent, Llama is at 80 to 100 percent. The gap is not arithmetic quality, it is execution. Everything after this page explains why that matters.",
 "Tool accuracy is the first dimension that separates at all: Llama collapses to single digits, Qwen drops on Macro, and the hosted pair differ by 1.3 points. That 1.3 points is exactly the resolution problem the next pages address.",
 "Three explanations, each tied to logged evidence rather than speculation. Llama hallucinates parameters; the hosted pair is structurally correct; latency differs because serving behaviour differs. Keep the audit example ready for Q&A.",
 "Four separators that survive the ceiling: repeat stability, tolerance depth, paired latency and call fingerprints. The mac_0002 audit is the strongest single piece of evidence - one task, three correct runs and two wrong ones.",
 "Limitations are stated as measurement limits, not confessions. The Macro and distractor limits are the ones a examiner will press, so answer them with the future-work line rather than defending.",
 "Three sentences that mirror the report's conclusion: what was built, what was found, and what the contribution is. Land on the last clause - a benchmark designed to keep measuring after the numbers stop moving.",
 "Stop talking here. If the panel is quiet, offer the audit trail and the demo as the two things they can inspect.",
]
for sl, note in zip(prs.slides, NOTES):
    sl.notes_slide.notes_text_frame.text = note

try:
    prs.save(str(TARGET))
    out = TARGET
except Exception as e:
    prs.save("/tmp/deck_build/DerivBench_Presentation_v1.pptx")
    out = Path("/tmp/deck_build/DerivBench_Presentation_v1.pptx")
    print("save fallback:", e)

print("slides:", len(prs.slides._sldIdLst))
print("out:", out, out.stat().st_size)
