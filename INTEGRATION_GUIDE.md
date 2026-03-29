# RV-DAFF Integration Guide

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        RV-DAFF System                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐         ┌──────────────┐                    │
│  │  GA Fuzzer   │────────▶│    Bridge    │──────┐             │
│  │  (Module A)  │         │  (Module B)  │      │             │
│  └──────────────┘         └──────────────┘      │             │
│         ▲                         │              ▼             │
│         │                         │      ┌─────────────┐       │
│         │                         │      │   Gazebo    │       │
│         │                         │      │  Simulator  │       │
│         │                         │      └─────────────┘       │
│         │                         ▼              │             │
│         │                  ┌──────────────┐     │             │
│         └──────────────────│   Monitor    │◀────┘             │
│                            │  (Module C)  │                   │
│                            └──────────────┘                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Prerequisites

### 1. System Requirements
- **OS**: Ubuntu 24.04 (Noble Numbat)
- **ROS 2**: Jazzy Jalisco (pre-installed)
- **Python**: 3.12+ with venv
- **Gazebo**: Classic 11
- **TurtleBot3**: ros-jazzy-turtlebot3-*

### 2. Dependency Installation Status

✅ **Completed**:
- Python virtual environment at `~/rv-daff-nshell/venv`
- stable-baselines3 2.2.1 (TD3 agent)
- DEAP 1.4.1 (genetic algorithms)
- PyTorch 2.10.0 (neural networks)
- colorama 0.4.6 (live dashboard)
- numpy, pandas, matplotlib, scipy, gymnasium
- colcon build tools

⏳ **Pending**:
- Gazebo Classic 11 installation (blocked by apt conflicts)
- TurtleBot3 Gazebo packages

## Installation Steps

### Step 1: Install Gazebo Classic 11

**Option A: Using Snap (Recommended)**
```bash
sudo snap install gazebo --classic
# Verify installation
gazebo --version
```

**Option B: Fix APT Conflicts**
```bash
# Remove conflicting repository
sudo rm /etc/apt/sources.list.d/gazebo-stable.list

# Add correct repository
sudo sh -c 'echo "deb http://packages.osrfoundation.org/gazebo/ubuntu-stable `lsb_release -cs` main" > /etc/apt/sources.list.d/gazebo-stable.list'
wget https://packages.osrfoundation.org/gazebo.key -O - | sudo apt-key add -

# Install
sudo apt update
sudo apt install gazebo11 libgazebo11-dev -y
```

### Step 2: Install TurtleBot3 Packages

```bash
# Check if already installed
ros2 pkg list | grep turtlebot3

# If not present, install
sudo apt install ros-jazzy-turtlebot3* -y
sudo apt install ros-jazzy-dynamixel-sdk -y
sudo apt install ros-jazzy-turtlebot3-msgs -y
sudo apt install ros-jazzy-turtlebot3-gazebo -y
```

### Step 3: Set TurtleBot3 Model

```bash
# Add to ~/.bashrc
echo "export TURTLEBOT3_MODEL=burger" >> ~/.bashrc
echo "export GAZEBO_MODEL_PATH=$GAZEBO_MODEL_PATH:$(ros2 pkg prefix turtlebot3_gazebo)/share/turtlebot3_gazebo/models" >> ~/.bashrc
source ~/.bashrc
```

### Step 4: Build ROS 2 Workspace

```bash
cd ~/rv-daff-nshell/rv_daff_ws
source /home/pes2ug23cs442/rv-daff-nshell/venv/bin/activate
colcon build --symlink-install
source install/setup.bash
```

## Running the System

### Method 1: Using ROS 2 Launch (Recommended)

```bash
# Activate environment
cd ~/rv-daff-nshell
source venv/bin/activate
cd rv_daff_ws
source install/setup.bash

# Launch Gazebo with TurtleBot3 (Terminal 1)
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py

# Launch RV-DAFF system (Terminal 2)
ros2 launch rv_daff_fuzzer rv_daff_system.launch.py
```

### Method 2: Using Orchestrator Script

```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python scripts/orchestrator.py
# Select option: [3] Run Full Integration
```

### Method 3: Manual Launch (Component-by-Component)

**Terminal 1: Gazebo**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2: Bridge Node**
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source install/setup.bash
ros2 run rv_daff_bridge bridge_node
```

**Terminal 3: Monitor Node**
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source install/setup.bash
ros2 run rv_daff_monitor monitor_node
```

**Terminal 4: Fuzzer with Live Dashboard**
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source install/setup.bash
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

## Live Dashboard Features

The enhanced fuzzer displays real-time monitoring:

```
════════════════════════════════════════════════════════════════════════════════
                           🎯 RV-DAFF Fuzzing Dashboard
════════════════════════════════════════════════════════════════════════════════
┌────────┬──────┬──────────┬───────────┬─────────┬──────────┐
│ Gen    │ Ind  │ Min_Dist │ Result    │ Fitness │ Time     │
├────────┼──────┼──────────┼───────────┼─────────┼──────────┤
│ 0      │ 1    │ 0.512    │ PASS      │ 3.456   │ 30.12s   │
│ 0      │ 2    │ 0.198    │ COLLISION │ 8.921   │ 12.34s   │  ← RED
│ 0      │ 3    │ 0.340    │ FAIL      │ 5.123   │ 30.05s   │  ← YELLOW
│ 0      │ 4    │ 0.089    │ GOAL      │ 9.512   │ 28.76s   │  ← GREEN
└────────┴──────┴──────────┴───────────┴─────────┴──────────┘

Generation 0 Complete: Avg Fitness = 6.753 | Best = 9.512 | Failures = 2/10
```

