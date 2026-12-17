
import argparse
import csv
import multiprocessing as mp
import os
import time
from pathlib import Path

import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

N = 20_800_000
NUMBER_OF_STUDENTS = N // 5
NUMBER_OF_COURSES = 40
NUMBER_OF_CLASSES = 20

INPUT_FILE = "input.csv"
OUTPUT_DIR = "parallel_output"

# Grade points are stored as integer hundredths.
GRADE_POINTS = np.array(
    [400, 367, 333, 300, 267, 233, 200, 167, 0],
    dtype=np.int32
)

GRADE_NAMES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]

# Shared read-only dataset inherited by workers using fork.
RECORDS = None


# ============================================================
# READ INPUT
# ============================================================

def read_input():
    global RECORDS

    print("Reading input.csv...")

    records = np.empty((N, 5), dtype=np.int32)

    with open(INPUT_FILE, "r", newline="") as file:
        reader = csv.reader(file)
        next(reader)

        for index, row in enumerate(reader):
            records[index] = [
                int(row[0]),
                int(row[1]),
                int(row[2][1:]),
                int(row[3]),
                int(row[4])
            ]

    RECORDS = records

    print(f"Successfully loaded {len(RECORDS):,} records.")


# ============================================================
# WORKER FUNCTION
# Each worker processes a separate row range.
# ============================================================

def process_chunk(task):
    start, end = task

    chunk = RECORDS[start:end]

    student_ids = chunk[:, 0]
    class_ids = chunk[:, 1]
    course_codes = chunk[:, 2]
    credits = chunk[:, 3]
    marks = chunk[:, 4]

    # Assign a grade index to every record.
    grade_index = np.select(
        [
            marks >= 85,
            marks >= 80,
            marks >= 75,
            marks >= 70,
            marks >= 65,
            marks >= 60,
            marks >= 55,
            marks >= 50
        ],
        [0, 1, 2, 3, 4, 5, 6, 7],
        default=8
    )

    points = GRADE_POINTS[grade_index]

    # Weighted grade points for each course record.
    weighted_points = points * credits

    # Aggregate weighted points for each student.
    partial_weighted = np.bincount(
        student_ids,
        weights=weighted_points,
        minlength=NUMBER_OF_STUDENTS + 1
    ).astype(np.uint16)

    # Aggregate credit hours for each student.
    partial_credits = np.bincount(
        student_ids,
        weights=credits,
        minlength=NUMBER_OF_STUDENTS + 1
    ).astype(np.uint8)

    # Store each student's class ID.
    partial_classes = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.uint8
    )

    partial_classes[student_ids] = class_ids

    # Course-grade distribution.
    distribution_index = (
        (course_codes - 1) * 9 + grade_index
    )

    partial_distribution = np.bincount(
        distribution_index,
        minlength=NUMBER_OF_COURSES * 9
    )

    return (
        partial_weighted,
        partial_credits,
        partial_classes,
        partial_distribution
    )


# ============================================================
# CALCULATE FINAL GPA AND RANKS
# ============================================================

def calculate_gpa_and_ranks(weighted_sum, total_credits, student_class):

    # Round GPA to two decimal places using half-up rounding.
    gpa_hundredths = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.int32
    )

    gpa_hundredths[1:] = (
        2 * weighted_sum[1:] + total_credits[1:]
    ) // (2 * total_credits[1:])

    student_ids = np.arange(
        1,
        NUMBER_OF_STUDENTS + 1,
        dtype=np.int32
    )

    student_gpas = gpa_hundredths[1:]
    student_classes = student_class[1:]

    # Sort by class ascending, GPA descending, student ID ascending.
    order = np.lexsort((
        student_ids,
        -student_gpas,
        student_classes
    ))

    sorted_ids = student_ids[order]
    sorted_gpas = student_gpas[order]
    sorted_classes = student_classes[order]

    # Competition ranking: 1, 2, 2, 4.
    new_group = np.empty(NUMBER_OF_STUDENTS, dtype=bool)
    new_group[0] = True

    new_group[1:] = (
        (sorted_classes[1:] != sorted_classes[:-1]) |
        (sorted_gpas[1:] != sorted_gpas[:-1])
    )

    positions = np.arange(
        1,
        NUMBER_OF_STUDENTS + 1,
        dtype=np.int32
    )

    group_starts = np.maximum.accumulate(
        np.where(new_group, positions, 0)
    )

    ranks = positions - group_starts + 1

    return (
        student_ids,
        student_gpas,
        sorted_ids,
        sorted_gpas,
        sorted_classes,
        ranks
    )


