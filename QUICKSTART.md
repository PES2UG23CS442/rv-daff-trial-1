# RV-DAFF Quick Start Guide

## ✅ Installation Complete - What We Have

### 1. **Project Structure**
```
rv-daff-nshell/
├── venv/                          # Python virtual environment (ACTIVE)
├── rv_daff_ws/                    # ROS 2 workspace (BUILT ✓)
│   ├── src/
│   │   ├── rv_daff_bridge/       # Module B: Simulation Orchestrator
│   │   ├── rv_daff_monitor/      # Module C: LTL Runtime Monitor
│   │   └── rv_daff_fuzzer/       # Module A: GA Fuzzer
│   ├── build/
│   └── install/
├── scripts/
│   ├── train_td3_agent.py        # 15-min DRL training
│   ├── bridge_template.py        # Standalone bridge test
│   └── setup_env.sh              # Environment setup helper
├── config/
├── results/                       # GA results stored here
└── progress_status/               # Session tracking
```

### 2. **Dependencies Installed** ✅
- ✅ ROS 2 Jazzy (pre-installed on system)
- ✅ Python 3.12 + venv
- ✅ stable-baselines3 2.2.1 (TD3 agent)
- ✅ DEAP 1.4.1 (Genetic algorithms)
- ✅ NumPy, Pandas, Matplotlib, SciPy, Gymnasium
- ✅ PyTorch 2.10 (CPU)
- ✅ colcon (ROS 2 build tool)

### 3. **Core Modules Implemented** ✅

#### **Module A: Fuzzer (GA)**
- File: `rv_daff_ws/src/rv_daff_fuzzer/rv_daff_fuzzer/fuzzer_node.py`
- Status: ✅ TESTED & WORKING
- Features:
  - DEAP-based genetic algorithm
  - Population: 10, Generations: 5
  - Genome: [x1, y1, x2, y2] - 2 obstacle positions
  - Fitness function: Maximize near-misses
  - JSON output with evolution stats

#### **Module B: Bridge (Simulation Orchestrator)**
- File: `rv_daff_ws/src/rv_daff_bridge/rv_daff_bridge/bridge_node.py`
- Status: ✅ IMPLEMENTED (needs Gazebo testing)
- Features:
  - Gazebo spawn/delete service clients
  - SDF XML generation for obstacles
  - Genome parser
  - Cleanup management

#### **Module C: Monitor (LTL Verification)**
- File: `rv_daff_ws/src/rv_daff_monitor/rv_daff_monitor/monitor_node.py`
- Status: ✅ IMPLEMENTED (needs sensor testing)
- Features:
  - Safety property: G(dist > 0.25m)
  - Liveness property: F(dist_to_goal < 0.1m)
  - Fitness calculation for GA
  - Real-time monitoring

### 4. **TD3 Agent Training Script** ✅
- File: `scripts/train_td3_agent.py`
- Purpose: Generate baseline navigation policy (15-min training)
- Status: Ready to run

---

## 🚀 How to Use

### **Environment Setup** (Run this in every new terminal)
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
source /opt/ros/jazzy/setup.bash
source rv_daff_ws/install/setup.bash
export TURTLEBOT3_MODEL=burger
```

Or use the helper script:
```bash
source ~/rv-daff-nshell/setup_env.sh
```

### **Test Individual Modules**

#### 1. Test Fuzzer (Standalone)
```bash
ros2 run rv_daff_fuzzer fuzzer_node
```
✅ **Verified Working** - Outputs results to `results/` folder

#### 2. Train TD3 Agent (Optional - 15 min)
```bash
cd ~/rv-daff-nshell
source venv/bin/activate
python scripts/train_td3_agent.py --train --timesteps 50000
```

#### 3. Test Bridge Node (Requires Gazebo)
```bash
# Terminal 1: Start Gazebo
gazebo --verbose

# Terminal 2: Run bridge
ros2 run rv_daff_bridge bridge_node
```

#### 4. Test Monitor Node (Requires Robot)
```bash
ros2 run rv_daff_monitor monitor_node
```

---

## 📋 Next Steps for MVP

### **Immediate (Today)**
1. ✅ Verify all dependencies installed
2. ✅ Test fuzzer standalone (DONE)
3. ⏳ Install/test Gazebo Classic
4. ⏳ Test TurtleBot3 simulation
5. ⏳ Create integration launch file

### **Tomorrow**
1. Connect Bridge ↔ Gazebo
2. Test obstacle spawning
3. Integrate Monitor with sensors
4. Create 30-second evaluation loop

### **Day 3-4**
1. Full end-to-end pipeline
2. Connect Fuzzer → Bridge → Monitor
3. Implement TD3 agent interface
4. Run complete GA (Pop=10, Gen=5)

### **Day 5**
1. Analyze failure scenarios
2. Generate visualizations
3. Create counter-example database
4. Final report

---

## 🐛 Known Issues & Workarounds

### Issue 1: APT Conflict with ROS 2 Repository
- **Problem**: Signed-By conflict prevents apt install
- **Workaround**: Use pip in venv for Python packages
- **Status**: Resolved for Python deps, ROS packages pre-installed

### Issue 2: Gazebo Not Installed
- **Problem**: Gazebo Classic not available via apt
- **Next Step**: Try installing via ROS 2 packages or snap
- **Command**: `sudo snap install gazebo --classic`

### Issue 3: TurtleBot3 Packages
- **Problem**: Not verified if installed
- **Check**: `ros2 pkg list | grep turtlebot3`
- **Install**: Requires fixing APT or using rosdep

---

## 📊 Progress: **60% Complete**

- ✅ Infrastructure & Setup
- ✅ All 3 core modules implemented
- ✅ Python dependencies
- ✅ ROS 2 workspace built
- ⏳ Gazebo integration pending
- ⏳ End-to-end testing pending

---

## 🎯 MVP Specifications (From Clarifications)

| Parameter | Value |
|-----------|-------|
| DRL Agent | TD3 (pre-trained or 15-min warmup) |
| Simulator | Gazebo Classic 11 |
| Robot | TurtleBot3 Burger |
| Eval Time | T = 30s per run |
| Early Exit | On collision or goal |
| Population | 10 individuals |
| Generations | 5 |
| Fitness | 1 / (min_distance + ε) |

---

## 📝 Useful Commands

```bash
# Check ROS 2 packages
ros2 pkg list

# List nodes
ros2 node list

# Check topics
ros2 topic list

# View results
cat results/fuzzing_results_*.json | jq

# Rebuild workspace
cd rv_daff_ws && colcon build --symlink-install

# Test Python environment
python -c "import stable_baselines3, deap; print('✅ All imports OK')"
```

---

## 💡 Tips
- Always source both ROS 2 and workspace setup files
- Use `--symlink-install` for faster iteration
- Results auto-saved with timestamps
- Fuzzer runs headless (no GUI needed for testing)
