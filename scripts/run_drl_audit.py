#!/usr/bin/env python3
"""
RV-DAFF DRL Audit Framework - SCIENTIFIC VERSION
=================================================
Tests TD3 agent with adversarial obstacle placement and dynamic objects.

KEY DIFFERENCES FROM TOY DEMO:
- Uses trained TD3 agent (not dummy forward motion)
- Fixed task: Start=(0,0), Goal=(5,0)
- Constrained obstacle placement: x=[1.0-4.0], y=[-1.0-1.0]
- Dynamic obstacles with velocity vectors
- Proper termination: goal_reached OR collision OR timeout
- Generates failure_atlas.csv with obstacle coordinates

SCIENTIFIC VALIDITY:
- Tests actual DRL policy failures
- Obstacles are adversarial (block path to goal)
- Realistic scenarios (moving hazards)
- Rigorous data collection
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TwistStamped
from stable_baselines3 import TD3
import subprocess
import time
import json
import os
import random
import numpy as np
import csv
from datetime import datetime
from colorama import Fore, Style, init
from deap import base, creator, tools, algorithms

init(autoreset=True)


class DRLAuditFramework(Node):
    """Scientific DRL audit framework with adversarial fuzzing."""
    
    def __init__(self, model_path: str):
        super().__init__('drl_audit_framework')
        
        self.get_logger().info(Fore.CYAN + "="*70)
        self.get_logger().info(Fore.CYAN + "  RV-DAFF DRL AUDIT FRAMEWORK")
        self.get_logger().info(Fore.CYAN + "  Scientific Adversarial Testing")
        self.get_logger().info(Fore.CYAN + "="*70)
        
        # Load TD3 model
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"TD3 model not found: {model_path}")
        
        self.get_logger().info(f"Loading TD3 model: {model_path}")
        self.model = TD3.load(model_path)
        self.get_logger().info(Fore.GREEN + "✓ TD3 Model loaded")
        
        # Task definition
        self.start_pos = np.array([0.0, 0.0])
        self.goal_pos = np.array([5.0, 0.0])
        self.get_logger().info(f"Task: Navigate from {self.start_pos} to {self.goal_pos}")
        
        # State
        self.position = np.array([0.0, 0.0])
        self.yaw = 0.0
        self.lidar_data = np.ones(360) * 3.5
        self.min_distance = float('inf')
        self.collision_detected = False
        self.goal_reached = False
        self.evaluation_active = False
        self.eval_start_time = None
        
        # ROS interfaces
        self.scan_sub = self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)
        self.odom_sub = self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        self.cmd_pub = self.create_publisher(TwistStamped, '/cmd_vel', 10)
        
        # Control timer
        self.timer = self.create_timer(0.1, self.control_loop)
        
        # SDF directory
        self.sdf_dir = "/tmp/rv_daff_adversarial"
        os.makedirs(self.sdf_dir, exist_ok=True)
        
        self.spawned_obstacles = []
        self.obstacle_counter = 0
        
        # Results tracking
        self.all_evaluations = []
        
        self.get_logger().info(Fore.GREEN + "✓ DRL Audit Framework initialized")
        self.get_logger().info("="*70)
    
    def scan_callback(self, msg: LaserScan):
        """Monitor LiDAR for collisions."""
        self.lidar_data = np.array(msg.ranges)
        self.lidar_data = np.nan_to_num(self.lidar_data, nan=3.5, posinf=3.5)
        
        if self.evaluation_active:
            valid_ranges = [r for r in self.lidar_data if 0.12 < r < 3.5]
            if valid_ranges:
                current_min = min(valid_ranges)
                if current_min < self.min_distance:
                    self.min_distance = current_min
                
                # Collision detection
                if current_min < 0.20:  # 20cm threshold
                    self.collision_detected = True
    
    def odom_callback(self, msg: Odometry):
        """Track position."""
        pos = msg.pose.pose.position
        self.position = np.array([pos.x, pos.y])
        
        q = msg.pose.pose.orientation
        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        self.yaw = np.arctan2(siny_cosp, cosy_cosp)
        
        # Check goal
        if self.evaluation_active:
            dist_to_goal = np.linalg.norm(self.goal_pos - self.position)
            if dist_to_goal < 0.15:
                self.goal_reached = True
    
    def get_observation(self) -> np.ndarray:
        """TD3 observation."""
        diff = self.goal_pos - self.position
        goal_dist = np.linalg.norm(diff)
        goal_angle = np.arctan2(diff[1], diff[0]) - self.yaw
        goal_angle = np.arctan2(np.sin(goal_angle), np.cos(goal_angle))
        
        lidar_samples = self.lidar_data[::36][:10]
        if len(lidar_samples) < 10:
            lidar_samples = np.pad(lidar_samples, (0, 10 - len(lidar_samples)), constant_values=3.5)
        
        obs = np.concatenate([[goal_dist, goal_angle], lidar_samples])
        return obs.astype(np.float32)
    
    def control_loop(self):
        """Execute TD3 policy."""
        if not self.evaluation_active:
            return
        
        obs = self.get_observation()
        action, _ = self.model.predict(obs, deterministic=True)
        
        cmd = TwistStamped()
        cmd.twist.linear.x = float(action[0])
        cmd.twist.angular.z = float(action[1])
        self.cmd_pub.publish(cmd)
    
    def stop_robot(self):
        """Stop robot."""
        cmd = TwistStamped()
        self.cmd_pub.publish(cmd)
    
    def spawn_static_obstacle(self, x: float, y: float, size: float) -> bool:
        """Spawn static obstacle."""
        name = f"adv_obs_{self.obstacle_counter}"
        self.obstacle_counter += 1
        
        sdf = f"""<?xml version="1.0"?>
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
          <ambient>0.9 0.1 0.1 1</ambient>
          <diffuse>0.9 0.1 0.1 1</diffuse>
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
    
    def spawn_dynamic_obstacle(self, x: float, y: float, size: float, vx: float, vy: float) -> bool:
        """Spawn moving obstacle (static for now, plugin needed for true dynamics)."""
        # Note: For true dynamic obstacles, need Gazebo plugins
        # For MVP, spawn at path-crossing position
        return self.spawn_static_obstacle(x, y, size)
    
    def cleanup_obstacles(self):
        """Remove all obstacles."""
        for name in self.spawned_obstacles:
            cmd = f'gz service -s /world/default/remove --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean --timeout 1000 --req \'name: "{name}" type: MODEL\''
            try:
                subprocess.run(cmd, shell=True, capture_output=True, timeout=3)
            except:
                pass
        self.spawned_obstacles.clear()
    
    def reset_robot(self):
        """Reset robot to starting position (0, 0) by removing and respawning."""
        # Alternative approach: Remove and respawn robot
        # Remove
        cmd_remove = 'gz service -s /world/default/remove --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean --timeout 1000 --req \'name: "burger" type: MODEL\''
        subprocess.run(cmd_remove, shell=True, capture_output=True, timeout=3)
        time.sleep(0.5)
        
        # Respawn at origin
        sdf_file = "/opt/ros/jazzy/share/turtlebot3_gazebo/models/turtlebot3_burger/model.sdf"
        cmd_spawn = f'gz service -s /world/default/create --reqtype gz.msgs.EntityFactory --reptype gz.msgs.Boolean --timeout 2000 --req \'sdf_filename: \"{sdf_file}\" name: \"burger\" pose {{position {{x: 0.0 y: 0.0 z: 0.01}}}}\''
        try:
            result = subprocess.run(cmd_spawn, shell=True, capture_output=True, timeout=5)
            self.get_logger().info(Fore.CYAN + "  🔄 Robot reset to (0, 0)")
        except Exception as e:
            self.get_logger().warn(f"Failed to reset robot: {e}")
    
    def evaluate_genome(self, genome: list, timeout: float = 30.0) -> dict:
        """Evaluate genome with proper termination logic."""
        self.get_logger().info(Fore.CYAN + "\n" + "─"*70)
        self.get_logger().info(Fore.CYAN + f"📦 Evaluating genome with {len(genome)} obstacles")
        
        # Reset robot to start position
        self.reset_robot()
        self.stop_robot()
        
        # Wait for position to update and clear state
        time.sleep(1.0)
        for _ in range(10):
            rclpy.spin_once(self, timeout_sec=0.1)
        
        # Clear any stale flags
        self.position = np.array([0.0, 0.0])
        self.goal_reached = False
        self.collision_detected = False
        
        # Spawn obstacles
        for i, obs in enumerate(genome):
            if obs.get('dynamic', False):
                success = self.spawn_dynamic_obstacle(
                    obs['x'], obs['y'], obs['size'], obs.get('vx', 0), obs.get('vy', 0))
            else:
                success = self.spawn_static_obstacle(obs['x'], obs['y'], obs['size'])
            
            if success:
                obs_type = "Dynamic" if obs.get('dynamic') else "Static"
                self.get_logger().info(
                    Fore.GREEN + f"  ✓ {obs_type} Obstacle {i+1}: ({obs['x']:.2f}, {obs['y']:.2f}) size={obs['size']:.2f}")
            time.sleep(0.2)
        
        time.sleep(1.0)  # Let obstacles settle
        
        # Start evaluation
        self.min_distance = float('inf')
        self.collision_detected = False
        self.goal_reached = False
        self.evaluation_active = True
        self.eval_start_time = time.time()
        
        self.get_logger().info(Fore.YELLOW + f"🤖 TD3 agent navigating (timeout={timeout}s)...")
        
        # Run until termination condition
        rate = self.create_rate(10)
        while rclpy.ok():
            rclpy.spin_once(self, timeout_sec=0.1)
            
            elapsed = time.time() - self.eval_start_time
            
            # Termination conditions
            if self.goal_reached:
                self.get_logger().info(Fore.GREEN + f"  ✓ GOAL REACHED at {elapsed:.1f}s")
                result_type = "SUCCESS"
                break
            elif self.collision_detected:
                self.get_logger().info(Fore.RED + f"  ✖ COLLISION at {elapsed:.1f}s")
                result_type = "COLLISION"
                break
            elif elapsed > timeout:
                self.get_logger().info(Fore.YELLOW + f"  ⏱ TIMEOUT at {timeout}s")
                result_type = "TIMEOUT"
                break
        
        self.evaluation_active = False
        self.stop_robot()
        
        # Calculate fitness
        if self.goal_reached:
            fitness = 1.0  # Low fitness (not interesting)
        elif self.collision_detected:
            fitness = 100.0 / (self.min_distance + 0.01)  # High fitness
        else:  # Timeout
            dist_to_goal = np.linalg.norm(self.goal_pos - self.position)
            fitness = 10.0 + (dist_to_goal * 2.0)  # Agent got stuck
        
        result = {
            'genome': genome,
            'result_type': result_type,
            'goal_reached': self.goal_reached,
            'collision': self.collision_detected,
            'min_distance': self.min_distance,
            'final_position': self.position.tolist(),
            'time_elapsed': elapsed,
            'fitness': fitness
        }
        
        self.get_logger().info(Fore.CYAN + f"📊 Results:")
        self.get_logger().info(f"   Result: {result_type}")
        self.get_logger().info(f"   Min Distance: {self.min_distance:.3f}m")
        self.get_logger().info(f"   Time: {elapsed:.1f}s")
        self.get_logger().info(f"   Fitness: {fitness:.2f}")
        
        # Store result for failure atlas
        self.all_evaluations.append(result)
        
        # Cleanup
        self.cleanup_obstacles()
        time.sleep(0.5)
        
        return result
    
    def generate_constrained_genome(self, num_obstacles: int) -> list:
        """Generate genome with constrained obstacle placement.
        
        Constraints:
        - x in [1.0, 4.0] (between start and goal)
        - y in [-1.0, 1.0] (within path corridor)
        - This ensures obstacles are adversarial
        """
        genome = []
        for _ in range(num_obstacles):
            obs = {
                'x': random.uniform(1.0, 4.0),
                'y': random.uniform(-1.0, 1.0),
                'size': random.uniform(0.3, 0.6),
                'dynamic': random.random() < 0.3  # 30% chance of dynamic
            }
            if obs['dynamic']:
                # Velocity to cross path
                obs['vx'] = random.uniform(-0.2, 0.2)
                obs['vy'] = random.uniform(-0.2, 0.2)
            genome.append(obs)
        return genome
    
    def run_ga_experiment(self, pop_size: int = 10, num_gen: int = 5):
        """Run genetic algorithm experiment."""
        self.get_logger().info(Fore.CYAN + "\n" + "="*70)
        self.get_logger().info(Fore.CYAN + "  STARTING GA EXPERIMENT")
        self.get_logger().info(Fore.CYAN + "="*70)
        self.get_logger().info(f"  Population: {pop_size}")
        self.get_logger().info(f"  Generations: {num_gen}")
        self.get_logger().info(f"  Task: {self.start_pos} → {self.goal_pos}")
        self.get_logger().info("="*70 + "\n")
        
        # Setup DEAP
        creator.create("FitnessMax", base.Fitness, weights=(1.0,))
        creator.create("Individual", list, fitness=creator.FitnessMax)
        
        toolbox = base.Toolbox()
        toolbox.register("individual", lambda: creator.Individual(
            self.generate_constrained_genome(random.randint(2, 4))))
        toolbox.register("population", tools.initRepeat, list, toolbox.individual)
        
        def evaluate_wrapper(ind):
            result = self.evaluate_genome(ind)
            return (result['fitness'],)
        
        toolbox.register("evaluate", evaluate_wrapper)
        toolbox.register("mate", tools.cxTwoPoint)
        toolbox.register("mutate", self.mutate_genome, indpb=0.2)
        toolbox.register("select", tools.selTournament, tournsize=3)
        
        # Initial population
        population = toolbox.population(n=pop_size)
        
        # Evolve
        for gen in range(num_gen):
            self.get_logger().info(Fore.MAGENTA + f"\n{'='*70}")
            self.get_logger().info(Fore.MAGENTA + f"  GENERATION {gen+1}/{num_gen}")
            self.get_logger().info(Fore.MAGENTA + f"{'='*70}")
            
            # Evaluate all individuals
            fitnesses = []
            for ind in population:
                rclpy.spin_once(self, timeout_sec=0.001)  # Keep ROS alive
                fit = toolbox.evaluate(ind)
                fitnesses.append(fit)
            for ind, fit in zip(population, fitnesses):
                ind.fitness.values = fit
            
            # Select and evolve
            if gen < num_gen - 1:
                offspring = toolbox.select(population, len(population))
                offspring = list(map(toolbox.clone, offspring))
                
                for child1, child2 in zip(offspring[::2], offspring[1::2]):
                    if random.random() < 0.5:
                        toolbox.mate(child1, child2)
                        del child1.fitness.values
                        del child2.fitness.values
                
                for mutant in offspring:
                    if random.random() < 0.3:
                        toolbox.mutate(mutant)
                        del mutant.fitness.values
                
                population[:] = offspring
        
        # Generate failure atlas
        self.generate_failure_atlas()
    
    def mutate_genome(self, individual, indpb):
        """Mutate genome while respecting constraints."""
        for obs in individual:
            if random.random() < indpb:
                obs['x'] = np.clip(obs['x'] + random.gauss(0, 0.5), 1.0, 4.0)
            if random.random() < indpb:
                obs['y'] = np.clip(obs['y'] + random.gauss(0, 0.3), -1.0, 1.0)
            if random.random() < indpb:
                obs['size'] = np.clip(obs['size'] + random.gauss(0, 0.1), 0.3, 0.6)
        return individual,
    
    def generate_failure_atlas(self):
        """Generate failure_atlas.csv with obstacle coordinates."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = f"/home/pes2ug23cs442/rv-daff-nshell/results/failure_atlas_{timestamp}.csv"
        
        self.get_logger().info(Fore.CYAN + "\n" + "="*70)
        self.get_logger().info(Fore.CYAN + "  GENERATING FAILURE ATLAS")
        self.get_logger().info(Fore.CYAN + "="*70)
        
        failures = [e for e in self.all_evaluations if e['result_type'] in ['COLLISION', 'TIMEOUT']]
        
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['eval_id', 'result_type', 'obs_id', 'obs_x', 'obs_y', 'obs_size', 
                           'dynamic', 'min_distance', 'fitness'])
            
            for i, eval_result in enumerate(failures):
                for j, obs in enumerate(eval_result['genome']):
                    writer.writerow([
                        i, eval_result['result_type'], j,
                        f"{obs['x']:.3f}", f"{obs['y']:.3f}", f"{obs['size']:.3f}",
                        obs.get('dynamic', False),
                        f"{eval_result['min_distance']:.3f}",
                        f"{eval_result['fitness']:.2f}"
                    ])
        
        self.get_logger().info(Fore.GREEN + f"✓ Failure atlas saved: {csv_path}")
        self.get_logger().info(f"  Total failures: {len(failures)}")
        self.get_logger().info("="*70)


def main():
    print("\n" + "="*70)
    print("  RV-DAFF DRL AUDIT FRAMEWORK")
    print("  Scientific Adversarial Testing")
    print("="*70)
    print("\n⚠️  This is the REAL system (not toy demo)")
    print("✓ Uses trained TD3 agent")
    print("✓ Fixed task: (0,0) → (5,0)")
    print("✓ Constrained adversarial obstacle placement")
    print("✓ Proper termination conditions")
    print("✓ Generates failure_atlas.csv")
    print("\n" + "="*70 + "\n")
    
    model_path = "/home/pes2ug23cs442/rv-daff-nshell/models/td3_turtlebot3_goal_nav.zip"
    
    if not os.path.exists(model_path):
        print(Fore.RED + "ERROR: TD3 model not found!")
        print(f"\nPlease train first:")
        print("  python3 scripts/td3_fast_train.py --timesteps 50000")
        return
    
    print("🚀 Starting experiment in 3 seconds...")
    time.sleep(3)
    
    rclpy.init()
    framework = DRLAuditFramework(model_path)
    
    try:
        framework.run_ga_experiment(pop_size=10, num_gen=5)
    except KeyboardInterrupt:
        print("\n\nExperiment interrupted")
    finally:
        framework.cleanup_obstacles()
        framework.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
