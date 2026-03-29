#!/bin/bash
# Quick 30-second test of the complete system

echo "🧪 RV-DAFF QUICK SYSTEM TEST"
echo "This will run a minimal experiment (1 evaluation) to verify everything works"
echo ""

cd ~/rv-daff-nshell

# Check prerequisites
if [ ! -f "models/td3_turtlebot3_goal_nav.zip" ]; then
    echo "❌ TD3 model not found! Run training first:"
    echo "   source venv/bin/activate && python3 scripts/td3_fast_train.py --timesteps 100000"
    exit 1
fi

# Cleanup
pkill -9 -f "gz sim" 2>/dev/null
pkill -9 -f "run_drl_audit" 2>/dev/null
sleep 2

# Graphics compatibility (black Gazebo GUI on some Wayland/driver setups)
if [ "${XDG_SESSION_TYPE:-}" = "wayland" ] && [ -z "${QT_QPA_PLATFORM:-}" ]; then
    export QT_QPA_PLATFORM=xcb
fi
if [ "${RV_DAFF_SOFTWARE_RENDERING:-1}" = "1" ]; then
    export LIBGL_ALWAYS_SOFTWARE=1
    export MESA_GL_VERSION_OVERRIDE=3.3
    export MESA_GLSL_VERSION_OVERRIDE=330
fi

# Launch Gazebo
echo "🚀 Launching Gazebo..."
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo empty_world.launch.py > /tmp/test_gazebo.log 2>&1 &
sleep 15

# Quick test
echo "🧪 Running 1 test evaluation..."
source venv/bin/activate
python3 scripts/run_drl_audit.py --generations 1 --population 1 2>&1 | tee /tmp/test_experiment.log

# Check results
if grep -q "Result:" /tmp/test_experiment.log; then
    echo ""
    echo "✅ TEST PASSED!"
    echo ""
    grep -E "(Result:|Min Distance:|Time:)" /tmp/test_experiment.log | tail -3
    echo ""
    echo "System is working correctly! Run full experiment:"
    echo "  ./run_experiment.sh"
else
    echo ""
    echo "❌ TEST FAILED - Check logs:"
    echo "  /tmp/test_experiment.log"
    echo "  /tmp/test_gazebo.log"
fi

# Cleanup option
read -p "Stop Gazebo? (Y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    pkill -9 -f "gz sim"
fi
