# Parallel Result Processing (CS-426, Assignment 04), Reg# 235168

Needs Ubuntu (or WSL), Python 3.10+, 4+ cores.

    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt

Everything at once (size rule, timings, diff, memory, profile, report):

    python3 run_all.py

Step by step (use the final N shown in the report):

    python3 generate_data.py --records N
    python3 serial.py
    python3 parallel.py --workers 4          # also 1, 2, 8; add --lock for the lock test
    diff -r serial_output parallel_output    # no output = identical

Correctness test on a small input:

    python3 generate_data.py --records 200000 && python3 serial.py && python3 test_small.py

| File | Purpose |
|---|---|
| core.py | loading, grading, GPA, ranking, writing (shared by both versions) |
| serial.py / parallel.py | the two versions |
| memory.py | peak memory with psutil |
| run_all.py / make_report.py | measurements and Word report |
