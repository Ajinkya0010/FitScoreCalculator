import pandas as pd
import json
import os

# Paths
json_path = 'data_filter/mentors_available.json'
csv_path = 'data/Climate_Mentors.csv'
output_csv_path = 'data_new/mentors_updated.csv'

try:
    # 1. Load JSON (The Source of Truth for the list)
    with open(json_path, 'r', encoding='utf-8') as f:
        mentors_json = json.load(f)
    
    # 2. Load Original CSV (The Source of Truth for profile content)
    df_original = pd.read_csv(csv_path)
    # Create lookup by lower-case name
    mentor_lookup = {}
    for _, row in df_original.iterrows():
        name = str(row['mentor_name']).strip().lower()
        # Handle typo fix again just in case, though JSON has correct names now
        mentor_lookup[name] = row.to_dict()

    # 3. Construct new DataFrame rows
    new_rows = []
    
    # Get columns from original CSV to maintain structure
    columns = df_original.columns.tolist()
    
    for m_json in mentors_json:
        name = m_json.get('mentor_name', '').strip()
        new_id = m_json.get('mentor_id', '')
        
        # Lookup in manual/original data
        name_key = name.lower()
        
        # Handle Sabrina/Sabina match if CSV still has Sabina
        if "sabina" in name_key and name_key not in mentor_lookup:
             # Try finding "Sabina" in lookup if JSON has "Sabrina"
             pass # JSON has "Sabina Broggini" as written in step 73 diff?
             # Wait, in step 68 I wrote "Sabina Broggini" name in JSON. 
             # In step 73 the user edited the file but kept names.
             # The CSV has "Sabrina" or "Sabina"? 
             # Step 14 CSV view: Line 21: MENTOR_019,Sabrina Broggini,... (Wait, read carefully)
             # Step 14 output: "MENTOR_019,Sabrina Broggini,..."
             # My previous code in Step 29/60 handled "Sabina" -> "Sabrina".
             # The JSON might have "Sabina" if I wrote it that way.
             # Let's be robust.
        
        row_data = {}
        
        if name_key in mentor_lookup:
            # Copy all data from original
            row_data = mentor_lookup[name_key].copy()
            # OVERWRITE the ID with the new one from JSON
            row_data['mentor_id'] = new_id
        elif name_key == "sabina broggini" and "sabrina broggini" in mentor_lookup:
             row_data = mentor_lookup["sabrina broggini"].copy()
             row_data['mentor_id'] = new_id
             row_data['mentor_name'] = name # Keep JSON name preference? Or CSV? JSON name is "Sabina" in my code, CSV is "Sabrina". Best to use CSV name for correctness? User provided list has "Sabina". I'll stick to JSON name or CSV name?
             # User said "filter mentor_name should be the one that is present in mentors_available".
             row_data['mentor_name'] = name # Use JSON name to strictly match filter condition
        else:
            # New/Manual mentor
            print(f"Warning: Mentor '{name}' not found in original CSV. Creating empty profile.")
            # Initialize with empty strings for all columns
            # Initialize with empty strings for all columns
            row_data = {col: '' for col in columns}
            row_data['mentor_id'] = new_id
            row_data['mentor_name'] = name
            # We don't have other info like title/bio unless we hardcode or it was in JSON (which it isn't anymore)
        
        # Ensure only original columns are present and in order
        ordered_row = {col: row_data.get(col, '') for col in columns}
        new_rows.append(ordered_row)

    # 4. Create DataFrame and Save
    df_new = pd.DataFrame(new_rows, columns=columns)
    df_new.to_csv(output_csv_path, index=False)
    print(f"Successfully created {output_csv_path} with {len(df_new)} rows.")
    print("Columns:", df_new.columns.tolist())

except Exception as e:
    print(f"Error: {e}")
