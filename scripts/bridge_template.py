"""
RV-DAFF Bridge Script: Simulation Orchestrator
===============================================
This module provides the interface between the Genetic Algorithm Fuzzer
and the Gazebo simulation environment.

Responsibilities:
- Parse genome from fuzzer
- Generate SDF/world files dynamically
- Spawn/delete obstacles programmatically
- Manage simulation lifecycle (reset, step, terminate)
- Synchronize with ROS 2 clock for deterministic evaluation
"""

import rclpy
from rclpy.node import Node
from gazebo_msgs.srv import SpawnEntity, DeleteEntity, GetEntityState
from std_srvs.srv import Empty
from geometry_msgs.msg import Pose, Point, Quaternion
import xml.etree.ElementTree as ET
import numpy as np
import time
from typing import Dict, List, Tuple, Optional


class GazeboBridge(Node):
    """
    The Bridge between the Fuzzer and Gazebo Simulation.
    
    Genome Format: [obstacle_positions, obstacle_velocities, friction, noise]
    """
    
    def __init__(self):
        super().__init__('rv_daff_bridge')
        
        # Service clients for Gazebo control
        self.spawn_entity_client = self.create_client(SpawnEntity, '/spawn_entity')
        self.delete_entity_client = self.create_client(DeleteEntity, '/delete_entity')
        self.reset_simulation_client = self.create_client(Empty, '/reset_simulation')
        self.pause_physics_client = self.create_client(Empty, '/pause_physics')
        self.unpause_physics_client = self.create_client(Empty, '/unpause_physics')
        
        # Wait for services to become available
        self.get_logger().info("Waiting for Gazebo services...")
        self._wait_for_services()
        self.get_logger().info("✅ Bridge initialized and connected to Gazebo")
        
        # Track spawned obstacles
        self.spawned_obstacles: List[str] = []
        self.current_genome_id = 0
        
    def _wait_for_services(self, timeout_sec=10.0):
        """Wait for all required Gazebo services to be available."""
        services = [
            (self.spawn_entity_client, '/spawn_entity'),
            (self.delete_entity_client, '/delete_entity'),
            (self.reset_simulation_client, '/reset_simulation'),
        ]
        
        for client, name in services:
            if not client.wait_for_service(timeout_sec=timeout_sec):
                self.get_logger().error(f"Service {name} not available!")
                raise RuntimeError(f"Gazebo service {name} unavailable")
    
    def parse_genome(self, genome: List[float]) -> Dict:
        """
        Parse a flat genome array into structured parameters.
        
        Genome structure (example with 2 obstacles):
        [x1, y1, vx1, vy1, x2, y2, vx2, vy2, friction, noise_sigma]
        
        Args:
            genome: Flat list of genome parameters
            
        Returns:
            Dictionary with parsed parameters
        """
        # Assuming 2 obstacles for MVP
        n_obstacles = 2
        params_per_obstacle = 4  # x, y, vx, vy
        
        params = {
            'obstacles': [],
            'friction': genome[-2] if len(genome) >= 2 else 0.5,
            'lidar_noise': genome[-1] if len(genome) >= 1 else 0.01
        }
        
        for i in range(n_obstacles):
            start_idx = i * params_per_obstacle
            if start_idx + params_per_obstacle <= len(genome) - 2:
                params['obstacles'].append({
                    'x': genome[start_idx],
                    'y': genome[start_idx + 1],
                    'vx': genome[start_idx + 2],
                    'vy': genome[start_idx + 3],
                })
        
        return params
    
    def generate_box_sdf(self, name: str, x: float, y: float, z: float = 0.5,
                         size: Tuple[float, float, float] = (0.5, 0.5, 1.0)) -> str:
        """
        Generate SDF XML for a simple box obstacle.
        
        Args:
            name: Unique identifier for the obstacle
            x, y, z: Position coordinates
            size: Box dimensions (width, depth, height)
            
        Returns:
            SDF XML string
        """
        sdf_template = f"""<?xml version="1.0" ?>
<sdf version="1.6">
  <model name="{name}">
    <static>true</static>
    <link name="link">
      <pose>{x} {y} {z} 0 0 0</pose>
      <collision name="collision">
        <geometry>
          <box>
            <size>{size[0]} {size[1]} {size[2]}</size>
          </box>
        </geometry>
        <surface>
          <friction>
            <ode>
              <mu>0.8</mu>
              <mu2>0.8</mu2>
            </ode>
          </friction>
        </surface>
      </collision>
      <visual name="visual">
        <geometry>
          <box>
            <size>{size[0]} {size[1]} {size[2]}</size>
          </box>
        </geometry>
        <material>
          <ambient>0.8 0.2 0.2 1</ambient>
          <diffuse>0.8 0.2 0.2 1</diffuse>
        </material>
      </visual>
    </link>
  </model>
</sdf>"""
        return sdf_template
    
    def spawn_obstacle(self, name: str, x: float, y: float, z: float = 0.5) -> bool:
        """
        Spawn a box obstacle at the specified position.
        
        Args:
            name: Unique identifier for the obstacle
            x, y, z: Position coordinates
            
        Returns:
            True if successful, False otherwise
        """
        request = SpawnEntity.Request()
        request.name = name
        request.xml = self.generate_box_sdf(name, x, y, z)
        request.robot_namespace = ""
        request.initial_pose = Pose()
        request.reference_frame = "world"
        
        try:
            future = self.spawn_entity_client.call_async(request)
            rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
            
            if future.result() is not None:
                if future.result().success:
                    self.spawned_obstacles.append(name)
                    self.get_logger().info(f"✅ Spawned obstacle '{name}' at ({x:.2f}, {y:.2f})")
                    return True
                else:
                    self.get_logger().error(f"❌ Failed to spawn '{name}': {future.result().status_message}")
                    return False
            else:
                self.get_logger().error(f"❌ Spawn service call failed for '{name}'")
                return False
                
        except Exception as e:
            self.get_logger().error(f"❌ Exception during spawn: {e}")
            return False
    
    def delete_obstacle(self, name: str) -> bool:
        """
        Delete an obstacle from the simulation.
        
        Args:
            name: Identifier of the obstacle to delete
            
        Returns:
            True if successful, False otherwise
        """
        request = DeleteEntity.Request()
        request.name = name
        
        try:
            future = self.delete_entity_client.call_async(request)
            rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
            
            if future.result() is not None and future.result().success:
                if name in self.spawned_obstacles:
                    self.spawned_obstacles.remove(name)
                self.get_logger().info(f"🗑️  Deleted obstacle '{name}'")
                return True
            else:
                self.get_logger().warn(f"⚠️  Could not delete '{name}'")
                return False
                
        except Exception as e:
            self.get_logger().error(f"❌ Exception during delete: {e}")
            return False
    
    def cleanup_all_obstacles(self):
        """Remove all spawned obstacles from the simulation."""
        self.get_logger().info(f"Cleaning up {len(self.spawned_obstacles)} obstacles...")
        for obstacle_name in self.spawned_obstacles[:]:
            self.delete_obstacle(obstacle_name)
    
    def reset_simulation(self) -> bool:
        """
        Reset the Gazebo simulation to initial state.
        
        Returns:
            True if successful, False otherwise
        """
        request = Empty.Request()
        
        try:
            future = self.reset_simulation_client.call_async(request)
            rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
            self.get_logger().info("🔄 Simulation reset")
            return True
        except Exception as e:
            self.get_logger().error(f"❌ Reset failed: {e}")
            return False
    
    def execute_genome(self, genome: List[float]) -> Dict:
        """
        Execute a complete evaluation cycle for a given genome.
        
        Workflow:
        1. Parse genome parameters
        2. Clean up previous obstacles
        3. Spawn new obstacles
        4. Unpause simulation
        5. Wait for evaluation period
        6. Collect results
        
        Args:
            genome: Flat genome array
            
        Returns:
            Dictionary with evaluation results
        """
        self.current_genome_id += 1
        self.get_logger().info(f"\n{'='*60}")
        self.get_logger().info(f"Evaluating Genome #{self.current_genome_id}")
        self.get_logger().info(f"{'='*60}")
        
        # Parse genome
        params = self.parse_genome(genome)
        self.get_logger().info(f"Parsed parameters: {params}")
        
        # Cleanup previous obstacles
        self.cleanup_all_obstacles()
        time.sleep(0.5)
        
        # Spawn new obstacles
        for i, obs in enumerate(params['obstacles']):
            obstacle_name = f"adversarial_box_{self.current_genome_id}_{i}"
            self.spawn_obstacle(obstacle_name, obs['x'], obs['y'])
        
        # Simulation will be evaluated by external monitor
        # Return configuration for logging
        return {
            'genome_id': self.current_genome_id,
            'params': params,
            'obstacles_spawned': len(self.spawned_obstacles),
            'timestamp': time.time()
        }


def test_bridge_basic():
    """Test basic bridge functionality with a simple obstacle."""
    rclpy.init()
    bridge = GazeboBridge()
    
    try:
        # Test 1: Spawn a single obstacle
        bridge.get_logger().info("\n--- Test 1: Spawn obstacle ---")
        success = bridge.spawn_obstacle("test_box_1", 2.0, 1.0, 0.5)
        
        if success:
            bridge.get_logger().info("✅ Test passed: Obstacle spawned")
            time.sleep(2)
            
            # Test 2: Delete the obstacle
            bridge.get_logger().info("\n--- Test 2: Delete obstacle ---")
            success = bridge.delete_obstacle("test_box_1")
            
            if success:
                bridge.get_logger().info("✅ Test passed: Obstacle deleted")
            
        # Test 3: Execute a genome
        bridge.get_logger().info("\n--- Test 3: Execute genome ---")
        test_genome = [1.5, 0.5, 0.0, 0.0,  # Obstacle 1: x, y, vx, vy
                       -1.0, 1.5, 0.0, 0.0,  # Obstacle 2: x, y, vx, vy
                       0.5,  # friction
                       0.01]  # lidar noise
        
        result = bridge.execute_genome(test_genome)
        bridge.get_logger().info(f"Genome execution result: {result}")
        
        time.sleep(3)
        bridge.cleanup_all_obstacles()
        
    finally:
        bridge.destroy_node()
        rclpy.shutdown()


def main():
    """Main entry point for the bridge node."""
    rclpy.init()
    bridge = GazeboBridge()
    
    try:
        bridge.get_logger().info("🚀 RV-DAFF Bridge Node is running...")
        bridge.get_logger().info("Waiting for genome inputs from fuzzer...")
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        bridge.get_logger().info("\n🛑 Shutting down bridge...")
    finally:
        bridge.cleanup_all_obstacles()
        bridge.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    # Run test mode by default
    # Change to main() for production use
    test_bridge_basic()
    # main()
