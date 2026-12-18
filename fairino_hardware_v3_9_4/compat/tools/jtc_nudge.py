#!/usr/bin/env python3
"""Move ONE joint by a tiny angle through fairino5_controller and back.

  python3 jtc_nudge.py [--joint j6] [--deg 0.2] [--secs 4]

Reads the current /joint_states, sends a goal that changes only the chosen
joint by --deg (capped at 0.5 deg), waits for the result, then sends a goal back
to the exact start position. Prints the start, the end of each move, and
status/error_code. It refuses to run if /joint_states is older than 1 s.
"""
import argparse
import math
import sys
import time

import rclpy
from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectoryPoint

NAMES = [f"j{i}" for i in range(1, 7)]
MAX_DEG = 0.5


class Nudge(Node):
    def __init__(self, controller):
        super().__init__("jtc_nudge")
        self.js, self.js_t = None, 0.0
        self.create_subscription(JointState, "/joint_states", self._js, 10)
        self.ac = ActionClient(self, FollowJointTrajectory,
                               f"/{controller}/follow_joint_trajectory")

    def _js(self, m):
        self.js, self.js_t = m, time.monotonic()

    def joints(self):
        self.js = None
        t0 = time.monotonic()
        while self.js is None:
            rclpy.spin_once(self, timeout_sec=0.1)
            if time.monotonic() - t0 > 5:
                sys.exit("no /joint_states for 5 s, aborting")
        if time.monotonic() - self.js_t > 1.0:
            sys.exit("/joint_states is stale, aborting")
        return [self.js.position[self.js.name.index(n)] for n in NAMES]

    def go(self, target, secs):
        g = FollowJointTrajectory.Goal()
        g.trajectory.joint_names = NAMES
        p = JointTrajectoryPoint(positions=list(target))
        p.time_from_start = Duration(sec=int(secs), nanosec=int((secs % 1) * 1e9))
        g.trajectory.points = [p]
        f = self.ac.send_goal_async(g)
        rclpy.spin_until_future_complete(self, f)
        h = f.result()
        if not h.accepted:
            sys.exit("goal rejected")
        r = h.get_result_async()
        rclpy.spin_until_future_complete(self, r)
        time.sleep(0.5)
        end = self.joints()
        print(f"  status {r.result().status} error_code {r.result().result.error_code}"
              f" end deg {[round(math.degrees(x), 3) for x in end]}")
        return end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--joint", default="j6", choices=NAMES)
    ap.add_argument("--deg", type=float, default=0.2)
    ap.add_argument("--secs", type=float, default=4.0)
    ap.add_argument("--controller", default="fairino5_controller")
    a = ap.parse_args()
    if abs(a.deg) > MAX_DEG:
        sys.exit(f"--deg is capped at {MAX_DEG}")

    rclpy.init()
    n = Nudge(a.controller)
    if not n.ac.wait_for_server(timeout_sec=10):
        sys.exit("controller action server not available")
    start = n.joints()
    print(f"start deg {[round(math.degrees(x), 3) for x in start]}")
    i = NAMES.index(a.joint)
    target = list(start)
    target[i] += math.radians(a.deg)
    print(f"move {a.joint} by {a.deg:+} deg over {a.secs} s")
    n.go(target, a.secs)
    print(f"back to start over {a.secs} s")
    end = n.go(start, a.secs)
    print(f"final error {a.joint}: {math.degrees(end[i] - start[i]):+.4f} deg")
    rclpy.shutdown()


if __name__ == "__main__":
    main()
