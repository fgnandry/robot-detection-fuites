"""Nœud ROS 2 : transforme les détections brutes en fuites positionnées sur le plan.

Abonnement : /leak_detections (leak_interfaces/LeakDetection)
Publication : /leaks (leak_interfaces/Leak)
"""
import rclpy
import tf2_geometry_msgs  # noqa: F401  (enregistre la conversion de PointStamped)
from geometry_msgs.msg import PointStamped
from leak_interfaces.msg import Leak, LeakDetection
from rclpy.duration import Duration
from rclpy.node import Node
from tf2_ros import Buffer, TransformException, TransformListener

from .core import FilterParameters, LeakTracker, direction_to_point, is_plausible_leak


class DetectionNode(Node):
    def __init__(self):
        super().__init__('detection_node')
        self.declare_parameter('map_frame', 'map')
        self.declare_parameter('min_confidence', 0.6)
        self.declare_parameter('min_frequency_khz', 25.0)
        self.declare_parameter('max_frequency_khz', 80.0)
        self.declare_parameter('min_level_db', 0.0)
        self.declare_parameter('merge_radius_m', 0.5)
        # Beaucoup de caméras acoustiques ne donnent qu'une direction :
        # on suppose alors la source à cette distance.
        self.declare_parameter('default_distance_m', 3.0)

        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.map_frame = g('map_frame')
        self.default_distance = g('default_distance_m')
        self.filter = FilterParameters(g('min_confidence'), g('min_frequency_khz'),
                                       g('max_frequency_khz'), g('min_level_db'))
        self.tracker = LeakTracker(g('merge_radius_m'))
        # TODO : recharger les fuites connues depuis la base (tracker.seed) pour
        # garder les mêmes identifiants d'une ronde à l'autre.

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.pub = self.create_publisher(Leak, 'leaks', 10)
        self.create_subscription(LeakDetection, 'leak_detections', self.on_detection, 10)

    def on_detection(self, det: LeakDetection):
        ok, reason = is_plausible_leak(det.confidence, det.frequency_khz,
                                       det.sound_level_db, self.filter)
        if not ok:
            self.get_logger().debug(f'Détection rejetée : {reason}')
            return

        dist = det.distance_m if det.distance_m > 0 else self.default_distance
        x, y, z = direction_to_point(det.azimuth_rad, det.elevation_rad, dist)
        local = PointStamped()
        local.header = det.header
        local.point.x, local.point.y, local.point.z = x, y, z
        try:
            p = self.tf_buffer.transform(local, self.map_frame, timeout=Duration(seconds=0.5)).point
        except TransformException as e:
            self.get_logger().warn(f'Position impossible à calculer : {e}')
            return

        leak, is_new = self.tracker.update(det.inspection_point, (p.x, p.y, p.z),
                                           det.flow_l_min, det.confidence, det.image_path)
        msg = Leak()
        msg.id = leak.id
        msg.inspection_point = leak.inspection_point
        msg.position.x, msg.position.y, msg.position.z = leak.position
        msg.flow_l_min = leak.flow_l_min
        msg.confidence = leak.confidence
        msg.image_path = leak.image_path
        msg.times_seen = leak.times_seen
        msg.is_new = is_new
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = DetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
