"""Lance Nav2 (et éventuellement la cartographie SLAM).

Cartographier la zone (piloter le robot au clavier, puis sauvegarder la carte) :
    ros2 launch leak_robot_navigation navigation.launch.py slam:=True
    ros2 run nav2_map_server map_saver_cli -f ~/robot-detection-fuites/src/leak_robot_navigation/maps/zone

Naviguer sur une carte existante :
    ros2 launch leak_robot_navigation navigation.launch.py map:=<chemin>/zone.yaml
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    nav2_bringup = get_package_share_directory('nav2_bringup')
    navigation = get_package_share_directory('leak_robot_navigation')

    return LaunchDescription([
        DeclareLaunchArgument('slam', default_value='False'),
        DeclareLaunchArgument('map', default_value=os.path.join(navigation, 'maps', 'zone.yaml')),
        DeclareLaunchArgument('use_sim_time', default_value='True'),
        # Paramètres Nav2 par défaut pour commencer ; copier ce fichier dans
        # ce paquet (config/nav2_params.yaml) pour régler rayon du robot, vitesses, etc.
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(nav2_bringup, 'params', 'nav2_params.yaml')),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(nav2_bringup, 'launch', 'bringup_launch.py')),
            launch_arguments={
                'slam': LaunchConfiguration('slam'),
                'map': LaunchConfiguration('map'),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
                'params_file': LaunchConfiguration('params_file'),
            }.items(),
        ),
    ])
