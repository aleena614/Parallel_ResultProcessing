"""Serial reference version: one process, one thread."""
import time
import numpy as np
import core

data = core.load("input.csv", lambda name, n, dtype: np.empty(n, dtype))
students = len(data["sid"]) // 5

start = time.perf_counter()                      # input is already in memory
student_class = np.zeros(students + 1, dtype=np.uint8)
totals = np.zeros(students + 1, dtype=np.uint32)
dist = core.process_records(data, 0, len(data["sid"]), totals, student_class)
gpa = core.gpa_from_totals(totals)
table = core.rank_table(core.class_histogram(student_class[1:], gpa[1:]))
rank = table[student_class, gpa]
elapsed = time.perf_counter() - start

print(f"Processing time: {elapsed:.4f} s")
core.write_outputs("serial_output", student_class[1:], gpa[1:], rank[1:], dist)
