#!/bin/bash
set -e # Exit immediately if a command exits with a non-zero status

echo "==========================================="
echo "   Starting Ion Labs Fit Score Pipeline    "
echo "==========================================="

# Ensure we are in the correct directory (optional check, but good for safety)
if [ ! -f "final_fit.py" ]; then
    echo "Error: Please run this script from the root directory contains final_fit.py"
    exit 1
fi

echo "[1/7] Regenerating Venture Data (Inputs)..."
python3 data_cleaner/generate_session3_ventures.py

echo "[2/7] Regenerating Mentor Data..."
python3 create_updated_csv.py

echo "[3/7] Regenerating Raw Preferences (from Excel)..."
python3 data_cleaner/generate_venture_prefs.py

echo "[4/7] Generating Final Preferences (Matching IDs)..."
python3 pref.py

echo "[5/7] Running Fit 1 Batch Job (Profile Fit)..."
# Note: This requires API calls
python3 submit_batch_job.py

echo "[6/7] Running Fit 2 Batch Job (Objectives Fit)..."
# Note: This requires API calls
python3 submit_fit2_batch_job.py

echo "[7/7] Aggregating Final Scores..."
python3 final_fit.py

echo "==========================================="
echo "          Pipeline Complete!               "
echo "     Check 'final_fit_scores.csv'          "
echo "==========================================="
