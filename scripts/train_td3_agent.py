"""
TD3 Agent Training Script for TurtleBot3 Navigation
===================================================
A quick 15-minute warm-up training session to generate a baseline TD3 policy.
For MVP, this creates a functional (not optimal) navigation agent.

Environment: TurtleBot3 Burger in empty world, goal-reaching task
Algorithm: Twin Delayed DDPG (TD3) from Stable Baselines3
"""

import gymnasium as gym
import numpy as np
from stable_baselines3 import TD3
from stable_baselines3.common.noise import NormalActionNoise
import os
import time

class SimpleTurtleBotEnv(gym.Env):
    """
    Minimal Gym environment for TurtleBot3 goal-reaching.
    
    State: [distance_to_goal, angle_to_goal, min_lidar_distance]
    Action: [linear_velocity, angular_velocity]
    Reward: -distance_to_goal - collision_penalty + goal_bonus
    """
    
    def __init__(self):
        super().__init__()
        
        # Action space: [linear_vel: 0-0.22 m/s, angular_vel: -2.84 to 2.84 rad/s]
        self.action_space = gym.spaces.Box(
            low=np.array([0.0, -2.84]),
            high=np.array([0.22, 2.84]),
            dtype=np.float32
        )
        
        # Observation space: [dist_to_goal, angle_to_goal, min_lidar_dist]
        self.observation_space = gym.spaces.Box(
            low=np.array([0.0, -np.pi, 0.0]),
            high=np.array([10.0, np.pi, 3.5]),
            dtype=np.float32
        )
        
        self.goal_position = np.array([3.0, 3.0])
        self.current_position = np.array([0.0, 0.0])
        self.current_yaw = 0.0
        self.min_lidar_distance = 3.5
        self.step_count = 0
        self.max_steps = 500
        
    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        
        # Random start position
        self.current_position = np.random.uniform(-1.0, 1.0, size=2)
        self.current_yaw = np.random.uniform(-np.pi, np.pi)
        
        # Random goal position
        self.goal_position = np.random.uniform(2.0, 4.0, size=2)
        
        self.step_count = 0
        self.min_lidar_distance = 3.5
        
        return self._get_obs(), {}
    
    def _get_obs(self):
        """Get current observation."""
        delta = self.goal_position - self.current_position
        distance_to_goal = np.linalg.norm(delta)
        angle_to_goal = np.arctan2(delta[1], delta[0]) - self.current_yaw
        
        # Normalize angle to [-pi, pi]
        angle_to_goal = np.arctan2(np.sin(angle_to_goal), np.cos(angle_to_goal))
        
        return np.array([
            distance_to_goal,
            angle_to_goal,
            self.min_lidar_distance
        ], dtype=np.float32)
    
    def step(self, action):
        """Execute action and return next state."""
        linear_vel, angular_vel = action
        dt = 0.1  # 100ms timestep
        
        # Update robot pose (simple kinematic model)
        self.current_yaw += angular_vel * dt
        self.current_yaw = np.arctan2(np.sin(self.current_yaw), np.cos(self.current_yaw))
        
        dx = linear_vel * np.cos(self.current_yaw) * dt
        dy = linear_vel * np.sin(self.current_yaw) * dt
        self.current_position += np.array([dx, dy])
        
        # Simulate lidar (random for now, would be real in Gazebo)
        self.min_lidar_distance = np.random.uniform(0.5, 3.5)
        
        # Calculate reward
        distance_to_goal = np.linalg.norm(self.goal_position - self.current_position)
        
        reward = -distance_to_goal * 0.1  # Distance penalty
        terminated = False
        truncated = False
        
        # Goal reached
        if distance_to_goal < 0.2:
            reward += 100.0
            terminated = True
        
        # Collision (min distance < 0.25m)
        if self.min_lidar_distance < 0.25:
            reward -= 50.0
            terminated = True
        
        # Timeout
        self.step_count += 1
        if self.step_count >= self.max_steps:
            truncated = True
        
        return self._get_obs(), reward, terminated, truncated, {}
    
    def render(self):
        pass


