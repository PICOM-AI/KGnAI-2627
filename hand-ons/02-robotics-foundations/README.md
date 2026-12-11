# Robotics Foundations — From Sensor Measurements to Navigation Evidence

In this lab you will read a TurtleBot4 sensor measurement, locate it in the map, send a navigation goal, and explain the result using saved evidence. Follow the four exercises in order. Each provides a complete example and a small change for you to try.

Allow 120 minutes for the four exercises, detailed costmap activity, discussion and troubleshooting. The optional inflation-tuning experiment takes another 10–15 minutes. For a 90-minute session, complete the costmap activity as guided preparation and discuss its results during Exercise 3.

| Exercise | Lecture 5 | Time |
| --- | --- | --- |
| 1. Read the robot’s sensors | Sensors, units and observations, slides 19–29 | 15 min |
| 2. Locate a measurement in space and time | Frames and timestamps, slides 30–37 | 20 min |
| 3. Inspect costmaps, then send a navigation goal | Occupancy, costmaps, clearance, feedback and actions, slides 38–51 | 45–50 min |
| 4. Explain one event using evidence | Episode records and provenance, slides 52–58 | 20 min |

## Requirements

Complete [Hand-on 01](../01-turtlebot4-simulator/README.md) first. You need its local Docker image, `turtlebot4:x11`, and a running simulator named `turtlebot4_sim`. Either GUI or headless mode works. On macOS and Windows, keep your VNC viewer connected. On Windows, run every command below in Ubuntu under WSL.

Use the default ROS domain and middleware from Hand-on 01. The exercise container shares its network and uses UDP for ROS communication.

Start the simulator using Hand-on 01 and leave that terminal open. Open a second terminal and change into this folder:

```bash
cd ~/projects/KGnAI-2627/hand-ons/02-robotics-foundations
```

If you cloned the repository elsewhere, use that location instead. Run all commands from this folder. You can inspect the complete Python examples in `scripts/container/lab.py`. The scripts save results under `outputs/`, which remains on your computer after the container stops. Repeating an exercise replaces its corresponding output files. Copy that folder if you want to keep an earlier episode.

## Build the exercise image

Choose the command for your operating system:

```bash
# Ubuntu
./scripts/ubuntu/1build_docker.sh

# macOS
./scripts/macos/1build_docker.sh

# Windows with WSL 2
./scripts/windows/1build_docker.sh
```

This builds `turtlebot4:foundations` from your Hand-on 01 image and adds RDFLib for Exercise 4. Build it once. Wait for the build to finish before continuing.

The examples below use `scripts/ubuntu/`. On macOS substitute `scripts/macos/`, and on Windows substitute `scripts/windows/`. All three run the same Python examples. Keep one exercise running at a time.

## Exercise 1 — Read the robot’s sensors

In RViz, enable the LiDAR Scan and Image displays. Observe how the laser and camera describe different parts of the scene. The laser records ranges and the camera preview records pixels.

Run:

```bash
./scripts/ubuntu/2read_sensors.sh
```

The example waits for a laser scan and selects its first valid beam. Read the printed topic, timestamp, frame, beam index, range in metres and angle in radians. It also calculates:

```text
x = range × cos(angle)
y = range × sin(angle)
```

The values in `outputs/scan.json` describe one beam in the scanner frame. The complete scan’s ranges and metadata are saved as `outputs/source-scan.json`. A `null` range in that file represents a non-finite return. A range outside the sensor limits is also unsuitable for this calculation.

**Try it:** Open the complete scan file and choose another valid index. Run the example again, replacing 10 with your chosen index:

```bash
./scripts/ubuntu/2read_sensors.sh --beam 10
```

Recalculate x and y with a calculator in radians. This second command captures a new scan, so use its timestamp and saved values for the comparison.

**Explain:** Does the range alone tell you whether the reflecting surface belongs to a wall or a trolley?

## Exercise 2 — Locate a measurement in space and time

In RViz, inspect the robot model and TF display. If TF is absent, click **Add**, choose the **TF** display type, and enable its frame names. Find the scanner frame reported in Exercise 1. Compare it with `base_link`, `odom` and `map`.

Run:

```bash
./scripts/ubuntu/3transform_measurement.sh
```

The example first collects transforms, then captures a fresh scan. It selects a valid beam and obtains the scanner-to-map transform at that beam’s measurement time. It rotates and translates the point into the map frame. The result is saved in `outputs/transform.json`, including the source measurement and the transform used. The scan files from Exercise 1 are updated to match this new source.

Compare the scanner coordinates and map coordinates. They describe the same measured return relative to different origins and axes. The scan timestamp is simulation time. For a beam after index zero, the example also accounts for the scan’s `time_increment`.

**Try it:** Request the odometry frame:

```bash
./scripts/ubuntu/3transform_measurement.sh --target odom
```

This captures another measurement. To compare coordinates for exactly the same return, use the source and transform saved together in one `transform.json`.

**Explain:** Why could using the latest transform for an older scan place the obstacle incorrectly when the robot is moving? Why does a map frame help navigation while the odometry frame helps describe continuous local motion?

If a map transform is unavailable, try `--target odom` and report the missing map relationship.

## Exercise 3 — Inspect costmaps and navigate

First complete the [detailed costmap activity](docs/costmaps.md). Compare occupancy with global and local traversal costs, inspect the layer pipeline and robot footprint, and calculate one grid-cell centre. Keep the costmap displays available for the navigation attempt below. The optional tuning experiment lets you change inflation, compare the cost field, and restore the original parameters.

