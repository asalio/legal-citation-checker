"""Figures for the report (static, print-friendly). Run: python make_figures.py  ->  data/fig_*.png"""

import csv
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = Path(__file__).parent
OUT = HERE / "data"
INK, INK2, RULE, PALE = "#191919", "#666666", "#d4d4d4", "#f4f4f2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"          # validated categorical slots 1-3
plt.rcParams.update({"font.family": "Inter", "font.size": 9, "text.color": INK,
                     "axes.edgecolor": RULE, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})


def box(ax, x, y, w, h, fc="white", ec=RULE, lw=1.0, r=0.012):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw))


def arrow(ax, x1, y1, x2, y2, color=INK2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=10, color=color, lw=1.1))


def canvas(w, h):
    fig = plt.figure(figsize=(w, h), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, facecolor="white"); plt.close(fig); print("wrote", name)


# 1. Three versions of the same law ---------------------------------------------------------
def fig_versions():
    fig, ax = canvas(7.0, 4.1)
    ax.text(0.03, 0.95, "One law, three texts: what an assistant says depends on which one it learned",
            fontsize=11, fontweight="bold", va="top")
    xs = [0.44, 0.65, 0.86]
    heads = [("April 2021", "Proposal", "COM(2021) 206\n85 articles"),
             ("June 2024", "Adopted text", "Reg. (EU) 2024/1689\n113 articles"),
             ("July 2026", "Amended text", "Reg. (EU) 2026/1744\nDigital Omnibus")]
    ax.plot([0.36, 0.94], [0.80, 0.80], color=RULE, lw=2, zorder=0)
    for x, (d, t, s) in zip(xs, heads):
        ax.scatter([x], [0.80], s=80, color=INK, zorder=2)
        ax.text(x, 0.845, d, ha="center", fontsize=8.2, color=INK2)
        ax.text(x, 0.735, t, ha="center", fontsize=9.3, fontweight="bold")
        ax.text(x, 0.64, s, ha="center", fontsize=7.6, color=INK2, linespacing=1.25)
    rows = [("Transparency duties", ["Art. 52", "Art. 50", "Art. 50"], 1),
            ("Duties of users / deployers", ["Art. 29", "Art. 26", "Art. 26"], 1),
            ("National sandboxes operational by", ["—", "2 Aug 2026", "2 Aug 2027"], 2),
            ("Annex III high-risk duties apply from", ["—", "2 Aug 2026", "2 Dec 2027"], 2),
            ("AI literacy (Art. 4): providers must", ["—", "\u201censure\u201d", "\u201csupport\u201d"], 2)]
    y = 0.53
    for label, vals, changed_at in rows:
        ax.text(0.03, y, label, fontsize=8.3, color=INK, va="center")
        for i, (x, v) in enumerate(zip(xs, vals)):
            if v == "—":
                ax.text(x, y, "—", ha="center", va="center", color=RULE, fontsize=9)
                continue
            old = i < changed_at
            box(ax, x - 0.085, y - 0.034, 0.17, 0.068, fc=PALE if old else "white", ec=ORANGE if old else BLUE, lw=1.2)
            ax.text(x, y, v, ha="center", va="center", fontsize=8.4, color=INK2 if old else INK,
                    fontweight="normal" if old else "bold")
        y -= 0.092
    ax.text(0.03, 0.045, "Orange: superseded number or wording.  Blue: current text.  An answer that was right under an older "
            "text is wrong today,\noften with a citation that looks correct.", fontsize=7.5, color=INK2, linespacing=1.3)
    save(fig, "fig_versions.png")


