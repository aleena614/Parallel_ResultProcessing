# Parallel Result Processing for the Examination Branch

CS-426 Parallel and Distributed Computing, Assignment 04 (Fall 2026)
Student: Aleena, Reg# 235168 (d = 8) | Instructor: Dr. Umar Ishfaq

The program reads exam records, then calculates each student's GPA, each student's rank within their class,
and the grade distribution of every course. A serial version is the reference; a parallel version
(Python `multiprocessing`) must write **identical** output files and stay under **1 GB** of memory.

## Requirements

- Ubuntu (or WSL with Ubuntu), at least 4 CPUs
- Python 3.10 or later (tested with 3.14.4)
- Packages: `numpy`, `pandas`, `psutil`, `matplotlib` (see `requirements.txt`)

## Setup

```bash
git clone https://github.com/aleena614/Parallel_ResultProcessing.git
cd Parallel_ResultProcessing
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Quick correctness test (about 1 minute)

```bash
python3 generate_data.py --records 200000
python3 serial.py
python3 test_small.py
```

Expected last line: `PASS: all three files match the independent calculation`.
`test_small.py` recomputes everything with plain Python and `Decimal` and compares it with `serial_output/`.

## Run everything automatically

```bash
python3 run_all.py 2>&1 | tee run_log.txt
```

This applies the size rule, runs serial 5 times and parallel 5 times each with 1, 2, 4 and 8 workers
(plus 5 runs of the locked-counter variant), checks every parallel run with `diff`, measures peak memory,
profiles the serial version with cProfile, records `lscpu`, saves the numbers in `results.json`, and draws the charts in `figures/`.
It takes a long time on a small laptop. Keep the computer plugged in and close other programs.

## Run step by step

Use the final N reported in the performance report (16,800,000 on my computer).

```bash
python3 generate_data.py --records 16800000     # creates input.csv (about 330 MB, not uploaded)
python3 serial.py                               # prints the processing time, writes serial_output/
python3 parallel.py --workers 4                 # also try 1, 2 and 8; writes parallel_output/
diff -r serial_output parallel_output           # no output means the files are identical
python3 parallel.py --workers 4 --lock          # variant with one locked shared grade counter
```

## Files

| File | Purpose |
|---|---|
| `generate_data.py` | Creates `input.csv` using seed 235168 (the full registration number) |
| `core.py` | Shared code: reading, grading, GPA, ranking, writing (used by both versions) |
| `serial.py` | Serial reference version (one process, one thread) |
| `parallel.py` | Parallel version using processes and shared memory |
| `memory.py` | Peak memory of a command, added over all its processes (psutil) |
| `test_small.py` | Independent check of the serial output on a small input |
| `run_all.py` | Runs all measurements and writes `results.json` |
| `make_charts.py` | Draws the dependency diagram and the speedup and efficiency charts into `figures/` |
| `requirements.txt` | Python packages |

`input.csv` is not in the repository because `generate_data.py` recreates it exactly.

## Figures

`figures/` holds the dependency diagram, the speedup chart and the efficiency chart used in the report.

## Design in short

- **Timing:** only the processing phase is timed (`time.perf_counter()`), starting after `input.csv` is in memory
  and stopping before the output files are written. Process creation is included.
- **Identical results:** grade points are whole numbers (points × 100). GPA = (2W + C) // (2C), which rounds half-up
  exactly. Integer sums give the same answer in any order, so parallel and serial results match.
- **Memory:** records are stored as compact typed arrays (8 bytes per record) in shared memory, so workers
  read one copy. The CSV is read and processed in blocks.
- **Parallel phases:** (1) workers grade their slice of records and add to private totals rows,
  (2) after a barrier, workers add the rows and compute GPAs for a range of students,
  (3) after a second barrier, workers look up ranks. Grade counters are kept separately per worker
  and combined afterwards (no locks needed).
- **Ranking:** rank = 1 + number of students in the same class with a higher GPA, so equal GPAs share a rank
  and the next rank is skipped (1, 2, 2, 4).

## Results on my computer

Intel Core i5-5200U (2 physical cores, 4 threads), Ubuntu on WSL2, Python 3.14.4, N = 16,800,000.

| Workers | Median time (s) | Speedup | Efficiency |
|---|---|---|---|
| Serial | 2.125 | 1.00 | 100% |
| 1 | 2.313 | 0.92 | 92% |
| 2 | 1.576 | 1.35 | 67% |
| 4 | 1.262 | 1.68 | 42% |
| 8 | 1.328 | 1.60 | 20% |

Peak memory (summed PSS) is at most 486 MB, under the 1 GB limit. All parallel outputs are identical to the
serial outputs. The target S(4) ≥ 2.0 was not reached; the report explains this with Amdahl's Law and the hardware
(2 physical cores).
