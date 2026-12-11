# Costmaps — From occupied space to navigable space

This activity extends Exercise 3 of Hand-on 02 and practises Lecture 5, slides 38–51, especially occupancy grids (41–42), costmaps (43), representation selection (46) and clearance (48). Complete it before sending the navigation goal. Allow 25–30 minutes for the core activity; the final tuning experiment is optional and takes another 10–15 minutes.

You will distinguish occupancy from traversal cost, inspect the robot footprint and costmap layers, compare global and local maps, and explain how inflation affects planning.

## 1. Why a map is not enough

An occupancy grid describes estimated occupied, free and unknown cells. It does not by itself describe whether the whole robot can pass through a location. A robot has width, sensors have limits, and moving close to obstacles can be undesirable even without a predicted collision.

A costmap assigns navigation costs to cells. Obstacle cells and their surroundings affect the paths and motions Nav2 considers. The planner and controller also apply their own algorithms, constraints and scoring rules. A costmap supplies important inputs; it is not itself a path or a motion command.

```mermaid
flowchart LR
  Map["SLAM occupancy map"] --> Static["Static layer"]
  Scan["LaserScan + TF at measurement time"] --> Obstacles["Obstacle / voxel layer"]
  Static --> Layers["Combined obstacle information"]
  Obstacles --> Layers
  Layers --> Inflation["Inflation layer"]
  Shape["Configured footprint or radius"] --> Inflation
  Inflation --> Costs["Costmap"]
  Costs --> Planning["Planner / controller"]
  Shape --> Planning
  Goal["Goal and estimated robot state"] --> Planning
  Planning --> Motion["Path and velocity commands"]
```

A cell can be free in the occupancy map and have a nonzero cost in the costmap because it is close to an obstacle. That extra cost is a navigation preference or constraint, not a new sensor return.

## 2. Compare the global and local costmaps

The installed course image contains the following settings in `/opt/ros/humble/share/turtlebot4_navigation/config/nav2.yaml`. Treat these as expected configuration values; inspect the running parameters in Step 4 because launch overrides or another image can change them.

| Property | Global costmap | Local costmap |
| --- | --- | --- |
| Main consumer | Global path planner | Local motion controller |
| Reference frame | `map` | `odom` |
| Area | Map-sized; follows the supplied map | Rolling 3 m × 3 m window around the robot |
| Configured resolution | 0.06 m/cell | 0.06 m/cell |
| Update / publication frequency | 1 / 1 Hz | 5 / 2 Hz |
| Layers | Static, obstacle, inflation | Static, voxel, inflation |
| Scan obstacle marking range | Up to 2.5 m | Up to 2.5 m |
| Scan ray-clearing range | Up to 3.0 m | Up to 3.0 m |
| Robot radius | 0.175 m | 0.175 m |
| Inflation radius / scaling factor | 0.45 m / 4.0 | 0.45 m / 4.0 |

A static layer can adopt the incoming map's geometry and resolution. Read the actual published metadata before calculating cell coordinates. The configured frequency is a target, not a measured real-time guarantee on a slow computer.

The global costmap also receives live scans; it is not just a stored map. The local costmap also has a static layer; it is not just a scan. “Static layer” names the layer's role, not a guarantee that its map never changes: SLAM can update the supplied map.

**Predict:** Which costmap window moves with the robot? Why is the continuous `odom` frame useful for local motion?

## 3. Display the maps in RViz

Start the simulator from Hand-on 01 in GUI or headless mode. Both provide the same ROS navigation interfaces. On macOS or Windows, use RViz through the VNC viewer. Keep the simulator running throughout this activity.

1. Set RViz **Fixed Frame** to `map`.
2. Keep the existing occupancy-map display on `/map`. If absent, choose **Add → Map** and select `/map`. Name it **Occupancy map**.
3. Choose **Add → Map** again. Name it **Global costmap**, set Topic to `/global_costmap/costmap`, and set **Color Scheme** to `costmap`. Set Alpha to about `0.6` so underlying geometry remains visible.
4. Add another **Map** display named **Local costmap**, with Topic `/local_costmap/costmap`, Color Scheme `costmap` and Alpha about `0.6`.
5. Add **Polygon** displays for `/global_costmap/published_footprint` and `/local_costmap/published_footprint`. These show the footprint actually published by each costmap.
6. Enable only one costmap display at a time. Compare the same wall in the occupancy map, global costmap and local costmap. Use the Displays checkboxes to avoid confusing overlapping colours.
7. Inspect each display's Status. If a Map display remains empty, expand its Topic settings and use **Reliable** reliability and **Transient Local** durability. Confirm the topic exists before changing other settings.

