# 📋 Complete Command Reference

## 🚀 Installation & Setup Commands

### Initial Environment Setup
```bash
# Navigate to project
cd ~/rv-daff-nshell

# Activate virtual environment
source venv/bin/activate

# Source ROS 2
source /opt/ros/jazzy/setup.bash

# Source workspace
cd rv_daff_ws
source install/setup.bash

# Set TurtleBot3 model
export TURTLEBOT3_MODEL=burger
```

### One-Liner Setup (Copy-Paste Ready)
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash && export TURTLEBOT3_MODEL=burger
```

---

## 🔨 Build Commands

### Build All Packages
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source ~/rv-daff-nshell/venv/bin/activate
colcon build --symlink-install
source install/setup.bash
```

### Build Specific Package
```bash
colcon build --symlink-install --packages-select rv_daff_fuzzer
colcon build --symlink-install --packages-select rv_daff_bridge
colcon build --symlink-install --packages-select rv_daff_monitor
```

### Clean Build
```bash
rm -rf build/ install/ log/
colcon build --symlink-install
```

---

## ▶️ Running the System

### Option 1: Standalone Fuzzer (No Gazebo)
**Fastest way to test - Live Dashboard included!**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

### Option 2: Full System with ROS 2 Launch

**Terminal 1 - Gazebo:**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2 - RV-DAFF System:**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 launch rv_daff_fuzzer rv_daff_system.launch.py
```

### Option 3: Orchestrator Script
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python scripts/orchestrator.py
```
Then select from menu:
- `1` - Test standalone fuzzer (simulated)
- `2` - Launch Gazebo only
- `3` - Run full integration
- `4` - Test bridge services
- `5` - Monitor sensor data

### Option 4: Manual Component Launch

**Terminal 1 - Gazebo:**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2 - Bridge Node:**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_bridge bridge_node
```

**Terminal 3 - Monitor Node:**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_monitor monitor_node
```

**Terminal 4 - Enhanced Fuzzer:**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

---

## 🔍 Verification & Debugging Commands

### System Verification
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python scripts/verify_installation.py
```

### Check ROS 2 Installation
```bash
# Check ROS version
echo $ROS_DISTRO

# List all ROS packages
ros2 pkg list

# List TurtleBot3 packages
ros2 pkg list | grep turtlebot3

# List our custom packages
ros2 pkg list | grep rv_daff
```

### Check Python Packages
```bash
source ~/rv-daff-nshell/venv/bin/activate
pip list | grep -E "(stable-baselines3|deap|colorama|torch)"
```

### Check Gazebo
```bash
# Check snap installation
snap list gazebo

# Check Gazebo command
which gz || which gazebo

# Test Gazebo launch
gazebo --version
```

---

## 🔬 ROS 2 Inspection Commands

### Topics

**List Topics:**
```bash
ros2 topic list
```

**Echo Topics:**
```bash
# View LiDAR data
ros2 topic echo /scan

# View odometry
ros2 topic echo /odom

# View robot commands
ros2 topic echo /cmd_vel

# View monitor results
ros2 topic echo /monitor/result
```

**Topic Info:**
```bash
ros2 topic info /scan
ros2 topic info /odom
ros2 topic hz /scan    # Check publishing rate
```

### Services

**List Services:**
```bash
ros2 service list
```

**Service Info:**
```bash
ros2 service type /bridge/spawn_obstacle
ros2 service type /bridge/delete_obstacle
ros2 service type /bridge/execute_genome
```

**Call Services:**
```bash
# Spawn obstacle at (1.0, 1.0) with size 0.5
ros2 service call /bridge/spawn_obstacle rv_daff_bridge/srv/SpawnObstacle "{x: 1.0, y: 1.0, size: 0.5}"

# Delete obstacle
ros2 service call /bridge/delete_obstacle rv_daff_bridge/srv/DeleteObstacle "{obstacle_id: 'obstacle_0'}"

# Reset simulation
ros2 service call /bridge/reset_simulation std_srvs/srv/Empty
```

### Nodes

**List Nodes:**
```bash
ros2 node list
```

**Node Info:**
```bash
ros2 node info /rv_daff_fuzzer
ros2 node info /rv_daff_bridge
ros2 node info /rv_daff_monitor
```

---

## 🤖 TD3 Agent Training

### Train New Agent (15 minutes)
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python scripts/train_td3_agent.py --train --timesteps 50000
```

### Test Trained Agent
```bash
python scripts/train_td3_agent.py --test --model-path models/td3_turtlebot3_burger.zip
```

---

## 📊 Results & Analysis

### View Results
```bash
# List all results
ls -lth ~/rv-daff-nshell/results/

# View latest result
cat ~/rv-daff-nshell/results/fuzzing_results_*.json | python -m json.tool | less

# Count failure scenarios
cat ~/rv-daff-nshell/results/fuzzing_results_*.json | jq '.failure_scenarios | length'

# View best genome
cat ~/rv-daff-nshell/results/fuzzing_results_*.json | jq '.best_genome'
```

### Generate Plots (if analysis script exists)
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python scripts/analyze_results.py --input results/fuzzing_results_*.json --output plots/
```

---

## 🐛 Troubleshooting Commands

### Fix "ros2 command not found"
```bash
source /opt/ros/jazzy/setup.bash
```

### Fix "Package not found after build"
```bash
cd ~/rv-daff-nshell/rv_daff_ws
source install/setup.bash
```

### Fix "Python module not found"
```bash
source ~/rv-daff-nshell/venv/bin/activate
```

### Kill Stuck Gazebo
```bash
killall -9 gzserver gzclient
ps aux | grep gz | grep -v grep | awk '{print $2}' | xargs kill -9
```

### Check If Processes Running
```bash
# Check Gazebo
ps aux | grep -E "(gzserver|gzclient)" | grep -v grep

