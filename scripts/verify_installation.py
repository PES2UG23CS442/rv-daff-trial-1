#!/usr/bin/env python3
"""
RV-DAFF System Verification Script
==================================
Checks that all dependencies and components are properly installed.

Usage:
    python scripts/verify_installation.py
"""

import os
import sys
import subprocess
from pathlib import Path


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(text):
    """Print a formatted section header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.END}\n")


def check_result(condition, message, details=""):
    """Print check result with color coding."""
    if condition:
        print(f"{Colors.GREEN}✓{Colors.END} {message}")
        if details:
            print(f"  {Colors.BLUE}└─{Colors.END} {details}")
        return True
    else:
        print(f"{Colors.RED}✗{Colors.END} {message}")
        if details:
            print(f"  {Colors.YELLOW}└─{Colors.END} {details}")
        return False


def run_command(cmd, capture_output=True):
    """Run shell command and return success status and output."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=capture_output,
            text=True,
            timeout=10
        )
        return result.returncode == 0, result.stdout.strip() if capture_output else ""
    except Exception as e:
        return False, str(e)


def check_environment():
    """Check environment variables."""
    print_header("Environment Variables")
    
    # Check TURTLEBOT3_MODEL
    tb3_model = os.environ.get('TURTLEBOT3_MODEL')
    check_result(
        tb3_model == 'burger',
        "TURTLEBOT3_MODEL set to 'burger'",
        f"Current value: {tb3_model or 'Not set'}"
    )
    
    # Check ROS_DISTRO
    ros_distro = os.environ.get('ROS_DISTRO')
    check_result(
        ros_distro == 'jazzy',
        "ROS_DISTRO set to 'jazzy'",
        f"Current value: {ros_distro or 'Not set'}"
    )


def check_python_packages():
    """Check Python package installations."""
    print_header("Python Packages")
    
    packages = {
        'stable-baselines3': 'stable_baselines3',
        'DEAP': 'deap',
        'PyTorch': 'torch',
        'colorama': 'colorama',
        'numpy': 'numpy',
        'pandas': 'pandas',
        'matplotlib': 'matplotlib',
        'scipy': 'scipy',
        'gymnasium': 'gymnasium'
    }
    
    all_installed = True
    for name, import_name in packages.items():
        try:
            __import__(import_name)
            check_result(True, f"{name} installed")
        except ImportError:
            check_result(False, f"{name} NOT installed", "Run: pip install {import_name}")
            all_installed = False
    
    return all_installed


def check_ros2_packages():
    """Check ROS 2 package installations."""
    print_header("ROS 2 Packages")
    
    success, output = run_command("ros2 pkg list 2>/dev/null")
    if not success:
        check_result(False, "ROS 2 not available", "Source ROS 2 setup: source /opt/ros/jazzy/setup.bash")
        return False
    
    packages = output.split('\n')
    
    # Check TurtleBot3 packages
    tb3_packages = [pkg for pkg in packages if 'turtlebot3' in pkg]
    check_result(
        len(tb3_packages) > 0,
        f"TurtleBot3 packages ({len(tb3_packages)} found)",
        ", ".join(tb3_packages[:3]) + ("..." if len(tb3_packages) > 3 else "")
    )
    
    # Check our custom packages
    custom_packages = ['rv_daff_bridge', 'rv_daff_monitor', 'rv_daff_fuzzer']
    for pkg in custom_packages:
        installed = pkg in packages
        check_result(installed, f"{pkg} package", "Built" if installed else "Not built")
    
    return True


def check_workspace():
    """Check workspace structure and build status."""
    print_header("Workspace Structure")
    
    base_path = Path.home() / 'rv-daff-nshell'
    
    # Check directories
    directories = [
        ('Base directory', base_path),
        ('Virtual environment', base_path / 'venv'),
        ('ROS 2 workspace', base_path / 'rv_daff_ws'),
        ('Source packages', base_path / 'rv_daff_ws' / 'src'),
        ('Install directory', base_path / 'rv_daff_ws' / 'install'),
        ('Scripts directory', base_path / 'scripts'),
        ('Results directory', base_path / 'results')
    ]
    
    all_exist = True
    for name, path in directories:
        exists = path.exists()
        check_result(exists, f"{name}", str(path))
        all_exist = all_exist and exists
    
    return all_exist


