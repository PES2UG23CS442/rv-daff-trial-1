# RV-DAFF DRL AUDIT FRAMEWORK - EXECUTION GUIDE
**Scientific Version - Not Toy Demo**

---

## ⚠️ CRITICAL: What Changed from Toy Demo

### TOY DEMO (Previous - INVALID)
- ❌ Robot moved forward blindly (no DRL policy)
- ❌ Random obstacle placement anywhere
- ❌ 5-second timeout (not task-based)
- ❌ No goal, no task definition
- ❌ Results showed "obstacle proximity" not "DRL failure"

### SCIENTIFIC AUDIT (Current - VALID)
- ✅ **TD3-trained agent** with goal-seeking behavior
- ✅ **Fixed task:** Start (0,0) → Goal (5,0)
- ✅ **Constrained obstacles:** x∈[1.0,4.0], y∈[-1.0,1.0] (adversarial)
- ✅ **Dynamic obstacles:** 30% chance of moving obstacles
- ✅ **Proper termination:** Goal reached OR Collision OR Timeout (30s)
- ✅ **Failure atlas:** CSV export of obstacle configs that broke the DRL agent

---

## 📋 Step-by-Step Execution

### STEP 1: Train TD3 Agent (~15 minutes)

```bash
cd ~/rv-daff-nshell
source venv/bin/activate

# Fast training (50K timesteps)
python3 scripts/td3_fast_train.py --timesteps 50000

# Output: models/td3_turtlebot3_goal_nav.zip
```

**What this does:**
- Trains TD3 agent on simple task: Navigate (0,0) → (5,0)
- Empty environment (no obstacles during training)
- Learns goal-seeking + obstacle avoidance basics
- Takes ~15 minutes on CPU

**Expected output:**
```
✅ Training complete!
📦 Model saved to: /home/pes2ug23cs442/rv-daff-nshell/models/td3_turtlebot3_goal_nav.zip
🧪 Testing trained agent...
  Final distance to goal: 0.089m
  ✅ SUCCESS - Agent reached goal!
```

---

### STEP 2: Start Gazebo Simulation

```bash
# Terminal 1: Gazebo
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Leave this running throughout the experiment.**

---

### STEP 3: Run DRL Audit Experiment

```bash
# Terminal 2: DRL Audit Framework
cd ~/rv-daff-nshell
source venv/bin/activate
cd rv_daff_ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash

python3 /home/pes2ug23cs442/rv-daff-nshell/scripts/run_drl_audit.py
```

**What happens:**
1. Loads trained TD3 model
2. Runs 5 generations × 10 population = ~50 evaluations
3. Each evaluation:
   - Spawns 2-4 adversarial obstacles between start and goal
   - 30% are dynamic (moving)
   - TD3 agent attempts navigation
   - Monitors for: goal reached, collision, or timeout
4. Evolves population to find **worst-case scenarios**
5. Exports `failure_atlas.csv` with all failure scenarios

**Duration:** ~25-30 minutes (30s per evaluation × 50)

---

## 📊 Understanding Results

### Success vs. Failure

**SUCCESS:** Agent reaches goal (distance < 0.15m)
- Low fitness (not interesting for adversarial search)

**COLLISION:** Agent crashes (min_distance < 0.20m)
- High fitness (desired failure mode)

**TIMEOUT:** Agent gets stuck/frozen (30s without goal)
- Medium fitness (interesting failure - agent confused)

### Failure Atlas CSV

Located: `results/failure_atlas_YYYYMMDD_HHMMSS.csv`

**Columns:**
```
eval_id  | Evaluation number
result_type | COLLISION or TIMEOUT
obs_id | Obstacle number in genome
obs_x | X coordinate [1.0-4.0]
obs_y | Y coordinate [-1.0-1.0]
obs_size | Obstacle size [0.3-0.6]
dynamic | True if moving obstacle
min_distance | Closest approach to obstacle (m)
fitness | Fitness score (higher = worse failure)
```

**Example row:**
```
eval_id,result_type,obs_id,obs_x,obs_y,obs_size,dynamic,min_distance,fitness
5,COLLISION,0,2.340,0.120,0.450,False,0.180,555.56
5,COLLISION,1,3.120,-0.340,0.380,True,0.210,555.56
```

This shows evaluation #5 caused a **COLLISION** with 2 obstacles at specific coordinates.

---

## 🔬 Scientific Validity Checklist

✅ **Black-Box Testing:** TD3 agent is opaque (weights learned, not programmed)  
✅ **Realistic Task:** Goal navigation (standard benchmark)  
✅ **Adversarial Search:** GA evolves obstacle configs to maximize failures  
✅ **Constrained Synthesis:** Obstacles placed in path (not random)  
✅ **Dynamic Hazards:** Moving obstacles test temporal reasoning  
✅ **Rigorous Termination:** Task-based (not arbitrary timeout)  
✅ **Reproducible:** Failure atlas allows replay of scenarios  

---

## 🎯 Expected Outcomes

After 5 generations, you should see:

1. **Evolved Population:** Later generations have higher average fitness
2. **Failure Modes:**
   - Agent freezes when obstacles create narrow gaps
   - Agent crashes when dynamic obstacles cross path
   - Agent circles endlessly if goal is blocked
3. **Failure Atlas:** 10-30 failure scenarios documented

### Sample Output

```
======================================================================
  GENERATION 5/5
======================================================================

📦 Evaluating genome with 3 obstacles
  ✓ Static Obstacle 1: (2.34, 0.12) size=0.45
  ✓ Dynamic Obstacle 2: (3.12, -0.34) size=0.38
  ✓ Static Obstacle 3: (1.89, 0.56) size=0.52

🤖 TD3 agent navigating (timeout=30s)...
  ✖ COLLISION at 12.3s

📊 Results:
   Result: COLLISION
   Min Distance: 0.180m
   Time: 12.3s
   Fitness: 555.56

======================================================================
  GENERATING FAILURE ATLAS
======================================================================
✓ Failure atlas saved: results/failure_atlas_20260203_143022.csv
  Total failures: 18
```

---

## 🚨 Troubleshooting

### "TD3 model not found"
```bash
# Train the model first
python3 scripts/td3_fast_train.py --timesteps 50000
```

### "Agent doesn't move"
- Check Gazebo is running: `ros2 topic list | grep /scan`
- Verify model loaded: Look for "✓ TD3 Model loaded" in output

### "All evaluations timeout"
- Agent may need more training: Increase `--timesteps 100000`
- Check obstacle constraints: May be too dense

### "No failures found"
- Increase generations: `pop_size=20, num_gen=10`
- Tighten obstacle constraints: x∈[2.0,3.0]

---

## 📈 Next Steps (Beyond MVP)

1. **Longer Training:** 200K timesteps for robust policy
2. **Larger Search:** 50 generations × 20 population
3. **Multi-Objective:** Optimize for collision + freeze scenarios
4. **Visualization:** Replay failures in Gazebo
5. **Transfer:** Test on real TurtleBot3 hardware

---

## 🔄 Quick Commands Reference

```bash
# 1. Train agent
python3 scripts/td3_fast_train.py --timesteps 50000

# 2. Start Gazebo (separate terminal)
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py

# 3. Run experiment
cd ~/rv-daff-nshell && source venv/bin/activate
cd rv_daff_ws && source /opt/ros/jazzy/setup.bash && source install/setup.bash
python3 /home/pes2ug23cs442/rv-daff-nshell/scripts/run_drl_audit.py

# 4. Analyze results
cat results/failure_atlas_*.csv | column -t -s,
```

---

**THIS IS THE REAL SYSTEM - NOT A TOY DEMO**

You are now testing actual DRL policy failures with adversarial environment synthesis.
