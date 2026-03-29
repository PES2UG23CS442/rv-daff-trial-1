#!/usr/bin/env python3
"""
Quick Integration Test for RV-DAFF System
Tests: Gazebo running → Topics available → Monitor receiving data
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
import sys
import time


class IntegrationTester(Node):
    def __init__(self):
        super().__init__('integration_tester')
        self.scan_received = False
        self.odom_received = False
        
        # Subscribe to verify data flow
        self.scan_sub = self.create_subscription(
            LaserScan, '/scan', self.scan_callback, 10)
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10)
        
        # Publisher to test cmd_vel
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        self.get_logger().info("🔍 Integration Tester Started")
    
    def scan_callback(self, msg):
        if not self.scan_received:
            self.get_logger().info(f"✓ /scan received: {len(msg.ranges)} laser points")
            self.scan_received = True
    
    def odom_callback(self, msg):
        if not self.odom_received:
            pos = msg.pose.pose.position
            self.get_logger().info(f"✓ /odom received: pos=({pos.x:.2f}, {pos.y:.2f})")
            self.odom_received = True
    
    def test_command_publish(self):
        """Test publishing movement commands"""
        cmd = Twist()
        cmd.linear.x = 0.1
        self.cmd_pub.publish(cmd)
        self.get_logger().info("✓ Published test command to /cmd_vel")
    
    def check_completion(self):
        if self.scan_received and self.odom_received:
            self.get_logger().info("\n" + "="*60)
            self.get_logger().info("✅ INTEGRATION TEST PASSED")
            self.get_logger().info("="*60)
            self.get_logger().info("✓ Gazebo is running")
            self.get_logger().info("✓ TurtleBot3 is spawned")
            self.get_logger().info("✓ Sensor data flowing")
            self.get_logger().info("✓ Ready for fuzzing experiments!")
            self.get_logger().info("="*60)
            return True
        return False


def main():
    rclpy.init()
    tester = IntegrationTester()
    
    print("\n" + "="*60)
    print("RV-DAFF INTEGRATION TEST")
    print("="*60)
    print("Testing: Gazebo + TurtleBot3 + ROS 2 Topics")
    print("="*60 + "\n")
    
    # Give it 10 seconds to receive data
    start_time = time.time()
    timeout = 10.0
    
    while rclpy.ok() and (time.time() - start_time) < timeout:
        rclpy.spin_once(tester, timeout_sec=0.1)
        
        if tester.check_completion():
            time.sleep(0.5)
            tester.test_command_publish()
            time.sleep(1)
            tester.destroy_node()
            rclpy.shutdown()
            return 0
    
    # Timeout
    tester.get_logger().error("\n❌ INTEGRATION TEST FAILED: Timeout")
    if not tester.scan_received:
        tester.get_logger().error("   - No /scan data received")
    if not tester.odom_received:
        tester.get_logger().error("   - No /odom data received")
    
    tester.destroy_node()
    rclpy.shutdown()
    return 1


if __name__ == '__main__':
    sys.exit(main())
