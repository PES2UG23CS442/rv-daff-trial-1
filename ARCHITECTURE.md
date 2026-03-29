# RV-DAFF System Architecture

## High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             RV-DAFF System                                  │
│                   (Runtime Verification + DRL + Fuzzing)                    │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  USER INTERFACE                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌────────────────────────────────────────────────────────────────┐        │
│  │             🎯 Live Dashboard (Console Output)                 │        │
│  ├────────────────────────────────────────────────────────────────┤        │
│  │ Gen | Ind | Min_Dist | Result    | Fitness | Time             │        │
│  │ 0   | 1   | 0.512    | PASS      | 3.456   | 30.12s           │        │
│  │ 0   | 2   | 0.198    | COLLISION | 8.921   | 12.34s  ← RED    │        │
│  │ 0   | 3   | 0.340    | FAIL      | 5.123   | 30.05s  ← YELLOW │        │
│  └────────────────────────────────────────────────────────────────┘        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  MODULE A: GENETIC ALGORITHM FUZZER                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐      ┌─────────────────┐      ┌──────────────────┐   │
│  │  Population     │─────▶│   Evaluation    │─────▶│   Selection      │   │
│  │  Generation     │      │   (Bridge Call) │      │   (Tournament)   │   │
│  └─────────────────┘      └─────────────────┘      └──────────────────┘   │
│           ▲                                                  │              │
│           │                                                  ▼              │
│  ┌─────────────────┐      ┌─────────────────┐      ┌──────────────────┐   │
│  │  Mutation +     │◀─────│  Fitness        │◀─────│  Crossover       │   │
│  │  Next Gen       │      │  Assignment     │      │  Offspring       │   │
│  └─────────────────┘      └─────────────────┘      └──────────────────┘   │
│                                   ▲                                         │
│                                   │                                         │
│                         Genome: [(x1,y1,s1), (x2,y2,s2), ...]             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     │ ROS 2 Service Call
                                     │ /bridge/execute_genome
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  MODULE B: SIMULATION BRIDGE                                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────┐       │
│  │  Services:                                                      │       │
│  │  • /bridge/spawn_obstacle   (SpawnObstacle)                    │       │
│  │  • /bridge/delete_obstacle  (DeleteObstacle)                   │       │
│  │  • /bridge/execute_genome   (ExecuteGenome)                    │       │
│  │  • /bridge/reset_simulation (Empty)                            │       │
│  └─────────────────────────────────────────────────────────────────┘       │
│                                                                             │
│  ┌──────────────┐     ┌──────────────┐     ┌───────────────┐             │
│  │ Parse Genome │────▶│ Generate SDF │────▶│ Spawn in      │             │
│  │              │     │ XML          │     │ Gazebo        │             │
│  └──────────────┘     └──────────────┘     └───────────────┘             │
│                                                      │                      │
│                                                      ▼                      │
│  ┌──────────────┐     ┌──────────────┐     ┌───────────────┐             │
│  │ Cleanup      │◀────│ Collect      │◀────│ Run TD3 Agent │             │
│  │ (Delete)     │     │ Results      │     │ (30 seconds)  │             │
│  └──────────────┘     └──────────────┘     └───────────────┘             │
│                               │                      │                      │
│                               │                      │ pub: /cmd_vel       │
│                               │                      ▼                      │
│                               │              ┌───────────────┐             │
│                               │              │  Gazebo       │             │
│                               │              │  Simulation   │             │
│                               │              └───────────────┘             │
│                               │                      │                      │
│                               └──────────────────────┘                      │
│                                        │                                    │
└────────────────────────────────────────│────────────────────────────────────┘
                                         │
                                         │ Monitor Feedback
                                         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  MODULE C: LTL RUNTIME MONITOR                                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────────┐           ┌──────────────────────┐              │
