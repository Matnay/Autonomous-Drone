"""Arming and OFFBOARD mode handling shared by the control scripts."""
import rospy
from mavros_msgs.msg import State
from mavros_msgs.srv import CommandBool, SetMode

RATE_HZ = 20  # PX4 leaves OFFBOARD if setpoints arrive slower than 2 Hz
WARMUP_SETPOINTS = 100
RETRY_PERIOD = 5.0  # seconds between mode or arming requests


class OffboardClient(object):
    """Create after rospy.init_node()."""

    def __init__(self):
        self.state = State()
        self.rate = rospy.Rate(RATE_HZ)
        self._arm = rospy.ServiceProxy('/mavros/cmd/arming', CommandBool)
        self._set_mode = rospy.ServiceProxy('/mavros/set_mode', SetMode)
        rospy.Subscriber('/mavros/state', State, self._state_cb)

    def _state_cb(self, msg):
        if msg.mode != self.state.mode:
            rospy.loginfo('Mode: %s', msg.mode)
        if msg.armed != self.state.armed:
            rospy.loginfo('Armed: %s', msg.armed)
        self.state = msg

    def engage(self, publish_setpoint):
        """Arm in OFFBOARD mode, calling publish_setpoint() throughout.

        Returns once PX4 reports both. The mode is not requested again after
        that, so a pilot can take over from the RC transmitter.
        """
        while not self.state.connected:
            self.rate.sleep()

        # PX4 refuses OFFBOARD unless setpoints are already streaming.
        for _ in range(WARMUP_SETPOINTS):
            publish_setpoint()
            self.rate.sleep()

        last_request = None
        while not (self.state.mode == 'OFFBOARD' and self.state.armed):
            now = rospy.Time.now()
            if last_request is None or now - last_request > rospy.Duration(RETRY_PERIOD):
                # Both in one go: PX4 can drop OFFBOARD while disarmed.
                if self.set_mode('OFFBOARD'):
                    self.arm()
                last_request = now
            publish_setpoint()
            self.rate.sleep()

    def arm(self):
        try:
            accepted = self._arm(value=True).success
        except rospy.ServiceException as exc:
            rospy.logwarn('Arming call failed: %s', exc)
            return False
        if not accepted:
            rospy.logwarn('PX4 refused to arm')
        return accepted

    def set_mode(self, mode):
        try:
            accepted = self._set_mode(base_mode=0, custom_mode=mode).mode_sent
        except rospy.ServiceException as exc:
            rospy.logwarn('Mode change to %s failed: %s', mode, exc)
            return False
        if not accepted:
            rospy.logwarn('PX4 refused mode %s', mode)
        return accepted

    def land(self):
        """Land where the drone is. PX4 disarms itself after touchdown."""
        return self.set_mode('AUTO.LAND')