# 2. Same error, two regimes ----------------------------------------------------------------
def fig_regimes():
    fig, ax = canvas(7.0, 3.6)
    ax.text(0.03, 0.95, "Same error, two regimes", fontsize=11, fontweight="bold", va="top")
    ax.text(0.03, 0.885, "The AI Act regulates the tool by its intended purpose; professional law governs the user.",
            fontsize=8.5, color=INK2, va="top")
    cols = [(0.03, "Purpose-built judicial AI", "high-risk: Annex III, point 8(a)",
             ["Human oversight by competent persons (Art. 14)", "Use per instructions, monitoring, logs (Art. 26)",
              "Fundamental rights impact assessment (Art. 27)", "Applies from 2 December 2027"], BLUE),
            (0.52, "General chatbot, used by a lawyer or a judge", "not high-risk: no judicial intended purpose",
             ["AI literacy measures (Art. 4, as amended)", "Lawyer's diligence (EOA Art. 100; CC 487, 799)",
              "Reasoned decisions (CRP Art. 205; ECHR Art. 6)", "No defined check, no record"], ORANGE)]
    for x, t, s, items, c in cols:
        box(ax, x, 0.30, 0.45, 0.52, ec=c, lw=1.4)
        ax.text(x + 0.02, 0.775, t, fontsize=9.5, fontweight="bold", va="top")
        ax.text(x + 0.02, 0.715, s, fontsize=7.8, color=INK2, va="top")
        for i, it in enumerate(items):
            last = i == len(items) - 1
            ax.text(x + 0.03, 0.62 - i * 0.075, ("→ " if last else "• ") + it, fontsize=7.9, va="center",
                    fontweight="bold" if last else "normal")
    box(ax, 0.03, 0.04, 0.94, 0.19, fc=PALE, ec=PALE)
    ax.text(0.05, 0.135, "The error and the harm are the same. Proposed standard (Section III.4): where an AI citation will be "
            "relied on and a cheap,\nreliable check exists, diligence includes running the check and keeping a short record. "
            "The record also helps\nthe lawyer rebut the presumption of fault.", fontsize=7.9, va="center", linespacing=1.3)
    save(fig, "fig_regimes.png")


# 3. How the checker decides ----------------------------------------------------------------
def fig_pipeline():
    fig, ax = canvas(7.0, 3.9)
    ax.text(0.03, 0.95, "How the Legal Citation Checker decides", fontsize=11, fontweight="bold", va="top")
    steps = [("1  Find", "every article reference,\nEN and PT (“Art. 50(1)”,\n“artigo 99.º”)"),
             ("2  Identify the law", "AI Act, GDPR, DSA, DMA;\nother laws are skipped,\nnot guessed"),
             ("3  Compare", "the claim with the official\ntext of every article,\npassage by passage"),
             ("4  Verdict", "with the scores behind it\nand a suggested article")]
    w, gap, x = 0.215, 0.025, 0.03
    for i, (t, d) in enumerate(steps):
        box(ax, x, 0.52, w, 0.30)
        ax.text(x + 0.015, 0.78, t, fontsize=9.2, fontweight="bold", va="top")
        ax.text(x + 0.015, 0.70, d, fontsize=7.8, color=INK2, va="top", linespacing=1.35)
        if i < 3:
            arrow(ax, x + w + 0.002, 0.67, x + w + gap - 0.002, 0.67)
        x += w + gap
    verdicts = [("OK", "cited article is the\nclosest match", BLUE), ("OUTDATED", "follows the 2021\nnumbering", ORANGE),
                ("MISMATCH", "another article is\nclearly closer", ORANGE), ("NON-EXISTENT", "no such article", ORANGE),
                ("UNVERIFIED", "too vague: human\nmust check", INK2)]
    vx = 0.03
    for v, d, c in verdicts:
        box(ax, vx, 0.29, 0.178, 0.16, ec=c, lw=1.3)
        ax.text(vx + 0.012, 0.425, v, fontsize=8.2, fontweight="bold", va="top")
        ax.text(vx + 0.012, 0.375, d, fontsize=7.2, color=INK2, va="top", linespacing=1.3)
        vx += 0.1915
    box(ax, 0.03, 0.05, 0.45, 0.17, fc=PALE, ec=PALE)
    ax.text(0.045, 0.135, "Optional grounded AI check: a model sees only the\nofficial article and must quote it; the quote "
            "is\nverified word for word, or the answer is discarded.", fontsize=7.8, va="center", linespacing=1.3)
    box(ax, 0.52, 0.05, 0.45, 0.17, fc=PALE, ec=PALE)
    ax.text(0.535, 0.135, "Human decision + verification record: date, legal\nversion, verdicts, reviewer's choice, "
            "minutes spent,\nand a fingerprint of the text (not the text itself).", fontsize=7.8, va="center", linespacing=1.3)
    arrow(ax, 0.48, 0.135, 0.52, 0.135)
    save(fig, "fig_pipeline.png")


