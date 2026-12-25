#!/usr/bin/env python
"""Fly to a target position, sidestepping obstacles seen by a laser scanner.

Commands go to the gi/* topics of the GAAS offboard controller
(px4_mavros_run.py), which has to be running with the drone already in the air.
Moves are relative to the drone's body, so its heading must stay along +x.

Parameters: ~x, ~y, ~z, the target in metres in the local ENU frame
(default 10, 0, 1).
"""
import math

import rospy
from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import LaserScan

CLEAR, OBSTACLE, NEAR_OBSTACLE = 0, 1, 2
OBSTACLE_RANGE = 6.0  # m
NEAR_RANGE = 4.0  # m
TOLERANCE = 0.2  # m, on each axis
MOVE_SECONDS = 2


def classify_scan(ranges):
    """Obstacle level from the four middle beams, or None if none is valid."""
    mid = len(ranges) // 2
    beams = [r for r in ranges[max(mid - 1, 0):mid + 3] if not math.isnan(r)]
    if not beams:
        return None
    nearest = min(beams)
    if nearest < NEAR_RANGE:
        return NEAR_OBSTACLE
    if nearest < OBSTACLE_RANGE:
        return OBSTACLE
    return CLEAR


def clamp(value, low, high):
    return max(low, min(high, value))


def move_x(error, obstacle):
    """Next (x, y, z) move for the x axis, avoiding obstacles ahead."""
    if error > TOLERANCE:
        if obstacle == NEAR_OBSTACLE:
            return (-1, 3, 0)
        if obstacle == OBSTACLE:
            return (0, 3, 0)
        return (min(error, 2), 0, 0)
    if error < -TOLERANCE:
        return (max(error, -0.5), 0, 0)
    return None


def move_y(error):
    return (0, clamp(error, -1, 1), 0) if abs(error) > TOLERANCE else None


def move_z(error):
    return (0, 0, clamp(error, -0.5, 0.5)) if abs(error) > TOLERANCE else None


class Navigator(object):

    def __init__(self, target):
        self.target = target
        self.position = None
        self.obstacle = None
        self.pub = rospy.Publisher('gi/set_pose/position', PoseStamped, queue_size=10)
        rospy.Subscriber('mavros/local_position/pose', PoseStamped, self.pose_cb)
        rospy.Subscriber('scan', LaserScan, self.scan_cb)

    def pose_cb(self, msg):
        p = msg.pose.position
        self.position = (p.x, p.y, p.z)

    def scan_cb(self, msg):
        level = classify_scan(msg.ranges)
        if level is None:
            return
        if level != self.obstacle:
            rospy.loginfo(('Path clear', 'Obstacle ahead', 'Near obstacle ahead')[level])
        self.obstacle = level

    def error(self, axis):
        return self.target[axis] - self.position[axis]

    def arrived(self):
        return all(abs(self.error(axis)) <= TOLERANCE for axis in range(3))

    def move(self, offset):
        """Move by offset, in the body frame, and wait for it to finish."""
        if offset is None:
            return
        msg = PoseStamped()
        msg.header.stamp = rospy.Time.now()
        msg.header.frame_id = 'base_link'
        msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = offset
        self.pub.publish(msg)
        rospy.sleep(MOVE_SECONDS)

    def run(self):
        while self.position is None or self.obstacle is None:
            rospy.loginfo_throttle(5, 'Waiting for the drone position and a laser scan')
            rospy.sleep(0.1)

        while not rospy.is_shutdown() and not self.arrived():
            self.move(move_x(self.error(0), self.obstacle))
            self.move(move_y(self.error(1)))
            self.move(move_z(self.error(2)))
        rospy.loginfo('Arrived at the target')


if __name__ == '__main__':
    rospy.init_node('navigator')
    try:
        Navigator((
            rospy.get_param('~x', 10.0),
            rospy.get_param('~y', 0.0),
            rospy.get_param('~z', 1.0),
        )).run()
    except rospy.ROSInterruptException:
        pass
