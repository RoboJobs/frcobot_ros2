#!/usr/bin/env python3
"""Short-session / bare-connect stress test. SIMULATOR ONLY (refuses 192.168.58.2).
Build tools/short_session.cpp first; set SHORT_SESSION_BIN to the binary."""
# SIMULATOR ONLY. Health = complete XML-RPC request on 20003.
import socket, subprocess, sys, time, xmlrpc.client, os
IP = "192.168.50.2"
assert IP != "192.168.58.2"
def healthy():
    socket.setdefaulttimeout(5)
    try:
        return xmlrpc.client.ServerProxy(f"http://{IP}:20003/RPC2").GetRobotErrorCode()
    except Exception as e:
        return None
def bare(port):
    s = socket.create_connection((IP, port), timeout=5); time.sleep(0.5); s.close()
env = dict(os.environ, LD_LIBRARY_PATH="/home/juan/ros2_ws/build/fairino_hardware_v3_9_4/libfairino")
steps = [("A sdk-session", lambda: subprocess.run([os.environ.get("SHORT_SESSION_BIN", "./short_session"), IP], env=env, capture_output=True, timeout=30)),
         ("B bare-8080", lambda: bare(8080)),
         ("C bare-20004", lambda: bare(20004))]
print(time.strftime("%T"), "baseline", healthy(), flush=True)
for name, fn in steps:
    for i in range(10):
        try: fn()
        except Exception as e: print(time.strftime("%T"), name, i, "action error", repr(e), flush=True)
        time.sleep(3)
        h = healthy()
        print(time.strftime("%T"), name, i, "health", h, flush=True)
        if h is None:
            print("STOP: simulator controller not answering"); sys.exit(1)
print("all steps passed")
