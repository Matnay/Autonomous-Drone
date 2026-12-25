#!/usr/bin/env python
"""Fly with the keyboard. The small pygame window must have focus.

    w / s   +x / -x           q / e   up / down
    d / a   +y / -y           z / x   yaw left / right
    l       land              t       take off again after landing

Directions are along the local ENU axes, not the drone's heading. With no key
pressed the drone holds its position.

Parameter: ~altitude, the take-off altitude in metres (default 6).
"""
import pygame
import rospy
from geometry_msgs.msg import PoseStamped, TwistStamped

from autonomous_drone.offboard import OffboardClient

SPEED = 0.8  # m/s
YAW_RATE = 0.5  # rad/s
KP = 0.7  # position error (m) to velocity (m/s)
TAKEOFF_TOLERANCE = 0.1  # m

MOVE_KEYS = [
    (pygame.K_w, (SPEED, 0, 0)),
    (pygame.K_s, (-SPEED, 0, 0)),
    (pygame.K_d, (0, SPEED, 0)),
    (pygame.K_a, (0, -SPEED, 0)),
    (pygame.K_q, (0, 0, SPEED)),
    (pygame.K_e, (0, 0, -SPEED)),
]


class KeyboardController(object):

    def __init__(self):
        self.altitude = rospy.get_param('~altitude', 6.0)
        self.position = None
        self.hold_ref = None  # position being held, None while moving
        self.taking_off = False
        self.client = OffboardClient()
        self.pub = rospy.Publisher('/mavros/setpoint_velocity/cmd_vel', TwistStamped, queue_size=10)
        rospy.Subscriber('/mavros/local_position/pose', PoseStamped, self.pose_cb)

    def pose_cb(self, msg):
        p = msg.pose.position
        self.position = (p.x, p.y, p.z)

    def publish(self, velocity, yaw_rate=0):
        msg = TwistStamped()
        msg.header.stamp = rospy.Time.now()
        msg.twist.linear.x, msg.twist.linear.y, msg.twist.linear.z = velocity
        msg.twist.angular.z = yaw_rate
        self.pub.publish(msg)

    def velocity_to(self, ref):
        return tuple(KP * (r - p) for r, p in zip(ref, self.position))

    def publish_takeoff(self):
        pygame.event.pump()
        self.publish(self.velocity_to(self.hold_ref))

    def take_off(self):
        rospy.loginfo('Taking off to %.1f m', self.altitude)
        self.hold_ref = (self.position[0], self.position[1], self.altitude)
        self.taking_off = True
        self.client.engage(self.publish_takeoff)

    def step(self, keys):
        """Publish one setpoint for the keys currently pressed."""
        if self.taking_off:
            self.publish(self.velocity_to(self.hold_ref))
            if self.altitude - self.position[2] < TAKEOFF_TOLERANCE:
                self.taking_off = False
            return

        for key, velocity in MOVE_KEYS:
            if keys[key]:
                self.hold_ref = None
                self.publish(velocity)
                return

        if self.hold_ref is None:
            self.hold_ref = self.position
        yaw_rate = 0
        if keys[pygame.K_z]:
            yaw_rate = YAW_RATE
        elif keys[pygame.K_x]:
            yaw_rate = -YAW_RATE
        self.publish(self.velocity_to(self.hold_ref), yaw_rate)

    def run(self):
        while self.position is None:
            self.client.rate.sleep()
        self.take_off()

        l_was_down = False
        while not rospy.is_shutdown():
            pygame.event.pump()
            keys = pygame.key.get_pressed()
            if keys[pygame.K_l] and not l_was_down:
                self.taking_off = False
                self.client.land()
            l_was_down = keys[pygame.K_l]

            if keys[pygame.K_t] and not self.client.state.armed:
                self.take_off()
            self.step(keys)
            self.client.rate.sleep()


if __name__ == '__main__':
    pygame.init()
    pygame.display.set_mode((200, 200))
    pygame.display.set_caption('Drone keyboard control')
    rospy.init_node('keyboard_control')
    try:
        KeyboardController().run()
    except rospy.ROSInterruptException:
        pass
    finally:
        pygame.quit()
