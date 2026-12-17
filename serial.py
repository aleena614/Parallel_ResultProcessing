
import csv
import os
import time
import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

N = 20800000

RECORDS_PER_STUDENT = 5
NUMBER_OF_STUDENTS = N // RECORDS_PER_STUDENT

NUMBER_OF_COURSES = 40
NUMBER_OF_CLASSES = 20

INPUT_FILE = "input.csv"
OUTPUT_FOLDER = "serial_output"

GRADE_NAMES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]

# Grade points multiplied by 100 to avoid floating-point
# errors during GPA calculation.
GRADE_POINTS = np.array(
    [400, 367, 333, 300, 267, 233, 200, 167, 0],
    dtype=np.int64
)


# ============================================================
# STEP 1: READ INPUT DATA
# ============================================================

def read_input():

    print("Reading input.csv...")

    records = np.empty((N, 5), dtype=np.int32)

    with open(INPUT_FILE, "r", newline="") as file:

        reader = csv.reader(file)

        # Skip header
        next(reader)

        index = 0

        for row in reader:

            if index >= N:
                raise ValueError(
                    "Input file contains more records than expected."
                )

            student_id = int(row[0])
            class_id = int(row[1])
            course_number = int(row[2][1:])
            credit_hours = int(row[3])
            marks = int(row[4])

            records[index] = [
                student_id,
                class_id,
                course_number,
                credit_hours,
                marks
            ]

            index += 1

    if index != N:
        raise ValueError(
            f"Expected {N} records, but found {index}."
        )

    print(f"Successfully loaded {index:,} records.")

    return records


# ============================================================
# STEP 2: PROCESS RESULTS
# ============================================================

def process_results(records):

    # Separate columns
    student_ids = records[:, 0]
    class_ids = records[:, 1]
    course_numbers = records[:, 2]
    credit_hours = records[:, 3]
    marks = records[:, 4]

    # --------------------------------------------------------
    # A. Assign grades based on marks
    # --------------------------------------------------------

    conditions = [
        marks >= 85,
        marks >= 80,
        marks >= 75,
        marks >= 70,
        marks >= 65,
        marks >= 60,
        marks >= 55,
        marks >= 50
    ]

    grade_values = [0, 1, 2, 3, 4, 5, 6, 7]

    grade_index = np.select(
        conditions,
        grade_values,
        default=8
    )

    # --------------------------------------------------------
    # B. Calculate weighted grade points
    # --------------------------------------------------------

    points = GRADE_POINTS[grade_index]

    weighted_points = points * credit_hours

    weighted_sum = np.bincount(
        student_ids,
        weights=weighted_points,
        minlength=NUMBER_OF_STUDENTS + 1
    ).astype(np.int64)

    total_credits = np.bincount(
        student_ids,
        weights=credit_hours,
        minlength=NUMBER_OF_STUDENTS + 1
    ).astype(np.int64)

    # --------------------------------------------------------
    # C. Calculate GPA using half-up rounding
    # --------------------------------------------------------

    gpa_hundredths = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.int64
    )

    # Start from index 1 because student ID 0 does not exist.
    # This also prevents division by zero.
    gpa_hundredths[1:] = (
        2 * weighted_sum[1:] + total_credits[1:]
    ) // (2 * total_credits[1:])

    # --------------------------------------------------------
    # D. Store each student's class
    # --------------------------------------------------------

    student_class = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.int32
    )

    student_class[student_ids] = class_ids

    # --------------------------------------------------------
    # E. Calculate course-wise grade distribution
    # --------------------------------------------------------

    distribution_index = (
        (course_numbers - 1) * 9 + grade_index
    )

    distribution = np.bincount(
        distribution_index,
        minlength=NUMBER_OF_COURSES * 9
    ).reshape(NUMBER_OF_COURSES, 9)

    # --------------------------------------------------------
    # F. Calculate student ranks within each class
    # --------------------------------------------------------

    ranks = np.zeros(
        NUMBER_OF_STUDENTS + 1,
        dtype=np.int32
    )

    for class_id in range(1, NUMBER_OF_CLASSES + 1):

        # Get students belonging to the current class
        ids = np.where(student_class == class_id)[0]

        if len(ids) == 0:
            continue

        # Sort by GPA descending.
        # Student ID ascending breaks sorting ties consistently.
        sorted_order = np.lexsort((
            ids,
            -gpa_hundredths[ids]
        ))

        sorted_ids = ids[sorted_order]

        sorted_gpas = gpa_hundredths[sorted_ids]

        # Competition ranking: 1, 2, 2, 4
        positions = np.arange(
            1,
            len(sorted_ids) + 1
        )

        new_rank = np.concatenate((
            [True],
            sorted_gpas[1:] != sorted_gpas[:-1]
        ))

        class_ranks = np.maximum.accumulate(
            np.where(new_rank, positions, 1)
        )

        ranks[sorted_ids] = class_ranks

    return (
        gpa_hundredths,
        ranks,
        distribution,
        student_class
    )


