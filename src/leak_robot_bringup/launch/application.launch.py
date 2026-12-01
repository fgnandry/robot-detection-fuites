"""Lance les nœuds applicatifs : inspection, détection et rapport.

    ros2 launch leak_robot_bringup application.launch.py use_sim_time:=true
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time')

    def cfg(pkg, name):
        return os.path.join(get_package_share_directory(pkg), 'config', name)

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        Node(package='leak_inspection', executable='inspection_node', output='screen',
             parameters=[cfg('leak_inspection', 'inspection.yaml'), {'use_sim_time': use_sim_time}]),
        Node(package='leak_detection', executable='detection_node', output='screen',
             parameters=[cfg('leak_detection', 'detection.yaml'), {'use_sim_time': use_sim_time}]),
        Node(package='leak_reporting', executable='reporting_node', output='screen',
             parameters=[cfg('leak_reporting', 'reporting.yaml'), {'use_sim_time': use_sim_time}]),
    ])
