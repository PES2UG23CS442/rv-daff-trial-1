"""
RV-DAFF Launch File
==================
Launches all RV-DAFF components in a coordinated manner.

Usage:
    ros2 launch rv_daff_fuzzer rv_daff_system.launch.py
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, ExecuteProcess, TimerAction
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """Generate launch description for RV-DAFF system."""
    
    # Declare launch arguments
    use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation time'
    )
    
    enhanced_fuzzer = DeclareLaunchArgument(
        'enhanced',
        default_value='true',
        description='Use enhanced fuzzer with dashboard'
    )
    
    # Bridge Node
    bridge_node = Node(
        package='rv_daff_bridge',
        executable='bridge_node',
        name='rv_daff_bridge',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time')
        }]
    )
    
    # Monitor Node (delayed start)
    monitor_node = TimerAction(
        period=2.0,
        actions=[
            Node(
                package='rv_daff_monitor',
                executable='monitor_node',
                name='rv_daff_monitor',
                output='screen',
                parameters=[{
                    'use_sim_time': LaunchConfiguration('use_sim_time')
                }]
            )
        ]
    )
    
    # Fuzzer Node (delayed start)
    fuzzer_node = TimerAction(
        period=4.0,
        actions=[
            Node(
                package='rv_daff_fuzzer',
                executable='fuzzer_enhanced',
                name='rv_daff_fuzzer',
                output='screen',
                parameters=[{
                    'use_sim_time': LaunchConfiguration('use_sim_time')
                }]
            )
        ]
    )
    
    return LaunchDescription([
        use_sim_time,
        enhanced_fuzzer,
        bridge_node,
        monitor_node,
        fuzzer_node
    ])
