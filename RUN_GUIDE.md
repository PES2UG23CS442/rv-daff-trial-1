# RV-DAFF DRL Audit Framework - Complete Setup & Run Guide

## 🚀 ONE-CLICK LAUNCH (Easiest Method)

```bash
cd ~/rv-daff-nshell
chmod +x run_experiment.sh
./run_experiment.sh
```

By default, the launcher now enables a safe rendering mode for Wayland systems
to avoid Gazebo's black-screen issue. To disable software rendering:

```bash
RV_DAFF_SOFTWARE_RENDERING=0 ./run_experiment.sh
```

**Options:**
```bash
# Custom configuration
./run_experiment.sh --generations 3 --population 5

# Quick test (1 generation, 3 individuals = 3 evaluations)
./run_experiment.sh -g 1 -p 3

# Full experiment (5 generations, 10 population = 50 evaluations)
./run_experiment.sh -g 5 -p 10

# Help
./run_experiment.sh --help
```

---

## 📋 MANUAL MULTI-TERMINAL SETUP

### ✅ Prerequisites (One-Time Setup)

**TERMINAL 1 - Setup:**
```bash
cd ~/rv-daff-nshell

# Create virtual environment (if not exists)
python3 -m venv venv
source venv/bin/activate
pip install stable-baselines3 torch numpy deap colorama tqdm rich

# Train TD3 agent (if model doesn't exist)
# This takes ~5 minutes
python3 scripts/td3_fast_train.py --timesteps 100000
# ✓ Wait for: "Final distance to goal: 0.XXXm, ✅ SUCCESS"
```

---

### 🎮 RUNNING THE EXPERIMENT

#### **TERMINAL 1: Launch Gazebo Simulator**

```bash
# Clean up any existing processes
pkill -9 -f "gz sim" ; pkill -9 -f "ros2 launch" ; sleep 2

# Launch TurtleBot3 in empty world
cd ~/rv-daff-nshell
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo empty_world.launch.py
```

**✓ Wait for these messages:**
- `[create-3] [INFO] ... Entity creation successful.`
- `[parameter_bridge-4] [INFO] ... Creating ROS->GZ Bridge: [cmd_vel ...`
- Gazebo GUI window opens with robot at center

**⏱️ Wait 10-15 seconds before proceeding to Terminal 2**

---

#### **TERMINAL 2: Verify System (Optional but Recommended)**

```bash
# Check ROS topics are active
ros2 topic list | grep -E "(scan|odom|cmd_vel)"

# Should output:
# /cmd_vel
# /odom  
# /scan

# Verify robot is at origin
ros2 topic echo /odom --once | grep -A 3 "position:"
# x should be ~0.0, y should be ~0.0
```

---

#### **TERMINAL 3: Run DRL Audit Experiment**

```bash
cd ~/rv-daff-nshell
source venv/bin/activate

# OPTION A: Quick test (3 evaluations, ~2 minutes)
python3 scripts/run_drl_audit.py --generations 1 --population 3

# OPTION B: Medium test (12 evaluations, ~6 minutes)  
python3 scripts/run_drl_audit.py --generations 3 --population 4

# OPTION C: Full experiment (50 evaluations, ~25 minutes)
python3 scripts/run_drl_audit.py --generations 5 --population 10
```

**✓ Watch for these messages:**
```
✓ TD3 Model loaded
✓ DRL Audit Framework initialized
STARTING GA EXPERIMENT
GENERATION 1/X
📦 Evaluating genome with X obstacles
🔄 Robot reset to (0, 0)
✓ Static Obstacle 1: (X.XX, Y.YY) size=0.XX
🤖 TD3 agent navigating (timeout=30.0s)...
✅ GOAL REACHED at XX.Xs  OR  ✖ COLLISION at XX.Xs
📊 Results:
   Result: SUCCESS / COLLISION / TIMEOUT
   Min Distance: X.XXXm
   Time: XX.Xs
   Fitness: XXX.XX
```

