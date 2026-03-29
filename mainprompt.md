### SYSTEM ARCHITECTURE SPECIFICATION: RV-DAFF (Project Sprint: 5 Days)

**Role:** You are acting as the Lead Systems Architect & Senior Robotics Engineer. 
**Project Title:** Runtime Verification-Driven Adversarial Fuzzing Framework (RV-DAFF).
**Mission:** Design and implement a Minimum Viable Product (MVP) to identify safety-critical failure modes in Deep Reinforcement Learning (DRL) navigation policies through search-based adversarial environment synthesis.

---

### 1. SYSTEM CONTEXT & DESIGN PHILOSOPHY
We are addressing the "Black-Box Verification Problem." Standard DRL agents (TD3/PPO) on TurtleBot3 exhibit stochastic behaviors that cannot be verified via static code analysis. Our solution is a closed-loop "Attack-and-Audit" pipeline.
- **The Core Novelty:** Using the output of a Formal Runtime Monitor (LTL-based) as the "Fitness Function" for a Search-Based Software Testing (SBST) engine.

---

### 2. TECHNICAL STACK (VM TARGET: UBUNTU 24.04)
- **Middleware:** ROS 2 Jazzy (Communication via Pub/Sub and Services).
- **Simulation:** Gazebo 11 (Running in --headless mode).
- **Control Policy:** Stable Baselines3 (SB3) wrapping a TD3 Policy Network.
- **Fuzzing Engine:** Python-based Genetic Algorithm using the DEAP library.
- **Verification Engine:** Discrete-time LTL monitor implemented as a synchronous ROS 2 Node.

---

### 3. MODULAR ARCHITECTURE (THE THREE PILLARS)

#### **Module A: The Adversary (Genetic Algorithm Fuzzer)**
- **Genome Definition:** $X = [w_p, w_s, f, n]$. 
    - $w_p$: Wall/Obstacle coordinates $(x, y)$.
    - $w_s$: Dynamic obstacle velocity $(m/s)$.
    - $f$: Surface friction coefficient.
    - $n$: LiDAR Gaussian noise magnitude.
- **Objective:** Maximize "Safety Violation Probability."
- **Fitness Function:** $F(X) = 1 / (\text{min\_distance\_to\_obstacle} + \epsilon)$. High fitness = near-miss or collision.

#### **Module B: The Bridge (Simulation Orchestrator)**
- **Responsibility:** Atomic state management.
- **Interface:** ROS 2 Service Client (`/reset_simulation`, `/spawn_entity`).
- **Logic:** 1. Parse Genome from Fuzzer. 
    2. Generate `.sdf` or `.world` file overlay.
    3. Trigger simulation reset.
    4. Sync simulation clock with ROS 2 `/clock` to ensure deterministic evaluation.

#### **Module C: The Judge (LTL Runtime Monitor)**
- **Logic:** Evaluates trace $\sigma$ against LTL Property $\phi$.
- **Primary Property:** $\phi = G(\text{dist} > 0.25m)$ (Safety) $\land$ $F(\text{dist\_to\_goal} < 0.1m)$ (Liveness).
- **Implementation:** Monitor consumes `sensor_msgs/LaserScan` and `nav_msgs/Odometry`. It outputs a boolean `violation_flag` and a float `safety_margin`.

---

### 4. DATA FLOW & INTEGRATION
1. **Adversary** selects a population of Genomes.
2. **Bridge** executes a headless Gazebo run for each Genome.
3. **DRL Agent** navigates the environment for $T$ seconds.
4. **Judge** monitors the stream and logs the `min_distance`.
5. **Adversary** receives results, performs Crossover/Mutation, and generates the next generation.

---

### 5. EXECUTION PLAN (5-DAY NUTSHELL)

**Day 1: Infrastructure & Agent Integration**
- Provision ROS 2 Jazzy. Integrate a pre-trained TD3 policy for TurtleBot3. Verify "Point A to Point B" navigation in a static world.

**Day 2: The "God" Script (The Bridge)**
- Develop the Python script to talk to Gazebo services. Must be able to spawn/delete obstacles programmatically without restarting the ROS core.

**Day 3: Formal Monitor & LTL Implementation**
- Script the LTL monitor node. Implement the mathematical transition from 'Safe' to 'Violation' state based on LiDAR thresholds.

**Day 4: Evolutionary Loop (The Fuzzer)**
- Integrate the DEAP library. Connect the GA output to the Bridge input. Ensure the loop can run "headless" overnight.

**Day 5: Analysis & Result Aggregation**
- Generate a failure database. Extract "Counter-Example" scenarios where the DRL agent failed the formal property.

---

### YOUR FIRST TASK:
1. Initialize the project structure. Provide the directory layout for a clean ROS 2 workspace (`rv_daff_ws`).
2. Give me a `docker-compose` or a list of `apt-get` commands for a fresh Ubuntu 24.04 VM to ensure all dependencies (SB3, Gazebo, ROS 2, DEAP) are locked in.
3. Provide a Python template for the **Bridge Script** that can spawn a simple box obstacle at a specific $(x, y)$ coordinate in Gazebo via ROS 2 CLI or Service calls.