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
DATA_DIR = 'data'

# 1. Load Data
# Note: Using the folder specified (data/)
mentors_df = pd.read_csv(os.path.join(DATA_DIR, 'Climate_Mentors.csv'))

# Create mapping for mentors (Normalized Name -> ID)
mentor_map = {normalize(name): m_id for name, m_id in zip(mentors_df['mentor_name'], mentors_df['mentor_id'])}

# Fuzzy mapping for common typos found in the preference CSV
typo_map = {
    "juliangary": "juliangray",
    "laureantbertiau": "laurentbertiau",
    "jasonvongaal": "jasonvangaal",
    "jasonblackstockmentor": "jasonblackstock",
    "gaetanbonhome": "gaetanbonhomme"
}

# Venture mapping (Mapping CSV names to IDs from your JSON files)
venture_map = {
    "absmartmaterials": "startup_006", "aerleum": "startup_012",
    "biohaloaps": "startup_004", "caplyzer": "startup_007",
    "coreactive": "startup_010", "curaclimateinc": "startup_014",
    "enspiredsolutions": "startup_011", "m4life": "startup_013",
    "phasetree": "startup_017", "thalya": "startup_008",
    "zeni": "startup_005", "cealminerals": "startup_003",
    "eroceanresearch": "startup_009", "eroceanrecherche": "startup_009",
    "haliogenpower": "startup_016", "heatrixgmbh": "startup_001",
    "intace": "startup_015", "mykor": "startup_018",
    "valencetechnologies": "startup_002"
}

# 2. Define New Weights
weights = {
    'Mentor_PREF_1': 1.0,
    'Mentor_PREF_2': 0.66,
    'Mentor_PREF_3': 0.33
}

# 3. Load Preferences CSV with encoding fix
# Using utf-8-sig to handle Excel CSV artifacts and avoid UnicodeDecodeErrors
try:
    # Use the filename as it appears in your data folder
    pref_df = pd.read_csv(os.path.join(DATA_DIR, 'ventures_pref.xlsxm'), encoding='utf-8-sig')
except FileNotFoundError:
    # Fallback if the file was renamed locally
    pref_df = pd.read_csv(os.path.join(DATA_DIR, 'ventures_pref.csv'), encoding='utf-8-sig')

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
            
        m_norm = normalize(m_name_raw)
        m_norm = typo_map.get(m_norm, m_norm) # Check for known typos
        m_id = mentor_map.get(m_norm)
        
        if m_id:
            results.append({
                'startup_id': v_id,
                'mentor_id': m_id,
                'weight': weight
            })

# 5. Export to CSV (Anonymized: only IDs and weights)
final_df = pd.DataFrame(results)
final_df.to_csv('pref.csv', index=False)

print(f"Process Complete. 'pref.csv' generated with {len(final_df)} entries.")