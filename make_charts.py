"""Draws the dependency diagram and the speedup and efficiency charts into figures/ (from results.json)."""
import json, os, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("figures", exist_ok=True)


def diagram():
    fig, ax = plt.subplots(figsize=(7, 6.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")

    def box(x, y, text, par):
        ax.text(x, y, text, ha="center", va="center", fontsize=9,
                bbox=dict(boxstyle="round,pad=0.5", fc="#cfe8cf" if par else "#f4d6b0", ec="#333"))

    def arrow(a, b):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->"))

    box(5, 9.5, "Read input.csv (serial, not timed)", False)
    for x, i in [(1.7, 1), (5, 2), (8.3, "p")]:
        box(x, 8.0, f"Phase 1, worker {i}\ngrade own records\nadd to own totals row\ncount own grades", True)
        arrow((5, 9.2), (x, 8.65)); arrow((x, 7.35), (5, 6.65))
    box(5, 6.4, "BARRIER: all records of every student are counted", False)
    box(5, 5.2, "Phase 2 (split by student)\nadd the rows, compute GPA, build class histogram", True)
    box(5, 3.9, "BARRIER: every GPA known. Combine histograms,\nbuild rank table, add grade counters", False)
    box(5, 2.6, "Phase 3 (split by student)\nlook up each student's class rank", True)
    box(5, 1.3, "Write gpa.csv, ranks.csv, distribution.csv (serial, not timed)", False)
    for a, b in [(6.15, 5.65), (4.75, 4.35), (3.45, 3.05), (2.15, 1.6)]:
        arrow((5, a), (5, b))
    box(3.3, 0.3, "Parallel", True); box(6.7, 0.3, "Serial / waiting", False)
    fig.savefig("figures/dependency.png", dpi=180, bbox_inches="tight"); plt.close(fig)


diagram()
if os.path.exists("results.json"):
    R = json.load(open("results.json"))
    ts = statistics.median(R["serial"])
    ps = [1, 2, 4, 8]
    sp = [ts / statistics.median(R["parallel"][str(p)]) for p in ps]
    f4 = min(1, max(0, (4 / sp[2] - 1) / 3))                  # Amdahl serial fraction from 4 workers
    for name, label, vals, ideal in [("speedup", "Speedup", sp, ps),
                                     ("efficiency", "Efficiency", [s / p for s, p in zip(sp, ps)], [1] * 4)]:
        plt.figure(figsize=(6, 3.2))
        plt.plot(ps, vals, "o-", label="Measured"); plt.plot(ps, ideal, "--", label="Ideal")
        if name == "speedup":
            plt.plot(ps, [1 / (f4 + (1 - f4) / p) for p in ps], ":", label="Amdahl (f from 4 workers)")
        plt.xticks(ps); plt.xlabel("Workers"); plt.ylabel(label); plt.grid(alpha=.3); plt.legend()
        plt.tight_layout(); plt.savefig(f"figures/{name}.png", dpi=180); plt.close()
print("Charts saved in figures/")
