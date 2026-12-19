"""Create input.csv. Usage: python3 generate_data.py --records N"""
import argparse
import numpy as np
import pandas as pd
from core import SEED, BLOCK

ap = argparse.ArgumentParser()
ap.add_argument("--records", type=int, default=(SEED % 10 + 1) * 200_000)
ap.add_argument("--out", default="input.csv")
args = ap.parse_args()
n, s = args.records, args.records // 5
rng = np.random.default_rng(SEED)

classes = rng.integers(1, 21, s, dtype=np.uint8)          # one class per student
courses = np.empty((s, 5), dtype=np.uint8)                # 5 different courses per student
for a in range(0, s, 200_000):
    k = min(200_000, s - a)
    courses[a:a + k] = rng.random((k, 40)).argsort(axis=1)[:, :5] + 1
courses = courses.ravel()
marks = rng.integers(0, 101, n, dtype=np.uint8)
order = np.arange(n, dtype=np.uint32)
rng.shuffle(order)                                        # random record order

names = np.array([f"C{c:02d}" for c in range(41)], dtype=object)
with open(args.out, "w", newline="") as f:
    f.write("student_id,class_id,course_code,credit_hours,marks\n")
    for a in range(0, n, BLOCK):
        i = order[a:a + BLOCK]
        student = i // 5
        c = courses[i]
        pd.DataFrame({0: student + 1, 1: classes[student], 2: names[c], 3: c % 4 + 1,
                      4: marks[i]}).to_csv(f, header=False, index=False, lineterminator="\n")
print(f"Seed {SEED}: {n:,} records, {s:,} students written to {args.out}")
