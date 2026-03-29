#!/usr/bin/env python3
"""
RV-DAFF Complete Pipeline Demo
===============================
Shows the full system running: Fuzzer → Bridge → Gazebo → Monitor → Feedback

This is a simplified version that demonstrates the complete integration.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
import subprocess
import time
import json
import os
import random
from colorama import Fore, Style, init

init(autoreset=True)


class SimplifiedRVDAFFPipeline(Node):
    """Complete RV-DAFF pipeline in one node for demonstration."""
    
    def __init__(self):
        super().__init__('rv_daff_pipeline_demo')
        
        self.get_logger().info(Fore.CYAN + "="*70)
        self.get_logger().info(Fore.CYAN + "  RV-DAFF COMPLETE PIPELINE DEMONSTRATION")
        self.get_logger().info(Fore.CYAN + "="*70)
        
        # Subscribers for monitoring
        self.scan_sub = self.create_subscription(
            LaserScan, '/scan', self.scan_callback, 10)
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10)
        
        # Publisher for robot control
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        # State
        self.current_min_distance = float('inf')
        self.robot_position = (0.0, 0.0)
        self.evaluation_start_time = None
        self.spawned_obstacles = []
        self.obstacle_counter = 0
        
        # SDF directory
        self.sdf_dir = "/tmp/rv_daff_demo"
        os.makedirs(self.sdf_dir, exist_ok=True)
        
        self.get_logger().info(Fore.GREEN + "✓ Pipeline node initialized")
        
    def scan_callback(self, msg: LaserScan):
        """Monitor LiDAR for safety violations."""
        valid_ranges = [r for r in msg.ranges if msg.range_min < r < msg.range_max]
        if valid_ranges:
            min_dist = min(valid_ranges)
            if min_dist < self.current_min_distance:
                self.current_min_distance = min_dist
    
    def odom_callback(self, msg: Odometry):
        """Track robot position."""
        pos = msg.pose.pose.position
        self.robot_position = (pos.x, pos.y)
    
    def spawn_obstacle(self, x: float, y: float, size: float) -> bool:
        """Spawn obstacle in Gazebo."""
        name = f"demo_obs_{self.obstacle_counter}"
        self.obstacle_counter += 1
        
        sdf = f"""<?xml version="1.0" ?>
<sdf version="1.8">
  <model name="{name}">
    <pose>{x} {y} {size/2} 0 0 0</pose>
    <static>true</static>
    <link name="link">
      <collision name="collision">
        <geometry><box><size>{size} {size} {size}</size></box></geometry>
      </collision>
      <visual name="visual">
        <geometry><box><size>{size} {size} {size}</size></box></geometry>
        <material>
          <ambient>0.8 0.2 0.2 1</ambient>
          <diffuse>0.8 0.2 0.2 1</diffuse>
        </material>
      </visual>
    </link>
  </model>
