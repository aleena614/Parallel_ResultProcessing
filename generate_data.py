
import csv
import random
import time

# Student's registration number
SEED = 235168

# Initial number of examination records
N = 20800000

# Each student has exactly 5 course records
NUMBER_OF_COURSES = 5

# Create random generator using registration number
rng = random.Random(SEED)

def generate_data():

    start_time = time.perf_counter()

    number_of_students = N // NUMBER_OF_COURSES

    records = []

    print("Generating examination records...")
    print(f"Total records: {N:,}")
    print(f"Total students: {number_of_students:,}")

    for student_id in range(1, number_of_students + 1):

        # Assign a random class to the student
        class_id = rng.randint(1, 20)

        # Select 5 different courses
        courses = rng.sample(range(1, 41), NUMBER_OF_COURSES)

        for course_number in courses:

            course_code = f"C{course_number:02d}"

            # Calculate fixed credit hours
            credit_hours = (course_number % 4) + 1

            # Generate random marks
            marks = rng.randint(0, 100)

            record = (
                f"{student_id},{class_id},"
                f"{course_code},{credit_hours},{marks}\n"
            )

            records.append(record)

    print("Shuffling records...")
    rng.shuffle(records)

    print("Writing input.csv...")

    with open("input.csv", "w", newline="") as file:

        file.write(
            "student_id,class_id,course_code,credit_hours,marks\n"
        )

        file.writelines(records)

    end_time = time.perf_counter()

    print("\n========== DATASET GENERATED ==========")
    print(f"Registration Number: {SEED}")
    print(f"Random Seed: {SEED}")
    print(f"Total Students: {number_of_students:,}")
    print(f"Total Records: {len(records):,}")
    print(f"Output File: input.csv")
    print(f"Generation Time: {end_time - start_time:.2f} seconds")


if __name__ == "__main__":
    generate_data()