# ============================================================
# WRITE OUTPUT FILES
# ============================================================

def write_outputs(results, distribution):

    (
        student_ids,
        student_gpas,
        sorted_ids,
        sorted_gpas,
        sorted_classes,
        ranks
    ) = results

    output_path = Path(OUTPUT_DIR)
    output_path.mkdir(exist_ok=True)

    # GPA output.
    with open(output_path / "gpa.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["student_id", "gpa"])

        for student_id, gpa in zip(student_ids, student_gpas):
            writer.writerow([
                int(student_id),
                f"{gpa / 100:.2f}"
            ])

    # Class ranking output.
    with open(output_path / "ranks.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["class_id", "student_id", "gpa", "rank"])

        for class_id, student_id, gpa, rank in zip(
            sorted_classes,
            sorted_ids,
            sorted_gpas,
            ranks
        ):
            writer.writerow([
                int(class_id),
                int(student_id),
                f"{gpa / 100:.2f}",
                int(rank)
            ])

    # Course-grade distribution output.
    with open(
        output_path / "distribution.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)
        writer.writerow(["course_code", "grade", "count"])

        distribution = distribution.reshape(
            NUMBER_OF_COURSES, 9
        )

        for course_index in range(NUMBER_OF_COURSES):
            for grade_index, grade_name in enumerate(GRADE_NAMES):

                writer.writerow([
                    f"C{course_index + 1:02d}",
                    grade_name,
                    int(distribution[course_index, grade_index])
                ])


# ============================================================
# MAIN PARALLEL PROCESSING
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Parallel student result processing"
    )

    parser.add_argument(
        "--workers",
        type=int,
        choices=[1, 2, 4, 8],
        required=True
    )

    args = parser.parse_args()
    workers = args.workers

    read_input()

    print()
    print("=" * 45)
    print(f"PARALLEL RESULT PROCESSING ({workers} WORKERS)")
    print("=" * 45)

    # Divide the input rows into approximately equal chunks.
    chunk_size = N // workers

    tasks = []

    for worker_index in range(workers):
        start = worker_index * chunk_size

        if worker_index == workers - 1:
            end = N
        else:
            end = start + chunk_size

        tasks.append((start, end))

    # Arrays used to combine worker results.
    weighted_sum = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.uint32
    )

    total_credits = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.uint8
    )

    student_class = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.uint8
    )

    distribution = np.zeros(
        NUMBER_OF_COURSES * 9,
        dtype=np.int64
    )

    # Use fork so workers share the already-loaded input array.
    context = mp.get_context("fork")

    start_time = time.perf_counter()

    with context.Pool(processes=workers) as pool:

        for result in pool.imap_unordered(process_chunk, tasks):

            partial_weighted, partial_credits, partial_classes, partial_distribution = result

            weighted_sum += partial_weighted
            total_credits += partial_credits

            np.maximum(
                student_class,
                partial_classes,
                out=student_class
            )

            distribution += partial_distribution

    # Calculate GPA and ranks after combining worker results.
    results = calculate_gpa_and_ranks(
        weighted_sum,
        total_credits,
        student_class
    )

    end_time = time.perf_counter()

    processing_time = end_time - start_time

    print()
    print("========== PARALLEL RESULTS ==========")
    print(f"Students processed: {NUMBER_OF_STUDENTS:,}")
    print(f"Records processed: {N:,}")
    print(f"Number of workers: {workers}")
    print(f"Parallel processing time: {processing_time:.4f} seconds")

    write_outputs(results, distribution)

    print()
    print(f"Output files saved in '{OUTPUT_DIR}'.")


if __name__ == "__main__":
    main()
