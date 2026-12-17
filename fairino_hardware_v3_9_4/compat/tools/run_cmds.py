#!/usr/bin/env python3
"""Run the command table against /fairino_remote_command_service.

Starts ros2_cmd_server (fairino_hardware_v3_9_4) pointed at --ip, sends every
command in cmd_table.py that the target allows, tags each one in the proxy /
fake-controller log via a UDP marker, and records the service reply and
whether the server survived.

Targets:
  fake  - tools/fake_ctrl.py (offline)  : everything incl. motion block
  sim   - fr_proxy.py -> simulator      : everything incl. motion block
  real  - read-only rows only (real=True); never motion, IO, config.
The real robot's address (192.168.58.2) always gets 'real' restrictions,
whatever --target says.

    run_cmds.py --target fake --ip 127.0.0.3 --out results.jsonl
"""
import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time

import rclpy
from rclpy.node import Node

from fairino_msgs.srv import RemoteCmdInterface
from fairino_msgs.msg import RobotNonrtState

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmd_table import T, SKIPPED  # noqa: E402

REAL_ROBOT_IP = "192.168.58.2"
PKG = "fairino_hardware_v3_9_4"


class Server:
    def __init__(self, ip, logpath):
        self.ip, self.logpath, self.p = ip, logpath, None

    def start(self):
        from ament_index_python.packages import get_package_prefix
        env = dict(os.environ, FAIRINO_ROBOT_IP=self.ip,
                   LD_LIBRARY_PATH=get_package_prefix(PKG) + "/lib:" + os.environ.get("LD_LIBRARY_PATH", ""))
        self.log = open(self.logpath, "a")
        self.log.write(f"\n===== start {time.strftime('%H:%M:%S')} =====\n")
        self.log.flush()
        self.p = subprocess.Popen(["ros2", "run", PKG, "ros2_cmd_server"], env=env,
                                  stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)

    def alive(self):
        return self.p is not None and self.p.poll() is None

    def stop(self, grace=10):
        if self.alive():
            os.killpg(self.p.pid, signal.SIGINT)
            try:
                self.p.wait(grace)
            except subprocess.TimeoutExpired:
                os.killpg(self.p.pid, signal.SIGKILL)
                self.p.wait()
        return None if self.p is None else self.p.returncode


class Runner(Node):
    def __init__(self, marker_addr):
        super().__init__("compat_runner")
        self.cli = self.create_client(RemoteCmdInterface, "fairino_remote_command_service")
        self.state = None
        self.create_subscription(RobotNonrtState, "nonrt_state_data", self._st, 10)
        self.marker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.marker_addr = marker_addr

    def _st(self, m):
        self.state = m

    def mark(self, text):
        if self.marker_addr:
            self.marker.sendto(text.encode(), self.marker_addr)

    def call(self, cmd_str, timeout=15.0):
        req = RemoteCmdInterface.Request()
        req.cmd_str = cmd_str
        fut = self.cli.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=timeout)
        if not fut.done():
            return None
        return fut.result().cmd_res

    def joints(self, wait=3.0):
        t = time.time()
        while time.time() - t < wait:
            rclpy.spin_once(self, timeout_sec=0.1)
            if self.state is not None:
                s = self.state
                return [s.j1_cur_pos, s.j2_cur_pos, s.j3_cur_pos, s.j4_cur_pos, s.j5_cur_pos, s.j6_cur_pos]
        return None


