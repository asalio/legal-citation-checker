"""Draws the 'moved articles' chart: proposal (2021) numbers -> final AI Act numbers."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

C = {int(k): v for k, v in json.load(open("data/concordance.json")).items()}
SHOW = [29, 52, 53, 59, 60, 62, 69, 71]
HIGHLIGHT = 52
SHORT = {29: "Deployers' (users') obligations", 50: "Documentation keeping", 51: "Registration",
         52: "Transparency: chatbots, deepfakes", 53: "Regulatory sandboxes", 55: "SMEs and start-ups",
         59: "National competent authorities", 60: "EU database", 62: "Serious incidents",
         69: "Codes of conduct", 70: "Confidentiality", 71: "Penalties"}

fig, ax = plt.subplots(figsize=(11, 6))
ax.set_xlim(0, 10); ax.axis("off")
LEFT = sorted(SHOW)
RIGHT = sorted({C[p]["final"] for p in SHOW})
lpos = {n: 1 - i / (len(LEFT) - 1) for i, n in enumerate(LEFT)}
rpos = {n: 1 - i / (len(RIGHT) - 1) for i, n in enumerate(RIGHT)}
ax.text(1.6, 1.1, "2021 Commission proposal", ha="center", fontsize=12, weight="bold")
ax.text(8.4, 1.1, "Final AI Act (Reg. 2024/1689)", ha="center", fontsize=12, weight="bold")
for p in SHOW:
    f = C[p]["final"]
    hot = p == HIGHLIGHT
    col, lw, a = ("#C0392B", 2.6, 1) if hot else ("#7F8C8D", 1.2, .8)
    ax.annotate("", xy=(7.4, rpos[f]), xytext=(2.6, lpos[p]),
                arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, alpha=a, shrinkA=2, shrinkB=2))
    ax.text(2.5, lpos[p], f"Art. {p}", ha="right", va="center", fontsize=11, color=col, weight="bold" if hot else "normal")
    ax.text(7.5, rpos[f], f"Art. {f}", ha="left", va="center", fontsize=11, color=col, weight="bold" if hot else "normal")
    ax.text(8.45, rpos[f], SHORT[p], ha="left", va="center", fontsize=9.5, color="#333")
ax.set_ylim(-0.08, 1.15)
fig.suptitle("Same rule, new number: AI Act articles that moved", fontsize=15, weight="bold", y=0.99)
fig.text(0.5, 0.01, "An AI assistant trained on older texts may cite the left-hand number. "
         "Source: COM(2021) 206 final; Regulation (EU) 2024/1689.", ha="center", fontsize=9, color="#555")
plt.savefig("data/moved_articles.png", dpi=160, bbox_inches="tight")
print("saved")