Look for obstacle cells, a band of inflated costs, unknown space and the local window boundary. Colours depend on the selected scheme; use the legend and the value encoding below rather than treating a colour as a probability.

The local costmap is transformed into RViz's `map` frame using TF. Its own message frame remains `odom`. If TF is unavailable, the display can fail even while the costmap publisher is running.

**Save:** Two screenshots of the same area, one showing occupancy and one showing an inflated costmap. Identify a location with no occupied cell but a nonzero traversal cost.

## 4. Inspect the running configuration

These commands work in Ubuntu, macOS Terminal, or Ubuntu under WSL. They run the ROS tools inside the existing simulator container. Open a new host terminal in the Hand-on 02 folder and enter:

```bash
docker cp config/fastdds.xml turtlebot4_sim:/tmp/lab-dds.xml
docker exec -it -e FASTRTPS_DEFAULT_PROFILES_FILE=/tmp/lab-dds.xml \
  turtlebot4_sim bash
source /opt/ros/humble/setup.bash
ros2 daemon stop
```

The supplied Fast DDS profile uses UDP, matching the exercise clients. Stopping an older CLI daemon makes subsequent commands discover nodes with this profile. It does not stop the simulator. The next CLI command can take a few seconds to discover services. The parameter and lifecycle commands below bypass the CLI daemon and allow three seconds for discovery. Wait for each command to return to the prompt before entering the next one.

Run the following inside that container shell:

```bash
ros2 node list
ros2 topic list -t
ros2 lifecycle get /global_costmap/global_costmap --no-daemon --spin-time 3
ros2 lifecycle get /local_costmap/local_costmap --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap plugins --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap plugins --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap global_frame --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap global_frame --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap rolling_window --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap width --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap height --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap robot_radius --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap footprint --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap footprint_padding --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap inflation_layer.inflation_radius --no-daemon --spin-time 3
ros2 param get /global_costmap/global_costmap inflation_layer.cost_scaling_factor --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap inflation_layer.inflation_radius --no-daemon --spin-time 3
ros2 param get /local_costmap/local_costmap inflation_layer.cost_scaling_factor --no-daemon --spin-time 3
ros2 param get /planner_server GridBased.allow_unknown --no-daemon --spin-time 3
```

The costmap lifecycle nodes should be active during navigation. If names differ, use the names returned by `ros2 node list`. If they are absent, check that navigation was enabled by the simulator launch. Avoid waiting indefinitely for a missing node.

`robot_radius` defines a circular model when no explicit polygon footprint is configured. An explicit footprint takes precedence over that circular fallback. Padding enlarges the effective footprint. The simulator's physical collision geometry and Nav2's configured navigation footprint are separate descriptions; changing one does not automatically change the other.

Inspect metadata without printing every cell:

```bash
ros2 topic echo /map nav_msgs/msg/OccupancyGrid --once --field info --qos-durability transient_local --qos-reliability reliable
ros2 topic echo /global_costmap/costmap nav_msgs/msg/OccupancyGrid --once --field info --qos-durability transient_local --qos-reliability reliable
ros2 topic echo /local_costmap/costmap nav_msgs/msg/OccupancyGrid --once --field info --qos-durability transient_local --qos-reliability reliable
```

Use Ctrl+C if no message arrives. Record resolution, width, height and origin. Each topic is sampled separately, so these commands do not produce a synchronized snapshot.

For an axis-aligned grid, cell `(column, row)` has centre:

```text
x = origin_x + (column + 0.5) × resolution
y = origin_y + (row    + 0.5) × resolution
array index = row × width + column
```

For a rotated origin, rotate that local cell-centre vector by the origin orientation before adding the origin position. Coordinates belong to the message's frame.

**Calculate:** Using the lecture fixture with origin `(1.00, 2.00)` m, resolution `0.20` m and cell `(3, 2)`, obtain `(1.70, 2.50)` m. Then calculate a valid cell centre using your live metadata. Label the fixture and live calculation separately.

When finished with this shell, use `exit` to return to the host terminal. This leaves the simulator running.

## 5. Read the layer pipeline

**Static layer:** Converts the supplied occupancy map into navigation costs according to its configuration. Unknown cells are not measurements of free space.

