#!/bin/bash
set -e

source /opt/ros/${ROS_DISTRO:-jazzy}/setup.bash
source /gello_ws/install/setup.bash

CONFIG_FILE="${CONFIG_FILE:-/gello_ws/config/ur_gello.yaml}"

echo "============================================"
echo " UR GELLO Publisher (wrapper)"
echo "  ROS_DOMAIN_ID : ${ROS_DOMAIN_ID}"
echo "  RMW           : ${RMW_IMPLEMENTATION}"
echo "  CONFIG_FILE   : ${CONFIG_FILE}"
echo "============================================"

exec python3 /gello_ws/wrapper/ur_gello_publisher.py \
    --ros-args -p config_file:="${CONFIG_FILE}"
