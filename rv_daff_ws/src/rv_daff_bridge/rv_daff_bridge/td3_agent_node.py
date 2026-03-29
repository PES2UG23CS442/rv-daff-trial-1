#!/usr/bin/env python3
"""
TD3 Agent ROS Node for TurtleBot3
==================================
Loads trained TD3 model and executes goal-seeking navigation in Gazebo.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
import numpy as np
from stable_baselines3 import TD3
import os
from pathlib import Path


class TD3AgentNode(Node):
    """ROS 2 node that runs TD3 agent for navigation."""
    
    def __init__(self, model_path: str, goal_position: tuple = (5.0, 0.0)):
        super().__init__('td3_agent_node')
        
        self.get_logger().info("="*70)
        self.get_logger().info("  TD3 AGENT NODE - Goal Navigation")
        self.get_logger().info("="*70)
        
        # Load TD3 model
        if not os.path.exists(model_path):
            self.get_logger().error(f"Model not found: {model_path}")
            self.get_logger().error("Please train a model first using td3_fast_train.py")
            raise FileNotFoundError(f"TD3 model not found: {model_path}")
        
        self.get_logger().info(f"Loading TD3 model from: {model_path}")
        self.model = TD3.load(model_path)
        self.get_logger().info("✅ Model loaded successfully")
        
        # Goal
        self.goal = np.array(goal_position)
        self.get_logger().info(f"🎯 Goal position: ({self.goal[0]:.2f}, {self.goal[1]:.2f})")
        
        # State
        self.position = np.array([0.0, 0.0])
        self.yaw = 0.0
        self.lidar_data = np.ones(360) * 3.5
        self.active = False
        self.goal_reached = False
        
        # ROS 2 interfaces
        self.scan_sub = self.create_subscription(
            LaserScan, '/scan', self.scan_callback, 10)
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        # Control timer (10 Hz)
        self.timer = self.create_timer(0.1, self.control_loop)
        
        self.get_logger().info("✅ TD3 Agent ready and waiting for sensor data...")
        self.get_logger().info("="*70)
    
    def scan_callback(self, msg: LaserScan):
        """Process LiDAR scan."""
        self.lidar_data = np.array(msg.ranges)
        # Replace inf/nan with max range
        self.lidar_data = np.nan_to_num(self.lidar_data, nan=3.5, posinf=3.5)
    
    def odom_callback(self, msg: Odometry):
        """Process odometry."""
        pos = msg.pose.pose.position
        self.position = np.array([pos.x, pos.y])
        
        # Extract yaw from quaternion
        q = msg.pose.pose.orientation
        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self.yaw = np.arctan2(siny_cosp, cosy_cosp)
    
    def get_observation(self) -> np.ndarray:
        """Construct observation vector for TD3."""
        # Distance and angle to goal
        diff = self.goal - self.position
        goal_dist = np.linalg.norm(diff)
        goal_angle = np.arctan2(diff[1], diff[0]) - self.yaw
        
        # Normalize angle to [-pi, pi]
        goal_angle = np.arctan2(np.sin(goal_angle), np.cos(goal_angle))
        
        # Sample 10 LiDAR points (every 36 degrees)
        lidar_samples = self.lidar_data[::36][:10]
        if len(lidar_samples) < 10:
            lidar_samples = np.pad(lidar_samples, (0, 10 - len(lidar_samples)), constant_values=3.5)
        
        obs = np.concatenate([[goal_dist, goal_angle], lidar_samples])
        return obs.astype(np.float32)
    
    def control_loop(self):
        """Main control loop - executes TD3 policy."""
        if not self.active:
            return
        
        # Check if goal reached
        dist_to_goal = np.linalg.norm(self.goal - self.position)
        if dist_to_goal < 0.15:
            if not self.goal_reached:
                self.get_logger().info(f"🎯 GOAL REACHED! Distance: {dist_to_goal:.3f}m")
                self.goal_reached = True
                self.stop_robot()
            return
        
        # Get observation
        obs = self.get_observation()
        
        # Predict action using TD3
        action, _ = self.model.predict(obs, deterministic=True)
        
        # Publish velocity command
        cmd = Twist()
        cmd.linear.x = float(action[0])
        cmd.angular.z = float(action[1])
        self.cmd_pub.publish(cmd)
    
    def start_navigation(self):
        """Start navigation."""
        self.active = True
        self.goal_reached = False
        self.get_logger().info("🚀 Starting navigation...")
    
    def stop_navigation(self):
        """Stop navigation."""
        self.active = False
        self.stop_robot()
        self.get_logger().info("⏸  Navigation stopped")
    
    def stop_robot(self):
        """Send zero velocity command."""
        cmd = Twist()
        cmd.linear.x = 0.0
        cmd.angular.z = 0.0
        self.cmd_pub.publish(cmd)
    
    def reset_state(self):
        """Reset navigation state."""
        self.goal_reached = False
        self.active = False
        self.stop_robot()


def main(args=None):
    rclpy.init(args=args)
    
    # Default model path
    model_path = "/home/pes2ug23cs442/rv-daff-nshell/models/td3_turtlebot3_goal_nav.zip"
    
    # Check if model exists
    if not os.path.exists(model_path):
        print("\n" + "="*70)
        print("  ⚠️  TD3 MODEL NOT FOUND")
        print("="*70)
        print(f"\nExpected model at: {model_path}")
        print("\nPlease train the model first:")
        print("  cd ~/rv-daff-nshell")
        print("  source venv/bin/activate")
        print("  python3 scripts/td3_fast_train.py --timesteps 50000")
        print("\nThis will take ~15 minutes.")
        print("="*70 + "\n")
        return
    
    try:
        node = TD3AgentNode(model_path=model_path, goal_position=(5.0, 0.0))
        node.start_navigation()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if 'node' in locals():
            node.stop_navigation()
            node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
