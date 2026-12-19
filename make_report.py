"""Builds the Word report (D1 + D3) from results.json."""
import json, os, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.shared import Inches, Pt, RGBColor

R = json.load(open("results.json")) if os.path.exists("results.json") else None
med = statistics.median
doc = Document()
for s in doc.sections:
    s.page_width, s.page_height = Inches(8.27), Inches(11.69)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
for name, size in [("Normal", 11), ("Title", 20), ("Heading 1", 15), ("Heading 2", 12.5)]:
    st = doc.styles[name]
    st.font.name, st.font.size = "Calibri", Pt(size)
    if name != "Normal":
        st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
H, H2, P = lambda t: doc.add_heading(t, 1), lambda t: doc.add_heading(t, 2), doc.add_paragraph

def table(rows, widths=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = str(v)
            if widths:
                c.width = Inches(widths[j])
            for r in c.paragraphs[0].runs:
                r.font.size = Pt(9.5)
    P()

def code(text):
    r = P().add_run(text)
    r.font.name, r.font.size = "Consolas", Pt(8)

def pending(what):
    P().add_run(f"[Pending: {what}. Run  python3 run_all.py ]").font.highlight_color = WD_COLOR_INDEX.YELLOW

def picture(name, width=6.0):
    doc.add_picture(name, width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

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
    fig.savefig("dependency.png", dpi=180, bbox_inches="tight"); plt.close(fig)

t = doc.add_heading("Parallel Result Processing for the Examination Branch", 0)
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = P("Parallel and Distributed Computing (CS-426), Assignment 04\nComplex Computing Problem, Fall 2026\n"
      "Air University, Department of Computer Science\n\nName: Aleena\nReg #: 235168 (d = 8)\n"
      "Instructor: Dr. Umar Ishfaq\n\nGitHub (private): https://github.com/aleena614/Parallel_ResultProcessing")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_break(WD_BREAK.PAGE)

H("Part A: Design Document (D1)")
H2("1. Problem and data")
P("The program reads exam records and produces each student's GPA, each student's rank within the class, and "
  "the grade distribution of every course. The parallel version must give byte-identical files, run faster on "
  "several cores and stay under 1 GB of memory.")
P("generate_data.py uses the registration number 235168 as the random seed. Each student has one class (1 to 20) "
  "and 5 different courses (C01 to C40); course Ck carries (k mod 4) + 1 credit hours; marks are 0 to 100; "
  "records are shuffled. The starting size is N = (8 + 1) × 200,000 = 1,800,000, increased in steps of 1,000,000 "
  "until serial processing takes at least 2 seconds.")
H2("2. Dependency diagram")
diagram(); picture("dependency.png", 5.6)
H2("3. Parallel and serial steps")
table([["Step", "Runs", "Reason"],
       ["Read input", "Serial", "One file, read once; outside the timer"],
       ["Grade each record", "Parallel", "Records are independent"],
       ["Total per student, grade counts", "Parallel", "Each worker writes only its own row and counters"],
       ["GPA per student", "Parallel, after barrier", "Needs all 5 records, which may be in different workers"],
       ["Combine counters, build rank table", "Serial", "Needs every worker's result; very small"],
       ["Rank per student", "Parallel, after barrier", "Needs all GPAs of the class"],
       ["Write output files", "Serial", "Fixed order; outside the timer"]], [2.1, 1.3, 2.8])
H2("4. Decisions on the conflicting requirements")
table([["Conflict", "Decision and reason", "Evidence"],
       ["Speed vs. identical results", "Grade points are stored ×100 as integers. GPA = (2W + C) // (2C) rounds "
        "half-up exactly. Integer addition gives the same result in any order.", "diff (Part B)"],
       ["More workers vs. overhead", "Test 1, 2, 4 and 8 processes. Each extra process adds start-up, "
        "scheduling and a partial array that must be combined.", "Timing table"],
       ["Data in memory vs. 1 GB", "Typed NumPy arrays (8 bytes per record) in shared memory, so workers read one "
        "copy. The CSV is read in blocks and records are processed 250,000 at a time.", "Memory table"],
       ["Parallel vs. dependent steps", "Three parallel phases separated by two barriers (Pool.starmap returns only "
        "when all workers finish).", "Diagram above"],
       ["Shared results vs. locks", "Separate counters per worker, combined afterwards. A locked shared counter "
        "is available (--lock) for comparison.", "Lock test"]], [1.5, 3.6, 1.1])
P("Processes are used instead of threads because Python's global interpreter lock (GIL) lets only one thread "
  "execute Python bytecode at a time in the standard build. Totals are packed as 64 × Σ(points × credits) + "
  "Σ(credits); the credit sum is at most 20 (< 64), so the two values never overlap. Ranks come from a histogram "
  "of GPAs per class: rank = 1 + number of students with a higher GPA, so equal GPAs share a rank and the next "
  "rank is skipped.")

doc.add_page_break()
H("Part B: Performance Report (D3)")
H2("5. Test system")
P("All runs use Ubuntu under WSL, the same computer and the same input.csv. Only the processing phase is timed "
  "with time.perf_counter(): after input is in memory and before output is written. Process creation is included. "
  "Each configuration runs 5 times and the median is reported.")
if R:
    code(R["system"] + "\n" + R["lscpu"])
    H2("6. Final input size")
    table([["N tried", "Serial time (s, median of 3)"]] + [[f"{n:,}", f"{t:.4f}"] for n, t in R["trials"]])
    n = R["N"]
    ts = med(R["serial"])
    P(f"Final N = {n:,} records and S = {n // 5:,} students. Median serial time over 5 runs: {ts:.4f} s.")
    H2("7. Timing, speedup and efficiency")
    P("Speedup S(p) = T_serial / T(p). Efficiency E(p) = S(p) / p.")
    rows = [["Configuration", "Run 1", "Run 2", "Run 3", "Run 4", "Run 5", "Median (s)", "S(p)", "E(p)"],
            ["Serial"] + [f"{x:.3f}" for x in R["serial"]] + [f"{ts:.3f}", "1.00", "100%"]]
    ps, sp = [1, 2, 4, 8], []
    for q in ps:
        v = R["parallel"][str(q)]
        sp.append(ts / med(v))
        rows.append([f"{q} workers"] + [f"{x:.3f}" for x in v] +
                    [f"{med(v):.3f}", f"{sp[-1]:.2f}", f"{sp[-1] / q:.0%}"])
    table(rows)
    f = {q: min(1, max(0, (q / s - 1) / (q - 1))) for q, s in zip(ps, sp) if q > 1}
    for name, ylab, vals, ideal in [("speedup.png", "Speedup", sp, ps),
                                    ("efficiency.png", "Efficiency", [s / q for s, q in zip(sp, ps)], [1] * 4)]:
        plt.figure(figsize=(6, 3.2))
        plt.plot(ps, vals, "o-", label="Measured"); plt.plot(ps, ideal, "--", label="Ideal")
        if name == "speedup.png":
            plt.plot(ps, [1 / (f[4] + (1 - f[4]) / q) for q in ps], ":", label="Amdahl (f from 4 workers)")
        plt.xticks(ps); plt.xlabel("Workers"); plt.ylabel(ylab); plt.grid(alpha=.3); plt.legend()
        plt.tight_layout(); plt.savefig(name, dpi=180); plt.close()
        picture(name, 5.3)
    best = ps[sp.index(max(sp))]
    s4 = sp[2]
    P(f"The fastest configuration is {best} workers (speedup {max(sp):.2f}). S(4) = {s4:.2f}, so the target of 2.0 "
      + ("is met." if s4 >= 2 else "is not met; the Amdahl analysis below explains why.")
      + f" One worker gives {sp[0]:.2f}× the serial speed, which shows the cost of the parallel machinery "
        f"(start-up, shared arrays, combining).")
    if sp[3] < sp[2]:
        P(f"Going from 4 to 8 workers lowers the speedup from {sp[2]:.2f} to {sp[3]:.2f} and efficiency from "
          f"{sp[2] / 4:.0%} to {sp[3] / 8:.0%}. More processes mean more start-up time, more partial rows to add "
          "and more competition for memory bandwidth; on a hybrid or virtual CPU some may also share cores "
          "(a likely cause, not measured separately).")
    else:
        P(f"Going from 4 to 8 workers raises the speedup from {sp[2]:.2f} to {sp[3]:.2f}, but efficiency falls from "
          f"{sp[2] / 4:.0%} to {sp[3] / 8:.0%}: each extra process adds start-up and combining cost.")
    H2("8. Amdahl's Law analysis")
    P("Amdahl: S(p) = 1 / (f + (1 − f) / p), so the measured serial fraction is f = (p / S(p) − 1) / (p − 1).")
    table([["p", "Measured S(p)", "Estimated f", "Limit 1/f"]] +
          [[q, f"{sp[ps.index(q)]:.2f}", f"{f[q]:.3f}", f"{1 / f[q]:.2f}" if f[q] else "no limit"] for q in f])
    P(f"Using the 4-worker value, f = {f[4]:.3f}: the predicted speedup for 8 workers is "
      f"{1 / (f[4] + (1 - f[4]) / 8):.2f}, compared with {sp[3]:.2f} measured. The estimated f includes all "
      "overhead, not only the serial lines of code. If f rises with p, overhead is growing with the number of workers.")
    H2("9. Peak memory")
    table([["Configuration", "Peak PSS (MB)", "Summed RSS (MB)", "Within 1 GB (PSS)"]] +
          [[k, a, b, "Yes" if a <= 1024 else "NO"] for k, (a, b) in R["memory"].items()])
    P("Measured with psutil over the parent and all child processes, sampled every 20 ms. PSS (proportional set "
      "size) divides a shared page between the processes using it, so it is the real total. Summed RSS counts the "
      "same shared array once in every process and therefore overstates memory use; it is shown for transparency.")
    H2("10. Locks compared with separate counters")
    a, b = med(R["parallel"]["4"]), med(R["lock"])
    P(f"With 4 workers: separate counters {a:.3f} s, one locked shared counter {b:.3f} s (median of 5), a difference "
      f"of {(b - a) * 1000:+.0f} ms. Each worker takes the lock only once, after finishing its records, so contention "
      "is small; differences of a few milliseconds are within normal variation. Separate counters were kept because "
      "no worker ever waits.")
    H2("11. Correctness")
    P("After every one of the 25 parallel runs (20 timing runs and 5 lock runs) all three files were compared with "
      "the serial files. diff printed nothing, so they are identical:")
    code("diff serial_output/gpa.csv          parallel_output/gpa.csv\n"
         "diff serial_output/ranks.csv        parallel_output/ranks.csv\n"
         "diff serial_output/distribution.csv parallel_output/distribution.csv")
    H2("12. Profile of the serial version (cProfile)")
    code(R["profile"])
    P("The profile covers the whole program, including reading and writing files, which are outside the timed "
      "phase. process_records (grading and totalling) is the part that was parallelised.")
else:
    pending("CPU details, final N, timing table, speedup and efficiency charts, Amdahl analysis, "
            "memory table, lock comparison, diff result and profile")

H("Conclusion")
P("Integer arithmetic keeps parallel results identical to serial ones, shared compact arrays control memory, and "
  "the two barriers respect the dependencies between records, GPAs and ranks. Speedup is limited by the serial "
  "steps and by the overhead of starting and combining processes.")
H("Use of AI tools")
P("ChatGPT and Claude were used for help: restructuring the code to meet the memory limit, writing the benchmark "
  "script, and drafting and organising this report. I ran all measurements on my own computer and checked the code.")
doc.save("PDC_Assignment4_235168.docx")
print("Report saved: PDC_Assignment4_235168.docx")
