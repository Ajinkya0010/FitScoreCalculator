import json
import pandas as pd
import re
import os

def load_json(filepath):
    with open(filepath, 'r') as f:
        return json.load(f)

def parse_bullets_to_text(text):
    if pd.isna(text) or not isinstance(text, str):
        return ""
    # Just return the text as is, or maybe clean up excessive newlines if needed
    # The JSON schema usually expects a single string for descriptions/updates
    return text.strip()

def parse_inc_location(inc_status):
    if pd.isna(inc_status) or not isinstance(inc_status, str):
        return "Unknown", "Unknown"
    
    # Text usually looks like "Incorporated (City, Country)" or just "Incorporated" or "Not Incorporated"
    # We want to extract City, Country if available.
    # Look for pattern "(City, Country)"
    match = re.search(r'\((.*?)\)', inc_status)
    if match:
        location_str = match.group(1)
        # Split by comma
        parts = [p.strip() for p in location_str.split(',')]
        if len(parts) >= 2:
            city = parts[0]
            country = parts[-1] # Take the last part as country
            return city, country
        elif len(parts) == 1:
            return parts[0], "Unknown" # Or could be Country? Hard to say
    return "Unknown", "Unknown"

def parse_three_points(text):
    if pd.isna(text) or not isinstance(text, str):
        return ["", "", ""]
    
    # Split by newlines
    lines = [L.strip() for L in text.split('\n') if L.strip()]
    
    # Clean leading bullets
    points = []
    for line in lines:
        # Remove common bullet markers
        clean_line = re.sub(r'^[\-\*•\d\.]+\s*', '', line).strip()
        if clean_line:
            points.append(clean_line)
            
    # Pad to 3
    while len(points) < 3:
        points.append("")
        
    return points[:3] # Ensure at most 3