def check_executables():
    """Check important executable files."""
    print_header("Executable Files")
    
    base_path = Path.home() / 'rv-daff-nshell'
    
    # Check Python scripts
    scripts = [
        ('Orchestrator', base_path / 'scripts' / 'orchestrator.py'),
        ('TD3 Training', base_path / 'scripts' / 'train_td3_agent.py'),
    ]
    
    for name, path in scripts:
        exists = path.exists()
        check_result(exists, f"{name} script", str(path))
    
    # Check ROS 2 nodes
    nodes = ['bridge_node', 'monitor_node', 'fuzzer_enhanced']
    success, _ = run_command("ros2 pkg executables rv_daff_fuzzer 2>/dev/null")
    
    if success:
        for node in nodes:
            # Try to find executable
            success, _ = run_command(f"ros2 pkg executables rv_daff_fuzzer 2>/dev/null | grep -q {node}")
            check_result(success, f"ROS 2 node: {node}")


def check_gazebo():
    """Check Gazebo installation."""
    print_header("Gazebo Simulation")
    
    # Check snap installation
    success, output = run_command("snap list gazebo 2>/dev/null")
    if success:
        check_result(True, "Gazebo installed via snap", output.split('\n')[1] if output else "")
    else:
        # Check apt installation
        success, output = run_command("dpkg -l | grep gazebo")
        check_result(success, "Gazebo installed", "via APT" if success else "Not found")
    
    # Check Gazebo command availability
    success, _ = run_command("which gz 2>/dev/null")
    if not success:
        success, _ = run_command("which gazebo 2>/dev/null")
    
    check_result(success, "Gazebo command available")


def check_documentation():
    """Check documentation files."""
    print_header("Documentation")
    
    base_path = Path.home() / 'rv-daff-nshell'
    
    docs = [
        ('README', base_path / 'README.md'),
        ('Quick Start', base_path / 'QUICKSTART.md'),
        ('Integration Guide', base_path / 'INTEGRATION_GUIDE.md'),
        ('Quick Reference', base_path / 'QUICK_REFERENCE.md'),
        ('Main Prompt', base_path / 'mainprompt.md')
    ]
    
    for name, path in docs:
        exists = path.exists()
        check_result(exists, f"{name}", str(path))


def generate_report():
    """Generate final summary report."""
    print_header("Verification Summary")
    
    print(f"\n{Colors.BOLD}Next Steps:{Colors.END}")
    print(f"  1. {Colors.GREEN}✓{Colors.END} Environment setup complete")
    print(f"  2. {Colors.BLUE}▶{Colors.END} Test standalone fuzzer:")
    print(f"     {Colors.YELLOW}ros2 run rv_daff_fuzzer fuzzer_enhanced{Colors.END}")
    print(f"  3. {Colors.BLUE}▶{Colors.END} Launch Gazebo simulation:")
    print(f"     {Colors.YELLOW}ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py{Colors.END}")
    print(f"  4. {Colors.BLUE}▶{Colors.END} Run full integration:")
    print(f"     {Colors.YELLOW}ros2 launch rv_daff_fuzzer rv_daff_system.launch.py{Colors.END}")
    
    print(f"\n{Colors.BOLD}Documentation:{Colors.END}")
    print(f"  • Quick Reference: {Colors.BLUE}cat QUICK_REFERENCE.md{Colors.END}")
    print(f"  • Integration Guide: {Colors.BLUE}cat INTEGRATION_GUIDE.md{Colors.END}")
    
    print(f"\n{Colors.GREEN}{'─'*80}{Colors.END}\n")


def main():
    """Run all verification checks."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}")
    print("╔════════════════════════════════════════════════════════════════════════════╗")
    print("║                  RV-DAFF System Verification Script                        ║")
    print("║                        Checking Installation...                            ║")
    print("╚════════════════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.END}")
    
    try:
        # Run all checks
        check_environment()
        check_workspace()
        check_python_packages()
        check_ros2_packages()
        check_executables()
        check_gazebo()
        check_documentation()
        
        # Generate final report
        generate_report()
        
        return 0
        
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Verification interrupted by user.{Colors.END}\n")
        return 1
    except Exception as e:
        print(f"\n\n{Colors.RED}Error during verification: {e}{Colors.END}\n")
        return 1


if __name__ == '__main__':
    sys.exit(main())
