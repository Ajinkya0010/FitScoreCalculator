import pandas as pd

# 1. Load the input data
fit1_df = pd.read_csv('data_new/fit1_scores_results_S3.csv')[['startup_id', 'mentor_id', 'FIT1']]
fit2_df = pd.read_csv('data_new/fit2_scores_results_S3.csv')[['startup_id', 'mentor_id', 'FIT2']]
pref_df = pd.read_csv('data_new/pref_S3.csv')[['startup_id', 'mentor_id', 'weight']]

# 2. Define the constants
alpha = 0.3
beta = 0.452

# 3. Merge datasets
df = pd.merge(fit1_df, fit2_df, on=['startup_id', 'mentor_id'], how='outer')
df = pd.merge(df, pref_df, on=['startup_id', 'mentor_id'], how='left')
df['weight'] = df['weight'].fillna(0)

# 4. Calculate components
# Base Score: a mix of profile and objective fit
df['Base'] = alpha * df['FIT1'] + (1 - alpha) * df['FIT2']

# Preference Bonus: beta * the rank weight (r1, r2, r3)
df['Bonus'] = beta * df['weight']

# Final Score and Clamping
df['S'] = df['Base'] + df['Bonus']
df['FIT'] = df['S'].clip(0, 1)

# 5. Create and export the three matrices
base_matrix = df.pivot(index='startup_id', columns='mentor_id', values='Base')
bonus_matrix = df.pivot(index='startup_id', columns='mentor_id', values='Bonus')
final_fit_matrix = df.pivot(index='startup_id', columns='mentor_id', values='FIT')

# Save to CSV files
base_matrix.to_csv('base_scores.csv')
bonus_matrix.to_csv('pref_bonus_scores.csv')
final_fit_matrix.to_csv('final_fit_scores.csv')

print("Matrices generated and saved to CSV files.")