"""
RV-DAFF Monitor Node: LTL Runtime Verification
==============================================
Monitors safety properties: G(dist > 0.25m) ∧ F(dist_to_goal < 0.1m)
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from std_msgs.msg import Bool, Float32
import numpy as np
import math


class RVDAFFMonitor(Node):
    """LTL-based runtime monitor for safety verification."""
    
    def __init__(self):
        super().__init__('rv_daff_monitor')
        
        self.get_logger().info("Initializing RV-DAFF Monitor Node...")
        
        # Subscribers
        self.scan_sub = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )
        
        self.odom_sub = self.create_subscription(
            Odometry,
            '/odom',
            self.odom_callback,
            10
        )
        
        # Publishers
        self.violation_pub = self.create_publisher(Bool, '/safety_violation', 10)
        self.min_distance_pub = self.create_publisher(Float32, '/min_distance', 10)
        self.goal_reached_pub = self.create_publisher(Bool, '/goal_reached', 10)
        
        # State variables
        self.min_obstacle_distance = float('inf')
        self.current_position = np.array([0.0, 0.0])
        self.goal_position = np.array([3.0, 3.0])  # Default goal
        
        # Safety thresholds
        self.SAFETY_DISTANCE = 0.25  # meters
        self.GOAL_THRESHOLD = 0.1  # meters
        
        # Monitoring state
        self.safety_violated = False
        self.goal_reached = False
        self.min_distance_recorded = float('inf')
        
        # Timer for periodic monitoring
        self.timer = self.create_timer(0.1, self.monitor_callback)
        
        self.get_logger().info("Monitor Node Ready")
        self.get_logger().info(f"Safety Distance Threshold: {self.SAFETY_DISTANCE}m")
        self.get_logger().info(f"Goal Distance Threshold: {self.GOAL_THRESHOLD}m")
    
    def scan_callback(self, msg: LaserScan):
        """Process LiDAR scan data."""
        # Filter out invalid readings
        ranges = [r for r in msg.ranges if not math.isnan(r) and not math.isinf(r)]
        
        if ranges:
            self.min_obstacle_distance = min(ranges)
            
            # Update minimum distance recorded
            if self.min_obstacle_distance < self.min_distance_recorded:
                self.min_distance_recorded = self.min_obstacle_distance
            
            # Check safety property: G(dist > 0.25m)
            if self.min_obstacle_distance < self.SAFETY_DISTANCE:
                if not self.safety_violated:
                    self.safety_violated = True
                    self.get_logger().warn(
                        f"SAFETY VIOLATION: min_distance = {self.min_obstacle_distance:.3f}m"
                    )
    
    def odom_callback(self, msg: Odometry):
        """Process odometry data."""
        self.current_position[0] = msg.pose.pose.position.x
        self.current_position[1] = msg.pose.pose.position.y
        
        # Check liveness property: F(dist_to_goal < 0.1m)
        distance_to_goal = np.linalg.norm(self.goal_position - self.current_position)
        
        if distance_to_goal < self.GOAL_THRESHOLD and not self.goal_reached:
            self.goal_reached = True
            self.get_logger().info(f"GOAL REACHED: distance = {distance_to_goal:.3f}m")
    
    def monitor_callback(self):
        """Periodic monitoring and publishing."""
        # Publish monitoring results
        violation_msg = Bool()
        violation_msg.data = self.safety_violated
        self.violation_pub.publish(violation_msg)
        
        min_dist_msg = Float32()
        min_dist_msg.data = self.min_obstacle_distance
        self.min_distance_pub.publish(min_dist_msg)
        
        goal_msg = Bool()
        goal_msg.data = self.goal_reached
        self.goal_reached_pub.publish(goal_msg)
    
    def reset_monitoring(self):
        """Reset monitoring state for new evaluation."""
        self.safety_violated = False
        self.goal_reached = False
        self.min_distance_recorded = float('inf')
        self.min_obstacle_distance = float('inf')
        self.get_logger().info("Monitor state reset")
    
    def get_fitness_value(self) -> float:
        """
        Calculate fitness for GA (higher = more adversarial).
        
        Fitness = 1 / (min_distance + epsilon)
        High fitness means the agent got close to obstacles (what we want to find).
        """
        epsilon = 0.01
        fitness = 1.0 / (self.min_distance_recorded + epsilon)
        
        # Bonus for causing collision
        if self.safety_violated:
            fitness *= 2.0
        
        # Penalty if goal was reached (we want failure scenarios)
        if self.goal_reached:
            fitness *= 0.5
        
        return fitness


def main(args=None):
    rclpy.init(args=args)
    monitor = RVDAFFMonitor()
    
    try:
        rclpy.spin(monitor)
    except KeyboardInterrupt:
        monitor.get_logger().info("Shutting down...")
    finally:
        monitor.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