**Obstacle layer:** Marks observed obstacle endpoints and uses suitable range rays to clear previously marked obstacle cells. Clearing is evidence along a ray; it does not mean every unseen area is clear.

**Voxel layer:** Maintains a discretized vertical obstacle representation and projects it into the local 2D costmap. Our configuration feeds it a planar LaserScan. Using a voxel layer does not turn that scan into complete 3D perception or guarantee detection of an overhanging obstacle.

**Inflation layer:** Assigns costs around lethal obstacle cells using distance and the robot's inscribed radius. This allows planning to account for the body and to prefer clearance. Not every nonzero inflated cell is forbidden.

A live observation can clear the obstacle layer while a static-layer obstacle remains. Clearing a navigation costmap does not erase a wall from the SLAM map. The source layer matters when explaining a persistent obstacle.

## 6. Understand inflation and cost values

The inflation radius is measured from an obstacle cell, not from the robot's outer edge. It sets the distance over which that layer computes inflated costs. It is not the robot radius, a universal stopping distance, or a hard minimum-clearance rule.

The scaling factor controls how quickly costs fall with distance. **A larger scaling factor makes costs decay faster**, leaving a narrower band of substantial cost for the same inflation radius. A smaller scaling factor spreads substantial costs farther from the obstacle.

For the Humble implementation, outside the inscribed region the idealized single-obstacle cost is:

```text
C(d) = floor(252 × exp(−k × (d − r_inscribed)))
```

Here `d` is obstacle distance in metres, `k` is the cost scaling factor, and `r_inscribed` is the radius of the largest circle centred on the robot origin contained in the effective footprint. The inflation update applies this profile only within its configured radius. Grid discretization and combined layers affect actual cells.

Using the illustrative values `r_inscribed = 0.175 m` and `k = 4.0`:

| Obstacle distance | Approximate raw cost |
| --- | --- |
| 0 m | 254, lethal obstacle |
| 0.10 m | 253, inside the inscribed region |
| 0.25 m | 186 |
| 0.35 m | 125 |
| 0.45 m | 83 |
| Beyond 0.45 m | No contribution from this obstacle's inflation at the default radius |

The actual inscribed radius includes the configured footprint and padding; the table uses the stated teaching radius rather than claiming these are measured live cell values. Another obstacle or layer can contribute cost beyond this obstacle's radius.

There are two encodings to distinguish:

| Meaning | Raw Nav2 cost, `/…/costmap_raw` | OccupancyGrid visualization, `/…/costmap` |
| --- | --- | --- |
| Free | 0 | 0 |
| Graded traversal cost | 1–252 | Scaled to 1–98 |
| Inscribed inflated obstacle | 253 | 99 |
| Lethal obstacle | 254 | 100 |
| Unknown | 255 | −1 |

The visualization conversion loses numerical detail. A costmap value of 80 in the OccupancyGrid message is not an 80% occupancy probability. The `/map` topic also uses OccupancyGrid, but carries the occupancy producer's meaning rather than this costmap conversion.

Our installed planner configuration allows planning through unknown cells (`GridBased.allow_unknown: true`). Record the live value before discussing unknown space. Allowed by a planner policy does not mean observed free or guaranteed traversable.

## 7. Observe a navigation attempt

Return to the main guide's Exercise 3. Undock, choose a nearby known clear goal and run the supplied navigation script. Keep the global costmap and global path visible, then compare the local costmap and local path during motion.

Distinguish four things: the occupancy evidence, the cost field, the proposed path and the executed motion. The cost field helps explain available choices, but a screenshot alone cannot establish why a particular planner selected one route.

For a simplified circular robot of radius `r`, a straight passage of width `w` requires at least `w > 2r` for positive geometric clearance in the idealized planar model. If the desired clearance on each side is `m`, use `w > 2(r + m)` as a teaching criterion. This does not account for turns, discretization, uncertainty or a noncircular payload. A 0.35 m diameter robot with 0.10 m desired clearance on each side needs more than 0.55 m under that model. These dimensions are a worked example, not measurements of the maze.

**Explain:** Why might a wider route be preferred even when a shorter route contains no occupied centre cell? Does a named door connecting two rooms prove that the loaded robot can pass?

## 8. Optional experiment — Change inflation and compare

Perform this experiment in simulation while the robot is stationary and no navigation action is active. Change one parameter on the global costmap; keep the local costmap unchanged so you can explain their different roles.

