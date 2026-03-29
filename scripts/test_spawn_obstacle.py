#!/usr/bin/env python3
"""
Test script to spawn a box obstacle in Gazebo using gz commands
"""

import subprocess
import sys

# SDF for a simple box obstacle
box_sdf = """<?xml version="1.0" ?>
<sdf version="1.8">
  <model name="test_obstacle_box">
    <pose>1.0 1.0 0.5 0 0 0</pose>
    <static>true</static>
    <link name="box_link">
      <collision name="box_collision">
        <geometry>
          <box>
            <size>0.5 0.5 1.0</size>
          </box>
        </geometry>
      </collision>
      <visual name="box_visual">
        <geometry>
          <box>
            <size>0.5 0.5 1.0</size>
          </box>
        </geometry>
        <material>
          <ambient>1 0 0 1</ambient>
          <diffuse>1 0 0 1</diffuse>
        </material>
      </visual>
    </link>
  </model>
</sdf>"""

print("🔨 Testing Gazebo Obstacle Spawning...")
print(f"📦 Spawning red box at (1.0, 1.0, 0.5)")

# Save SDF to temp file
with open("/tmp/test_obstacle.sdf", "w") as f:
    f.write(box_sdf)

# Spawn using gz service
cmd = 'gz service -s /world/default/create --reqtype gz.msgs.EntityFactory --reptype gz.msgs.Boolean --timeout 1000 --req \'sdf_filename: "/tmp/test_obstacle.sdf"\''

try:
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
    print(f"\n✅ Command executed:")
    print(f"   Return code: {result.returncode}")
    if result.stdout:
        print(f"   Output: {result.stdout}")
    if result.stderr:
        print(f"   Stderr: {result.stderr}")
    
    if result.returncode == 0:
        print("\n✅ SUCCESS: Box obstacle spawned in Gazebo!")
        print("   Check Gazebo GUI to see the red box at position (1.0, 1.0)")
    else:
        print(f"\n❌ FAILED: Could not spawn obstacle")
        
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    sys.exit(1)

print("\n💡 To remove it, you would need to use /world/default/remove service")