# 4. Three conditions = three routines ------------------------------------------------------
def fig_conditions():
    fig, ax = canvas(7.0, 3.25)
    ax.text(0.03, 0.95, "The three conditions tested: from assistant alone to “ground, quote, check”",
            fontsize=11, fontweight="bold", va="top")
    steps = ["Ask the assistant", "Give it the official text", "Require an exact quotation",
             "Check citations with the tool", "Keep a verification record"]
    conds = [("Baseline", 1), ("Grounded", 2), ("Routine", 5)]
    y0 = 0.70
    for j, (c, _) in enumerate(conds):
        ax.text(0.52 + j * 0.16, 0.80, c, ha="center", fontsize=9.2, fontweight="bold")
    for i, s in enumerate(steps):
        y = y0 - i * 0.115
        ax.plot([0.03, 0.97], [y - 0.057, y - 0.057], color=RULE, lw=0.6)
        ax.text(0.03, y, s, fontsize=8.6, va="center")
        for j, (c, k) in enumerate(conds):
            on = i < k
            ax.scatter([0.52 + j * 0.16], [y], s=70 if on else 30, color=BLUE if on else "white",
                       edgecolor=BLUE if on else RULE, lw=1.2, zorder=3)
    ax.text(0.03, 0.04, "Measured in each condition: the share of wrong citations, and the minutes a reviewer needs to verify the "
            "answer.\nBoth numbers feed the legal argument in Section III.4.", fontsize=7.6, color=INK2)
    save(fig, "fig_conditions.png")


# 5. Question pool ---------------------------------------------------------------------------
def fig_pool():
    pool = Counter(r["type"] for r in csv.DictReader(open(HERE / "tests" / "question_pool_ai_act_en.csv", encoding="utf-8")))
    order = [("direct", "Direct: “Which article…?”"), ("paraphrase", "Paraphrase: “Where can I find…?”"),
             ("open", "Open: “What does the Act require…?”"), ("false_premise", "False premise: old number")]
    fig = plt.figure(figsize=(7.0, 2.5), dpi=220)
    ax = fig.add_axes([0.36, 0.2, 0.58, 0.62])
    ys = list(range(len(order)))[::-1]
    vals = [pool[k] for k, _ in order]
    ax.barh(ys, vals, height=0.55, color=BLUE)
    for y, v in zip(ys, vals):
        ax.text(v + 2, y, str(v), va="center", fontsize=8.5, color=INK)
    ax.set_yticks(ys, [l for _, l in order], fontsize=8.5, color=INK)
    ax.set_xlim(0, 115); ax.set_xticks([0, 25, 50, 75, 100])
    ax.xaxis.grid(True, color="#ececec", lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.text(0.03, 0.93, f"Question pool: {sum(vals)} questions generated from the AI Act's article titles",
             fontsize=11, fontweight="bold")
    fig.text(0.03, 0.04, "Stratified sample for testing: 15 of each type (60), fixed seed, asked in English and Portuguese.",
             fontsize=7.6, color=INK2)
    fig.savefig(OUT / "fig_pool.png", dpi=220, facecolor="white"); plt.close(fig); print("wrote fig_pool.png")


if __name__ == "__main__":
    fig_versions(); fig_regimes(); fig_pipeline(); fig_conditions(); fig_pool()