│  │  Subscribe to:       │           │  LTL Properties:     │              │
│  │  • /scan (LiDAR)     │           │  • G(dist > 0.25m)  │              │
│  │  • /odom (Odometry)  │           │  • F(dist_to_goal   │              │
│  └──────────────────────┘           │      < 0.1m)        │              │
│           │                          └──────────────────────┘              │
│           │                                   │                             │
│           ▼                                   ▼                             │
│  ┌─────────────────────────────────────────────────────────┐              │
│  │            Runtime Verification Engine                  │              │
│  │                                                          │              │
│  │  For each timestep:                                     │              │
│  │  1. Read sensor data (LiDAR, odometry)                 │              │
│  │  2. Calculate min_distance to obstacles                │              │
│  │  3. Calculate distance to goal                          │              │
│  │  4. Check safety violation: dist < 0.25m?             │              │
│  │  5. Check goal reached: dist_to_goal < 0.1m?          │              │
│  │  6. Update fitness calculation                          │              │
│  └─────────────────────────────────────────────────────────┘              │
│                               │                                             │
│                               ▼                                             │
│  ┌─────────────────────────────────────────────────────────┐              │
│  │  Publish to: /monitor/result                            │              │
│  │  {                                                      │              │
│  │    "min_distance": 0.237,                              │              │
│  │    "safety_violated": true,                            │              │
│  │    "goal_reached": false,                              │              │
│  │    "fitness": 8.921                                    │              │
│  │  }                                                      │              │
│  └─────────────────────────────────────────────────────────┘              │
│                               │                                             │
└───────────────────────────────│─────────────────────────────────────────────┘
                                │
                                │ Fitness Feedback
                                ▼
                        [Back to Fuzzer]
```

## Data Flow Sequence

```
1. INITIALIZATION
   ├─ Fuzzer generates initial population (10 genomes)
   ├─ Each genome = [(x1,y1,size1), (x2,y2,size2)]
   └─ Start evaluation loop

2. EVALUATION (for each genome)
   ├─ Fuzzer calls /bridge/execute_genome(genome)
   │
   ├─ Bridge receives genome
   │   ├─ Generate SDF XML for obstacles
   │   ├─ Spawn obstacles in Gazebo
   │   ├─ Reset robot to start position
   │   └─ Activate TD3 agent
   │
   ├─ Simulation runs (max 30 seconds)
   │   ├─ TD3 publishes /cmd_vel commands
   │   ├─ Gazebo updates physics
   │   ├─ Robot moves, sensors publish data
   │   │   ├─ /scan (LiDAR points)
   │   │   └─ /odom (position, velocity)
   │   │
   │   └─ Monitor subscribes to sensors
   │       ├─ Calculate min_distance
   │       ├─ Check safety: dist < 0.25m?
   │       ├─ Check goal: dist_to_goal < 0.1m?
   │       └─ Publish /monitor/result
   │
   ├─ Bridge collects monitor results
   │   ├─ Delete spawned obstacles
   │   └─ Return fitness to fuzzer
   │
   └─ Fuzzer receives fitness
       └─ Update dashboard with results

3. EVOLUTION
   ├─ After all 10 genomes evaluated
   ├─ Select best performers (tournament)
   ├─ Apply crossover (mate selected genomes)
   ├─ Apply mutation (Gaussian noise)
   └─ Create next generation → Go to step 2

4. TERMINATION
   ├─ After 5 generations (50 evaluations)
   ├─ Save results to JSON
   │   ├─ Best genome (highest fitness)
   │   ├─ All failure scenarios
   │   └─ Fitness evolution history
   └─ Display final report
```

## Component Communication

```
┌────────────┐
│  Fuzzer    │
└────┬───────┘
     │
     │ ROS 2 Service Call
     │ /bridge/execute_genome
     │
     ▼
┌────────────┐
│  Bridge    │──────────────┐
└────┬───────┘              │
     │                      │ Gazebo Services
     │ Subscribe            │ (spawn/delete)
     │ /monitor/result      │
     │                      ▼
     │              ┌──────────────┐
     │              │   Gazebo     │
     │              │  Simulator   │
     │              └──────┬───────┘
     │                     │
     │                     │ Topics:
     │                     │ /scan, /odom
     │                     │ /cmd_vel
     │                     │
     ▼                     ▼
┌────────────┐      ┌──────────────┐
│  Monitor   │◀─────│   TD3 Agent  │
└────────────┘      └──────────────┘
     │
     │ Publish
     │ /monitor/result
     │
     └────────▶ [Back to Bridge]
```

## ROS 2 Topic/Service Map

### Topics
```
/scan                  [sensor_msgs/LaserScan]
  └─ Publisher: Gazebo LiDAR plugin
  └─ Subscriber: Monitor Node

