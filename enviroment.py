from game import Board

import numpy as np
from typing import Tuple, Dict, Protocol, Any
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

# random.seed(42) 

# ---------------- Agent Interface ----------------

class Agent(Protocol):
    def __call__(self, state: np.ndarray) -> np.ndarray:
        """
        Given a state, return Q-values (or scores) for all actions.
        """
        ...

class RandomAgent:
    def __call__(self, state: np.ndarray) -> np.ndarray:
        # return random Q-values for all actions
        return np.random.rand(ACTION_SPACE_SIZE)

    def __str__(self) -> str:
        return "Random Agent"

class DQNAgent(nn.Module):
    def __init__(self, input_shape: tuple[int, int], num_actions: int):
        super().__init__() # type: ignore
        self.input_shape = input_shape
        self.num_actions = num_actions

        self.fc1 = nn.Linear(input_shape[0] * input_shape[1], 512)
        self.fc2 = nn.Linear(512, 256)
        self.fc3 = nn.Linear(256, num_actions)

    def forward(self, x: np.ndarray) -> torch.Tensor:
        if isinstance(x, np.ndarray): # type: ignore
            x = torch.tensor(x, dtype=torch.float32) # type: ignore
        x = x.flatten(start_dim=-2) # type: ignore
        x = F.relu(self.fc1(x)) # type: ignore
        x = F.relu(self.fc2(x)) # type: ignore
        q_values = self.fc3(x)
        return q_values

    # make it conform to the Agent protocol
    def __call__(self, state: np.ndarray) -> np.ndarray:
        self.eval()  # inference mode
        with torch.no_grad():
            q_values = self.forward(state).cpu().numpy()
        return q_values

# ---------------- Game Environment ----------------

import numpy as np
import gymnasium as gym
from gymnasium import spaces
from typing import Tuple, Dict, Any

# Constants for your game
NUM_ROWS = 4
NUM_COLS = 14
NUM_CELLS = NUM_ROWS * NUM_COLS
ACTION_SPACE_SIZE = NUM_CELLS * NUM_CELLS  # all from→to moves


def encode_action(from_pos: Tuple[int, int], to_pos: Tuple[int, int]) -> int:
    fr = from_pos[0] * NUM_COLS + from_pos[1]
    to = to_pos[0] * NUM_COLS + to_pos[1]
    return fr * NUM_CELLS + to


def decode_action(action_id: int) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    fr = action_id // NUM_CELLS
    to = action_id % NUM_CELLS
    return (fr // NUM_COLS, fr % NUM_COLS), (to // NUM_COLS, to % NUM_COLS)

class GameEnv(gym.Env[np.ndarray, int]):
    metadata = {"render.modes": ["human"]}
    board: Board

    def __init__(self, number_of_shuffles_allowed: int = 3):
        super().__init__()
        self.action_space = spaces.Discrete(ACTION_SPACE_SIZE) # type: ignore
        self.observation_space = spaces.Box(
            low=-1, high=52, shape=(NUM_ROWS, NUM_COLS), dtype=np.int32
        )
        # Game-specific init
        self.current_points: float = 0
        self.number_of_shuffles_allowed: int = number_of_shuffles_allowed

    def reset(self) -> Tuple[np.ndarray, np.ndarray]: # type: ignore
        self.board = Board()
        self.current_points = 0
        self.shuffles_left = self.number_of_shuffles_allowed - 1
        state = self._get_state()
        mask = self._get_legal_action_mask()
        return state, mask

    def step(self, action_id: int) -> Tuple[np.ndarray, float, bool, Dict[str, Any]]: # type: ignore
        action = decode_action(action_id)
        from_pos, to_pos = action

        if not action in self.board.get_possible_moves():
            reward = -1.0
            done = False
            state = self._get_state()
            info = self._get_info()
            info["mask"] = self._get_legal_action_mask()
            return state, reward, done, info

        # Execute move
        reward = self.board.move_card(from_pos, to_pos)
        self.current_points += reward

        # after move is done, if no more moves possible for next step, shuffle (if more shuffles available) or end the game
        if not self.board.get_possible_moves():
            if self.shuffles_left > 0:
                self.board.shuffle_board()
                self.shuffles_left -= 1
        
        if self.board.is_win_condition_met():
            reward += 100.0

        done = len(self.board.get_possible_moves()) == 0 or self.board.is_win_condition_met()
        state = self._get_state()
        mask = self._get_legal_action_mask()
        info = self._get_info()
        info["mask"] = mask
        info["move"] = self._move_info(from_pos, to_pos)
        info["win"] = self.board.is_win_condition_met()
        info["completed_cards"] = self.board.cards_completed

        return state, reward, done, info

    def _get_state(self) -> np.ndarray:
        return np.array(self.board.numeric_board(), dtype=np.int32)

    def _get_legal_action_mask(self) -> np.ndarray:
        mask = np.zeros(ACTION_SPACE_SIZE, dtype=np.float32)
        for (from_pos, to_pos) in self.board.get_possible_moves():
            mask[encode_action(from_pos, to_pos)] = 1.0
        return mask

    def _get_info(self) -> Dict[str, Any]:
        return {
            "points": self.current_points,
            "completed_columns": self.board.count_completed_columns(),
            "completed_rows": self.board.count_completed_rows(),
            "moves_left": len(self.board.get_possible_moves()),
        }
    
    def _move_info(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int]) -> str:
        to_row, to_column = to_pos
        return f"{self.board.get_card(to_row, to_column)} moved from {from_pos[0]},{from_pos[1]} to {to_row},{to_column}"
        
        
# ------------------------
# Running the Environment 
# ------------------------

TRAINING_GUARD = 300
statistics: list[dict[str, Any]] = []

if __name__ == "__main__":

    num_episodes = 1_000
    print(f"Starting {num_episodes} episodes...")

    env = GameEnv(number_of_shuffles_allowed=3)
    # agent = RandomAgent()
    agent = DQNAgent((NUM_ROWS, NUM_COLS), ACTION_SPACE_SIZE)

    from tqdm import tqdm
    for episode in tqdm(range(1, num_episodes + 1), desc="Episodes", unit="episode"):
    # for episode in range(1, num_episodes + 1):
        state, mask = env.reset()
        total_reward = 0
        steps = 0
        training_guard_met = False

        while True:
            # get Q-values from agent
            q_values = agent(state)
            q_values[mask == 0] = -np.inf  # mask illegal moves
            action_id = int(np.argmax(q_values))

            # take step
            next_state, reward, done, info = env.step(action_id)
            mask = info["mask"]

            total_reward += reward
            steps += 1
            state = next_state

            if done:
                break

            if steps >= TRAINING_GUARD:
                training_guard_met = True
                break

        # record statistics
        statistics.append({
            "episode": episode,
            "total_reward": total_reward,
            "steps": steps,
            "completed_columns": info.get("completed_columns", 0),
            "completed_rows": info.get("completed_rows", 0),
            "win": info.get("win", False),
            "completed_cards": info.get("completed_cards", 0),
            "training_guard_met": training_guard_met,
        })

        # print(env.board)

        # print(f"Episode {episode}: Reward={total_reward}, Won?={info.get("win")}, Last move='{info.get("move")}'") # Steps={steps}, Completed columns={info.get('completed_columns',0)}, Completed rows={info.get('completed_rows',0)}")


    # write statistics to a file
    import csv

    with open("game_statistics_DQN.csv", "a", newline='') as csvfile:
        fieldnames = statistics[0].keys()
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for i, stats in enumerate(statistics, start=1):
            stats["episode"] = i
            writer.writerow(stats)