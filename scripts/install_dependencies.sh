#!/bin/bash
###############################################################################
# RV-DAFF Dependency Installation Script
# Target: Ubuntu 24.04 (Noble Numbat)
# Dependencies: ROS 2 Jazzy, Gazebo Classic 11, SB3, DEAP, TurtleBot3
###############################################################################

set -e  # Exit on error

echo "========================================="
echo "RV-DAFF Installation Script"
echo "Target: Ubuntu 24.04 + ROS 2 Jazzy"
echo "========================================="

# Update system
echo "[1/8] Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install basic dependencies
echo "[2/8] Installing basic dependencies..."
sudo apt install -y \
    curl \
    gnupg2 \
    lsb-release \
    software-properties-common \
    build-essential \
    python3-pip \
    python3-venv \
    git \
    wget \
    vim \
    tmux

# Add ROS 2 repository
echo "[3/8] Setting up ROS 2 Jazzy repository..."
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# Install ROS 2 Jazzy
echo "[4/8] Installing ROS 2 Jazzy (this may take 10-15 minutes)..."
sudo apt update
sudo apt install -y ros-jazzy-desktop ros-jazzy-ros-base

# Install ROS 2 development tools
echo "[5/8] Installing ROS 2 development tools..."
sudo apt install -y \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-argcomplete \
    ros-dev-tools

# Initialize rosdep
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
    echo "Initializing rosdep..."
    sudo rosdep init
fi
rosdep update

# Install Gazebo Classic 11
echo "[6/8] Installing Gazebo Classic 11..."
sudo apt install -y \
    gazebo \
    libgazebo-dev \
    ros-jazzy-gazebo-ros-pkgs \
    ros-jazzy-gazebo-ros2-control

# Install TurtleBot3 packages
echo "[7/8] Installing TurtleBot3 packages..."
sudo apt install -y \
    ros-jazzy-turtlebot3 \
    ros-jazzy-turtlebot3-msgs \
    ros-jazzy-turtlebot3-simulations \
    ros-jazzy-turtlebot3-gazebo \
    ros-jazzy-dynamixel-sdk \
    ros-jazzy-nav2-bringup

# Install Python dependencies
echo "[8/8] Installing Python packages (SB3, DEAP, etc.)..."
pip3 install --user --upgrade pip

pip3 install --user \
    stable-baselines3==2.2.1 \
    torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu \
    deap==1.4.1 \
    numpy==1.24.3 \
    matplotlib==3.7.1 \
    pandas==2.0.2 \
    scipy==1.10.1 \
    gym==0.26.2 \
    gymnasium==0.29.1

# Setup ROS 2 environment
echo ""
echo "========================================="
echo "Adding ROS 2 to bashrc..."
if ! grep -q "source /opt/ros/jazzy/setup.bash" ~/.bashrc; then
    echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc
    echo "export TURTLEBOT3_MODEL=burger" >> ~/.bashrc
    echo "export GAZEBO_MODEL_PATH=\$GAZEBO_MODEL_PATH:/opt/ros/jazzy/share/turtlebot3_gazebo/models" >> ~/.bashrc
fi

echo "========================================="
echo "✅ Installation Complete!"
echo "========================================="
echo ""
echo "Next Steps:"
echo "1. Source ROS 2: source /opt/ros/jazzy/setup.bash"
echo "2. Set TurtleBot3 model: export TURTLEBOT3_MODEL=burger"
echo "3. Build the workspace: cd ~/rv-daff-nshell/rv_daff_ws && colcon build"
echo ""
echo "To verify installation:"
echo "  - ROS 2: ros2 --version"
echo "  - Gazebo: gazebo --version"
echo "  - Python packages: pip3 list | grep -E '(stable-baselines3|deap)'"
echo ""
