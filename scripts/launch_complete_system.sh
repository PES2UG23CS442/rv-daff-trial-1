#!/bin/bash

# RV-DAFF Complete System Launcher
# ================================
# This script launches all components and runs the full demonstration

set -e

echo "=================================================="
echo "  RV-DAFF COMPLETE SYSTEM LAUNCHER"
echo "=================================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Directories
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_ROOT/venv"
WS_DIR="$PROJECT_ROOT/rv_daff_ws"
RESULTS_DIR="$PROJECT_ROOT/results"

# Create results directory
mkdir -p "$RESULTS_DIR"

# Check if Gazebo is running
echo -e "${CYAN}[1/3] Checking Gazebo status...${NC}"
if ! ros2 topic list | grep -q "/scan"; then
    echo -e "${RED}ERROR: Gazebo simulation is not running!${NC}"
    echo ""
    echo "Please start Gazebo first with:"
    echo "  export TURTLEBOT3_MODEL=burger"
    echo "  ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py"
    echo ""
    exit 1
fi
echo -e "${GREEN}✓ Gazebo is running${NC}"

# Check if monitor is running
echo -e "${CYAN}[2/3] Checking monitor status...${NC}"
if ! ros2 node list | grep -q "rv_daff_monitor"; then
    echo -e "${YELLOW}⚠ Monitor not running. Starting monitor...${NC}"
    cd "$WS_DIR"
    source /opt/ros/jazzy/setup.bash
    source install/setup.bash
    ros2 run rv_daff_monitor monitor_node &
    MONITOR_PID=$!
    sleep 2
    echo -e "${GREEN}✓ Monitor started (PID: $MONITOR_PID)${NC}"
else
    echo -e "${GREEN}✓ Monitor is already running${NC}"
fi

# Run the complete demo
echo -e "${CYAN}[3/3] Launching complete system demo...${NC}"
echo ""
sleep 1

cd "$PROJECT_ROOT"
source "$VENV_DIR/bin/activate"
cd "$WS_DIR"
source /opt/ros/jazzy/setup.bash
source install/setup.bash

python3 "$SCRIPT_DIR/run_complete_demo.py"

echo ""
echo -e "${GREEN}=================================================="
echo "  SYSTEM DEMO COMPLETE"
echo "==================================================${NC}"
echo ""
echo "Results saved in: $RESULTS_DIR"
echo ""
