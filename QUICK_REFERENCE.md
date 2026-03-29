# 🚀 RV-DAFF Quick Reference Card

## One-Command Cheatsheet

### Prerequisites Check
```bash
# Check ROS 2
ros2 pkg list | grep turtlebot3

# Check Python venv
ls ~/rv-daff-nshell/venv/bin/activate

# Check packages built
ls ~/rv-daff-nshell/rv_daff_ws/install
```

### Environment Setup (Run Once Per Terminal)
```bash
# Full setup
cd ~/rv-daff-nshell
source venv/bin/activate
cd rv_daff_ws
source install/setup.bash
export TURTLEBOT3_MODEL=burger
```

**OR use this one-liner:**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash && export TURTLEBOT3_MODEL=burger
```

---

## 🎯 Quick Launch Options

### Option 1: Standalone Fuzzer Test (No Gazebo Required)
**Fastest way to see the live dashboard in action**

```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

**Expected Output**: Live dashboard with colored output showing Gen/Ind/Result/Fitness

---

### Option 2: Full Integration with Gazebo (Recommended)

**Terminal 1 - Gazebo Simulation**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2 - RV-DAFF System**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 launch rv_daff_fuzzer rv_daff_system.launch.py
```

---

### Option 3: Manual Component Launch (Debugging)

**Terminal 1 - Gazebo**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2 - Bridge Node**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_bridge bridge_node
```

**Terminal 3 - Monitor Node**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_monitor monitor_node
```

**Terminal 4 - Enhanced Fuzzer**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

---

### Option 4: Using Orchestrator Script

```bash
cd ~/rv-daff-nshell && source venv/bin/activate
python scripts/orchestrator.py
```

Then choose from menu:
- `1` - Test standalone fuzzer (simulated)
- `2` - Launch Gazebo only
- `3` - Run full integration
- `4` - Test bridge services
- `5` - Monitor sensor data

---

## 🔧 Common Commands

### Rebuild Packages
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source ~/rv-daff-nshell/venv/bin/activate
colcon build --symlink-install
source install/setup.bash
```

### Check ROS 2 Topics
```bash
ros2 topic list
ros2 topic echo /scan --once
ros2 topic echo /odom --once
```

### Check ROS 2 Services
```bash
ros2 service list
ros2 service type /bridge/spawn_obstacle
```

### Test Bridge Services
```bash
# Spawn obstacle
ros2 service call /bridge/spawn_obstacle rv_daff_bridge/srv/SpawnObstacle "{x: 1.0, y: 1.0, size: 0.5}"

# Delete obstacle
ros2 service call /bridge/delete_obstacle rv_daff_bridge/srv/DeleteObstacle "{obstacle_id: 'obstacle_0'}"

# Reset simulation
ros2 service call /bridge/reset_simulation std_srvs/srv/Empty
```

### View Results
```bash
cd ~/rv-daff-nshell/results
ls -lth  # List by time, newest first
cat fuzzing_results_*.json | python -m json.tool | head -50
```

---

## 📊 Live Dashboard Interpretation

### Color Coding
- 🔴 **COLLISION** (Red): Safety violation (dist < 0.25m)
- 🟡 **FAIL** (Yellow): Timeout without goal
- 🟢 **GOAL** (Green): Successfully reached goal
- 🔵 **PASS** (Cyan): Completed without violations

### Fitness Interpretation
- **0-3**: Easy scenario, robot navigates smoothly
- **4-6**: Moderate difficulty, some close calls
- **7-9**: Hard scenario, near-misses or goals with difficulty
- **10+**: Adversarial failure case (collision or critical violation)

### Expected Output Structure
```
Gen | Ind | Min_Dist | Result    | Fitness | Time
0   | 1   | 0.512    | PASS      | 3.456   | 30.12s
0   | 2   | 0.198    | COLLISION | 8.921   | 12.34s  ← Found failure!
...
Generation 0 Complete: Avg Fitness = 6.753 | Best = 9.512
```

---

## 🐛 Troubleshooting Quick Fixes

### Problem: ros2 command not found
```bash
source /opt/ros/jazzy/setup.bash
```

### Problem: Package not found after build
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source install/setup.bash
```

### Problem: Python module not found (DEAP, colorama, etc.)
```bash
source ~/rv-daff-nshell/venv/bin/activate
pip list | grep -E "(deap|colorama|stable-baselines3)"
```

### Problem: Gazebo won't start
```bash
# Check if Gazebo is running
ps aux | grep gazebo
# Kill if stuck
killall gzserver gzclient
# Restart
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

### Problem: No sensor data (/scan or /odom)
```bash
# Check TurtleBot3 spawned
ros2 topic list | grep -E "(scan|odom)"
# If missing, restart Gazebo
```

### Problem: Fuzzer says "Service not available"
```bash
# Check bridge is running
ros2 node list | grep bridge
# If not, start it
ros2 run rv_daff_bridge bridge_node
```

---

## 📈 Performance Tips

### Speed Up Evaluation
- Reduce `max_eval_time` from 30s to 20s in fuzzer config
- Enable early termination on collision
- Run Gazebo headless (no GUI): `gzserver` only

### Improve Results
- Increase population: Pop=20
- More generations: Gen=10
- Adjust mutation rate: `MUTPB=0.3`

### Save Resources
- Use `--ros-args --log-level WARN` to reduce log spam
- Close Gazebo GUI if not needed for visualization
- Limit physics update rate in Gazebo world file

---

## 📁 File Locations

### Source Code
- Fuzzer: `rv_daff_ws/src/rv_daff_fuzzer/rv_daff_fuzzer/fuzzer_enhanced.py`
- Bridge: `rv_daff_ws/src/rv_daff_bridge/rv_daff_bridge/bridge_node.py`
- Monitor: `rv_daff_ws/src/rv_daff_monitor/rv_daff_monitor/monitor_node.py`

### Scripts
- Orchestrator: `scripts/orchestrator.py`
- TD3 Training: `scripts/train_td3_agent.py`

### Launch Files
- System Launch: `rv_daff_ws/src/rv_daff_fuzzer/launch/rv_daff_system.launch.py`

### Results
- JSON Output: `results/fuzzing_results_YYYYMMDD_HHMMSS.json`

### Documentation
- README: `README.md`
- Quick Start: `QUICKSTART.md`
- Integration Guide: `INTEGRATION_GUIDE.md`
- Progress Status: `progress_status/`

---

## ⏱️ Expected Timing

- **Standalone fuzzer test** (simulated): ~2-5 minutes
- **Single genome evaluation** (real Gazebo): ~30 seconds
- **Full GA run** (Pop=10, Gen=5): ~25 minutes
- **TD3 training** (50k steps): ~15 minutes

---

## 🎓 Learning Resources

- ROS 2 Jazzy: https://docs.ros.org/en/jazzy/
- TurtleBot3: https://emanual.robotis.com/docs/en/platform/turtlebot3/
- DEAP: https://deap.readthedocs.io/
- Stable-Baselines3: https://stable-baselines3.readthedocs.io/

---

**Last Updated**: February 3, 2026  
**For**: RV-DAFF MVP Sprint (5 days)