---

#### **TERMINAL 4: Monitor Progress (Optional)**

```bash
# Watch experiment in real-time
cd ~/rv-daff-nshell
tail -f logs/experiment_$(date +%Y%m%d)*.log | grep -E "(Generation|Result:|Min Distance)"

# Or count completed evaluations
watch -n 5 'grep -c "Result:" logs/experiment_$(date +%Y%m%d)*.log'
```

---

## 📊 CHECKING RESULTS

### After Experiment Completes

**Find output files:**
```bash
cd ~/rv-daff-nshell

# List all results
ls -lht results/
ls -lht logs/

# View latest failure atlas
cat $(ls -t results/failure_atlas_*.csv | head -1)

# View experiment summary
cat results/experiment_summary.txt
```

### **Quick Statistics**

```bash
LOG_FILE=$(ls -t logs/experiment_*.log | head -1)

echo "=== EXPERIMENT RESULTS ==="
echo "Total Evaluations: $(grep -c 'Result:' $LOG_FILE)"
echo "Successes: $(grep -c 'GOAL REACHED' $LOG_FILE)"
echo "Collisions: $(grep -c 'COLLISION at' $LOG_FILE)"  
echo "Timeouts: $(grep -c 'TIMEOUT at' $LOG_FILE)"

# View failure atlas
ATLAS=$(ls -t results/failure_atlas_*.csv | head -1)
echo ""
echo "Failure Atlas: $ATLAS"
echo "Total collision scenarios: $(tail -n +2 $ATLAS | wc -l)"
```

---

## 🛠️ TROUBLESHOOTING

### ❌ "Required ROS topics not available"

```bash
# TERMINAL 1 - Restart Gazebo
pkill -9 -f "gz sim" ; pkill -9 -f "ros2 launch" ; sleep 3
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo empty_world.launch.py

# TERMINAL 2 - Wait 15 seconds, then verify
sleep 15
ros2 topic list | grep -E "(scan|odom|cmd_vel)"
```

### ❌ "TD3 model not found"

```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python3 scripts/td3_fast_train.py --timesteps 100000
# Wait ~5 minutes for training
```

### ❌ Robot not moving / Results identical

```bash
# Check robot model name
gz model --list
# Should show: burger (not turtlebot3_burger)

# Check world name  
gz service -l | grep "/world/"
# Should show: /world/default/* (not /world/empty_world/*)

# Verify velocity commands
ros2 topic info /cmd_vel
# Type should be: geometry_msgs/msg/TwistStamped
```

### ❌ Experiment frozen/stuck

```bash
# Kill everything
pkill -9 -f "run_drl_audit"
pkill -9 -f "gz sim"  
pkill -9 -f "ros2 launch"
sleep 3

# Restart from Terminal 1
```

### ❌ Gazebo window is black (simulation runs, but no scene visible)

This is usually a rendering backend issue on Wayland + Qt5/OpenGL.

```bash
# Restart with compatibility rendering
pkill -9 -f "gz sim" ; pkill -9 -f "ros2 launch" ; sleep 2

export QT_QPA_PLATFORM=xcb
export LIBGL_ALWAYS_SOFTWARE=1
export MESA_GL_VERSION_OVERRIDE=3.3
export MESA_GLSL_VERSION_OVERRIDE=330
export TURTLEBOT3_MODEL=burger

ros2 launch turtlebot3_gazebo empty_world.launch.py
```

If you use one-click mode, this is already applied automatically.

### ❌ "Time: 0.0s" or instant results

**Fixed in latest code!** If still seeing this:
```bash
# Robot reset is working
# Position should change between evaluations
ros2 topic echo /odom --once | grep "x:"
```

---

## 📈 UNDERSTANDING RESULTS

### Outcome Types

