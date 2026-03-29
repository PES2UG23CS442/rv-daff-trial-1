# RV-DAFF Feasibility Trial - 4-Part Project Breakdown (Panel Version)

## Why this document exists
This project was built as a **feasibility trial**: can we practically combine DRL, adversarial fuzzing, and runtime verification to expose safety failures in robot navigation?

This breakdown splits the system into **4 explainable parts** so each team member can present one clear ownership area.

---

## 30-second system nutshell (opening slide)
We evaluate a trained TurtleBot3 navigation policy under adversarially generated obstacle scenarios.

Flow:
1. **Simulation & Bridge** sets up/reset world and obstacles in Gazebo.
2. **DRL Policy** controls robot toward a fixed goal.
3. **Adversarial Fuzzer (GA)** evolves obstacle placements to make the policy fail.
4. **Runtime Audit & Results** classifies outcomes (success/collision/timeout) and exports a failure atlas.

This gives reproducible evidence of where learned behavior breaks.

---

## Part 1 - Simulation & Bridge Infrastructure

### What this part does
This part is the **execution environment backbone**. It launches Gazebo, spawns/deletes obstacles, bridges simulator data to ROS 2 topics, and keeps each test resettable and repeatable.

### Why it matters for feasibility
Without deterministic environment control, adversarial testing is not scientific. This part proves we can run many trials automatically without manual world editing.

### Main libraries/technologies
- ROS 2 Jazzy (`rclpy`)
- Gazebo Sim/Harmonic (`gz service`, `ros_gz_sim`, `ros_gz_bridge`)
- Python `subprocess`, shell orchestration

### Core files connected to this part
- `rv_daff_ws/src/rv_daff_bridge/rv_daff_bridge/bridge_node.py`
- `rv_daff_ws/src/rv_daff_bridge/rv_daff_bridge/bridge_node_gz.py`
- `scripts/launch_empty_world.sh`
- `scripts/launch_complete_system.sh`
- `scripts/test_spawn_obstacle.py`
- `scripts/test_integration.py`
- `worlds/empty_world.world`

### How it works (simple sequence)
1. Launch world + TurtleBot3.
2. For each genome, create obstacle SDF.
3. Spawn obstacles via Gazebo world services.
4. Publish/bridge ROS topics (`/scan`, `/odom`, `/cmd_vel`).
5. Remove obstacles and reset for next evaluation.

### Interfaces this part provides
- World control services: create/remove entities.
- Topic bridge: sensor and control streams needed by policy + monitor.

### Code size (this part)
**712 LOC total** (primary implementation files).

---

## Part 2 - DRL Policy Training & Control Layer

### What this part does
This part is the **robot brain**. It trains (or loads) a TD3 policy to solve a fixed navigation task from start to goal, then emits motion commands during evaluation.

### Why it matters for feasibility
The trial is meaningful only if we test a real learned policy (not scripted forward motion). This part makes the benchmark scientifically relevant.

### Main libraries/technologies
- `stable-baselines3` (TD3)
- `torch`
- `numpy`, `gymnasium`
- ROS 2 messages for control and state

### Core files connected to this part
- `scripts/td3_fast_train.py`
- `scripts/train_td3_agent.py`
- `rv_daff_ws/src/rv_daff_bridge/rv_daff_bridge/td3_agent_node.py`
- Model artifact used by pipeline: `models/td3_turtlebot3_goal_nav.zip`

### How it works (simple sequence)
1. Define task: `(0,0) -> (5,0)`.
2. Train TD3 in simulation observations/action space.
3. Save model checkpoint.
4. During audits, load model and infer action each control step.
5. Publish velocity commands while monitor tracks safety.

### Interfaces this part consumes/provides
- Consumes: `/scan`, `/odom` observations.
- Publishes: `/cmd_vel` commands.
- Produces: trained model checkpoints.

### Code size (this part)
**652 LOC total**.

---

## Part 3 - Adversarial Fuzzer (Genetic Algorithm Search)

### What this part does
This part is the **adversary engine**. It evolves obstacle configurations (position/size/dynamics) to maximize failure likelihood or safety margin violations.

### Why it matters for feasibility
Random testing is weak. This part demonstrates **targeted search pressure** toward hard scenarios, which is the core contribution of RV-DAFF.

### Main libraries/technologies
- `DEAP` (GA operators, selection, mutation, crossover)
- `numpy`, `random`
- `colorama` (live dashboard visibility)

