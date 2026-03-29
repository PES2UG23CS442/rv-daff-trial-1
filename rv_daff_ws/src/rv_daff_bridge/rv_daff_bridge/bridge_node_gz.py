#!/usr/bin/env python3
"""
RV-DAFF Bridge Node (Updated for Gazebo Harmonic/Sim)
=====================================================
Orchestrates simulation by spawning obstacles using gz services.
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import Twist
import subprocess
import json
import time
import os
from typing import List, Dict, Tuple


class RVDAFFBridgeGZ(Node):
    """Bridge between GA Fuzzer and Gazebo Simulation (Gazebo Sim/Harmonic)."""
    
    def __init__(self):
        super().__init__('rv_daff_bridge_gz')
        
        self.get_logger().info("🌉 Initializing RV-DAFF Bridge (Gazebo Harmonic)...")
        
        # Track spawned obstacles
        self.spawned_obstacles: List[str] = []
        self.obstacle_counter = 0
        
        # Publisher for commands
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        # Subscriber for genome requests (simple string for now)
        self.genome_sub = self.create_subscription(
            String, '/fuzzer/genome', self.genome_callback, 10)
        
        # Temp directory for SDF files
        self.sdf_dir = "/tmp/rv_daff_obstacles"
        os.makedirs(self.sdf_dir, exist_ok=True)
        
        self.get_logger().info("✅ Bridge Node Ready (Gazebo Harmonic)")
        self.get_logger().info(f"   SDF Directory: {self.sdf_dir}")
    
    def generate_box_sdf(self, name: str, x: float, y: float, z: float = 0.5,
                         size: Tuple[float, float, float] = (0.5, 0.5, 1.0),
                         color: Tuple[float, float, float, float] = (1, 0, 0, 1)) -> str:
        """Generate SDF XML for a box obstacle."""
        sx, sy, sz = size
        r, g, b, a = color
        
        sdf = f"""<?xml version="1.0" ?>
<sdf version="1.8">
  <model name="{name}">
    <pose>{x} {y} {z} 0 0 0</pose>
    <static>true</static>
    <link name="box_link">
      <collision name="box_collision">
        <geometry>
          <box>
            <size>{sx} {sy} {sz}</size>
          </box>
        </geometry>
      </collision>
      <visual name="box_visual">
        <geometry>
          <box>
            <size>{sx} {sy} {sz}</size>
          </box>
        </geometry>
        <material>
          <ambient>{r} {g} {b} {a}</ambient>
          <diffuse>{r} {g} {b} {a}</diffuse>
        </material>
      </visual>
    </link>
  </model>
</sdf>"""
        return sdf
    
    def spawn_obstacle(self, x: float, y: float, size: float = 0.5) -> bool:
        """Spawn a box obstacle at (x, y) with given size."""
        obstacle_name = f"obstacle_{self.obstacle_counter}"
        self.obstacle_counter += 1
        
        # Generate SDF
        sdf_content = self.generate_box_sdf(
            obstacle_name, x, y, size/2, 
            size=(size, size, size),
            color=(0.8, 0.2, 0.2, 1.0)  # Red obstacles
        )
        
        # Save to file
        sdf_path = os.path.join(self.sdf_dir, f"{obstacle_name}.sdf")
        with open(sdf_path, 'w') as f:
            f.write(sdf_content)
        
        # Spawn using gz service
        cmd = f'gz service -s /world/default/create --reqtype gz.msgs.EntityFactory --reptype gz.msgs.Boolean --timeout 1000 --req \'sdf_filename: "{sdf_path}"\''
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and 'true' in result.stdout:
                self.spawned_obstacles.append(obstacle_name)
                self.get_logger().info(f"✅ Spawned {obstacle_name} at ({x:.2f}, {y:.2f})")
                return True
            else:
                self.get_logger().error(f"❌ Failed to spawn {obstacle_name}")
                return False
        except Exception as e:
            self.get_logger().error(f"❌ Exception spawning obstacle: {e}")
            return False
    
    def delete_obstacle(self, obstacle_name: str) -> bool:
        """Delete an obstacle by name."""
        cmd = f'gz service -s /world/default/remove --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean --timeout 1000 --req \'name: "{obstacle_name}" type: MODEL\''
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                if obstacle_name in self.spawned_obstacles:
                    self.spawned_obstacles.remove(obstacle_name)
                self.get_logger().info(f"✅ Deleted {obstacle_name}")
                return True
            else:
                self.get_logger().warn(f"⚠ Could not delete {obstacle_name}")
                return False
        except Exception as e:
            self.get_logger().error(f"❌ Exception deleting obstacle: {e}")
            return False
    
    def cleanup_all_obstacles(self):
        """Remove all spawned obstacles."""
        self.get_logger().info(f"🧹 Cleaning up {len(self.spawned_obstacles)} obstacles...")
        for obstacle_name in self.spawned_obstacles.copy():
            self.delete_obstacle(obstacle_name)
        self.spawned_obstacles.clear()
    
    def genome_callback(self, msg: String):
        """Handle genome evaluation request from fuzzer."""
        try:
            genome_data = json.loads(msg.data)
            self.get_logger().info(f"📦 Received genome with {len(genome_data['obstacles'])} obstacles")
            
            # Spawn obstacles from genome
            for obs in genome_data['obstacles']:
                self.spawn_obstacle(obs['x'], obs['y'], obs['size'])
            
            # TODO: Trigger TD3 agent navigation
            # TODO: Wait for monitor feedback
            # TODO: Cleanup and report fitness
            
        except Exception as e:
            self.get_logger().error(f"❌ Error processing genome: {e}")
    
    def test_spawn_genome(self):
        """Test method: spawn a sample genome."""
        self.get_logger().info("🧪 Testing genome spawn...")
        
        # Sample genome
        test_obstacles = [
            {'x': 1.0, 'y': 1.0, 'size': 0.5},
            {'x': -1.0, 'y': 0.5, 'size': 0.4},
            {'x': 0.0, 'y': -1.5, 'size': 0.6}
        ]
        
        for obs in test_obstacles:
            self.spawn_obstacle(obs['x'], obs['y'], obs['size'])
        
        self.get_logger().info(f"✅ Test complete: spawned {len(test_obstacles)} obstacles")
        return True


def main(args=None):
    rclpy.init(args=args)
    bridge = RVDAFFBridgeGZ()
    
    try:
        # Test spawn immediately on startup
        time.sleep(2)  # Wait for everything to initialize
        bridge.test_spawn_genome()
        
        bridge.get_logger().info("♻️  Bridge is spinning... (Ctrl+C to stop)")
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        bridge.get_logger().info("⏸  Interrupted by user")
    finally:
        bridge.get_logger().info("🧹 Cleaning up obstacles...")
        bridge.cleanup_all_obstacles()
        bridge.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