# Check ROS 2 nodes
ros2 node list

# Check for zombie processes
ps aux | grep -E "(ros2|python)" | grep -v grep
```

### Clean ROS 2 Logs
```bash
cd ~/rv-daff-nshell/rv_daff_ws
rm -rf log/
```

### Reset Everything
```bash
# Kill all ROS processes
pkill -9 -f ros2

# Kill Gazebo
killall -9 gzserver gzclient

# Clean build
cd ~/rv-daff-nshell/rv_daff_ws
rm -rf build/ install/ log/

# Rebuild
source ~/rv-daff-nshell/venv/bin/activate
colcon build --symlink-install
source install/setup.bash
```

---

## 📦 Package Management

### Install Missing Python Packages
```bash
source ~/rv-daff-nshell/venv/bin/activate
pip install stable-baselines3 deap torch colorama numpy pandas matplotlib scipy gymnasium
```

### Install Missing ROS Packages
```bash
sudo apt update
sudo apt install ros-jazzy-turtlebot3 ros-jazzy-turtlebot3-gazebo ros-jazzy-turtlebot3-msgs -y
```

### Update All Python Packages
```bash
source ~/rv-daff-nshell/venv/bin/activate
pip list --outdated
pip install --upgrade stable-baselines3 deap torch
```

---

## 📝 Git Commands (if version control added)

### Initialize Repository
```bash
cd ~/rv-daff-nshell
git init
git add .
git commit -m "Initial RV-DAFF implementation with live dashboard"
```

### Create .gitignore
```bash
cat > .gitignore << 'EOF'
# Python
venv/
__pycache__/
*.pyc
*.pyo
*.egg-info/

# ROS 2
rv_daff_ws/build/
rv_daff_ws/install/
rv_daff_ws/log/

# Results
results/*.json
models/*.zip

# IDE
.vscode/
.idea/
*.swp
EOF
```

---

## 🔧 Advanced Configuration

### Adjust Fuzzer Parameters
Edit `rv_daff_ws/src/rv_daff_fuzzer/rv_daff_fuzzer/fuzzer_enhanced.py`:
```python
POPULATION_SIZE = 20  # Increase for better exploration
GENERATIONS = 10      # More generations for convergence
MUTPB = 0.3          # Mutation probability
CXPB = 0.7           # Crossover probability
```

### Adjust Evaluation Time
```python
MAX_EVAL_TIME = 20.0  # Reduce from 30s to 20s for faster runs
```

### Enable GPU for PyTorch
```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Install GPU version
pip install torch --index-url https://download.pytorch.org/whl/cu118
```

### Gazebo Headless Mode (No GUI)
```bash
# Launch only gzserver (no GUI)
gzserver $(ros2 pkg prefix turtlebot3_gazebo)/share/turtlebot3_gazebo/worlds/turtlebot3_world.world
```

---

## 📚 Documentation Commands

### View Documentation
```bash
cd ~/rv-daff-nshell

# Quick reference
cat QUICK_REFERENCE.md

# Integration guide
cat INTEGRATION_GUIDE.md

# Architecture
cat ARCHITECTURE.md

# Final status
cat FINAL_STATUS_REPORT.md

# Browse with less (scrollable)
less INTEGRATION_GUIDE.md
```

### Generate PDF Documentation (if pandoc installed)
```bash
sudo apt install pandoc texlive-latex-base texlive-latex-extra
cd ~/rv-daff-nshell
pandoc INTEGRATION_GUIDE.md -o INTEGRATION_GUIDE.pdf
```

---

## 🎯 Quick Copy-Paste Commands

### Complete Setup + Run Fuzzer
```bash
cd ~/rv-daff-nshell && \
source venv/bin/activate && \
cd rv_daff_ws && \
source install/setup.bash && \
export TURTLEBOT3_MODEL=burger && \
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

### Rebuild + Test
```bash
cd ~/rv-daff-nshell/rv_daff_ws && \
source ~/rv-daff-nshell/venv/bin/activate && \
colcon build --symlink-install && \
source install/setup.bash && \
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

### Full System Launch (2 terminals needed)
**Terminal 1:**
```bash
export TURTLEBOT3_MODEL=burger && ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2:**
```bash
cd ~/rv-daff-nshell && source venv/bin/activate && cd rv_daff_ws && source install/setup.bash && ros2 launch rv_daff_fuzzer rv_daff_system.launch.py
```

---

## 🆘 Emergency Commands

### Everything Stuck - Nuclear Option
```bash
# Kill all ROS and Gazebo processes
pkill -9 -f "ros2|gzserver|gzclient|python.*fuzzer|python.*bridge|python.*monitor"

# Wait 2 seconds
sleep 2

# Clean workspace
cd ~/rv-daff-nshell/rv_daff_ws
rm -rf build/ install/ log/

# Rebuild
source ~/rv-daff-nshell/venv/bin/activate
colcon build --symlink-install

# Restart
source install/setup.bash
export TURTLEBOT3_MODEL=burger
ros2 run rv_daff_fuzzer fuzzer_enhanced
```

---

**Last Updated**: February 3, 2026  
**Maintainer**: RV-DAFF Team  
**Version**: 1.0