def train_td3_agent(total_timesteps=50000, save_path="models/td3_turtlebot_baseline.zip"):
    """
    Train TD3 agent for TurtleBot3 navigation.
    
    Args:
        total_timesteps: Training steps (50k = ~15 min on CPU)
        save_path: Where to save the trained model
    """
    print("=" * 60)
    print("TD3 Training Script - TurtleBot3 Navigation")
    print("=" * 60)
    
    # Create environment
    env = SimpleTurtleBotEnv()
    
    # Action noise for exploration
    n_actions = env.action_space.shape[-1]
    action_noise = NormalActionNoise(
        mean=np.zeros(n_actions),
        sigma=0.1 * np.ones(n_actions)
    )
    
    # Create TD3 agent
    print("\n🤖 Initializing TD3 Agent...")
    model = TD3(
        "MlpPolicy",
        env,
        action_noise=action_noise,
        learning_rate=1e-3,
        buffer_size=100000,
        learning_starts=1000,
        batch_size=256,
        tau=0.005,
        gamma=0.99,
        train_freq=(1, "episode"),
        gradient_steps=-1,
        policy_kwargs=dict(net_arch=[256, 256]),
        verbose=1,
        device="cpu"  # Change to "cuda" if GPU available
    )
    
    # Train
    print(f"\n🏋️  Training for {total_timesteps} timesteps...")
    print("This will take approximately 15 minutes on CPU.\n")
    
    start_time = time.time()
    model.learn(total_timesteps=total_timesteps, log_interval=10)
    training_time = time.time() - start_time
    
    # Save model
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    model.save(save_path)
    
    print("\n" + "=" * 60)
    print(f"✅ Training Complete!")
    print(f"⏱️  Training Time: {training_time/60:.2f} minutes")
    print(f"💾 Model Saved: {save_path}")
    print("=" * 60)
    
    return model


def test_trained_agent(model_path="models/td3_turtlebot_baseline.zip", n_episodes=5):
    """Test the trained agent."""
    print("\n🧪 Testing Trained Agent...")
    
    env = SimpleTurtleBotEnv()
    model = TD3.load(model_path, env=env)
    
    total_rewards = []
    successes = 0
    
    for episode in range(n_episodes):
        obs, _ = env.reset()
        episode_reward = 0
        done = False
        steps = 0
        
        while not done and steps < 500:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, _ = env.step(action)
            episode_reward += reward
            done = terminated or truncated
            steps += 1
            
            if terminated and reward > 50:  # Goal reached
                successes += 1
        
        total_rewards.append(episode_reward)
        print(f"Episode {episode+1}: Reward = {episode_reward:.2f}, Steps = {steps}")
    
    print(f"\n📊 Test Results:")
    print(f"  Average Reward: {np.mean(total_rewards):.2f} ± {np.std(total_rewards):.2f}")
    print(f"  Success Rate: {successes}/{n_episodes} ({100*successes/n_episodes:.1f}%)")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train TD3 agent for TurtleBot3")
    parser.add_argument("--train", action="store_true", help="Train new agent")
    parser.add_argument("--test", action="store_true", help="Test existing agent")
    parser.add_argument("--timesteps", type=int, default=50000, help="Training timesteps")
    parser.add_argument("--model", type=str, default="models/td3_turtlebot_baseline.zip",
                        help="Model path")
    
    args = parser.parse_args()
    
    if args.train:
        train_td3_agent(total_timesteps=args.timesteps, save_path=args.model)
    
    if args.test:
        test_trained_agent(model_path=args.model)
    
    if not args.train and not args.test:
        print("Usage: python train_td3_agent.py --train [--test] [--timesteps 50000]")
        print("\nQuick start: python train_td3_agent.py --train --timesteps 50000")
