import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random
from collections import deque
from tqdm import tqdm

# -------- Hyperparameters --------
GAMMA = 0.99
LR = 1e-3
BATCH_SIZE = 64
BUFFER_SIZE = 10000
EPS_START = 1.0
EPS_END = 0.05
EPS_DECAY = 0.995
TARGET_UPDATE = 10

device = "cuda" if torch.cuda.is_available() else "cpu"
# -------- game parameters --------
NUM_ROWS = 4
NUM_COLS = 14
NUM_CELLS = NUM_ROWS * NUM_COLS
ACTION_SPACE_SIZE = NUM_CELLS * NUM_CELLS  # all from→to moves

# -------- Replay Buffer --------
class ReplayBuffer:
    def __init__(self, capacity: int):
        self.buffer = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, done, mask):
        self.buffer.append((state, action, reward, next_state, done, mask))

    def sample(self, batch_size: int):
        batch = random.sample(self.buffer, batch_size)
        state, action, reward, next_state, done, mask = map(np.array, zip(*batch))
        return state, action, reward, next_state, done, mask

    def __len__(self):
        return len(self.buffer)

# -------- DQN Network --------
class DQN(nn.Module):
    def __init__(self, input_shape: tuple[int, int], num_actions: int):
        super().__init__()
        self.fc1 = nn.Linear(input_shape[0]*input_shape[1], 512)
        self.fc2 = nn.Linear(512, 256)
        self.fc3 = nn.Linear(256, num_actions)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.flatten(start_dim=-2)
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        return self.fc3(x)

# -------- DQN Agent Protocol --------
from typing import Protocol

class Agent(Protocol):
    def __call__(self, state: np.ndarray) -> np.ndarray:
        ...

class DQNAgent(nn.Module):
    def __init__(self, input_shape: tuple[int,int], num_actions: int):
        super().__init__()
        self.model = DQN(input_shape, num_actions)

    def forward(self, x: np.ndarray) -> torch.Tensor:
        if isinstance(x, np.ndarray):
            x = torch.tensor(x, dtype=torch.float32) # type: ignore
        return self.model(x)

    def __call__(self, state: np.ndarray) -> np.ndarray:
        self.eval()
        with torch.no_grad():
            q_values = self.forward(state).cpu().numpy()
        return q_values

# -------- Training Loop --------
def train_dqn(env, num_episodes: int):
    n_actions = env.action_space.n
    state_shape = (NUM_ROWS, NUM_COLS)

    policy_net = DQN(state_shape, n_actions).to(device)
    target_net = DQN(state_shape, n_actions).to(device)
    target_net.load_state_dict(policy_net.state_dict())
    target_net.eval()

    optimizer = optim.Adam(policy_net.parameters(), lr=LR)
    replay_buffer = ReplayBuffer(BUFFER_SIZE)
    epsilon = EPS_START
    statistics = []

    for episode in tqdm(range(1, num_episodes + 1), desc="Episodes"):
        state, mask = env.reset()
        total_reward = 0
        steps = 0
        done = False

        while not done:
            # Epsilon-greedy selection
            if random.random() < epsilon:
                legal_actions = np.where(mask==1)[0]
                action = np.random.choice(legal_actions)
            else:
                # use raw PyTorch network
                state_tensor = torch.tensor(state, dtype=torch.float32).unsqueeze(0).to(device)
                with torch.no_grad():
                    q_values = policy_net(state_tensor).cpu().numpy().flatten()
                q_values[mask==0] = -np.inf
                action = int(np.argmax(q_values))


            next_state, reward, done, info = env.step(action)
            next_mask = info["mask"]

            replay_buffer.push(state, action, reward, next_state, done, mask)
            state = next_state
            mask = next_mask
            total_reward += reward
            steps += 1

            # -------- Vectorized DQN Update --------
            if len(replay_buffer) >= BATCH_SIZE:
                s, a, r, s_next, d, m = replay_buffer.sample(BATCH_SIZE)

                s_tensor = torch.tensor(s, dtype=torch.float32).to(device)
                a_tensor = torch.tensor(a, dtype=torch.int64).unsqueeze(1).to(device)
                r_tensor = torch.tensor(r, dtype=torch.float32).unsqueeze(1).to(device)
                s_next_tensor = torch.tensor(s_next, dtype=torch.float32).to(device)
                done_tensor = torch.tensor(d, dtype=torch.float32).unsqueeze(1).to(device)
                mask_tensor = torch.tensor(m, dtype=torch.float32).to(device)

                # Current Q-values
                q_values = policy_net(s_tensor).gather(1, a_tensor)

                # Next Q-values with vectorized masking
                with torch.no_grad():
                    next_q = target_net(s_next_tensor)
                    next_q = next_q + (mask_tensor - 1) * 1e8  # illegal actions -> very negative
                    max_next_q, _ = next_q.max(dim=1, keepdim=True)
                    target = r_tensor + GAMMA * max_next_q * (1 - done_tensor)

                loss = nn.MSELoss()(q_values, target)
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

        # Decay epsilon
        epsilon = max(EPS_END, epsilon * EPS_DECAY)

        # Update target network periodically
        if episode % TARGET_UPDATE == 0:
            target_net.load_state_dict(policy_net.state_dict())

        # Save statistics
        statistics.append({
            "episode": episode,
            "total_reward": total_reward,
            "steps": steps,
            "completed_columns": info.get("completed_columns", 0),
            "completed_rows": info.get("completed_rows", 0)
        })

        print(f"Episode {episode}: reward={total_reward}, steps={steps}, "
              f"completed_columns={info.get('completed_columns',0)}, "
              f"completed_rows={info.get('completed_rows',0)}")

    return policy_net, statistics

from enviroment import GameEnv
env = GameEnv(number_of_shuffles_allowed=3)
policy_net, stats = train_dqn(env, num_episodes=1000)
