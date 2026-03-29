#!/bin/bash
# Quick environment setup for RV-DAFF

# Source ROS 2
source /opt/ros/jazzy/setup.bash

# Set TurtleBot3 model
export TURTLEBOT3_MODEL=burger

# Set Gazebo model path
export GAZEBO_MODEL_PATH=$GAZEBO_MODEL_PATH:/opt/ros/jazzy/share/turtlebot3_gazebo/models

# Activate Python venv if exists
if [ -d "$HOME/rv-daff-nshell/venv" ]; then
    source $HOME/rv-daff-nshell/venv/bin/activate
fi

# Source workspace if built
if [ -f "$HOME/rv-daff-nshell/rv_daff_ws/install/setup.bash" ]; then
    source $HOME/rv-daff-nshell/rv_daff_ws/install/setup.bash
fi

echo "✅ RV-DAFF environment ready"
echo "ROS 2: $(ros2 --help > /dev/null 2>&1 && echo 'Jazzy' || echo 'Not found')"
echo "TurtleBot3 Model: $TURTLEBOT3_MODEL"
