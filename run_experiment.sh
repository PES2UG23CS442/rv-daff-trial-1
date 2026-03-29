#!/bin/bash
################################################################################
# RV-DAFF DRL Audit Framework - One-Click Launcher
################################################################################

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "========================================================================"
echo "  RV-DAFF DRL Audit Framework - Automated Launch"
echo "========================================================================"
echo ""

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "❌ Error: Virtual environment not found!"
    echo "   Run: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Check if model exists
if [ ! -f "models/td3_turtlebot3_goal_nav.zip" ]; then
    echo "❌ Error: TD3 model not found!"
    echo "   Run: source venv/bin/activate && python3 scripts/td3_fast_train.py --timesteps 100000"
    exit 1
fi

# Create necessary directories
mkdir -p logs results

echo "✓ Prerequisites checked"
echo ""

# Kill any existing processes
echo "🧹 Cleaning up existing processes..."
pkill -9 -f "gz sim" 2>/dev/null || true
pkill -9 -f "gazebo" 2>/dev/null || true
pkill -9 -f "ros2 launch" 2>/dev/null || true
pkill -9 -f "run_drl_audit" 2>/dev/null || true
sleep 2
echo "✓ Cleanup complete"
echo ""

# Graphics compatibility (Gazebo GUI can appear black on Wayland/driver combos)
if [ "${XDG_SESSION_TYPE:-}" = "wayland" ] && [ -z "${QT_QPA_PLATFORM:-}" ]; then
    export QT_QPA_PLATFORM=xcb
    echo "🖥️  Wayland detected → forcing Qt X11 backend (QT_QPA_PLATFORM=xcb)"
fi

# Default to software rendering for stability (override with RV_DAFF_SOFTWARE_RENDERING=0)
if [ "${RV_DAFF_SOFTWARE_RENDERING:-1}" = "1" ]; then
    export LIBGL_ALWAYS_SOFTWARE=1
    export MESA_GL_VERSION_OVERRIDE=3.3
    export MESA_GLSL_VERSION_OVERRIDE=330
    echo "🖥️  Using software rendering (set RV_DAFF_SOFTWARE_RENDERING=0 to disable)"
fi

echo "   Display: ${DISPLAY:-unset}, Session: ${XDG_SESSION_TYPE:-unknown}"
echo ""

# Launch Gazebo with TurtleBot3
echo "🚀 Launching Gazebo with TurtleBot3 in empty world..."
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo empty_world.launch.py > /tmp/gazebo_launch.log 2>&1 &
GAZEBO_PID=$!

echo "   Waiting for Gazebo to initialize (15 seconds)..."
sleep 15

# Check if Gazebo is running
if ! ps -p $GAZEBO_PID > /dev/null; then
    echo "❌ Gazebo failed to launch!"
    echo "   Check logs: /tmp/gazebo_launch.log"
    exit 1
fi

echo "✓ Gazebo running (PID: $GAZEBO_PID)"
echo ""

# Verify ROS topics are available
echo "🔍 Verifying ROS topics..."
TOPICS_COUNT=$(ros2 topic list 2>/dev/null | grep -E "(scan|odom|cmd_vel)" | wc -l | tr -d ' ')
if [ "$TOPICS_COUNT" -lt 3 ]; then
    echo "❌ Required ROS topics not available!"
    echo "   Expected: /scan, /odom, /cmd_vel"
    echo "   Found: $(ros2 topic list 2>/dev/null | grep -E '(scan|odom|cmd_vel)')"
    echo "   Count: $TOPICS_COUNT"
    exit 1
fi
echo "✓ All required topics available ($TOPICS_COUNT/3)"
echo ""

# Parse command line arguments
GENERATIONS=5
POPULATION=10

while [[ $# -gt 0 ]]; do
    case $1 in
        -g|--generations)
            GENERATIONS="$2"
            shift 2
            ;;
        -p|--population)
            POPULATION="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  -g, --generations NUM   Number of generations (default: 5)"
            echo "  -p, --population NUM    Population size (default: 10)"
            echo "  -h, --help             Show this help message"
            echo ""
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Run with --help for usage information"
            exit 1
            ;;
    esac
done

# Calculate total evaluations
TOTAL_EVALS=$((GENERATIONS * POPULATION))
EST_TIME=$((TOTAL_EVALS * 30 / 60))

echo "========================================================================"
echo "  EXPERIMENT CONFIGURATION"
echo "========================================================================"
echo "  Generations:        $GENERATIONS"
echo "  Population:         $POPULATION"
echo "  Total Evaluations:  $TOTAL_EVALS"
echo "  Est. Runtime:       ~$EST_TIME minutes"
echo "========================================================================"
echo ""

# Launch experiment
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="logs/experiment_${TIMESTAMP}.log"

echo "🧪 Starting DRL Audit Experiment..."
echo "   Log file: $LOG_FILE"
echo ""

source venv/bin/activate
python3 scripts/run_drl_audit.py --generations $GENERATIONS --population $POPULATION 2>&1 | tee "$LOG_FILE"

EXPERIMENT_STATUS=$?

echo ""
echo "========================================================================"
if [ $EXPERIMENT_STATUS -eq 0 ]; then
    echo "  ✅ EXPERIMENT COMPLETED SUCCESSFULLY"
else
    echo "  ❌ EXPERIMENT FAILED (Exit code: $EXPERIMENT_STATUS)"
fi
echo "========================================================================"
echo ""

# Show results
if [ $EXPERIMENT_STATUS -eq 0 ]; then
    echo "📊 RESULTS SUMMARY:"
    echo ""
    
    SUCCESSES=$(grep -c "GOAL REACHED" "$LOG_FILE" || echo "0")
    COLLISIONS=$(grep -c "COLLISION at" "$LOG_FILE" || echo "0")
    TIMEOUTS=$(grep -c "TIMEOUT at" "$LOG_FILE" || echo "0")
    
    echo "  Total Evaluations:  $TOTAL_EVALS"
    echo "  Successes:          $SUCCESSES ($(( SUCCESSES * 100 / TOTAL_EVALS ))%)"
    echo "  Collisions:         $COLLISIONS ($(( COLLISIONS * 100 / TOTAL_EVALS ))%)"
    echo "  Timeouts:           $TIMEOUTS ($(( TIMEOUTS * 100 / TOTAL_EVALS ))%)"
    echo ""
    
    # Find failure atlas
    FAILURE_ATLAS=$(ls -t results/failure_atlas_*.csv 2>/dev/null | head -1)
    if [ -n "$FAILURE_ATLAS" ]; then
        echo "  Failure Atlas:      $FAILURE_ATLAS"
        FAILURE_COUNT=$(tail -n +2 "$FAILURE_ATLAS" | wc -l)
        echo "  Total Failures:     $FAILURE_COUNT obstacle configurations"
    fi
    
    echo ""
    echo "  Log File:           $LOG_FILE"
    echo ""
fi

# Cleanup option
echo ""
read -p "🧹 Stop Gazebo and cleanup? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Stopping Gazebo..."
    pkill -9 -f "gz sim" 2>/dev/null || true
    pkill -9 -f "gazebo" 2>/dev/null || true
    pkill -9 -f "ros2 launch" 2>/dev/null || true
    echo "✓ Cleanup complete"
fi

echo ""
echo "========================================================================"
echo "  Session Complete"
echo "========================================================================"
