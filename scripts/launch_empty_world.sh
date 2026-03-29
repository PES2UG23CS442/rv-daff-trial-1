#!/bin/bash
# Launch TurtleBot3 in EMPTY world for RV-DAFF testing

export TURTLEBOT3_MODEL=burger

# Graphics compatibility for Gazebo GUI (helps avoid black window)
if [ "${XDG_SESSION_TYPE:-}" = "wayland" ] && [ -z "${QT_QPA_PLATFORM:-}" ]; then
  export QT_QPA_PLATFORM=xcb
fi
if [ "${RV_DAFF_SOFTWARE_RENDERING:-1}" = "1" ]; then
  export LIBGL_ALWAYS_SOFTWARE=1
  export MESA_GL_VERSION_OVERRIDE=3.3
  export MESA_GLSL_VERSION_OVERRIDE=330
fi

# Kill any existing Gazebo
pkill -9 -f "gz sim" 2>/dev/null
sleep 2

echo "Starting Gazebo with EMPTY world + TurtleBot3..."

# Launch empty world
gz sim -r -v4 /home/pes2ug23cs442/rv-daff-nshell/worlds/empty_world.world &
GZ_PID=$!

sleep 5

# Spawn TurtleBot3 at (0, 0)
ros2 run ros_gz_sim create -world empty_world -file $(ros2 pkg prefix turtlebot3_gazebo --share)/models/turtlebot3_burger/model.sdf -name turtlebot3_burger -x 0.0 -y 0.0 -z 0.01 &

sleep 2

# Start bridge
ros2 run ros_gz_bridge parameter_bridge \
  /clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock \
  /cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist \
  /odom@nav_msgs/msg/Odometry[gz.msgs.Odometry \
  /scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan \
  /imu@sensor_msgs/msg/Imu[gz.msgs.IMU \
  /joint_states@sensor_msgs/msg/JointState[gz.msgs.Model \
  /tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V &

echo "✅ Gazebo launched with empty world"
echo "Robot spawned at (0, 0)"
echo ""
echo "Press Ctrl+C to stop"
wait