def generate_ventures():
    # File paths
    base_dir = "/Users/ajinkya/Webapps/ion_labs_fitScoreComputation"
    available_startups_path = os.path.join(base_dir, "data_filter/startups_available.json")
    profile_csv_path = os.path.join(base_dir, "data_new/raw_data/Venture Management-Startup Profile Text.csv")
    objectives_csv_path = os.path.join(base_dir, "data_new/raw_data/Venture Documents-Objectives + CEO Update S3.csv")
    
    output_shift1_path = os.path.join(base_dir, "data_new/Climate_Ventures_Shift1_S3.json")
    output_shift2_path = os.path.join(base_dir, "data_new/Climate_Ventures_Shift2_S3.json")

    # Load Data
    print("Loading data...")
    try:
        startups_available = load_json(available_startups_path)
    except FileNotFoundError:
        print(f"Error: Could not find {available_startups_path}")
        return

    try:
        profile_df = pd.read_csv(profile_csv_path)
        objectives_df = pd.read_csv(objectives_csv_path)
    except FileNotFoundError as e:
        print(f"Error loading CSVs: {e}")
        return

    # Fix: Objectives CSV has "Venture Name | Session" as the first column
    possible_name_cols = [c for c in objectives_df.columns if "Venture Name" in c]
    if possible_name_cols:
        col_name = possible_name_cols[0]
        objectives_df['Venture Name'] = objectives_df[col_name].astype(str).apply(lambda x: x.split('|')[0].strip())
    else:
        print("Warning: Could not find a 'Venture Name' like column in objectives CSV.")
        return

    if 'Venture Name' not in profile_df.columns:
         print(f"Error: 'Venture Name' not found in profile CSV.")
         return

    merged_df = pd.merge(profile_df, objectives_df, on="Venture Name", how="left")
    
    shift1_ventures = []
    shift2_ventures = []
    
    for item in startups_available:
        startup_name = item.get('startup_name')
        startup_id = item.get('startup_id')
        
        row = merged_df[merged_df['Venture Name'] == startup_name]
        
        if row.empty:
            print(f"Warning: Startup '{startup_name}' not found in CSV data.")
            continue
        
        row = row.iloc[0]
        
        # --- Objectives ---
        obj1 = str(row.get('[F] Proposed New Objective #1', '')).strip() if pd.notna(row.get('[F] Proposed New Objective #1')) else ""
        obj2 = str(row.get('[F] Proposed New Objective #2', '')).strip() if pd.notna(row.get('[F] Proposed New Objective #2')) else ""
        obj3 = str(row.get('[F] Proposed New Objective #3', '')).strip() if pd.notna(row.get('[F] Proposed New Objective #3')) else ""
        
        objectives_pipe = " | ".join([o for o in [obj1, obj2, obj3] if o])

        # --- Updates ---
        successes_blob = row.get('[F] Updates: 3 Successes', '')
        challenges_blob = row.get('[F] Updates: 3 Challenges', '')
        
        well_points = parse_three_points(successes_blob)
        bad_points = parse_three_points(challenges_blob)
        
        well_pipe = " | ".join([p for p in well_points if p])
        bad_pipe = " | ".join([p for p in bad_points if p])
        
        # Formatted CEO Update
        ceoupdate_text = "What is going well?\n"
        for p in well_points:
            if p: ceoupdate_text += f"* {p}\n"
        ceoupdate_text += "What are the biggest challenges?\n"
        for p in bad_points:
            if p: ceoupdate_text += f"* {p}\n"
        ceoupdate_text = ceoupdate_text.strip()
        
        # --- Location ---
        inc_status = row.get('[VO] Inc Status', '')
        if pd.isna(inc_status): inc_status = ""
        inc_status = str(inc_status)
        city, country = parse_inc_location(inc_status)
        
        # Heuristic for incstatus flag
        inc_flag = 1 if "Incorporated" in inc_status else 0
        
        venture_data = {
            "startup_description": parse_bullets_to_text(row.get('[Docs] Venture Description', '')),
            "startup_objective1": obj1,
            "startup_objective2": obj2,
            "startup_objective3": obj3,
            "startup_objectives": objectives_pipe,
            "startup_ceoupdate": ceoupdate_text,
            "startup_ceoupdate_well": well_pipe,
            "startup_ceoupdate_well1": well_points[0],
            "startup_ceoupdate_well2": well_points[1],
            "startup_ceoupdate_well3": well_points[2],
            "startup_ceoupdate_bad": bad_pipe,
            "startup_ceoupdate_bad1": bad_points[0],
            "startup_ceoupdate_bad2": bad_points[1],
            "startup_ceoupdate_bad3": bad_points[2],
            "startup_team": parse_bullets_to_text(row.get('[VO] Founding Team', '')),
            "startup_longtermview": parse_bullets_to_text(row.get('[VO] Long Term Vision', '')),
            "startup_inc": inc_status,
            "startup_incstatus": inc_flag,
            "startup_Inccountry": country,
            "startup_incstate": city,
            "startup_howwork": parse_bullets_to_text(row.get('[VO] How does the Product/Service Work?', '')),
            "startup_valueprop": parse_bullets_to_text(row.get('[VO] Value Proposition?', '')),
            "startup_competitors": parse_bullets_to_text(row.get('[VO] Competition/Competitive Advantage?', '')),
            "startup_tech": parse_bullets_to_text(row.get('[VO] Core Technology (Non-Technical)', '')),
            "startup_techadv": parse_bullets_to_text(row.get('[VO] Most Important Dimensions?', '')),
            "startup_ip": parse_bullets_to_text(row.get('[VO] IP?', '')),
            "CDL_stream": "Climate",
            "CDL_Session": 3,
            "CDL_cohort": 2025,
            "startup_name": startup_name,
            "startup_id": startup_id
        }
        
        # Add to appropriate lists based on availability
        if item.get('shift1_available'):
            shift1_ventures.append(venture_data)
        
        if item.get('shift2_available'):
            shift2_ventures.append(venture_data)

    # Write Outputs
    print(f"Writing {len(shift1_ventures)} ventures to Shift 1...")
    with open(output_shift1_path, 'w') as f:
        json.dump(shift1_ventures, f, indent=4)
        
    print(f"Writing {len(shift2_ventures)} ventures to Shift 2...")
    with open(output_shift2_path, 'w') as f:
        json.dump(shift2_ventures, f, indent=4)
        
    print("Done.")

if __name__ == "__main__":
    generate_ventures()