**Color Coding**:
- 🔴 **COLLISION**: min_dist < 0.25m (safety violation)
- 🟡 **FAIL**: Timeout without reaching goal
- 🟢 **GOAL**: Successfully reached goal
- 🔵 **PASS**: Completed without violations

## Verification Steps

### 1. Check ROS 2 Topics

```bash
# List all topics
ros2 topic list

# Expected topics:
# /scan                  (sensor_msgs/LaserScan)
# /odom                  (nav_msgs/Odometry)
# /cmd_vel               (geometry_msgs/Twist)
# /fuzzer/genome         (custom message)
# /monitor/result        (custom message)
```

### 2. Check ROS 2 Services

```bash
# List services
ros2 service list

# Expected services:
# /bridge/spawn_obstacle
# /bridge/delete_obstacle
# /bridge/execute_genome
# /bridge/reset_simulation
```

### 3. Test Individual Components

**Test Bridge**:
```bash
# Spawn a test obstacle
ros2 service call /bridge/spawn_obstacle rv_daff_bridge/srv/SpawnObstacle "{x: 1.0, y: 1.0, size: 0.5}"

# Delete it
ros2 service call /bridge/delete_obstacle rv_daff_bridge/srv/DeleteObstacle "{obstacle_id: 'obstacle_0'}"
```

**Test Monitor**:
```bash
# Echo monitor output
ros2 topic echo /monitor/result
```

**Test Fuzzer Standalone**:
```bash
# Run in simulated mode (no Gazebo required)
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

## Troubleshooting

### Issue 1: Gazebo Won't Start

**Symptoms**: `gzserver: command not found`

**Solutions**:
```bash
# Check installation
which gzserver

# If using snap
sudo snap install gazebo --classic

# Verify
gazebo --version
```

### Issue 2: TurtleBot3 Model Not Found

**Symptoms**: `Model 'burger' not found`

**Solutions**:
```bash
# Set model path
export GAZEBO_MODEL_PATH=$GAZEBO_MODEL_PATH:/opt/ros/jazzy/share/turtlebot3_gazebo/models

# Or reinstall TurtleBot3 packages
sudo apt install --reinstall ros-jazzy-turtlebot3-gazebo
```

### Issue 3: No Sensor Data

**Symptoms**: `/scan` or `/odom` topics missing

**Solutions**:
```bash
# Check TurtleBot3 is spawned
ros2 topic list | grep -E "(scan|odom)"

# Restart Gazebo simulation
ros2 service call /reset_simulation std_srvs/srv/Empty
```

### Issue 4: Fuzzer Can't Connect to Bridge

**Symptoms**: `Service /bridge/execute_genome not available`

**Solutions**:
```bash
# Check bridge is running
ros2 node list | grep bridge

# Check services are available
ros2 service list | grep bridge

# Restart bridge node
ros2 run rv_daff_bridge bridge_node
```

## Expected Results

After running a complete fuzzing session (Pop=10, Gen=5):

1. **Console Output**: Live dashboard showing 50 evaluations (5 gen × 10 pop)
2. **JSON Results**: `~/rv-daff-nshell/results/fuzzing_results_YYYYMMDD_HHMMSS.json`
3. **Failure Scenarios**: List of adversarial environments that triggered safety violations
4. **Best Genome**: Obstacle configuration with highest fitness (most challenging)

**Sample Output Structure**:
```json
{
  "metadata": {
    "timestamp": "2026-02-03T13:26:04",
    "generations": 5,
    "population_size": 10,
    "total_evaluations": 50
  },
  "best_genome": {
    "fitness": 9.5950,
    "obstacles": [
      {"x": -1.88, "y": 2.63, "size": 0.40},
      {"x": 0.23, "y": 0.15, "size": 0.58}
    ],
    "min_distance": 0.237,
    "safety_violated": true
  },
  "failure_scenarios": [
    {...},
    {...}
  ]
}
```

## Next Steps After Integration

1. **TD3 Agent Training** (15 minutes):
   ```bash
   cd ~/rv-daff-nshell
   source venv/bin/activate
   python scripts/train_td3_agent.py --train --timesteps 50000
   ```

2. **Full Experiment Run**:
   ```bash
   ros2 launch rv_daff_fuzzer rv_daff_system.launch.py
   # Wait for 5 generations to complete (~25 minutes)
   ```

3. **Analyze Results**:
   ```bash
   python scripts/analyze_results.py --input results/fuzzing_results_*.json
   ```

4. **Generate Visualizations**:
   - Fitness evolution plots
   - Failure scenario heatmaps
   - Safety violation distributions

## Performance Tuning

**Speed Up Evaluation**:
- Reduce `max_eval_time` from 30s to 20s
- Enable early termination on collision detection
- Use GPU-accelerated TD3 model (requires CUDA)

**Improve Convergence**:
- Increase population size: Pop=20
- Adjust mutation rate: `MUTPB=0.3`
- Enable elitism: Keep top 2 genomes unchanged

**Resource Management**:
- Limit Gazebo physics update rate: `<real_time_update_rate>100</real_time_update_rate>`
- Disable GUI for headless runs: `gzserver` only (no `gzclient`)

## References

- [ROS 2 Jazzy Documentation](https://docs.ros.org/en/jazzy/)
- [Gazebo Classic Documentation](http://gazebosim.org/tutorials)
- [TurtleBot3 Manual](https://emanual.robotis.com/docs/en/platform/turtlebot3/overview/)
- [DEAP Documentation](https://deap.readthedocs.io/)
- [Stable-Baselines3 Documentation](https://stable-baselines3.readthedocs.io/)

---

**Status**: System 60% complete, Gazebo installation pending  
**Last Updated**: 2026-02-03  
**Maintainer**: RV-DAFF Team
