cmake_minimum_required(VERSION 3.0.2)
project(autonomous_drone)

find_package(catkin REQUIRED)

catkin_python_setup()
catkin_package()

catkin_install_python(PROGRAMS
  scripts/keyboard_control.py
  scripts/mouse_control.py
  scripts/navigator.py
  scripts/obstacle_detector.py
  scripts/offboard_hover.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
