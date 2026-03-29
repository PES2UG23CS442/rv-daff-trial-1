# RV-DAFF Library Selection & Usage Rationale

## 1) Purpose of this document
This file lists the libraries/frameworks used in RV-DAFF, explains exactly where/how each is used, and justifies why each was selected versus common alternatives.

---

## 2) Core dependency map (high-level)

### 2.1 Robotics middleware and simulation
- ROS 2 Jazzy (`rclpy`, ROS message packages)
- Gazebo Sim/Harmonic toolchain (`gz`, `ros_gz_sim`, `ros_gz_bridge` in runtime commands)

### 2.2 DRL and numerical stack
- `stable-baselines3` (TD3)
- `torch`
- `numpy`
- `gymnasium`

### 2.3 Search-based testing / GA
- `deap`

### 2.4 Runtime UX and reporting
- `colorama`, `rich`, `tqdm`
- Python stdlib: `csv`, `json`, `datetime`, `subprocess`, etc.

### 2.5 Analysis/plotting support
- `pandas`, `matplotlib`, `scipy`

### 2.6 Testing/lint ecosystem
- `pytest`, `ament_flake8`, `ament_pep257`, `ament_copyright`

---

## 3) Exact library usage (detailed)

## 3.1 ROS 2 Python API (`rclpy`)
**Used in:** bridge, monitor, fuzzer nodes, and integrated audit runner.

**Exact usage:**
- Node lifecycle and spinning.
- Topic pub/sub for `/scan`, `/odom`, `/cmd_vel`.
- Timers for control loops and monitor callbacks.

**Why chosen:**
- Native ROS 2 Python API.
- Direct integration with TurtleBot3 ecosystem.
- Best fit for fast MVP iteration.

**Why not alternatives:**
- `rclcpp` (C++) offers higher performance but slower development speed for a 5-day feasibility sprint.

---

## 3.2 ROS message/service packages
### `sensor_msgs`, `nav_msgs`, `geometry_msgs`, `std_msgs`, `std_srvs`, `gazebo_msgs`

**Used for:**
- LiDAR, odometry, command velocity, monitor signals, reset/spawn service paths in modular node variants.

**Why chosen:**
- Standard ROS interfaces, interoperability with existing tooling.

**Why not custom messages everywhere:**
- Standard types reduce integration cost and debugging overhead.

---

## 3.3 Gazebo runtime (`gz` CLI + ROS-GZ bridge stack)

**Used in:** integrated runtime for entity spawn/remove and world manipulation.

**Exact usage:**
- `gz service -s /world/default/create ...`
- `gz service -s /world/default/remove ...`

**Why chosen:**
- Matches ROS 2 Jazzy deployment reality on current setup.
- Enables programmatic environment synthesis without manual GUI interaction.

**Why not only legacy Gazebo Classic APIs:**
- Environment/tooling availability favored Harmonic-style interfaces in this project context.

---

## 3.4 Stable-Baselines3 (`stable_baselines3`) - TD3

**Used in:** `scripts/td3_fast_train.py`, `scripts/train_td3_agent.py`, `scripts/run_drl_audit.py`.

**Exact usage:**
- TD3 model training and saving.
- Deterministic policy inference during evaluation.

**Why chosen:**
- Reliable, well-documented DRL baselines.
- Fast to integrate for benchmark reproducibility.
- TD3 is strong for continuous action control (linear/angular velocity).

**Why not alternatives:**
- `RLlib`: powerful but heavier infrastructure.
- `CleanRL`: lightweight but requires more boilerplate for equivalent setup.
- PPO could work, but TD3 is better aligned for deterministic continuous control in this setup.

---

## 3.5 PyTorch (`torch`)

**Used as backend for:** SB3 models.

**Exact usage:**
- Neural network training/inference engine under TD3.

**Why chosen:**
- Native SB3 backend.
- Strong ecosystem and CPU/GPU support.

**Why not TensorFlow/JAX in this MVP:**
- Would require switching policy stack or re-engineering training pipeline.

