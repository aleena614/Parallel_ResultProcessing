"""Independent check of serial_output against plain Python with Decimal (use a small N)."""
import csv
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP

def grade(m):
    for low, name, pts in [(85,"A","4.00"),(80,"A-","3.67"),(75,"B+","3.33"),(70,"B","3.00"),
                           (65,"B-","2.67"),(60,"C+","2.33"),(55,"C","2.00"),(50,"C-","1.67"),(0,"F","0.00")]:
        if m >= low:
            return name, Decimal(pts)

recs, cls, dist = defaultdict(list), {}, Counter()
for r in csv.DictReader(open("input.csv")):
    s, c = int(r["student_id"]), int(r["credit_hours"])
    name, pts = grade(int(r["marks"]))
    recs[s].append((pts, c)); cls[s] = int(r["class_id"]); dist[r["course_code"], name] += 1
gpa = {s: (sum(p * c for p, c in v) / sum(c for _, c in v)).quantize(Decimal("0.01"), ROUND_HALF_UP)
       for s, v in recs.items()}
assert [[str(s), str(gpa[s])] for s in sorted(gpa)] == list(csv.reader(open("serial_output/gpa.csv")))[1:]
rows = []
for k in range(1, 21):
    members = sorted((-gpa[s], s) for s in gpa if cls[s] == k)
    prev = None
    for i, (g, s) in enumerate(members, 1):
        if g != prev:
            rank, prev = i, g
        rows.append([str(k), str(s), str(-g), str(rank)])
assert rows == list(csv.reader(open("serial_output/ranks.csv")))[1:]
for code, name, count in list(csv.reader(open("serial_output/distribution.csv")))[1:]:
    assert dist[code, name] == int(count)
print("PASS: all three files match the independent calculation")