def motion_block(r, j):
    """Small moves around the current joint position (simulator / fake only)."""
    if j is None:
        print("motion block refused: no joint state on /nonrt_state_data", file=sys.stderr)
        return []
    # An all-zero reading is what a misdecoded 8081 frame gave (simulator, before e3ec159):
    # never build targets from it.
    if all(abs(x) < 1e-6 for x in j):
        print("motion block refused: joint reading is all zeros", file=sys.stderr)
        return []
    f = lambda v: ",".join(f"{x:.3f}" for x in v)  # noqa: E731
    j1 = list(j)
    j2 = list(j); j2[0] += 1.0
    j3 = list(j); j3[0] += 0.5; j3[1] += 0.5
    seq = [
        ("ResetAllError", ""), ("RobotEnable", "1"), ("Mode", "0"), ("SetSpeed", "10"),
        ("JNTPoint", "1," + f(j1)), ("JNTPoint", "2," + f(j2)), ("JNTPoint", "3," + f(j3)),
        ("MoveJ", "JNT2,10,0,0"), ("MoveJ", "JNT1,10,0,0"),
        ("MoveL", "JNT2,10,0,0"), ("MoveL", "JNT1,10,0,0"),
        ("MoveC", "JNT3,JNT2,10,0,0"), ("MoveJ", "JNT1,10,0,0"),
        ("SplineStart", ""), ("SplinePTP", "JNT2,10,0,0"), ("SplinePTP", "JNT1,10,0,0"), ("SplineEnd", ""),
        ("StartJOG", "0,1,1,5,10,1"), ("StopJOG", "1"), ("ImmStopJOG", ""),
        ("MoveJ", "JNT1,10,0,0"),
        ("ServoJ", f(j1) + ",0,0,0,0,0.008"), ("ServoJ", f(j1) + ",0,0,0,0,0.008"),
        ("StopMotion", ""),
    ]
    return seq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=["fake", "sim", "real"], required=True)
    ap.add_argument("--ip", required=True, help="address the server connects to (proxy / fake / robot)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--server-log", default=None)
    ap.add_argument("--only", help="comma-separated commands")
    ap.add_argument("--no-motion", action="store_true")
    ap.add_argument("--with-motion", action="store_true", help="run the motion block even with --only")
    ap.add_argument("--idle", type=float, default=0.0,
                    help="seconds to hold the session open before the first command")
    a = ap.parse_args()

    target = a.target
    if a.ip == REAL_ROBOT_IP and target != "real":
        print("192.168.58.2 is the real robot: forcing --target real", file=sys.stderr)
        target = "real"
    allow_write = target in ("fake", "sim")
    marker = (a.ip, 29999) if a.ip.startswith("127.") else None

    rows = [r for r in T if allow_write or r[3]]
    if a.only:
        sel = set(a.only.split(","))
        rows = [r for r in rows if r[0] in sel]

    out = open(a.out, "a")
    srv = Server(a.ip, a.server_log or a.out + ".server.log")
    trouble = []
    TROUBLE = ("reconnect to Robot fail", "Connection refused", "get realtime pkg failed",
               "reconnect robot failed")

    def check_log():
        """Stop at the first sign the controller is going away (real robot: no reconnect churn)."""
        if trouble or srv.p is None:
            return bool(trouble)
        try:
            text = open(srv.logpath, errors="replace").read()
        except OSError:
            return False
        for t in TROUBLE:
            if t in text:
                trouble.append(t)
                print(f"controller trouble in server log ({t!r}): stopping the server now", flush=True)
                srv.stop(grace=2)   # the SDK's reconnect loop delays a clean exit; don't let it retry
                return True
        return False
    import threading

    def watchdog():
        while not check_log():
            time.sleep(0.3)
    threading.Thread(target=watchdog, daemon=True).start()

    rclpy.init()
    r = Runner(marker)

    started = [False]

    def ensure_server():
        if srv.alive():
            return True
        if target == "real" and started[0]:
            # never open a second session to the real controller (short sessions crashed it, F5)
            return False
        started[0] = True
        srv.start()
        ok = r.cli.wait_for_service(timeout_sec=20)
        time.sleep(1.0)
        return ok and srv.alive()

    def run(cmd, args, cat):
        if not ensure_server():
            rec = dict(cmd=cmd, args=args, cat=cat, result=None, server="failed to start")
        else:
            r.mark(f"BEGIN {cmd}({args})")
            t0 = time.time()
            res = r.call(f"{cmd}({args})")
            dt = round(time.time() - t0, 3)
            time.sleep(0.2)
            alive = srv.alive()
            r.mark(f"END {cmd}")
            rec = dict(cmd=cmd, args=args, cat=cat, result=res, dt=dt,
                       server="alive" if alive else f"DIED rc={srv.p.returncode}")
        rec["t"] = round(time.time(), 3)
        out.write(json.dumps(rec) + "\n")
        out.flush()
        print(f"{cat:10} {cmd}({args[:40]}) -> {rec.get('result')!r:.60} [{rec['server']}]", flush=True)

    try:
        if a.idle > 0:
            ensure_server()
            t_end = time.time() + a.idle
            print(f"idle {a.idle:.0f} s with the session open", flush=True)
            while time.time() < t_end and not check_log() and srv.alive():
                time.sleep(0.5)
            out.write(json.dumps(dict(ev="idle", seconds=a.idle, trouble=trouble,
                                      server="alive" if srv.alive() else "stopped")) + "\n")
            print(f"idle done: trouble={trouble} server={'alive' if srv.alive() else 'stopped'}", flush=True)
        for cmd, args, cat, _ in rows:
            if check_log():
                break
            if target == "real" and started[0] and not srv.alive():
                print("server gone: stopping (no restart on the real robot)", flush=True)
                break
            run(cmd, args, cat)
            if target == "real":
                time.sleep(0.3)
        if allow_write and not a.no_motion and (a.with_motion or not a.only):
            ensure_server()
            for cmd, args in motion_block(r, r.joints()):
                run(cmd, args, "motion")
                if cmd.startswith("Move") or cmd.startswith("Spline"):
                    time.sleep(1.5 if target == "sim" else 0.1)
        for cmd, why in SKIPPED.items():
            out.write(json.dumps(dict(cmd=cmd, cat="skipped", reason=why)) + "\n")
    finally:
        rc = srv.stop()
        out.write(json.dumps(dict(ev="server_exit", rc=rc)) + "\n")
        print(f"server exit code {rc}")
        r.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
