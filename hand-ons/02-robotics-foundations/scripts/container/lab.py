"""Small ROS 2 examples for Lecture 5. All distances are metres."""
import argparse
import json
import math
import time
from pathlib import Path

OUT = Path("outputs")


def save(name, value):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def wait(node, predicate, seconds):
    import rclpy
    deadline = time.monotonic() + seconds
    while rclpy.ok() and time.monotonic() < deadline:
        if predicate():
            return True
        rclpy.spin_once(node, timeout_sec=0.1)
    return bool(predicate())


def scan_example(node, args, transform=False):
    for name in ("scan.json", "source-scan.json", "transform.json"):
        (OUT / name).unlink(missing_ok=True)
    from sensor_msgs.msg import LaserScan
    from rclpy.qos import qos_profile_sensor_data
    from rclpy.time import Time
    if transform:
        from tf2_ros import Buffer, TransformListener
        buffer = Buffer()
        listener = TransformListener(buffer, node)
        # Fill the buffer before selecting a scan so both sides of its time exist.
        wait(node, lambda: False, 2)
    messages = []
    subscription = node.create_subscription(
        LaserScan, "/scan", messages.append, qos_profile_sensor_data)
    if not wait(node, lambda: messages, args.timeout):
        raise RuntimeError("No /scan sample received. Check the simulator and ROS discovery.")
    if transform:
        def transform_ready():
            current = messages[-1]
            indices = [i for i, r in enumerate(current.ranges)
                       if math.isfinite(r) and current.range_min <= r <= current.range_max]
            if not indices:
                return False
            beam = indices[0] if args.beam is None else args.beam
            if beam not in indices:
                raise RuntimeError("Choose a valid finite beam index.")
            from rclpy.duration import Duration
            stamp = Time.from_msg(current.header.stamp) + Duration(
                nanoseconds=round(beam * current.time_increment * 1_000_000_000))
            return buffer.can_transform(args.target, current.header.frame_id, stamp)
        if not wait(node, transform_ready, args.timeout):
            raise RuntimeError("No scan with a transform at its acquisition time. Check TF and retry.")
    scan = messages[-1]
    valid = [i for i, r in enumerate(scan.ranges)
             if math.isfinite(r) and scan.range_min <= r <= scan.range_max]
    if not valid:
        raise RuntimeError("The scan has no valid finite returns.")
    index = valid[0] if args.beam is None else args.beam
    if index not in valid:
        raise RuntimeError("Choose a beam index with a finite return inside the sensor limits.")
    angle = scan.angle_min + index * scan.angle_increment
    # LaserScan.header.stamp is the acquisition time of the first ray.
    offset_ns = round(index * scan.time_increment * 1_000_000_000)
    ray_time = Time.from_msg(scan.header.stamp)
    from rclpy.duration import Duration
    ray_time = ray_time + Duration(nanoseconds=offset_ns)
    distance = float(scan.ranges[index])
    result = dict(origin="live TurtleBot4 simulator", topic="/scan",
                  stamp_sec=scan.header.stamp.sec, stamp_nanosec=scan.header.stamp.nanosec,
                  frame=scan.header.frame_id, beam_index=index, range_m=distance,
                  angle_rad=angle, x_m=distance * math.cos(angle), y_m=distance * math.sin(angle),
                  ray_offset_ns=offset_ns, ray_stamp_ns=ray_time.nanoseconds)
    # This file preserves the complete source sample for the selected beam.
    save("source-scan.json", dict(
        topic="/scan", frame=scan.header.frame_id,
        stamp_sec=result["stamp_sec"], stamp_nanosec=result["stamp_nanosec"],
        angle_min=scan.angle_min, angle_increment=scan.angle_increment,
        time_increment=scan.time_increment, range_min=scan.range_min, range_max=scan.range_max,
        ranges=[float(r) if math.isfinite(r) else None for r in scan.ranges]))
    save("scan.json", result)
    print(json.dumps(result, indent=2))
    if transform:
        if not wait(node, lambda: buffer.can_transform(args.target, scan.header.frame_id, ray_time),
                    args.timeout):
            raise RuntimeError("Transform missing at the beam time. Scan saved. Check map/odom and retry.")
        tf = buffer.lookup_transform(args.target, scan.header.frame_id, ray_time)
        q, t = tf.transform.rotation, tf.transform.translation
        # Rotate a 3D vector with a unit quaternion, then translate.
        v = (result["x_m"], result["y_m"], 0.0)
        u = (q.x, q.y, q.z)
        cross = lambda a, b: (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
        uv = cross(u, v)
        uuv = cross(u, uv)
        xyz = [v[i] + 2*q.w*uv[i] + 2*uuv[i] + (t.x, t.y, t.z)[i] for i in range(3)]
        record = dict(source=result, target_frame=args.target, target_xyz_m=xyz,
                      transform_stamp_sec=tf.header.stamp.sec,
                      transform_stamp_nanosec=tf.header.stamp.nanosec,
                      translation_m=[t.x, t.y, t.z], quaternion_xyzw=[q.x, q.y, q.z, q.w])
        save("transform.json", record)
        print(json.dumps(record, indent=2))


def goal_example(node, args):
    (OUT / "navigation.json").unlink(missing_ok=True)
    from geometry_msgs.msg import PointStamped, Twist
    from nav_msgs.msg import Path as NavPath
    from nav2_msgs.action import NavigateToPose
    from rclpy.action import ActionClient
    from tf2_ros import Buffer, TransformListener
    from rclpy.time import Time
    from action_msgs.msg import GoalStatus
    buffer = Buffer()
    listener = TransformListener(buffer, node)
    samples = {}
    subscriptions = []
    for topic, cls in [("/plan", NavPath), ("/received_global_plan", NavPath),
                       ("/local_plan", NavPath), ("/cmd_vel", Twist)]:
        def collect(msg, topic=topic):
            if isinstance(msg, NavPath):
                samples[topic] = dict(frame=msg.header.frame_id, poses=len(msg.poses))
            else:
                samples[topic] = dict(linear_x=msg.linear.x, angular_z=msg.angular.z)
        subscriptions.append(node.create_subscription(cls, topic, collect, 10))
    client = ActionClient(node, NavigateToPose, "/navigate_to_pose")
    if not client.wait_for_server(timeout_sec=args.timeout):
        raise RuntimeError("Nav2 action server unavailable. Check SLAM, transforms and lifecycle readiness.")
    if args.x is None:
        points = []
        subscriptions.append(node.create_subscription(PointStamped, "/clicked_point", points.append, 10))
        print("In RViz set Fixed Frame to map, select Publish Point, then click nearby clear floor.", flush=True)
        if not wait(node, lambda: points, args.timeout):
            raise RuntimeError("No clicked point received.")
        if points[-1].header.frame_id != "map":
            raise RuntimeError("Clicked point must use the map frame.")
        x, y = points[-1].point.x, points[-1].point.y
    else:
        x, y = args.x, args.y
    if not wait(node, lambda: node.get_clock().now().nanoseconds > 0, args.timeout):
        raise RuntimeError("No simulation clock received.")
    request = NavigateToPose.Goal()
    request.pose.header.frame_id = "map"
    request.pose.header.stamp = node.get_clock().now().to_msg()
    request.pose.pose.position.x, request.pose.pose.position.y = float(x), float(y)
    request.pose.pose.orientation.z = math.sin(args.yaw / 2)
    request.pose.pose.orientation.w = math.cos(args.yaw / 2)
    record = dict(goal_xy_m=[x, y], goal_yaw_rad=args.yaw, frame="map",
                  start_simulation_ns=node.get_clock().now().nanoseconds)
    future = client.send_goal_async(request)
    if not wait(node, future.done, args.timeout):
        raise RuntimeError("Goal acknowledgement timed out. Inspect Nav2 before sending another goal.")
    handle = future.result()
    record["goal_id"] = bytes(handle.goal_id.uuid).hex()
    record["accepted"] = handle.accepted
    if handle.accepted:
        result = handle.get_result_async()
        if wait(node, result.done, args.timeout):
            record["status_code"] = result.result().status
            record["status"] = {GoalStatus.STATUS_SUCCEEDED: "succeeded",
                                GoalStatus.STATUS_ABORTED: "aborted",
                                GoalStatus.STATUS_CANCELED: "canceled"}.get(result.result().status, "unknown")
        else:
            cancel = handle.cancel_goal_async()
            wait(node, cancel.done, 10)
            record["status"] = "timeout; cancellation requested"
    else:
        record["status"] = "rejected"
    record["end_simulation_ns"] = node.get_clock().now().nanoseconds
    record["observed_topics"] = samples
    try:
        pose = buffer.lookup_transform("map", "base_link", Time())
        record["final_pose"] = dict(frame="map", stamp_sec=pose.header.stamp.sec,
                                   stamp_nanosec=pose.header.stamp.nanosec,
                                   x=pose.transform.translation.x, y=pose.transform.translation.y)
    except Exception as error:
        record["final_pose_unavailable"] = str(error)
    save("navigation.json", record)
    print(json.dumps(record, indent=2))


def evidence_example(args):
    from rdflib import Graph, Namespace, Literal, RDF, XSD
    source = Path(args.input)
    sample = json.loads(source.read_text())
    graph = Graph()
    ex = Namespace("https://example.org/robot/")
    sosa = Namespace("http://www.w3.org/ns/sosa/")
    graph.bind("ex", ex)
    graph.bind("sosa", sosa)
    obs = ex[f"scan-{sample['stamp_sec']}-{sample['stamp_nanosec']}-{sample['beam_index']}"]
    graph.add((obs, RDF.type, sosa.Observation))
    graph.add((obs, sosa.madeBySensor, ex.lidar))
    graph.add((obs, sosa.observedProperty, ex.range))
    graph.add((obs, sosa.hasSimpleResult, Literal(sample["range_m"], datatype=XSD.double)))
    graph.add((obs, ex.unit, Namespace("http://qudt.org/vocab/unit/").M))
    for key, value in [("frame", sample["frame"]), ("origin", sample["origin"]),
                       ("simulationStamp", f"{sample['stamp_sec']}.{sample['stamp_nanosec']:09d}"),
                       ("source", str(source)), ("topic", sample["topic"]),
                       ("beamIndex", sample["beam_index"])]:
        graph.add((obs, ex[key], Literal(value)))
    if sample["origin"] == "live TurtleBot4 simulator":
        graph.add((obs, ex.sourceSample, Literal("outputs/source-scan.json")))
    OUT.mkdir(exist_ok=True)
    graph.serialize(OUT / "observations.ttl", format="turtle")
    rows = [dict(zip([str(v) for v in row.labels], [str(v) for v in row])) for row in
            graph.query(Path("config/observations.rq").read_text())]
    save("query-results.json", rows)
    timeline = [dict(simulation_time_ns=sample["stamp_sec"] * 1_000_000_000 + sample["stamp_nanosec"],
                     evidence=str(source), claim=f"Beam {sample['beam_index']} measured {sample['range_m']:.3f} m.",
                     uncertainty="Reflecting object identity is unknown.")]
    nav = OUT / "navigation.json"
    if nav.exists() and sample["origin"] == "live TurtleBot4 simulator":
        action = json.loads(nav.read_text())
        timeline.append(dict(simulation_time_ns=action["end_simulation_ns"],
                             evidence=str(nav), claim="Navigation action status: " + action["status"],
                             uncertainty="Payload transfer and object identity require further evidence."))
    timeline.sort(key=lambda event: event["simulation_time_ns"])
    save("timeline.json", timeline)
    print(json.dumps(rows, indent=2))
    print("Saved observations.ttl, query-results.json and timeline.json in outputs/.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["scan", "transform", "goal", "evidence"])
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--beam", type=int)
    parser.add_argument("--target", default="map")
    parser.add_argument("--yaw", type=float, default=0.0)
    parser.add_argument("--x", type=float)
    parser.add_argument("--y", type=float)
    parser.add_argument("--input", default="outputs/scan.json")
    args = parser.parse_args()
    if not math.isfinite(args.yaw):
        parser.error("Yaw must be finite.")
    if args.timeout <= 0 or (args.x is None) != (args.y is None):
        parser.error("Use a positive timeout and provide both --x and --y together.")
    if args.x is not None and not all(math.isfinite(v) for v in (args.x, args.y)):
        parser.error("Goal coordinates must be finite.")
    if args.command == "evidence":
        evidence_example(args)
        return
    import rclpy
    from rclpy.node import Node
    from rclpy.parameter import Parameter
    rclpy.init()
    node = Node("foundations_example", parameter_overrides=[Parameter("use_sim_time", value=True)])
    try:
        if args.command in ("scan", "transform"):
            scan_example(node, args, transform=args.command == "transform")
        else:
            goal_example(node, args)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, FileNotFoundError, ValueError) as error:
        raise SystemExit(str(error))