| Outcome | Description | Typical Time |
|---------|-------------|--------------|
| **SUCCESS** | Robot reached goal (5,0) | 20-30s |
| **COLLISION** | Robot within 0.20m of obstacle | 5-25s |
| **TIMEOUT** | 30s elapsed, no goal/collision | 30s |

### Fitness Scores

- **1.0**: Easy scenario (robot succeeded)
- **100-200**: Moderate difficulty (distant collision)
- **400-600**: Hard scenario (very close collision, 0.17-0.20m)

### Failure Atlas Format

```csv
eval_id,result_type,obs_id,obs_x,obs_y,obs_size,dynamic,min_distance,fitness
0,COLLISION,0,2.059,0.516,0.440,False,0.183,519.21
```

- **eval_id**: Evaluation number (0-49 for full experiment)
- **obs_x, obs_y**: Obstacle position on path from (0,0) to (5,0)
- **obs_size**: Obstacle radius (0.3-0.6m)
- **min_distance**: Closest robot approach (collision < 0.20m)
- **fitness**: Adversarial score (higher = harder scenario)

---

## 🎯 QUICK REFERENCE

### Complete Workflow (Copy-Paste)

**Terminal 1 - Gazebo:**
```bash
pkill -9 -f "gz sim" ; sleep 2
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo empty_world.launch.py
```

**Terminal 2 - Experiment (wait 15s after Terminal 1):**
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python3 scripts/run_drl_audit.py --generations 1 --population 3
```

**When finished:**
```bash
# View results
cat $(ls -t results/failure_atlas_*.csv | head -1)

# Cleanup
pkill -9 -f "gz sim"
pkill -9 -f "run_drl_audit"
```

---

## 📁 OUTPUT FILES

```
~/rv-daff-nshell/
├── results/
│   ├── failure_atlas_YYYYMMDD_HHMMSS.csv  # All collision scenarios
│   └── experiment_summary.txt              # Statistics
├── logs/
│   └── experiment_YYYYMMDD_HHMMSS.log     # Detailed log
└── models/
    └── td3_turtlebot3_goal_nav.zip        # Trained agent
```

---

## ⚙️ SYSTEM CONFIGURATION

### Default Parameters
```python
Start Position: (0, 0)
Goal Position: (5, 0)  
Obstacle Range: x∈[1.0, 4.0], y∈[-1.0, 1.0]
Collision Threshold: 0.20m
Goal Threshold: 0.15m
Evaluation Timeout: 30 seconds
```

### Experiment Sizing

| Config | Evaluations | Runtime | Use Case |
|--------|-------------|---------|----------|
| -g 1 -p 3 | 3 | ~2 min | Quick test |
| -g 2 -p 5 | 10 | ~5 min | Development |
| -g 3 -p 7 | 21 | ~10 min | Small experiment |
| -g 5 -p 10 | 50 | ~25 min | Full experiment |
| -g 10 -p 15 | 150 | ~75 min | Research study |

---

## 🆘 GETTING HELP

1. **Check experiment is running:**
   ```bash
   ps aux | grep run_drl_audit
   ```

2. **View live log:**
   ```bash
   tail -f logs/experiment_$(date +%Y%m%d)*.log
   ```

3. **Check Gazebo status:**
   ```bash
   ros2 node list
   ros2 topic list | grep -E "(scan|odom|cmd_vel)"
   ```

4. **Review system architecture:**
   ```bash
   cat mainprompt.md
   ```

---

## 🎓 SCIENTIFIC VALIDITY

This system implements:
- ✅ **Trained DRL Agent**: TD3 with 100K timesteps
- ✅ **Adversarial Fuzzing**: GA-evolved obstacle configurations  
- ✅ **Constrained Search Space**: Obstacles only on path to goal
- ✅ **Proper Termination**: Goal/Collision/Timeout detection
- ✅ **Reproducibility**: Logged scenarios in failure atlas
- ✅ **Fitness Metrics**: Quantified adversarial difficulty

**Publications:** See mainprompt.md for academic references
