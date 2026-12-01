"""Ronde d'inspection : va à chaque point, lance l'inspection, puis le rapport.

    ros2 run leak_mission patrol --ros-args -p mission_file:=<chemin>/mission_zone.yaml
"""
import os
import time

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from leak_interfaces.srv import GenerateReport, Inspect
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

from .mission import Waypoint, load_mission, yaw_to_quaternion


class Patrol(BasicNavigator):
    def __init__(self):
        super().__init__('patrol')
        self.declare_parameter('mission_file', '')
        self.inspect_client = self.create_client(Inspect, 'inspect')
        self.report_client = self.create_client(GenerateReport, 'generate_report')

    def pose(self, wp: Waypoint) -> PoseStamped:
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = wp.x
        pose.pose.position.y = wp.y
        q = pose.pose.orientation
        q.x, q.y, q.z, q.w = yaw_to_quaternion(wp.yaw)
        return pose

    def go_to(self, wp: Waypoint, attempts: int) -> bool:
        for attempt in range(1, attempts + 1):
            self.info(f'→ {wp.name} (essai {attempt}/{attempts})')
            self.goToPose(self.pose(wp))
            while not self.isTaskComplete():
                time.sleep(0.2)
            if self.getResult() == TaskResult.SUCCEEDED:
                return True
            self.warn(f'{wp.name} non atteint')
        return False

    def call(self, client, request, timeout_s=120.0):
        if not client.wait_for_service(timeout_sec=5.0):
            self.error(f'Service {client.srv_name} indisponible')
            return None
        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout_s)
        return future.result()

    def run(self):
        path = self.get_parameter('mission_file').value or os.path.join(
            get_package_share_directory('leak_mission'), 'config', 'mission_zone.yaml')
        mission = load_mission(path)
        self.info(f'Mission : {len(mission.points)} points ({path})')
        self.waitUntilNav2Active()

        missed = []
        for wp in mission.points:
            if not self.go_to(wp, mission.max_attempts):
                missed.append(wp.name)
                continue
            req = Inspect.Request()
            req.inspection_point = wp.name
            req.pan_angles_rad = wp.pan_angles_rad
            req.tilt_angles_rad = wp.tilt_angles_rad
            res = self.call(self.inspect_client, req)
            if res is None or not res.success:
                missed.append(wp.name)
            else:
                self.info(f'{wp.name} : {res.message}')

        time.sleep(1.0)  # laisse le temps aux dernières fuites d'être enregistrées
        report = self.call(self.report_client, GenerateReport.Request())
        if report and report.success:
            self.info(f'Rapport : {report.report_path} — {report.leaks_count} fuites, '
                      f'{report.total_annual_cost_eur:.0f} €/an')

        if mission.dock:
            self.go_to(mission.dock, mission.max_attempts)
        if missed:
            self.warn(f'Points non inspectés : {", ".join(missed)}')
        self.info('Ronde terminée')


def main():
    rclpy.init()
    patrol = Patrol()
    try:
        patrol.run()
    except KeyboardInterrupt:
        patrol.cancelTask()
    finally:
        patrol.destroy_node()
        rclpy.try_shutdown()