</sdf>"""
        
        sdf_path = os.path.join(self.sdf_dir, f"{name}.sdf")
        with open(sdf_path, 'w') as f:
            f.write(sdf)
        
        cmd = f'gz service -s /world/default/create --reqtype gz.msgs.EntityFactory --reptype gz.msgs.Boolean --timeout 1000 --req \'sdf_filename: "{sdf_path}"\''
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, timeout=3)
            if result.returncode == 0:
                self.spawned_obstacles.append(name)
                return True
        except:
            pass
        return False
    
    def delete_obstacle(self, name: str):
        """Delete obstacle from Gazebo."""
        cmd = f'gz service -s /world/default/remove --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean --timeout 1000 --req \'name: "{name}" type: MODEL\''
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=3)
        except:
            pass
    
    def cleanup_obstacles(self):
        """Remove all spawned obstacles."""
        for name in self.spawned_obstacles:
            self.delete_obstacle(name)
        self.spawned_obstacles.clear()
    
    def execute_simple_navigation(self, duration: float = 5.0):
        """Execute simple forward navigation."""
        self.get_logger().info(Fore.YELLOW + f"🤖 Executing navigation for {duration}s...")
        
        # Reset monitoring
        self.current_min_distance = float('inf')
        self.evaluation_start_time = time.time()
        
        # Simple forward command
        cmd = Twist()
        cmd.linear.x = 0.2  # Move forward slowly
        
        start = time.time()
        rate = self.create_rate(10)  # 10 Hz
        
        while (time.time() - start) < duration and rclpy.ok():
            self.cmd_pub.publish(cmd)
            rclpy.spin_once(self, timeout_sec=0.1)
        
        # Stop robot
        cmd.linear.x = 0.0
        self.cmd_pub.publish(cmd)
        
        return self.current_min_distance
    
    def evaluate_genome(self, genome: list) -> dict:
        """Evaluate a single genome (list of obstacles)."""
        self.get_logger().info(Fore.CYAN + "\n" + "─"*70)
        self.get_logger().info(Fore.CYAN + f"📦 Evaluating genome with {len(genome)} obstacles")
        
        # Spawn obstacles
        for i, obs in enumerate(genome):
            success = self.spawn_obstacle(obs['x'], obs['y'], obs['size'])
            if success:
                self.get_logger().info(
                    Fore.GREEN + f"  ✓ Obstacle {i+1}: ({obs['x']:.2f}, {obs['y']:.2f}) size={obs['size']:.2f}")
            time.sleep(0.3)  # Small delay between spawns
        
        # Wait for obstacles to settle
        time.sleep(1.0)
        
        # Execute navigation
        min_dist = self.execute_simple_navigation(duration=5.0)
        
        # Calculate fitness
        safety_threshold = 0.25
        if min_dist < safety_threshold:
            fitness = 10.0 / (min_dist + 0.01)  # High fitness for collisions
            result = Fore.RED + "COLLISION"
        elif min_dist < 0.5:
            fitness = 5.0 / (min_dist + 0.01)
            result = Fore.YELLOW + "NEAR-MISS"
        else:
            fitness = 1.0 / (min_dist + 0.01)
            result = Fore.GREEN + "SAFE"
        
        self.get_logger().info(Fore.CYAN + f"📊 Results:")
        self.get_logger().info(f"   Min Distance: {min_dist:.3f}m")
        self.get_logger().info(f"   Result: {result}{Style.RESET_ALL}")
        self.get_logger().info(f"   Fitness: {fitness:.2f}")
        
        # Cleanup
        self.cleanup_obstacles()
        time.sleep(0.5)
        
        return {
            'min_distance': min_dist,
            'fitness': fitness,
            'safe': min_dist >= safety_threshold
        }
    
    def run_demo_experiment(self, num_genomes: int = 3):
        """Run a demonstration fuzzing experiment."""
        self.get_logger().info(Fore.CYAN + "\n" + "="*70)
        self.get_logger().info(Fore.CYAN + "  STARTING DEMO EXPERIMENT")
        self.get_logger().info(Fore.CYAN + "="*70)
        self.get_logger().info(f"  Number of genomes: {num_genomes}")
        self.get_logger().info(f"  Safety threshold: 0.25m")
        self.get_logger().info("="*70 + "\n")
        
        results = []
        
        # Generate random genomes
        for i in range(num_genomes):
            self.get_logger().info(Fore.MAGENTA + f"\n{'='*70}")
            self.get_logger().info(Fore.MAGENTA + f"  GENOME {i+1}/{num_genomes}")
            self.get_logger().info(Fore.MAGENTA + f"{'='*70}")
            
            # Random genome: 2-3 obstacles
            num_obs = random.randint(2, 3)
            genome = []
            for _ in range(num_obs):
                genome.append({
                    'x': random.uniform(-2.0, 2.0),
                    'y': random.uniform(-2.0, 2.0),
                    'size': random.uniform(0.3, 0.7)
                })
            
            result = self.evaluate_genome(genome)
            results.append({'genome': genome, **result})
            
            time.sleep(1.0)  # Pause between evaluations
        
        # Summary
        self.get_logger().info(Fore.CYAN + "\n" + "="*70)
        self.get_logger().info(Fore.CYAN + "  EXPERIMENT COMPLETE")
        self.get_logger().info(Fore.CYAN + "="*70)
        
        safe_count = sum(1 for r in results if r['safe'])
        unsafe_count = len(results) - safe_count
        
        self.get_logger().info(f"  Total evaluations: {len(results)}")
        self.get_logger().info(Fore.GREEN + f"  Safe: {safe_count}")
        self.get_logger().info(Fore.RED + f"  Unsafe (violations): {unsafe_count}")
        
        if unsafe_count > 0:
            best_failure = max([r for r in results if not r['safe']], key=lambda x: x['fitness'])
            self.get_logger().info(Fore.YELLOW + f"\n  Best failure scenario:")
            self.get_logger().info(f"    Min distance: {best_failure['min_distance']:.3f}m")
            self.get_logger().info(f"    Fitness: {best_failure['fitness']:.2f}")
        
        self.get_logger().info("="*70)
        
        # Save results
        results_file = "/home/pes2ug23cs442/rv-daff-nshell/results/demo_results.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        self.get_logger().info(Fore.GREEN + f"\n✓ Results saved to: {results_file}")


def main():
    print("\n" + "="*70)
    print("  RV-DAFF COMPLETE SYSTEM DEMONSTRATION")
    print("="*70)
    print("\n📋 This demo shows:")
    print("  1. Fuzzer generates random obstacle configurations (genomes)")
    print("  2. Bridge spawns obstacles in Gazebo")
    print("  3. Robot navigates while being monitored")
    print("  4. Monitor measures minimum distance (safety metric)")
    print("  5. Fitness calculated based on LTL property violations")
    print("\n⏰ Each evaluation takes ~7 seconds")
    print("🎯 Goal: Find safety-critical failure scenarios\n")
    print("="*70 + "\n")
    
    input("Press ENTER to start the demonstration...")
    
    rclpy.init()
    pipeline = SimplifiedRVDAFFPipeline()
    
    try:
        # Wait for system to stabilize
        time.sleep(2.0)
        
        # Run demo with 3 genomes
        pipeline.run_demo_experiment(num_genomes=3)
        
        print("\n" + "="*70)
        print("  DEMO COMPLETE!")
        print("="*70)
        print("\n💡 The full system would run many more generations,")
        print("   evolving the population to find worst-case scenarios.")
        print("\n📊 Check results/demo_results.json for detailed output\n")
        
    except KeyboardInterrupt:
        print("\n\n⏸  Demo interrupted")
    finally:
        pipeline.cleanup_obstacles()
        pipeline.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