1. Read and write down the current global inflation radius and scaling factor using Step 4. Save a baseline screenshot of a wall and its surrounding cost band.
2. In the container shell, run:

   ```bash
   ros2 param set /global_costmap/global_costmap inflation_layer.inflation_radius 0.70 --no-daemon --spin-time 3
   ros2 param get /global_costmap/global_costmap inflation_layer.inflation_radius --no-daemon --spin-time 3
   ```

3. Confirm that setting the parameter succeeded. Wait for several costmap updates. Compare the same area and record whether the outer cost band extends farther. Grid resolution and the available space affect what is visible. The high-cost region close to the obstacle can remain the same because the scaling factor and footprint did not change.
4. Restore the **original recorded radius**. If it was the course default `0.45`, run:

   ```bash
   ros2 param set /global_costmap/global_costmap inflation_layer.inflation_radius 0.45 --no-daemon --spin-time 3
   ros2 param get /global_costmap/global_costmap inflation_layer.inflation_radius --no-daemon --spin-time 3
   ```

5. Optional second comparison: with the original radius restored, change `inflation_layer.cost_scaling_factor` from its recorded default `4.0` to `8.0`. Predict faster cost decay, take a screenshot, then restore `4.0`. If your starting value differed, restore that value instead.
6. Confirm both parameters match your baseline before leaving the activity. Runtime parameter changes do not edit the installed YAML. A complete simulator restart reloads the launch configuration.

If a parameter change is rejected, retain the error and inspect the node and parameter name. Do not edit the installed YAML during this activity. A successful parameter response should be followed by an observation of the published costmap; it is not by itself evidence that a different path was selected.

Changing inflation does not guarantee a route change. The same route may remain best, and other layers, planner settings, the robot footprint and the local controller still matter. The experiment demonstrates the cost field first. Any path comparison needs comparable start/goal poses and a record of the map and configuration at each attempt.

## 9. Evidence to keep and questions to answer

Save screenshots under `outputs/costmaps/` on your host computer and a short `notes.md` containing:

- The global/local frames, layer names, actual resolution, footprint/radius and inflation settings.
- The cell-centre calculation with its frame and metadata.
- One location that is free in occupancy but costly for navigation.
- Your navigation goal and result, with a description of the visible path and cost bands.
- If you tuned inflation, baseline and changed values, screenshots, and confirmation that you restored the originals.

The existing `navigation.json` records path summaries and the action outcome. It does **not** capture costmap grids or parameter settings. The existing RDF exercise describes the selected laser observation; it does **not** turn the costmap or planner reasoning into RDF. Preserve the additional evidence separately.

Be ready to answer:

1. Why does free occupancy not imply low traversal cost?
2. Why are robot radius and inflation radius different?
3. Why can a larger scaling factor reduce costs at a fixed distance?
4. Why can an obstacle persist after a scan-layer clearing operation?
5. What can this planar sensor miss?
6. What additional evidence would support a claim that inflation caused a detour?

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Costmap topic absent | Navigation launch, node list and lifecycle state |
| Topic exists but RViz is empty | Display type Map, correct topic, QoS, frame and TF status |
| Colours are confusing | Select costmap colour scheme; enable one costmap at a time |
| Local map looks smaller or moves | It is a rolling 3 m × 3 m window, not the global map |
| Inflation change is hard to see | Confirm parameter, wait for updates, choose a visible wall and compare the same view |
| Path does not change | A changed field need not change the best route; check start/goal and other navigation settings |
| Cleared obstacle returns | Check static-map evidence and fresh scan observations before clearing again |
| Visual updates lag | Compare update/publication settings and simulation speed; the display rate is not the control rate |

## Official references

- [Nav2 costmap configuration](https://docs.nav2.org/configuration/packages/configuring-costmaps.html) — layer, footprint and publication parameters; current documentation can include options newer than Humble.
- [Nav2 inflation configuration](https://docs.nav2.org/configuration/packages/costmap-plugins/inflation.html) — radius and decay factor.
- [Humble inflation implementation](https://github.com/ros-navigation/navigation2/blob/humble/nav2_costmap_2d/include/nav2_costmap_2d/inflation_layer.hpp) — cost calculation used in the worked example.
- [Humble costmap publisher](https://github.com/ros-navigation/navigation2/blob/humble/nav2_costmap_2d/src/costmap_2d_publisher.cpp) — conversion between raw costs and visualization values.
- [OccupancyGrid message](https://docs.ros.org/en/humble/p/nav_msgs/msg/OccupancyGrid.html) — metadata and row-major cell storage.