/odom                  [nav_msgs/Odometry]
  └─ Publisher: Gazebo diff_drive plugin
  └─ Subscriber: Monitor Node

/cmd_vel               [geometry_msgs/Twist]
  └─ Publisher: TD3 Agent (via Bridge)
  └─ Subscriber: Gazebo robot controller

/monitor/result        [custom message]
  └─ Publisher: Monitor Node
  └─ Subscriber: Bridge Node
```

### Services
```
/bridge/spawn_obstacle         [rv_daff_bridge/SpawnObstacle]
  └─ Request: {x: float, y: float, size: float}
  └─ Response: {success: bool, obstacle_id: string}

/bridge/delete_obstacle        [rv_daff_bridge/DeleteObstacle]
  └─ Request: {obstacle_id: string}
  └─ Response: {success: bool}

/bridge/execute_genome         [rv_daff_bridge/ExecuteGenome]
  └─ Request: {genome: Obstacle[]}
  └─ Response: {fitness: float, min_dist: float, ...}

/bridge/reset_simulation       [std_srvs/Empty]
  └─ Request: {}
  └─ Response: {}
```

## File Structure

```
rv-daff-nshell/
│
├── venv/                          # Python virtual environment
│   └── bin/activate               # Activation script
│
├── rv_daff_ws/                    # ROS 2 workspace
│   ├── src/
│   │   ├── rv_daff_fuzzer/        # Module A
│   │   │   ├── rv_daff_fuzzer/
│   │   │   │   ├── fuzzer_enhanced.py    ⭐ (Live Dashboard)
│   │   │   │   └── fuzzer_node.py
│   │   │   ├── launch/
│   │   │   │   └── rv_daff_system.launch.py
│   │   │   └── setup.py
│   │   │
│   │   ├── rv_daff_bridge/        # Module B
│   │   │   ├── rv_daff_bridge/
│   │   │   │   └── bridge_node.py
│   │   │   └── setup.py
│   │   │
│   │   └── rv_daff_monitor/       # Module C
│   │       ├── rv_daff_monitor/
│   │       │   └── monitor_node.py
│   │       └── setup.py
│   │
│   └── install/                   # Built packages
│
├── scripts/
│   ├── orchestrator.py            # Integration controller
│   ├── train_td3_agent.py         # TD3 training
│   └── verify_installation.py     # System check
│
├── results/                       # Output directory
│   └── fuzzing_results_*.json     # Experiment results
│
└── docs/
    ├── README.md
    ├── QUICKSTART.md
    ├── INTEGRATION_GUIDE.md
    ├── QUICK_REFERENCE.md
    └── FINAL_STATUS_REPORT.md
```

## Technology Stack

```
┌─────────────────────────────────────────────────┐
│  Operating System: Ubuntu 24.04 (Noble)         │
└─────────────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ▼            ▼            ▼
┌─────────────┐ ┌─────────┐ ┌──────────┐
│   ROS 2     │ │  Python │ │  Gazebo  │
│   Jazzy     │ │  3.12   │ │ Harmonic │
└─────────────┘ └─────────┘ └──────────┘
        │            │            │
        │            │            │
        ▼            ▼            ▼
┌──────────────────────────────────────┐
│         Application Layer            │
├──────────────────────────────────────┤
│  • Fuzzer (DEAP, colorama)          │
│  • Bridge (rclpy, gazebo_msgs)      │
│  • Monitor (rclpy, sensor_msgs)     │
│  • TD3 Agent (stable-baselines3)    │
└──────────────────────────────────────┘
```

## Key Libraries

| Library | Version | Purpose |
|---------|---------|---------|
| stable-baselines3 | 2.2.1 | TD3 RL agent |
| DEAP | 1.4.1 | Genetic algorithms |
| PyTorch | 2.10.0 | Neural networks |
| colorama | 0.4.6 | Terminal colors |
| rclpy | (Jazzy) | ROS 2 Python client |
| numpy | latest | Numerical computing |
| pandas | latest | Data analysis |
| matplotlib | latest | Visualization |

---

**Legend**:
- ⭐ = Feature highlight
- ▶ = Data flow direction
- ◀ = Feedback loop
- │ = Connection
- └─ = Branch/child element
