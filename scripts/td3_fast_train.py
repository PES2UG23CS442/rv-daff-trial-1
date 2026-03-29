#!/usr/bin/env python3
"""
TD3 Fast Training for TurtleBot3 Goal Navigation
=================================================
15-minute training run to learn basic goal-seeking behavior.

Start: (0, 0)
Goal: (5, 0)
Empty environment (no obstacles during training)
"""

import gymnasium as gym
import numpy as np
from stable_baselines3 import TD3
from stable_baselines3.common.noise import NormalActionNoise
from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
import os
from pathlib import Path


class TurtleBot3GoalEnv(gym.Env):
    """Simple TurtleBot3 goal navigation environment."""
    
    def __init__(self):
        super().__init__()
        
        # Observation: [goal_dist, goal_angle, 10 LiDAR samples]
        self.observation_space = gym.spaces.Box(
            low=np.array([0.0, -np.pi] + [0.0]*10),
            high=np.array([10.0, np.pi] + [3.5]*10),
            dtype=np.float32
        )
        
        # Action: [linear_vel, angular_vel]
        self.action_space = gym.spaces.Box(
            low=np.array([-0.22, -2.0]),
            high=np.array([0.22, 2.0]),
            dtype=np.float32
        )
        
        self.goal = np.array([5.0, 0.0])
        self.position = np.array([0.0, 0.0])
        self.yaw = 0.0
        self.steps = 0
        self.max_steps = 300
        
    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.position = np.array([0.0, 0.0])
        self.yaw = 0.0
        self.steps = 0
        return self._get_obs(), {}
    
    def _get_obs(self):
        """Get observation vector."""
        # Distance and angle to goal
        diff = self.goal - self.position
        goal_dist = np.linalg.norm(diff)
        goal_angle = np.arctan2(diff[1], diff[0]) - self.yaw
        
        # Normalize angle to [-pi, pi]
        goal_angle = np.arctan2(np.sin(goal_angle), np.cos(goal_angle))
        
        # Simulated LiDAR with occasional obstacles for training robustness
        lidar = np.ones(10) * 3.5
        if np.random.random() < 0.15:  # 15% chance (reduced from 30%)
            # Add 1 random obstacle
            idx = np.random.randint(0, 10)
            lidar[idx] = np.random.uniform(0.5, 2.0)  # Not too close
        
        obs = np.concatenate([[goal_dist, goal_angle], lidar])
        return obs.astype(np.float32)
    
    def step(self, action):
        """Execute action and return observation."""
        linear_vel, angular_vel = action
        dt = 0.1
        
        # Update robot state (simple kinematics)
        self.yaw += angular_vel * dt
        self.position[0] += linear_vel * np.cos(self.yaw) * dt
        self.position[1] += linear_vel * np.sin(self.yaw) * dt
        
        self.steps += 1
        
        # Calculate reward
        prev_dist = np.linalg.norm(self.goal - (self.position - np.array([linear_vel * np.cos(self.yaw - angular_vel * dt) * dt, linear_vel * np.sin(self.yaw - angular_vel * dt) * dt])))
        curr_dist = np.linalg.norm(self.goal - self.position)
        
        # Get current observation for collision check
        obs = self._get_obs()
        min_lidar = np.min(obs[2:])  # Min LiDAR reading
        
        # Reward shaping - progress toward goal
        reward = (prev_dist - curr_dist) * 10.0  # Reward getting closer
        
        # Check termination conditions
        terminated = False
        
        # Collision penalty (simulated)
        if min_lidar < 0.25:
            reward -= 50.0
            terminated = True
        
        # Success bonus
        elif curr_dist < 0.15:
            reward += 200.0
            terminated = True
        
        # Timeout
        truncated = self.steps >= self.max_steps
        
        # Strong penalty for not moving
        if abs(linear_vel) < 0.01 and not terminated:
            reward -= 2.0
        
        # Bonus for safe forward motion
        if min_lidar > 0.5 and linear_vel > 0.1:
            reward += 1.0
        
        obs = self._get_obs()
        return obs, reward, terminated, truncated, {}
    
    def render(self):
        pass


def train_td3_agent(total_timesteps: int = 50000, save_path: str = None):
    """Train TD3 agent for goal navigation."""
    print("="*70)
    print("  TD3 FAST TRAINING - TurtleBot3 Goal Navigation")
    print("="*70)
    print(f"  Task: Navigate from (0,0) to (5,0)")
    print(f"  Total timesteps: {total_timesteps:,}")
    print(f"  Training features: Obstacle avoidance + Goal seeking")
    print(f"  Estimated time: ~{total_timesteps//3000} minutes")
    print("="*70 + "\n")
    
    # Create environment
    env = TurtleBot3GoalEnv()
    
    # Action noise for exploration
    n_actions = env.action_space.shape[0]
    action_noise = NormalActionNoise(
        mean=np.zeros(n_actions),
        sigma=0.1 * np.ones(n_actions)
    )
    
    # Create model with higher exploration
    model = TD3(
        "MlpPolicy",
        env,
        action_noise=action_noise,
        learning_rate=3e-4,  # Lower learning rate
        buffer_size=100000,
        learning_starts=1000,
        batch_size=128,  # Smaller batch
        tau=0.005,
        gamma=0.98,  # Lower discount for faster learning
        policy_kwargs=dict(net_arch=[128, 128]),  # Smaller network
        verbose=1
    )
    
    # Callbacks
    if save_path is None:
        save_path = "/home/pes2ug23cs442/rv-daff-nshell/models"
    
    os.makedirs(save_path, exist_ok=True)
    
    checkpoint_callback = CheckpointCallback(
        save_freq=10000,
        save_path=save_path,
        name_prefix="td3_checkpoint"
    )
    
    # Train
    print("\n🚀 Starting training...\n")
    model.learn(
        total_timesteps=total_timesteps,
        callback=checkpoint_callback,
        progress_bar=True
    )
    
    # Save final model
    final_path = os.path.join(save_path, "td3_turtlebot3_goal_nav.zip")
    model.save(final_path)
    
    print(f"\n✅ Training complete!")
    print(f"📦 Model saved to: {final_path}")
    print(f"📊 Total timesteps: {total_timesteps:,}")
    
    # Quick test
    print("\n🧪 Testing trained agent...")
    obs, _ = env.reset()
    total_reward = 0
    for i in range(300):
        action, _ = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, _ = env.step(action)
        total_reward += reward
        if terminated or truncated:
            break
    
    dist_to_goal = np.linalg.norm(env.goal - env.position)
    print(f"  Final distance to goal: {dist_to_goal:.3f}m")
    print(f"  Total reward: {total_reward:.2f}")
    print(f"  Steps taken: {i+1}")
    
    if dist_to_goal < 0.15:
        print("  ✅ SUCCESS - Agent reached goal!")
    else:
        print("  ⚠️  Agent did not reach goal (may need more training)")
    
    return model, final_path


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--timesteps', type=int, default=100000,
                       help='Total training timesteps (default: 100000)')
    parser.add_argument('--save-path', type=str, default='/home/pes2ug23cs442/rv-daff-nshell/models',
                       help='Path to save trained model')
    
    args = parser.parse_args()
    
    train_td3_agent(total_timesteps=args.timesteps, save_path=args.save_path)
