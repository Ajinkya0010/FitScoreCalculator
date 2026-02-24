import pandas as pd
import os

def generate_prefs():
    base_dir = "/Users/ajinkya/Webapps/ion_labs_fitScoreComputation"
    input_path = os.path.join(base_dir, "data_new/raw_data/Climate Matching.xlsx")
    output_path = os.path.join(base_dir, "data_new/ventures_pref_S3.csv")
    
    print(f"Reading {input_path}...")
    try:
        df = pd.read_excel(input_path, sheet_name="Session 3")
    except Exception as e:
        print(f"Error reading Excel: {e}")
        return

    # Debug print columns
    # print("Original columns:", df.columns.tolist())
    
    # Map Columns
    # We want: Ventures, Mentor_PREF_1 ... Mentor_PREF_9
    # Input has: Unnamed: 1 (Venture), Mentor preferance #1 ... #9
    
    # Identify Venture Name column (Unnamed: 1)
    # Check if 'Unnamed: 1' exists or if index is different
    # Based on inspection, it is 'Unnamed: 1'
    
    rename_map = {
        "Unnamed: 1": "Ventures"
    }
    
    # Map preference columns
    # They look like 'Mentor preferance #1', 'Mentor preferance #2', etc.
    # Note spelling: "preferance"
    
    for i in range(1, 10):
        old_col = f"Mentor preferance #{i}"
        new_col = f"Mentor_PREF_{i}"
        rename_map[old_col] = new_col
        
    df_renamed = df.rename(columns=rename_map)
    
    # Select desired columns
    desired_cols = ["Ventures"] + [f"Mentor_PREF_{i}" for i in range(1, 10)]
    
    # Check if columns exist
    final_cols = [c for c in desired_cols if c in df_renamed.columns]
    
    if "Ventures" not in final_cols:
        print("Error: Could not find Venture column (mapped from 'Unnamed: 1')")
        return

    result_df = df_renamed[final_cols]
    
    # Filter valid rows
    # Drop where Venture is NaN
    result_df = result_df.dropna(subset=["Ventures"])
    
    # Writing to CSV
    print(f"Writing {len(result_df)} rows to {output_path}...")
    result_df.to_csv(output_path, index=False)
    print("Done.")

if __name__ == "__main__":
    generate_prefs()
