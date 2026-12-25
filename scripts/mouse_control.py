#!/usr/bin/env python
"""Fly with the mouse pointer, after taking off.

The quarter of the screen that the pointer is in sets the direction:

    top left      forward + left      top right      backward + left
    bottom left   forward + right     bottom right   backward + right

Near the centre of the screen the drone stops. Forward is +x and left is +y in
the local ENU frame, whatever the drone's heading.

Parameter: ~altitude, the take-off altitude in metres (default 4).
"""
import pyautogui
import rospy
from geometry_msgs.msg import PoseStamped, TwistStamped

from autonomous_drone.offboard import RATE_HZ, OffboardClient

SPEED = 1.0  # m/s along each axis
DEAD_ZONE = 40  # pixels either side of the screen centre
TAKEOFF_SECONDS = 10


def pointer_velocity(x, y, width, height):
    """Map a pointer position to (vx, vy)."""
    dx = x - width // 2
    dy = y - height // 2
    if abs(dx) <= DEAD_ZONE and abs(dy) <= DEAD_ZONE:
        return 0.0, 0.0
    return (SPEED if dx < 0 else -SPEED), (SPEED if dy < 0 else -SPEED)


def main():
    rospy.init_node('mouse_control')
    pose_pub = rospy.Publisher('/mavros/setpoint_position/local', PoseStamped, queue_size=10)
    vel_pub = rospy.Publisher('/mavros/setpoint_velocity/cmd_vel', TwistStamped, queue_size=10)

    pose = PoseStamped()
    pose.pose.position.z = rospy.get_param('~altitude', 4.0)
    pose.pose.orientation.w = 1.0

    def publish_takeoff():
        pose.header.stamp = rospy.Time.now()
        pose_pub.publish(pose)

    client = OffboardClient()
    client.engage(publish_takeoff)
    for _ in range(TAKEOFF_SECONDS * RATE_HZ):
        publish_takeoff()
        client.rate.sleep()

    rospy.loginfo('Mouse control active')
    width, height = pyautogui.size()
    while not rospy.is_shutdown():
        x, y = pyautogui.position()
        msg = TwistStamped()
        msg.header.stamp = rospy.Time.now()
        msg.twist.linear.x, msg.twist.linear.y = pointer_velocity(x, y, width, height)
        vel_pub.publish(msg)
        client.rate.sleep()


if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass
