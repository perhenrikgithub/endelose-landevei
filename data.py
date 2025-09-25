import pandas as pd

# Read the CSV file into a DataFrame

df = pd.read_csv("random_agent_stats.csv") # type: ignore

# average total reward calculation
average_reward = df['total_reward'].mean()
print(f"Average total reward: {average_reward:.2f}")

# win rate calculation
win_rate = df['win'].mean() * 100
print(f"Win rate: {win_rate:.2f}%")