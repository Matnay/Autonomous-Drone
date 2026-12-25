# Autonomous Drone

Python scripts for flying a PX4 drone in OFFBOARD mode through ROS and MAVROS: position hold, keyboard and mouse
control, and obstacle avoidance. They can all be tried in the PX4 SITL simulator with
[Gazebo](https://github.com/PX4/sitl_gazebo).

![3D occupancy map of the simulated world in RViz](docs/octomap.png)

[SLAM recording](docs/slam.mp4) · [More videos](https://drive.google.com/drive/u/0/folders/1qhfXiX-CNiFpI8fsTxjDEUSapS3mkc9u)

The map and recording show results from the project. The SLAM setup itself is not in this repository.

## Scripts

| Script | What it does | Parameters (default) |
| --- | --- | --- |
| `offboard_hover.py` | Takes off and holds a position | `x` (0), `y` (0), `z` (2) |
| `keyboard_control.py` | Flies with the keyboard | `altitude` (6) |
| `mouse_control.py` | Flies with the mouse pointer | `altitude` (4) |
| `navigator.py` | Flies to a target, sidestepping obstacles seen by a laser scanner | `x` (10), `y` (0), `z` (1) |
| `obstacle_detector.py` | Publishes `object_detected` (0 clear, 1 obstacle, 2 near) from a camera image | `show_image` (true) |

Distances are in metres. Positions are in the local ENU frame, whose origin is normally where the drone started.

## Installation

These steps are for Ubuntu 16.04 with ROS Kinetic and PX4 v1.8.0. The scripts are written to run on Python 2.7 and 3.

1. Install the dependencies:

   ```bash
   sudo apt install -y ninja-build exiftool protobuf-compiler libeigen3-dev genromfs \
       python-argparse python-empy python-toml python-numpy python-yaml python-dev python-pip python-pygame \
       python-catkin-tools python-wstool python-rosinstall-generator ros-kinetic-catkin ros-kinetic-cv-bridge
   pip install --user pandas jinja2 pyserial cerberus pyulog numpy toml pyquaternion pyautogui
   ```

2. Build MAVROS in a new workspace:

   ```bash
   mkdir -p ~/catkin_ws/src
   cd ~/catkin_ws
   catkin init && wstool init src

   rosinstall_generator --rosdistro kinetic mavlink | tee /tmp/mavros.rosinstall
   rosinstall_generator --upstream mavros | tee -a /tmp/mavros.rosinstall
   wstool merge -t src /tmp/mavros.rosinstall
   wstool update -t src -j4
   rosdep install --from-paths src --ignore-src -y

   sudo ./src/mavros/mavros/scripts/install_geographiclib_datasets.sh
   catkin build
   ```

3. Build this package:

   ```bash
   cd ~/catkin_ws/src
   git clone https://github.com/Matnay/Autonomous-Drone.git
   cd ~/catkin_ws
   catkin build autonomous_drone
   ```

4. Build PX4 and start the simulator:

   ```bash
   cd ~/catkin_ws/src
   git clone https://github.com/PX4/Firmware.git
   cd Firmware
   git checkout v1.8.0
   make posix_sitl_default gazebo
   ```

5. Add these lines to `~/.bashrc`, then open a new terminal:

   ```bash
   source ~/catkin_ws/devel/setup.bash
   source ~/catkin_ws/src/Firmware/Tools/setup_gazebo.bash ~/catkin_ws/src/Firmware ~/catkin_ws/src/Firmware/build/posix_sitl_default
   export ROS_PACKAGE_PATH=$ROS_PACKAGE_PATH:~/catkin_ws/src/Firmware
   export ROS_PACKAGE_PATH=$ROS_PACKAGE_PATH:~/catkin_ws/src/Firmware/Tools/sitl_gazebo
   ```

## Usage

> **Warning:** apart from `navigator.py` and `obstacle_detector.py`, the scripts arm the drone and take off as soon as
> they start. Try them in simulation first. On a real drone, keep an RC transmitter ready to take over.

With the simulator running, start MAVROS:

```bash
roslaunch mavros px4.launch fcu_url:="udp://:14540@127.0.0.1:14557"
```

Then run a script in another terminal. Parameters are set with `_name:=value`:

```bash
rosrun autonomous_drone offboard_hover.py _z:=5
```

### Keyboard control

The small window that opens must have focus. With no key pressed, the drone holds its position.

| Key | Action | Key | Action |
| --- | --- | --- | --- |
| `w` / `s` | +x / −x | `q` / `e` | Up / down |
| `d` / `a` | +y / −y | `z` / `x` | Yaw left / right |
| `l` | Land | `t` | Take off again after landing |

Directions are along the ENU axes and do not turn with the drone.

### Mouse control

After take-off, the quarter of the screen that the pointer is in sets the direction. Near the centre, the drone stops.
Forward is +x and left is +y, whatever the drone's heading.

| | Left half | Right half |
| --- | --- | --- |
| **Top** | Forward and left | Backward and left |
| **Bottom** | Forward and right | Backward and right |

### Navigator

`navigator.py` does not talk to PX4 itself. It needs:

- `px4_mavros_run.py` from
  [GAAS v0.7](https://github.com/generalized-intelligence/GAAS/tree/v0.7/demo/tutorial_1/1_px4_mavros_offboard_controller),
  which takes off and follows the `gi/set_pose/position` commands.
- A drone model with a forward-facing laser scanner publishing on `scan`. For another topic, add `scan:=/your/topic`.
- The drone heading along +x, because moves are relative to its body.

### Obstacle detector

`obstacle_detector.py` treats large dark areas in the image from `/iris/vi_sensor/left/image_raw` as obstacles.
`navigator.py` does not use its output.