### Core files connected to this part
- `rv_daff_ws/src/rv_daff_fuzzer/rv_daff_fuzzer/fuzzer_enhanced.py`
- `rv_daff_ws/src/rv_daff_fuzzer/rv_daff_fuzzer/fuzzer_node.py`

### How it works (simple sequence)
1. Generate initial obstacle genomes.
2. Execute each genome through simulation loop.
3. Receive fitness from safety outcome metrics.
4. Select + crossover + mutate.
5. Repeat across generations; preserve difficult cases.

### Interfaces this part uses
- Sends genome proposals to bridge/execution loop.
- Receives per-evaluation results (distance, outcome, fitness).

### Code size (this part)
**692 LOC total**.

---

## Part 4 - Runtime Verification, Audit Orchestration & Results

### What this part does
This is the **experiment brain + evidence layer**. It coordinates end-to-end execution, applies runtime safety/liveness checks, classifies outcomes, and exports panel-ready artifacts.

### Why it matters for feasibility
This part proves we can go from “scenario generation” to “measurable, reproducible evidence” in one automated loop.

### Main libraries/technologies
- ROS 2 (`rclpy`, sensor/odometry subscriptions)
- `stable-baselines3` inference in integrated runner
- `deap` inside unified audit pipeline
- `csv`, `json`, logging, shell automation

### Core files connected to this part
- `scripts/run_drl_audit.py` (main scientific integrated runner)
- `rv_daff_ws/src/rv_daff_monitor/rv_daff_monitor/monitor_node.py`
- `run_experiment.sh`
- `TEST_RUN.sh`
- `scripts/orchestrator.py`
- `scripts/run_complete_demo.py`
- `scripts/visualize_results.py`
- `scripts/verify_installation.py`

### How it works (simple sequence)
1. Validate prerequisites, launch system, load TD3 model.
2. For each GA candidate: reset robot/world, spawn obstacles.
3. Monitor `min_distance`, goal status, timeout.
4. Label outcome: `SUCCESS`, `COLLISION`, or `TIMEOUT`.
5. Compute fitness and drive next generation.
6. Export `failure_atlas_*.csv` and logs.

### Interfaces and outputs
- Subscribes: `/scan`, `/odom`
- Publishes: `/cmd_vel`
- Outputs:
  - `results/failure_atlas_*.csv`
  - `logs/experiment_*.log`
  - optional JSON/plots from analysis scripts

### Code size (this part)
**1972 LOC total**.

---

## Cross-part connection map (what to explain to panel)
- **Part 1** enables controlled simulation execution.
- **Part 2** supplies real learned behavior to be tested.
- **Part 3** intentionally searches for breaking cases.
- **Part 4** verifies and records evidence.

Together, this forms a closed loop:
**Generate adversary -> Execute -> Verify -> Learn harder adversary -> Report evidence**.

---

## Total code footprint (for feasibility trial)
Using primary implementation files in this breakdown:
- Part 1: 712 LOC
- Part 2: 652 LOC
- Part 3: 692 LOC
- Part 4: 1972 LOC

**Total: 4028 LOC**

> Note: `scripts/run_drl_audit.py` is an integrated script that touches multiple concerns; for presentation clarity it is counted under Part 4 (orchestration/evidence).

---

## Suggested 4-member speaking plan (easy to present)

### Presenter 1 (Part 1): "Environment Control"
Focus on reproducibility: world reset, obstacle spawn/delete, ROS-Gazebo bridge.

### Presenter 2 (Part 2): "Policy Under Test"
Focus on TD3 training objective, observation/action, why this is not a toy scripted controller.

### Presenter 3 (Part 3): "Adversarial Search"
Focus on genome design, DEAP evolution, why GA finds stronger failures than random testing.

### Presenter 4 (Part 4): "Verification & Evidence"
Focus on runtime properties, outcome labels, failure atlas, and what the results mean for safety claims.

---

## What to highlight as project feasibility proof
1. **End-to-end automation works** (one-click script + multi-terminal fallback).
2. **Scientific constraints exist** (fixed task, bounded adversarial placement, explicit termination rules).
3. **Results are reproducible** (failure atlas stores exact coordinates/configurations).
4. **System is extensible** (new properties, larger GA budgets, alternative policies, hardware transfer path).

---

## Final presentation tip
Avoid describing this as “we made a robot avoid obstacles.”  
Describe it as: **“We built a reproducible adversarial verification loop for black-box DRL policies.”**

That framing aligns with research feasibility and panel expectations.
