import pandas as pd
import numpy as np

# 1. Load the input data
fit1_df = pd.read_csv('results/fit1_scores_results.csv')[['startup_id', 'mentor_id', 'FIT1']]
fit2_df = pd.read_csv('results/fit2_scores_results.csv')[['startup_id', 'mentor_id', 'FIT2']]
pref_df = pd.read_csv('results/pref.csv')[['startup_id', 'mentor_id', 'weight']]

# 2. Define the constants from the formula
alpha = 0.3
beta = 0.452

# 3. Merge the datasets
# We perform an outer merge to ensure we have all startup-mentor pairs
df = pd.merge(fit1_df, fit2_df, on=['startup_id', 'mentor_id'], how='outer')

# Merge with preferences; if a pair is not in the preference list, weight is 0
df = pd.merge(df, pref_df, on=['startup_id', 'mentor_id'], how='left')
df['weight'] = df['weight'].fillna(0)

# 4. Apply Formulas
# Base_ij = α * FIT1_ij + (1 - α) * FIT2_ij
df['Base'] = alpha * df['FIT1'] + (1 - alpha) * df['FIT2']

# S_ij = Base_ij + β * PrefRank_ij (where weight contains r1, r2, r3)
df['S'] = df['Base'] + beta * df['weight']

# FIT_ij = Clamp(S_ij, 0, 1)
df['FIT'] = df['S'].clip(0, 1)

# 5. Generate the Matrix (M_ij = FIT_ij)
# Rows = Startups, Columns = Mentors
matrix_df = df.pivot(index='startup_id', columns='mentor_id', values='FIT')

# 6. Save the results
matrix_df.to_csv('final_fit_scores.csv')

print("Matrix successfully generated and saved to final_fit_scores.csv")