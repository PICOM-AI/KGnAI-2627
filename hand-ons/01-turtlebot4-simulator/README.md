# Hand-on 01: TurtleBot4 simulator setup

In this hand-on, you will start a TurtleBot4 simulation and observe it in Gazebo and RViz2. Choose the display mode that works best on your computer:

- **GUI:** Gazebo GUI + RViz2. Choose this when you need to inspect or edit Gazebo world entities.
- **Headless:** Gazebo server + RViz2. Choose this on machines that struggle with Gazebo's full GUI. RViz2 still shows the robot, map, lidar, camera, and TF, and provides Nav2 goal controls. Gazebo world editing is not available in this mode.

Both modes use the same simulator setup. Build the image for your operating system once, then run one mode at a time.

## Requirements

### Ubuntu

- Ubuntu 22.04 recommended, with Docker Engine installed and usable by your account.
- An active X11 desktop session (`DISPLAY` must be set) for RViz2.
- `/dev/dri` devices for sensor rendering. NVIDIA passthrough is enabled automatically when `nvidia-smi` is available; otherwise Docker uses the host's available DRI device.

### macOS

- Docker Desktop installed and running.
- A VNC viewer such as RealVNC Viewer or TigerVNC Viewer.
- Several GB of free disk space for Docker layers and the image.

Both macOS modes display the simulator in a VNC desktop. The connection is available at `127.0.0.1:5900` without a password. Connect from your Mac and do not expose this port to a network.

### Windows with WSL 2

- Windows 10/11 with WSL 2 and an Ubuntu distribution installed.
- Docker Desktop installed and running, with its WSL 2 engine enabled and WSL integration enabled for the Ubuntu distribution you use.
- A VNC viewer installed on Windows (for example, RealVNC Viewer or TigerVNC Viewer).
- Several GB of free disk space for Docker layers and the image.

Keep the course checkout in the WSL Linux filesystem (for example, under `~/projects`) for better file and build performance. Run the commands below from the Ubuntu/WSL terminal, not PowerShell. The simulator runs in a VNC desktop inside the container; connect the Windows VNC viewer to `127.0.0.1:5900`. The VNC port is unauthenticated and should remain local.

## Ubuntu setup

Build the course image:

```bash
./scripts/ubuntu/1build_docker_x11.sh
```

The script works when invoked from this folder or by its path from another directory. It builds and tags `turtlebot4:x11`.

Choose one simulator mode:

```bash
# Gazebo GUI + RViz2
./scripts/ubuntu/2bringup_docker_gui.sh

# Headless Gazebo + RViz2
./scripts/ubuntu/2.1bringup_docker_headless.sh
```

## macOS setup

Build the shared simulator image and the VNC-enabled image:

```bash
./scripts/macos/1build_docker_vnc.sh
```

Choose one simulator mode:

```bash
# Gazebo GUI + RViz2, displayed through VNC
./scripts/macos/2bringup_docker_vnc.sh

# Headless Gazebo + RViz2, displayed through VNC
./scripts/macos/2.1bringup_docker_vnc_headless.sh
```

After the VNC script starts, connect the viewer to `127.0.0.1:5900`. Press `Ctrl+C` in Terminal to stop the simulator.

## Windows setup (WSL 2)

Open Ubuntu from the Start menu or Windows Terminal. Confirm Docker Desktop is running and Docker commands work from this WSL distribution, then clone the course repository inside the Linux filesystem:

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/PICOM-AI/KGnAI-2627.git
cd KGnAI-2627/hand-ons/01-turtlebot4-simulator
```

Build the simulator and VNC images:

```bash
./scripts/windows/1build_docker_vnc.sh
```

Choose one mode:

```bash
# Gazebo GUI + RViz2, displayed through VNC
./scripts/windows/2bringup_docker_vnc.sh

# Headless Gazebo + RViz2, displayed through VNC
./scripts/windows/2.1bringup_docker_vnc_headless.sh
```

When the launch script is running, open the Windows VNC viewer and connect to `127.0.0.1:5900`. Keep the Ubuntu terminal open; press `Ctrl+C` there to stop the simulator. If Docker is unavailable from WSL, enable Docker Desktop's WSL integration for the Ubuntu distribution and restart that distribution.

## Using the simulator

All supported setups start the maze, standard TurtleBot4, SLAM, Nav2, and RViz2. In RViz2, use the Navigation panel to set an initial pose and send navigation goals. Headless mode hides Gazebo's 3D window but keeps the ROS sensors and RViz2 available. Direct Gazebo world/entity editing requires GUI mode.

Optional ROS launch arguments can follow a bringup command, for example:

```bash
./scripts/ubuntu/2.1bringup_docker_headless.sh world:=maze slam:=true nav2:=true
```

## What you should be able to do

After completing this hand-on, you should be able to start and stop the simulator, view the TurtleBot4 and maze, inspect sensor and map data in RViz2, and choose GUI or headless mode based on your computer and activity.
