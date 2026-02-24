import pandas as pd
import json
import unicodedata
import os

def normalize(text):
    """Removes accents, spaces, and special characters for accurate matching."""
    if not isinstance(text, str): return ""
    # Remove accents/diacritics (e.g., Gaëtan -> Gaetan)
    text = unicodedata.normalize('NFD', text).encode('ascii', 'ignore').decode('utf-8')
    # Lowercase and remove punctuation/spaces
    return text.lower().strip().replace('.', '').replace(' ', '').replace('*', '').replace('-', '')

# Define Folder Path
DATA_DIR = 'data_new'

# 1. Load Data
# Updated to use mentors_updated.csv
mentors_df = pd.read_csv(os.path.join(DATA_DIR, 'mentors_updated.csv'))

# Create mapping for mentors (Normalized Name -> ID)
mentor_map = {normalize(name): m_id for name, m_id in zip(mentors_df['mentor_name'], mentors_df['mentor_id'])}

# Fuzzy mapping for common typos found in the preference CSV
typo_map = {
    "juliangary": "juliangray",
    "laureantbertiau": "laurentbertiau",
    "jasonvongaal": "jasonvangaal",
    "jasonblackstockmentor": "jasonblackstock",
    "gaetanbonhome": "gaetanbonhomme",
    "eliizabethgrier": "elizabethgrier",
    "sabrinabroggini": "sabinabroggini"
}

# Venture mapping (Dynamically loaded from Session 3 JSONs)
try:
    s1 = json.load(open(os.path.join(DATA_DIR, 'Climate_Ventures_Shift1_S3.json')))
    s2 = json.load(open(os.path.join(DATA_DIR, 'Climate_Ventures_Shift2_S3.json')))
    ventures_all = s1 + s2
    venture_map = {normalize(v['startup_name']): v['startup_id'] for v in ventures_all}
except Exception as e:
    print(f"Error loading venture JSONs for mapping: {e}")
    exit(1)

# 2. Define New Weights
weights = {
    'Mentor_PREF_1': 1.0,
    'Mentor_PREF_2': 0.66,
    'Mentor_PREF_3': 0.33
}

# 3. Load Preferences CSV
try:
    pref_df = pd.read_csv(os.path.join(DATA_DIR, 'ventures_pref_S3.csv'), encoding='utf-8-sig')
except FileNotFoundError:
    print(f"Error: ventures_pref_S3.csv not found in {DATA_DIR}")
    exit(1)

results = []

# 4. Map Names to IDs and apply Weights
for _, row in pref_df.iterrows():
    v_norm = normalize(row['Ventures'])
    v_id = venture_map.get(v_norm)
    
    if not v_id:
        continue # Skip if venture name is not recognized
        
    for pref_col, weight in weights.items():
        m_name_raw = str(row[pref_col]).strip()
        
        # Skip empty preferences
        if pd.isna(row[pref_col]) or m_name_raw.lower() in ['nan', '', 'none']:
            continue

        # Clean name: remove comments like " - Very accomplished..."
        # Split on " - " to preserve names like "Anne-Marie"
        m_name_clean = m_name_raw.split(" - ")[0].strip()
        
        m_norm = normalize(m_name_clean)
        m_norm = typo_map.get(m_norm, m_norm) # Check for known typos
        m_id = mentor_map.get(m_norm)
        
        if m_id:
            results.append({
                'startup_id': v_id,
                'mentor_id': m_id,
                'weight': weight
            })
        else:
            # Debug: print unmatched names to help identify issues
            print(f"Warning: Mentor not found for '{m_name_raw}' (normalized: '{m_norm}')")

# 5. Export to CSV (Anonymized: only IDs and weights)
final_df = pd.DataFrame(results)
# Deduplicate: keep first occurrence (highest weight) if mentor listed multiple times
final_df = final_df.drop_duplicates(subset=['startup_id', 'mentor_id'], keep='first')
final_df.to_csv('data_new/pref_S3.csv', index=False)

print(f"Process Complete. 'pref_S3.csv' generated with {len(final_df)} entries.")