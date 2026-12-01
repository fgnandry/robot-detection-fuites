"""Nœud ROS 2 : enregistre les fuites confirmées et génère le rapport.

Abonnement : /leaks (leak_interfaces/Leak)
Service    : /generate_report (leak_interfaces/GenerateReport)
"""
import os

import rclpy
from leak_interfaces.msg import Leak
from leak_interfaces.srv import GenerateReport
from rclpy.node import Node

from .cost import CostParameters
from .database import LeakDatabase
from .report import write_report


class ReportingNode(Node):
    def __init__(self):
        super().__init__('reporting_node')
        self.declare_parameter('database_path', '~/leak_robot_data/fuites.db')
        self.declare_parameter('report_dir', '~/leak_robot_data/rapports')
        self.declare_parameter('hours_per_year', 8000.0)
        self.declare_parameter('specific_energy_kwh_per_nm3', 0.11)
        self.declare_parameter('electricity_price_eur_per_kwh', 0.15)
        self.declare_parameter('high_priority_eur', 1000.0)
        self.declare_parameter('medium_priority_eur', 300.0)

        db_path = os.path.expanduser(self.get_parameter('database_path').value)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db = LeakDatabase(db_path)
        self.cost_params = CostParameters(
            hours_per_year=self.get_parameter('hours_per_year').value,
            specific_energy_kwh_per_nm3=self.get_parameter('specific_energy_kwh_per_nm3').value,
            electricity_price_eur_per_kwh=self.get_parameter('electricity_price_eur_per_kwh').value,
            high_priority_eur=self.get_parameter('high_priority_eur').value,
            medium_priority_eur=self.get_parameter('medium_priority_eur').value,
        )

        self.create_subscription(Leak, 'leaks', self.on_leak, 10)
        self.create_service(GenerateReport, 'generate_report', self.on_generate_report)
        self.get_logger().info(f'Base de données : {db_path}')

    def on_leak(self, msg: Leak):
        self.db.upsert(msg.id, msg.inspection_point, msg.position.x, msg.position.y,
                       msg.position.z, msg.flow_l_min, msg.confidence, msg.image_path,
                       times_seen=msg.times_seen)
        if msg.is_new:
            self.get_logger().info(f'Nouvelle fuite {msg.id} ({msg.flow_l_min:.1f} l/min)')

    def on_generate_report(self, request, response):
        out = request.output_dir or self.get_parameter('report_dir').value
        try:
            path, total, count = write_report(self.db.list(), self.cost_params,
                                              os.path.expanduser(out))
        except OSError as e:
            response.success = False
            self.get_logger().error(f'Échec du rapport : {e}')
            return response
        response.success = True
        response.report_path = path
        response.leaks_count = count
        response.total_annual_cost_eur = total
        self.get_logger().info(f'Rapport : {path} — {count} fuites, {total:.0f} €/an')
        return response

    def destroy_node(self):
        self.db.close()
        super().destroy_node()


def main():
    rclpy.init()
    node = ReportingNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
