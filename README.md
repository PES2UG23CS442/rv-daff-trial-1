# RV-DAFF: Runtime Verification-Driven Adversarial Fuzzing Framework

A 5-day sprint project to identify safety-critical failure modes in Deep Reinforcement Learning navigation policies through search-based adversarial environment synthesis.

## Project Structure

```
rv-daff-nshell/
├── mainprompt.md              # Project specification and architecture
├── README.md                  # This file
├── scripts/                   # Installation and utility scripts
│   └── install_dependencies.sh
├── config/                    # Configuration files
├── results/                   # Output data and analysis
├── progress_status/           # Progress tracking files
│   └── session_1_initial_setup.md
└── rv_daff_ws/               # ROS 2 workspace
    ├── src/                  # ROS 2 packages (to be created)
    │   ├── rv_daff_bridge/   # Module B: Simulation orchestrator
    │   ├── rv_daff_monitor/  # Module C: LTL runtime monitor
    │   └── rv_daff_fuzzer/   # Module A: Genetic algorithm fuzzer
    ├── build/                # Build artifacts (auto-generated)
    ├── install/              # Install artifacts (auto-generated)
    └── log/                  # Build logs (auto-generated)
```

## Quick Start

### 1. Installation (Ubuntu 24.04)
```bash
cd ~/rv-daff-nshell
chmod +x scripts/install_dependencies.sh
./scripts/install_dependencies.sh
```

### 2. Environment Setup
```bash
source /opt/ros/jazzy/setup.bash
export TURTLEBOT3_MODEL=burger
```

### 3. Build Workspace
```bash
cd rv_daff_ws
colcon build
source install/setup.bash
```

## System Architecture

### Three Core Modules
1. **The Adversary (GA Fuzzer)**: Genetic algorithm to generate adversarial scenarios
2. **The Bridge (Simulation Orchestrator)**: Interface between fuzzer and Gazebo
3. **The Judge (LTL Runtime Monitor)**: Formal verification of safety properties

### Technical Stack
- **Middleware**: ROS 2 Jazzy
- **Simulation**: Gazebo Classic 11
- **DRL Policy**: Stable Baselines3 (TD3)
- **Fuzzing**: DEAP (Genetic Algorithms)
- **Verification**: LTL Runtime Monitor

## 5-Day Timeline
- **Day 1**: Infrastructure & Agent Integration
- **Day 2**: Bridge Script Development
- **Day 3**: LTL Monitor Implementation
- **Day 4**: GA Fuzzer Integration
- **Day 5**: Analysis & Results

## Dependencies
- ROS 2 Jazzy
- Gazebo Classic 11
- Python 3.12+
- Stable Baselines3
- DEAP
- TurtleBot3 packages
- PyTorch (CPU)

## License
Research/Educational Project

## Authors
RV-DAFF Development Team