Keep RViz visible. If the robot is on its charging dock, undock it first. Open another terminal and run:

```bash
docker cp config/fastdds.xml turtlebot4_sim:/tmp/lab-dds.xml
docker exec -it -e FASTRTPS_DEFAULT_PROFILES_FILE=/tmp/lab-dds.xml turtlebot4_sim bash -c 'source /opt/ros/humble/setup.bash; ros2 action send_goal /undock irobot_create_msgs/action/Undock "{}"'
```

Wait for the undocking result before sending a navigation goal. Inspect the map and find a nearby area of known clear floor. Run:

```bash
./scripts/ubuntu/4navigate.sh --timeout 120
```

Wait until the terminal asks you to click. In RViz set **Fixed Frame** to `map`, select **Publish Point**, and click nearby clear floor. The example uses that point as a `NavigateToPose` goal with yaw zero. Use `--yaw 1.57` to request approximately a quarter turn in radians. It waits for the action result and saves `outputs/navigation.json`.

While the robot moves, observe the laser and map. To display a path, click **Add**, choose **Path**, and select an available topic such as `/received_global_plan` or `/local_plan`. A path only appears after its publisher produces data. The example records the latest path summary and velocity command it receives from the relevant ROS topics. Its output includes the goal ID, requested coordinates, action status, simulation times and final pose when available.

**Try it:** Run a second nearby goal using coordinates you have checked on the map:

```bash
./scripts/ubuntu/4navigate.sh --x 1.0 --y 0.0 --timeout 120
```

The numbers above illustrate the command format. Check your map before choosing your actual target. The robot can reject or abort a goal. Timeouts use real elapsed seconds. On a slow simulator, increase the timeout. On timeout, the example requests cancellation and records that condition. If you interrupt the example yourself, use RViz’s navigation cancel control to cancel an active goal.

**Explain:** Compare the destination, planned path, velocity command and final pose. Which record supports a claim about the action’s outcome? Does a successful navigation result establish that a box was unloaded?

If no action server is available, check the map, transforms and Nav2 readiness in the simulator terminal. Preserve and discuss an unsuccessful attempt.

## Exercise 4 — Explain one event using evidence

Run:

```bash
./scripts/ubuntu/5explain_event.sh
```

The example converts your saved beam into a small RDF graph, runs `config/observations.rq`, and produces:

- `outputs/observations.ttl` with the observation ID, sensor, range, unit, frame, simulation timestamp and source reference.
- `outputs/query-results.json` with observations whose range is below two metres.
- `outputs/timeline.json` with the measurement and, when available, the navigation outcome.

Open the Turtle file and match the range, frame, time and beam index to the source files. The timestamp is expressed as simulated seconds, rather than a calendar time. Keep that distinction when interpreting the episode.

The timeline combines the latest saved examples. Check their simulation times to establish their order. A navigation status records the action outcome. Explaining why a planner chose a particular route requires additional evidence.

**Try it:** Change the range threshold in `config/observations.rq`. Predict whether your observation will appear and rerun the command. An empty query result can be correct.

For an offline worked example, use the supplied **synthetic** beam:

```bash
./scripts/ubuntu/5explain_event.sh --input assets/example-scan.json
```

The synthetic beam has range 1.0 m and angle zero, giving scanner coordinates (1.0, 0.0). The default query returns one row. This command works with the simulator stopped. The example graph labels its origin as synthetic. The synthetic example produces a measurement-only timeline.

**Explain:** Give a partner your query result and ask them to recover the same beam from the source file. State one claim the episode supports and one question that needs more observations.

## Connections to earlier lectures

Lecture 2 introduced observation identity and SOSA. Here the observation carries an actual range and a reference to its saved source sample. Lecture 3 supplied SPARQL patterns for retrieving that evidence. Lecture 4 distinguished visual predictions from scene and event claims. Apply the same reasoning before labelling a laser return as an object or claiming a delivery occurred.

For the home assignment, keep this working pipeline and your evidence files. Your lecturer will provide the requirements for extending it to a complete episode.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Simulator is missing | Start Hand-on 01 in another terminal. Keep its default container name `turtlebot4_sim`. |
| Image is missing | Run the build command for this lab after building Hand-on 01. |
| No scan arrives | Check the simulator terminal and RViz scan display. The default sample timeout is 60 seconds. |
| Selected beam is invalid | Inspect the saved ranges and choose a finite value within the sensor limits. |
| Transform is missing | Check the frame names and map updates. Try the odom target, then repeat when SLAM is ready. |
| No clicked point arrives | Set RViz Fixed Frame to map and use Publish Point after the terminal prompt. |
| Robot ignores velocity commands | Wait for undocking or another autonomous behavior to finish. |
| Navigation times out | Inspect the map and lifecycle logs. Choose a nearby clear target and retry after readiness. |
| Empty SPARQL results | Compare the range with the query filter. |
| Source file is missing | Run Exercise 1 or use the supplied synthetic example. |

## Reference

- [ROS LaserScan message](https://docs.ros.org/en/humble/p/sensor_msgs/msg/LaserScan.html)
- [ROS 2 tf2 tutorials](https://docs.ros.org/en/humble/Tutorials/Intermediate/Tf2/Tf2-Main.html)
- [Nav2 NavigateToPose action](https://api.nav2.org/actions/humble/navigatetopose.html)
- [SOSA observation vocabulary](https://www.w3.org/TR/vocab-ssn/)
