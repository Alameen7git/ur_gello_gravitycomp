"""
Wrapper ROS2 node that uses gello_software's DynamixelDriver (unmodified)
to publish UR-style joint states and gripper commands.

No upstream code is modified — this imports the driver directly.
"""

import os
import yaml
import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64

from franka_gello_state_publisher.dynamixel.driver import DynamixelDriver

UR_JOINT_ORDER = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]


class UrGelloPublisher(Node):
    def __init__(self):
        super().__init__("ur_gello_publisher")

        self.declare_parameter("config_file", "")
        config_file = self.get_parameter("config_file").get_parameter_value().string_value
        if not config_file:
            self.get_logger().fatal("config_file parameter is required")
            raise RuntimeError("config_file parameter is required")

        with open(config_file, "r") as f:
            cfg = yaml.safe_load(f)

        robot_type = cfg.get("robot_type", "")
        side = cfg.get("side", "lead")

        env_ns = os.environ.get("GELLO_TOPIC_NAMESPACE", "").strip().lstrip("/")
        if env_ns:
            self._ns = env_ns
        else:
            ns_parts = [p for p in [side, robot_type] if p]
            self._ns = "_".join(ns_parts)

        joint_name_parts = [p for p in [side, robot_type] if p]
        self._joint_prefix = cfg.get("joint_prefix", "_".join(joint_name_parts))

        self._num_arm_joints = cfg["num_arm_joints"]
        self._joint_signs = np.array(cfg["joint_signs"])
        self._assembly_offsets = np.array(cfg["assembly_offsets"])
        self._gripper = cfg.get("gripper", False)
        self._gripper_range_rad = cfg.get("gripper_range_rad", [0.0, 1.0])
        com_port = cfg["com_port"]
        baudrate = cfg.get("baudrate", 57600)
        publish_rate = cfg.get("publish_rate_hz", 25)

        joint_ids = list(cfg.get("joint_ids", range(1, self._num_arm_joints + 1)))
        if self._gripper:
            gripper_id = cfg.get("gripper_joint_id", self._num_arm_joints + 1)
            joint_ids.append(gripper_id)

        self.get_logger().info(f"Connecting to GELLO on {com_port}...")
        self._driver = DynamixelDriver(
            ids=joint_ids,
            port=com_port,
            baudrate=baudrate,
            autostart_polling=True,
        )

        self._joint_names = [f"{self._joint_prefix}_{name}" for name in UR_JOINT_ORDER[:self._num_arm_joints]]

        joint_topic = f"/{self._ns}/joint_states"
        gripper_topic = f"/{self._ns}/gripper_openness/command"

        # #region agent log
        try:
            import json, time, urllib.request
            _dbg = {"sessionId":"28f57a","hypothesisId":"A","location":"ur_gello_publisher.py:__init__","message":"ns_and_joints","data":{"side":side,"robot_type":robot_type,"env_ns":env_ns,"ns":self._ns,"joint_prefix":self._joint_prefix,"joint_names":self._joint_names,"joint_topic":joint_topic},"timestamp":int(time.time()*1000)}
            urllib.request.urlopen(urllib.request.Request("http://localhost:7245/ingest/1d47f5bc-d47e-4b8e-ac1b-0ad090449f9d",data=json.dumps(_dbg).encode(),headers={"Content-Type":"application/json","X-Debug-Session-Id":"28f57a"}),timeout=2)
        except Exception: pass
        # #endregion

        self._joint_pub = self.create_publisher(JointState, joint_topic, 10)
        self._gripper_pub = self.create_publisher(Float64, gripper_topic, 10)

        self.get_logger().info(f"Publishing joints on: {joint_topic}")
        self.get_logger().info(f"Publishing gripper on: {gripper_topic}")
        self.get_logger().info(f"Joint names: {self._joint_names}")

        self._timer = self.create_timer(1.0 / publish_rate, self._publish)

    def _publish(self):
        raw_joints = self._driver.get_joints()
        arm_raw = raw_joints[:self._num_arm_joints]
        arm_corrected = (arm_raw - self._assembly_offsets) * self._joint_signs

        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "base_link"
        msg.name = self._joint_names
        msg.position = [float(j) for j in arm_corrected]
        self._joint_pub.publish(msg)

        gripper_msg = Float64()
        if self._gripper:
            g_raw = float(raw_joints[-1])
            g_pct = (g_raw - self._gripper_range_rad[0]) / (
                self._gripper_range_rad[1] - self._gripper_range_rad[0]
            )
            gripper_msg.data = max(0.0, min(1.0, g_pct))
        else:
            gripper_msg.data = 0.0
        self._gripper_pub.publish(gripper_msg)

    def destroy_node(self):
        self._driver.write_value_by_name("torque_enable", [0] * len(self._driver._ids))
        self._driver.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    try:
        node = UrGelloPublisher()
    except (ConnectionError, RuntimeError) as e:
        print(f"Failed to start: {e}")
        rclpy.try_shutdown()
        return
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
