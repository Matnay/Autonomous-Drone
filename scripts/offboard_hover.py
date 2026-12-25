#!/usr/bin/env python
"""Take off and hold a fixed position.

Parameters: ~x, ~y, ~z in metres, in the local ENU frame (default 0, 0, 2).
"""
import rospy
from geometry_msgs.msg import PoseStamped

from autonomous_drone.offboard import OffboardClient


def main():
    rospy.init_node('offboard_hover')
    pose = PoseStamped()
    pose.pose.position.x = rospy.get_param('~x', 0.0)
    pose.pose.position.y = rospy.get_param('~y', 0.0)
    pose.pose.position.z = rospy.get_param('~z', 2.0)
    pose.pose.orientation.w = 1.0

    pub = rospy.Publisher('/mavros/setpoint_position/local', PoseStamped, queue_size=10)

    def publish():
        pose.header.stamp = rospy.Time.now()
        pub.publish(pose)

    client = OffboardClient()
    client.engage(publish)
    while not rospy.is_shutdown():
        publish()
        client.rate.sleep()


if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass
