"""
RV-DAFF Bridge Node: Simulation Orchestrator
============================================
Manages Gazebo simulation lifecycle and dynamic obstacle spawning.
"""

import rclpy
from rclpy.node import Node
from gazebo_msgs.srv import SpawnEntity, DeleteEntity
from std_srvs.srv import Empty
from geometry_msgs.msg import Pose
import time
from typing import List, Dict


class RVDAFFBridge(Node):
    """Bridge between GA Fuzzer and Gazebo simulation."""
    
    def __init__(self):
        super().__init__('rv_daff_bridge')
        
        self.get_logger().info("Initializing RV-DAFF Bridge Node...")
        
        # Service clients
        self.spawn_entity_client = self.create_client(SpawnEntity, '/spawn_entity')
        self.delete_entity_client = self.create_client(DeleteEntity, '/delete_entity')
        self.reset_world_client = self.create_client(Empty, '/reset_world')
        
        # Wait for services
        self.get_logger().info("Waiting for Gazebo services...")
        timeout_sec = 10.0
        
        if not self.spawn_entity_client.wait_for_service(timeout_sec=timeout_sec):
            self.get_logger().error("Spawn service not available!")
        else:
            self.get_logger().info("✓ Spawn service ready")
            
        if not self.delete_entity_client.wait_for_service(timeout_sec=timeout_sec):
            self.get_logger().error("Delete service not available!")
        else:
            self.get_logger().info("✓ Delete service ready")
        
        # Track spawned obstacles
        self.spawned_obstacles: List[str] = []
        self.genome_counter = 0
        
        self.get_logger().info("✅ Bridge Node Ready")
    
    def generate_box_sdf(self, name: str, x: float, y: float, z: float = 0.5,
                         size: tuple = (0.5, 0.5, 1.0)) -> str:
        """Generate SDF XML for a box obstacle."""
        return f"""<?xml version="1.0"?>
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
    
    def spawn_obstacle(self, name: str, x: float, y: float, z: float = 0.5) -> bool:
        """Spawn an obstacle in Gazebo."""
        request = SpawnEntity.Request()
        request.name = name
        request.xml = self.generate_box_sdf(name, x, y, z)
        request.robot_namespace = ""
        request.reference_frame = "world"
        
        future = self.spawn_entity_client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
        
        if future.result() and future.result().success:
            self.spawned_obstacles.append(name)
            self.get_logger().info(f"✓ Spawned: {name} at ({x:.2f}, {y:.2f})")
            return True
        else:
            self.get_logger().warn(f"✗ Failed to spawn: {name}")
            return False
    
    def delete_obstacle(self, name: str) -> bool:
        """Delete an obstacle from Gazebo."""
        request = DeleteEntity.Request()
        request.name = name
        
        future = self.delete_entity_client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
        
        if future.result() and future.result().success:
            if name in self.spawned_obstacles:
                self.spawned_obstacles.remove(name)
            self.get_logger().info(f"✓ Deleted: {name}")
            return True
        return False
    
    def cleanup_all_obstacles(self):
        """Remove all spawned obstacles."""
        self.get_logger().info(f"Cleaning up {len(self.spawned_obstacles)} obstacles...")
        for obstacle_name in self.spawned_obstacles[:]:
            self.delete_obstacle(obstacle_name)
    
    def execute_genome(self, genome: List[float]) -> Dict:
        """
        Execute evaluation for a genome.
        
        Genome format: [x1, y1, x2, y2, ..., friction, noise]
        """
        self.genome_counter += 1
        self.get_logger().info(f"\n{'='*50}")
        self.get_logger().info(f"Evaluating Genome #{self.genome_counter}")
        self.get_logger().info(f"{'='*50}")
        
        # Cleanup previous obstacles
        self.cleanup_all_obstacles()
        time.sleep(0.5)
        
        # Parse genome (assuming 2 obstacles)
        if len(genome) >= 4:
            self.spawn_obstacle(f"obs_{self.genome_counter}_1", genome[0], genome[1])
            self.spawn_obstacle(f"obs_{self.genome_counter}_2", genome[2], genome[3])
        
        return {
            'genome_id': self.genome_counter,
            'obstacles_spawned': len(self.spawned_obstacles),
            'timestamp': time.time()
        }


def main(args=None):
    rclpy.init(args=args)
    bridge = RVDAFFBridge()
    
    try:
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        bridge.get_logger().info("Shutting down...")
    finally:
        bridge.cleanup_all_obstacles()
        bridge.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
