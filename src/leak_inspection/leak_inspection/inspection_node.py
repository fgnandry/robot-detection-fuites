"""Nœud ROS 2 : au point d'inspection, balaie la zone avec la tourelle et la caméra acoustique.

Service    : /inspect (leak_interfaces/Inspect)
Publication : /leak_detections (leak_interfaces/LeakDetection)
              /joint_states (en simulation : position de la tourelle pan/tilt)
"""
import os
import threading
import time

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from leak_interfaces.msg import LeakDetection
from leak_interfaces.srv import Inspect
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState

from .acoustic_camera import SimulatedAcousticCamera
from .scan import scan_plan


class InspectionNode(Node):
    def __init__(self):
        super().__init__('inspection_node')
        self.declare_parameter('camera_type', 'simulated')   # 'simulated' ou 'vendor'
        self.declare_parameter('simulated_leaks_file', '')
        self.declare_parameter('camera_frame', 'acoustic_camera_link')
        self.declare_parameter('pan_joint', 'pan_joint')
        self.declare_parameter('tilt_joint', 'tilt_joint')
        self.declare_parameter('default_pan_angles_rad', [-1.5, -0.75, 0.0, 0.75, 1.5])
        self.declare_parameter('default_tilt_angles_rad', [0.0, 0.6])
        self.declare_parameter('settle_time_s', 0.5)      # stabilisation après mouvement
        self.declare_parameter('publish_joint_states', True)  # False si un vrai pilote de tourelle publie

        self.camera = self._make_camera()
        self.camera_frame = self.get_parameter('camera_frame').value
        self.pan = 0.0
        self.tilt = 0.0
        self._lock = threading.Lock()

        group = ReentrantCallbackGroup()
        self.det_pub = self.create_publisher(LeakDetection, 'leak_detections', 10)
        if self.get_parameter('publish_joint_states').value:
            self.js_pub = self.create_publisher(JointState, 'joint_states', 10)
            self.create_timer(0.05, self._publish_joint_states, callback_group=group)
        self.create_service(Inspect, 'inspect', self.on_inspect, callback_group=group)
        self.get_logger().info('Prêt pour les inspections')

    def _make_camera(self):
        kind = self.get_parameter('camera_type').value
        if kind == 'simulated':
            path = self.get_parameter('simulated_leaks_file').value or os.path.join(
                get_package_share_directory('leak_inspection'), 'config', 'simulated_leaks.yaml')
            with open(path, encoding='utf-8') as f:
                leaks = yaml.safe_load(f) or {}
            self.get_logger().info(f'Caméra acoustique SIMULÉE ({path})')
            return SimulatedAcousticCamera(leaks)
        raise ValueError(f'camera_type inconnu ou pas encore développé : {kind}')

    def _publish_joint_states(self):
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = [self.get_parameter('pan_joint').value, self.get_parameter('tilt_joint').value]
        with self._lock:
            msg.position = [self.pan, self.tilt]
        self.js_pub.publish(msg)

    def move_turret(self, pan, tilt):
        # TODO matériel réel : envoyer la consigne au pilote de la tourelle
        # et attendre qu'elle soit atteinte.
        with self._lock:
            self.pan, self.tilt = pan, tilt
        time.sleep(self.get_parameter('settle_time_s').value)

    def on_inspect(self, request, response):
        pans = list(request.pan_angles_rad) or self.get_parameter('default_pan_angles_rad').value
        tilts = list(request.tilt_angles_rad) or self.get_parameter('default_tilt_angles_rad').value
        count = 0
        try:
            for pan, tilt in scan_plan(pans, tilts):
                self.move_turret(pan, tilt)
                for d in self.camera.capture(pan, tilt, request.inspection_point):
                    msg = LeakDetection()
                    msg.header.stamp = self.get_clock().now().to_msg()
                    msg.header.frame_id = self.camera_frame
                    msg.inspection_point = request.inspection_point
                    msg.azimuth_rad = d.azimuth_rad
                    msg.elevation_rad = d.elevation_rad
                    msg.distance_m = d.distance_m
                    msg.frequency_khz = d.frequency_khz
                    msg.sound_level_db = d.sound_level_db
                    msg.flow_l_min = d.flow_l_min
                    msg.confidence = d.confidence
                    msg.image_path = d.image_path
                    self.det_pub.publish(msg)
                    count += 1
            self.move_turret(0.0, 0.0)   # tourelle repliée avant de rouler
        except Exception as e:  # noqa: BLE001 — une panne caméra ne doit pas bloquer la ronde
            response.success = False
            response.message = f'Erreur pendant l\'inspection : {e}'
            self.get_logger().error(response.message)
            return response
        response.success = True
        response.detections_count = count
        response.message = f'{len(pans) * len(tilts)} positions, {count} détections'
        self.get_logger().info(f'{request.inspection_point} : {response.message}')
        return response


def main():
    rclpy.init()
    node = InspectionNode()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