# ============================================================
# STEP 3: WRITE OUTPUT FILES
# ============================================================

def write_outputs(
    gpa_hundredths,
    ranks,
    distribution,
    student_class
):

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    # --------------------------------------------------------
    # A. Write GPA file
    # --------------------------------------------------------

    gpa_file = os.path.join(
        OUTPUT_FOLDER,
        "gpa.csv"
    )

    print("\nWriting gpa.csv...")

    with open(gpa_file, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow(["student_id", "gpa"])

        for student_id in range(
            1,
            NUMBER_OF_STUDENTS + 1
        ):

            gpa = gpa_hundredths[student_id]

            gpa_text = f"{gpa // 100}.{gpa % 100:02d}"

            writer.writerow([
                student_id,
                gpa_text
            ])

    # --------------------------------------------------------
    # B. Write ranks file
    # --------------------------------------------------------

    ranks_file = os.path.join(
        OUTPUT_FOLDER,
        "ranks.csv"
    )

    print("Writing ranks.csv...")

    student_ids = np.arange(
        1,
        NUMBER_OF_STUDENTS + 1
    )

    # Sort by class ID, rank, then student ID
    sorted_order = np.lexsort((
        student_ids,
        ranks[student_ids],
        student_class[student_ids]
    ))

    sorted_ids = student_ids[sorted_order]

    with open(ranks_file, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "class_id",
            "student_id",
            "gpa",
            "rank"
        ])

        for student_id in sorted_ids:

            gpa = gpa_hundredths[student_id]

            gpa_text = f"{gpa // 100}.{gpa % 100:02d}"

            writer.writerow([
                int(student_class[student_id]),
                int(student_id),
                gpa_text,
                int(ranks[student_id])
            ])

    # --------------------------------------------------------
    # C. Write course-wise grade distribution
    # --------------------------------------------------------

    distribution_file = os.path.join(
        OUTPUT_FOLDER,
        "distribution.csv"
    )

    print("Writing distribution.csv...")

    with open(distribution_file, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "course_code",
            "grade",
            "count"
        ])

        for course_index in range(NUMBER_OF_COURSES):

            course_code = f"C{course_index + 1:02d}"

            for grade_index in range(9):

                writer.writerow([
                    course_code,
                    GRADE_NAMES[grade_index],
                    int(distribution[course_index][grade_index])
                ])

    print("\nAll three output files created successfully.")


# ============================================================
# STEP 4: MAIN PROGRAM
# ============================================================

def main():

    print("========================================")
    print("       SERIAL RESULT PROCESSING")
    print("========================================")

    # Input reading happens before the timer.
    records = read_input()

    print("\nStarting serial processing...")

    # Timer starts after input has been loaded.
    start_time = time.perf_counter()

    (
        gpa_hundredths,
        ranks,
        distribution,
        student_class
    ) = process_results(records)

    # Timer stops before writing output files.
    end_time = time.perf_counter()

    processing_time = end_time - start_time

    print("\n========== SERIAL RESULTS ==========")

    print(f"Students processed: {NUMBER_OF_STUDENTS:,}")
    print(f"Records processed: {N:,}")

    print(
        f"Serial processing time: "
        f"{processing_time:.4f} seconds"
    )

    # Output writing is excluded from processing time.
    write_outputs(
        gpa_hundredths,
        ranks,
        distribution,
        student_class
    )

    print("\n========================================")
    print("Serial processing completed.")
    print("========================================")


if __name__ == "__main__":
    main()
