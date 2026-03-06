# File Versioning System for Daily Financial Reports

## Overview

This project implements a simple file versioning system for daily-generated CSV financial reports.

## Features

- Save daily financial reports as CSV files
- Tag reports by date and version number
- Avoid overwriting previous versions
- Support version rollback
- Automatically clean up old report versions

## Run

Install dependencies:

```bash
pip3 install pandas

Run the program:

python3 report_versioning.py

Example Output
	•	financial_report_2026-03-06_v1.csv
	•	financial_report_2026-03-06_v2.csv
	•	rollback to previous version
	•	cleanup old versions


