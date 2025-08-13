import pandas as pd
from pandas import DataFrame

# Read the CSV file into a DataFrame

scores_df: DataFrame = pd.read_csv("scores.csv") # type: ignore

# Calculate the average score
if 'Score' not in scores_df.columns:
    raise ValueError("The DataFrame does not contain a 'Score' column.")
if scores_df['Score'].isnull().any():
    raise ValueError("The 'Score' column contains null values.")

average_score: float = scores_df['Score'].mean() # type: ignore
print(f"Average score: {average_score:.2f}")

# minimum and maximum scores
min_score: int = scores_df['Score'].min() # type: ignore
max_score: int = scores_df['Score'].max() # type: ignore
print(f"Minimum score: {min_score} Points")
print(f"Maximum score: {max_score} Points")

num_of_games: int = len(scores_df) # type: ignore
print(f"Number of games played: {num_of_games:,}")

num_games_won: int = scores_df[scores_df['Won'] == True].shape[0] # type: ignore
print(f"Number of games won: {num_games_won:,}")
win_percentage: float = (num_games_won / num_of_games) * 100
print(f"Win percentage: {win_percentage:.2f}%")