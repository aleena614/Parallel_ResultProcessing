# Parallel Result Processing System

## Project Overview

This project implements a student result processing system using Python. It compares serial processing with parallel processing using Python's multiprocessing module.

The system processes student academic records, calculates student GPAs, assigns class ranks, and generates grade distributions for all courses.

## Objectives

- Generate a large dataset of student academic records.
- Calculate credit-weighted GPA for each student.
- Assign ranks to students within their respective classes.
- Calculate grade distributions for each course.
- Compare serial and parallel processing performance.
- Measure execution time, speedup, efficiency, and memory usage.

## Technologies Used

- Python 3.10+
- NumPy
- Multiprocessing
- psutil
- Matplotlib

## Project Files

| File | Description |
|---|---|
| `generate_data.py` | Generates the student academic dataset. |
| `serial.py` | Processes student results sequentially. |
| `parallel.py` | Processes student results using multiprocessing. |
| `.gitignore` | Excludes datasets, outputs, and virtual environments from GitHub. |

## Requirements

- Python 3.10 or newer
- Required Python libraries

Install the dependencies:

```bash
pip install numpy psutil matplotlib
```

## How to Run

### 1. Generate the Dataset

```bash
python generate_data.py
```

The generated dataset is saved as `input.csv`.

### 2. Run Serial Processing

```bash
python serial.py
```

The serial program processes all records using a single process.

### 3. Run Parallel Processing

Run the parallel program with different worker counts:

```bash
python parallel.py --workers 1
python parallel.py --workers 2
python parallel.py --workers 4
python parallel.py --workers 8
```

The parallel program divides the processing workload among multiple worker processes.

## Output Files

Both serial and parallel programs generate three result files:

| Output File | Description |
|---|---|
| `gpa.csv` | Student IDs and their calculated GPAs. |
| `ranks.csv` | Student GPAs and class-wise ranks. |
| `distribution.csv` | Grade counts for each course. |

The output files are saved in their respective directories:

- `serial_output/`
- `parallel_output/`

## Correctness Verification

The serial and parallel outputs are compared using the Linux `diff` command.

```bash
diff -q serial_output/gpa.csv parallel_output/gpa.csv
diff -q serial_output/ranks.csv parallel_output/ranks.csv
diff -q serial_output/distribution.csv parallel_output/distribution.csv
```

No output from these commands indicates that the corresponding files match.

## Performance Evaluation

The system is evaluated using:

- Execution time
- Speedup
- Parallel efficiency
- Peak memory usage
- Serial profiling using cProfile

Parallel processing is tested with 1, 2, 4, and 8 worker processes.

## Notes

- The input dataset is generated locally and is not included in this repository.
- The virtual environment and generated output files are excluded from GitHub.
- Run the dataset generator before running either processing program.
