"""REFERENCE ONLY: ROS 2 Jazzy read-only diagnostic subscriber, unexecuted.

Run only in an isolated simulation ROS graph with /lab/scan test data.
No publications, services, actions, velocity commands, actuator drivers,
robot discovery outside the lab or safety function. Runtime not installed here.
"""
import math
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


class ScanObserver(Node):
    """Report a bounded health summary, not a localization or safety decision."""
    def __init__(self):
        super().__init__("handbook_scan_observer")
        self.good = 0
        self.bad = 0
        self.last_stamp = -1
        self.subscription = self.create_subscription(
            LaserScan, "/lab/scan", self.on_scan, qos_profile_sensor_data
        )
        self.timer = self.create_timer(1.0, self.report)

    def on_scan(self, msg):
        now = self.get_clock().now().nanoseconds
        stamp = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec
        # Fixture-only age budget. Acquisition and receipt must share clock
        # domain; do not substitute wall time or use this for protective sensing.
        valid = (
            now > 0 and stamp >= 0 and 0 <= msg.header.stamp.nanosec < 1_000_000_000
            and self.last_stamp < stamp <= now
            and now - stamp <= 200_000_000
            and msg.header.frame_id == "laser"
            and math.isfinite(msg.range_min) and math.isfinite(msg.range_max)
            and 0 < msg.range_min < msg.range_max
            and len(msg.ranges) > 0
        )
        if valid:
            valid = all(
                value == math.inf or (
                    math.isfinite(value) and msg.range_min <= value <= msg.range_max
                )
                for value in msg.ranges
            )
        if valid:
            self.last_stamp = stamp
            self.good += 1
        else:
            self.bad += 1

    def report(self):
        self.get_logger().info(f"synthetic scan accepted={self.good}, rejected={self.bad}")


def main():
    rclpy.init()
    node = ScanObserver()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