---

## 3.6 DEAP (`deap`)

**Used in:** fuzzer and integrated audit loop.

**Exact usage:**
- `creator` for individual/fitness classes.
- `toolbox` registration for initialize/evaluate/select/mate/mutate.
- tournament selection + two-point crossover + mutation.

**Why chosen:**
- Mature GA toolkit with minimal boilerplate.
- Excellent for search-based software testing prototypes.

**Why not alternatives:**
- `PyGAD` is simpler but less flexible for custom evolutionary flows.
- Writing GA from scratch increases bug risk and engineering time.

---

## 3.7 NumPy (`numpy`)

**Used in:** monitor, policy observation processing, geometry, thresholds, vector operations.

**Exact usage:**
- Distance computations, angle normalization, observation vector assembly.
- LiDAR cleaning (`nan`/`inf` handling).

**Why chosen:**
- Standard numerical base in robotics/ML Python.

**Why not pure Python math only:**
- Lower performance, reduced clarity for vectorized operations.

---

## 3.8 Gymnasium (`gymnasium`)

**Used in:** training scripts for RL environment shape.

**Why chosen:**
- Current maintained environment API compatible with SB3.

**Why not old `gym`:**
- `gymnasium` is the maintained successor with cleaner compatibility trajectory.

---

## 3.9 Color and console UI: `colorama`, `rich`, `tqdm`

**Used for:**
- readable live logs/dashboard and progress visibility.

**Why chosen:**
- Faster debugging and better demo/panel readability.

**Why not plain print only:**
- hard to track failures over long runs.

---

## 3.10 Data/analysis stack: `pandas`, `matplotlib`, `scipy`

**Used for:**
- offline result analysis and plotting support scripts.

**Why chosen:**
- de-facto scientific Python stack.

**Why not custom plotting/data parsing:**
- unnecessary development overhead and lower maintainability.

---

## 3.11 Test/quality stack: `pytest`, `ament_*`

**Used for:**
- package linting and ROS package quality checks.

**Why chosen:**
- standard ROS 2 package quality baseline.

---

## 4) Python standard library usage (important supporting role)

Key stdlib modules used across scripts:
- `subprocess`: calls Gazebo services and launch commands.
- `csv`, `json`: structured results export.
- `datetime`, `time`: run timestamps and timeout logic.
- `os`, `pathlib`, `glob`: file and model path handling.
- `argparse`: CLI parsing in utility scripts.

These are essential for orchestration and reproducibility.

---

## 5) Dependency source summary

## 5.1 Pinned/declared Python requirements
From `requirements.txt`:
- stable-baselines3==2.2.1
- torch>=2.0.0
- deap==1.4.1
- numpy>=1.24.0
- matplotlib>=3.7.0
- pandas>=2.0.0
- scipy>=1.10.0
- gymnasium>=0.29.0
- pyyaml

## 5.2 ROS package dependencies
Declared in package.xml files across bridge/fuzzer/monitor:
- rclpy, std_msgs, geometry_msgs, nav_msgs, sensor_msgs, gazebo_msgs
- test dependencies: ament lint + pytest

---

## 6) Why this stack was right for a feasibility trial

1. **Speed to integration**: SB3 + DEAP + ROS2 Python gave fast prototyping.
2. **Scientific traceability**: structured logs + CSV outputs + deterministic scripts.
3. **Operational realism**: real simulator interfaces and real policy inference.
4. **Future extensibility**: can scale to larger experiments without full rewrite.

---

## 7) Tradeoffs and what could be upgraded later

1. Consolidate threshold values across monitor and integrated runner.
2. Promote true dynamic obstacle plugins from placeholder behavior.
3. Optionally migrate heavy runtime loops to C++ for performance.
4. Add experiment tracking framework (e.g., MLflow/W&B) for large studies.

---

## 8) One-line panel takeaway
The chosen libraries were not random: each was selected to maximize **integration speed, reproducibility, and scientific validity** under MVP timeline constraints.
