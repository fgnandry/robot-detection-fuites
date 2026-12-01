"""Lance Gazebo avec la zone d'usine, fait apparaître le robot et relie Gazebo à ROS 2.

    ros2 launch leak_robot_bringup simulation.launch.py
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    bringup = get_package_share_directory('leak_robot_bringup')
    description = get_package_share_directory('leak_robot_description')

    world = LaunchConfiguration('world')
    urdf = os.path.join(description, 'urdf', 'leak_robot.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', urdf]), value_type=str)

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': ['-r ', world]}.items(),
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        output='screen',
    )

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-topic', 'robot_description', '-name', 'leak_robot',
                   '-x', LaunchConfiguration('x'), '-y', LaunchConfiguration('y'), '-z', '0.05'],
        output='screen',
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        parameters=[{'config_file': os.path.join(bringup, 'config', 'gz_bridge.yaml'),
                     'use_sim_time': True}],
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument('world', default_value=os.path.join(bringup, 'worlds', 'zone_usine.sdf')),
        DeclareLaunchArgument('x', default_value='1.0', description='Position de départ (m)'),
        DeclareLaunchArgument('y', default_value='1.0', description='Position de départ (m)'),
        gazebo,
        robot_state_publisher,
        spawn,
        bridge,
    ])
