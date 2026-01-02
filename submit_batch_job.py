import pandas as pd
import json
import anthropic
import os
import time

# Try to import dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# 1. Load Data
try:
    startups_venture1_df = pd.read_json('data/Climate_Ventures_Shift1.json')
    startups_venture2_df = pd.read_json('data/Climate_Ventures_Shift2.json')
    startups_df = pd.concat([startups_venture1_df, startups_venture2_df], ignore_index=True)
    startups_df = startups_df.fillna('')
    
    mentors_df = pd.read_csv('data/Climate_Mentors.csv', encoding='utf-8-sig')
    mentors_df = mentors_df.fillna('')

except Exception as e:
    print(f"Error loading data: {e}")
    exit(1)

# 2. Setup API Key
api_key = os.getenv("CLAUDE_API_KEY")
if not api_key:
    print("CLAUDE_API_KEY not found in environment variables.")
    # Fallback/Check for other names just in case
    api_key = os.getenv("ANTHROPIC_API_KEY") 
    if not api_key:
         api_key = input("Please paste your Claude API Key: ").strip()

if not api_key:
    print("No API key provided. Exiting.")
    exit(1)

client = anthropic.Anthropic(api_key=api_key)

# 3. Define System Instructions (Invariant)
SYSTEM_INSTRUCTIONS = """
You are CDL Mentor–Startup Fit Scorer for component FIT2.
Goal: score how well the mentor’s expertise matches the startup’s CURRENT “needs now”
(objectives + CEO update), using the startup description only as background context.

Hard rules:
1) Use ONLY the text provided in the inputs. Do NOT use outside knowledge.
2) If objectives/update are missing or too vague, return a conservative score and state "insufficient info".
3) Do NOT treat protected attributes (gender, ethnicity, country of origin) as evidence for fit. Ignore them for scoring.
4) Output MUST be valid JSON only (no markdown, no extra text).
5) FIT2 and FIT2_confidence must be real numbers in [0, 1].
5) FIT2_evidence_quotes must be copied verbatim from the provided text.

Primary emphasis:
- Direct ability of mentor to help accomplish the listed objectives and address stated challenges.
Secondary emphasis:
- General alignment with startup domain (only as context).

Rubric (continuous):
- 0.00–0.15: Mentor cannot credibly help with current objectives/challenges.
- 0.16–0.35: Generic help; weak linkage to objectives/challenges.
- 0.36–0.60: Some credible linkage to at least one objective/challenge.
- 0.61–0.80: Strong linkage to multiple objectives/challenges; actionable expertise.
- 0.81–1.00: Exceptional linkage; mentor is highly “on point” for the most important needs now.

Return JSON with exactly these keys:
{
  "startup_id": "{{startup_id}}",
  "mentor_id": "{{mentor_id}}",
  "FIT2": number in [0,1],
  "FIT2_confidence": number in [0,1],
  "FIT2_explicability": "1–3 sentences. If insufficient info, explicitly say so.",
  "FIT2_evidence_quotes": [
    {"from": "startup" or "mentor", "quote": "short exact snippet"},
    {"from": "startup" or "mentor", "quote": "short exact snippet"}],
  "FIT2_objective_alignment": [
    {"objective": 1, "alignment": number in [0,1], "why": "short phrase"},
    {"objective": 2, "alignment": number in [0,1], "why": "short phrase"},
    {"objective": 3, "alignment": number in [0,1], "why": "short phrase"}],
  "FIT2_missing_info_flags": ["list missing critical info, if any"]
}

Constraints:
- FIT2 and FIT2_confidence must be numbers in [0,1].
- FIT2_explicability: 1–3 sentences.
- FIT2_evidence_quotes: exactly 2 items; each quote should be short (<= 25 words) and copied verbatim.
- FIT2_objective_alignment: always include 3 items; alignment in [0,1]; "why" is a short phrase.
- If insufficient info, set FIT2 <= 0.35 and include "insufficient info" in FIT2_explicability.
"""

def calculate_fit2(startup, mentor):
    print(f"Scoring S:{startup['startup_id']} - M:{mentor['mentor_id']}...")
    
    # Construct User Message (Variable Data)
    user_content = f"""
    Compute FIT2 for this startup–mentor pair using ONLY the text below.
    
    STARTUP (needs now)
    startup_id: {startup['startup_id']}
    startup_name: {startup['startup_id']}
    startup_description: {startup['startup_description']}
    
    startup_objective1: {startup['startup_objective1']}
    startup_objective2: {startup['startup_objective2']}
    startup_objective3: {startup['startup_objective3']}
    
    startup_ceoupdate_well1: {startup['startup_ceoupdate_well1']}
    startup_ceoupdate_well2: {startup['startup_ceoupdate_well2']}
    startup_ceoupdate_well3: {startup['startup_ceoupdate_well3']}
    startup_ceoupdate_bad1: {startup['startup_ceoupdate_bad1']}
    startup_ceoupdate_bad2: {startup['startup_ceoupdate_bad2']}
    startup_ceoupdate_bad3: {startup['startup_ceoupdate_bad3']}

    MENTOR (profile)
    mentor_id: {mentor['mentor_id']}
    mentor_name: {mentor['mentor_id']}
    mentor_title: {mentor['mentor_title']}
    mentor_mainaffiliation: {mentor['mentor_mainaffiliation']}
    mentor_techtags: {mentor['mentor_techtags']}
    mentor_optags: {mentor['mentor_optags']}
    mentor_keyinfo: {mentor['mentor_keyinfo']}
    mentor_bio: {mentor['mentor_bio']}
    mentor_profile_int: ""
    """

    try:
        response = client.messages.create(
            model="claude-sonnet-4-5-20250929", # Validated version ID
            max_tokens=1024,
            temperature=0.0,
            system=SYSTEM_INSTRUCTIONS,
            messages=[{"role": "user", "content": user_content}]
        )
        
        # Parse output
        response_text = response.content[0].text
        # Basic cleanup if code blocks are included
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]
            
        return json.loads(response_text)
        
    except Exception as e:
        print(f"Error calling Claude API: {e}")
        return {"startup_id": startup['startup_id'], "mentor_id": mentor['mentor_id'], "error": str(e)}

# 4. Loop and Execute
results = []
total_pairs = len(startups_df) * len(mentors_df)
print(f"Starting processing for {total_pairs} pairs...")

for _, startup in startups_df.iterrows():
    for _, mentor in mentors_df.iterrows():
        result = calculate_fit2(startup, mentor)
        results.append(result)
        time.sleep(1)

# 5. Save Results
output_file = 'fit2_scores_results.csv'
# Flatten or normalize JSON results for CSV
# Since structure is complex, we might want to save as JSONL or flatten specific fields.
# For now, let's save as CSV but keep JSON fields as strings where necessary or just standard DF save.
results_df = pd.DataFrame(results)
results_df.to_csv(output_file, index=False)
print(f"\nProcessing complete. Results saved to {output_file}")