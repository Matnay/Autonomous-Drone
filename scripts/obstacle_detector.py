#!/usr/bin/env python
"""Detect close obstacles as large dark areas in the camera image.

Publishes on object_detected (Int32): 0 clear, 1 obstacle, 2 near obstacle.

Parameter: ~show_image, whether to show the thresholded image (default true).
"""
import cv2
import cv_bridge
import numpy as np
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Int32

IMAGE_TOPIC = '/iris/vi_sensor/left/image_raw'
DARK_THRESHOLD = 50  # grey level at or below which a pixel is dark
ROI = (slice(117, 368), slice(221, 472))  # rows, columns: centre of a 752x480 image
OBSTACLE_PIXELS = 10000
NEAR_PIXELS = 20000


def classify(gray):
    dark = np.count_nonzero(gray[ROI] <= DARK_THRESHOLD)
    if dark > NEAR_PIXELS:
        return 2
    if dark > OBSTACLE_PIXELS:
        return 1
    return 0


class ObstacleDetector(object):

    def __init__(self):
        self.show_image = rospy.get_param('~show_image', True)
        self.bridge = cv_bridge.CvBridge()
        self.pub = rospy.Publisher('object_detected', Int32, queue_size=10)
        rospy.Subscriber(IMAGE_TOPIC, Image, self.image_cb, queue_size=1)

    def image_cb(self, msg):
        gray = self.bridge.imgmsg_to_cv2(msg, desired_encoding='mono8')
        level = classify(gray)
        if level:
            rospy.loginfo_throttle(1, 'Near obstacle' if level == 2 else 'Obstacle')
        self.pub.publish(level)
        if self.show_image:
            _, binary = cv2.threshold(gray, DARK_THRESHOLD, 255, cv2.THRESH_BINARY)
            cv2.imshow('obstacle_detector', binary)
            cv2.waitKey(3)


if __name__ == '__main__':
    rospy.init_node('obstacle_detector')
    ObstacleDetector()
    rospy.spin()
