"""Calculations shared by serial.py and parallel.py, so both do exactly the same arithmetic."""
import os
os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"  # no hidden threads
import numpy as np

SEED = 235168                      # registration number
CLASSES, COURSES = 20, 40
BLOCK = 1_000_000                  # rows per block when reading and writing files
STEP = 250_000                     # records per calculation step (limits temporary memory)
GRADES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]
POINTS = np.array([400, 367, 333, 300, 267, 233, 200, 167, 0], dtype=np.int32)  # points x 100
COLUMNS = [("sid", np.uint32), ("cls", np.uint8), ("course", np.uint8),
           ("credit", np.uint8), ("marks", np.uint8)]


def load(path, allocate):
    """Read input.csv block by block into compact arrays created by allocate(name, n, dtype)."""
    import pandas as pd            # imported here so worker processes never load pandas
    with open(path, "rb") as f:
        n = sum(b.count(b"\n") for b in iter(lambda: f.read(1 << 24), b"")) - 1
    data = {name: allocate(name, n, dtype) for name, dtype in COLUMNS}
    at = 0
    for part in pd.read_csv(path, chunksize=BLOCK):
        end = at + len(part)
        data["sid"][at:end] = part["student_id"]
        data["cls"][at:end] = part["class_id"]
        data["course"][at:end] = part["course_code"].str.slice(1).astype(np.uint8)
        data["credit"][at:end] = part["credit_hours"]
        data["marks"][at:end] = part["marks"]
        at = end
    return data


def process_records(data, lo, hi, totals, student_class):
    """Records lo..hi: grade them, total them per student, count grades per course.
    totals[s] = 64 * sum(points*credits) + sum(credits): two sums packed in one integer."""
    dist = np.zeros(COURSES * 9, dtype=np.int64)
    for a in range(lo, hi, STEP):
        b = min(a + STEP, hi)
        m = data["marks"][a:b]
        grade = np.select([m >= 85, m >= 80, m >= 75, m >= 70, m >= 65, m >= 60, m >= 55, m >= 50],
                          [0, 1, 2, 3, 4, 5, 6, 7], default=8)
        credit = data["credit"][a:b].astype(np.int32)
        sid = data["sid"][a:b]
        np.add.at(totals, sid, (64 * POINTS[grade] * credit + credit).astype(np.uint32))
        dist += np.bincount((data["course"][a:b].astype(np.int32) - 1) * 9 + grade,
                            minlength=COURSES * 9)
        student_class[sid] = data["cls"][a:b]     # all 5 records of a student agree
    return dist


def gpa_from_totals(totals):
    """Half-up rounding with whole numbers only; result is GPA x 100."""
    weighted, credits = totals // 64, totals % 64
    return ((2 * weighted + credits) // (2 * np.maximum(credits, 1))).astype(np.uint16)


def class_histogram(student_class, gpa):
    """How many students of each class have each GPA (0.00 to 4.00)."""
    key = student_class.astype(np.int32) * 401 + gpa
    return np.bincount(key, minlength=(CLASSES + 1) * 401)


def rank_table(hist):
    """Rank = 1 + number of students in the same class with a higher GPA (gives 1,2,2,4)."""
    h = hist.reshape(CLASSES + 1, 401)
    return (h[:, ::-1].cumsum(axis=1)[:, ::-1] - h + 1).astype(np.uint32)


def write_outputs(folder, student_class, gpa, rank, dist):
    """student_class, gpa and rank hold students 1..S only."""
    import pandas as pd
    os.makedirs(folder, exist_ok=True)
    n = len(gpa)
    text = np.array([f"{g // 100}.{g % 100:02d}" for g in range(401)], dtype=object)

    def save(name, header, make, count):
        with open(f"{folder}/{name}", "w", newline="") as f:
            f.write(header + "\n")
            for a in range(0, count, BLOCK):
                pd.DataFrame(make(a, a + BLOCK)).to_csv(f, header=False, index=False, lineterminator="\n")

    save("gpa.csv", "student_id,gpa",
         lambda a, b: {0: np.arange(a + 1, min(b, n) + 1), 1: text[gpa[a:b]]}, n)
    # stable sort on (class, rank) keeps student_id ascending among ties
    order = np.argsort(student_class.astype(np.int64) * (n + 1) + rank, kind="stable")

    def rank_rows(a, b):
        i = order[a:b]
        return {0: student_class[i], 1: i + 1, 2: text[gpa[i]], 3: rank[i]}

    save("ranks.csv", "class_id,student_id,gpa,rank", rank_rows, n)
    with open(f"{folder}/distribution.csv", "w", newline="") as f:
        f.write("course_code,grade,count\n")
        for c in range(COURSES):
            for g, name in enumerate(GRADES):
                f.write(f"C{c + 1:02d},{name},{dist[c * 9 + g]}\n")
