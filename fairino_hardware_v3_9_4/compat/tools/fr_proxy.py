#!/usr/bin/env python3
"""Logging proxy between the Fairino ROS2 stack / SDK and a controller.

Listens on a loopback address (default 127.0.0.2) on every port the stack
uses and forwards to the target controller. XML-RPC (20003) requests and
responses are decoded and written as JSON lines, so each ROS command can be
traced to the exact controller method, parameters and reply.

Markers: send a UDP datagram to <listen>:29999 and it is written into the log
(the test runner uses this to tag which ROS command produced which calls).

Usage:
    fr_proxy.py --target 192.168.50.2 --log calls.jsonl
    FAIRINO_ROBOT_IP=127.0.0.2 ros2 run fairino_hardware_v3_9_4 ros2_cmd_server
"""
import argparse
import asyncio
import json
import re
import sys
import time
import xmlrpc.client

TCP_PORTS = [20003, 20004, 8080, 8081, 8083, 20005]
UDP_PORTS = [20006]
MARKER_PORT = 29999


class Log:
    def __init__(self, path):
        self.f = open(path, "a", buffering=1)

    def write(self, **rec):
        rec["t"] = round(time.time(), 4)
        self.f.write(json.dumps(rec, default=str) + "\n")


def _http_messages(buf):
    """Split complete HTTP messages off the front of buf. Returns (msgs, rest)."""
    msgs = []
    while True:
        head_end = buf.find(b"\r\n\r\n")
        if head_end < 0:
            return msgs, buf
        head = buf[:head_end].decode("latin-1")
        m = re.search(r"content-length:\s*(\d+)", head, re.I)
        n = int(m.group(1)) if m else 0
        total = head_end + 4 + n
        if len(buf) < total:
            return msgs, buf
        msgs.append(buf[head_end + 4:total])
        buf = buf[total:]


def _decode(body, kind):
    try:
        if kind == "request":
            params, method = xmlrpc.client.loads(body)
            return {"method": method, "params": list(params)}
        params, _ = xmlrpc.client.loads(body)
        return {"result": list(params)}
    except xmlrpc.client.Fault as f:
        return {"fault": f.faultString, "code": f.faultCode}
    except Exception as e:  # keep the raw text when it does not parse
        return {"undecoded": body[:400].decode("latin-1"), "error": str(e)}


async def tcp_proxy(listen, port, target, log):
    async def handle(cr, cw):
        try:
            sr, sw = await asyncio.open_connection(target, port)
        except OSError as e:
            log.write(ev="connect_fail", port=port, error=str(e))
            cw.close()
            return
        log.write(ev="open", port=port)
        state = {"req": b"", "rsp": b"", "pending": []}

        async def pipe(r, w, direction):
            try:
                while True:
                    data = await r.read(65536)
                    if not data:
                        break
                    w.write(data)
                    await w.drain()
                    if port == 20003:
                        key = "req" if direction == "c2s" else "rsp"
                        state[key] += data
                        msgs, state[key] = _http_messages(state[key])
                        for body in msgs:
                            if key == "req":
                                d = _decode(body, "request")
                                state["pending"].append(d)
                            else:
                                d = _decode(body, "response")
                                req = state["pending"].pop(0) if state["pending"] else {}
                                log.write(ev="xmlrpc", **req, **{"reply": d})
            except (ConnectionError, OSError):
                pass
            finally:
                try:
                    w.close()
                except Exception:
                    pass

        await asyncio.gather(pipe(cr, sw, "c2s"), pipe(sr, cw, "s2c"))
        for req in state["pending"]:
            log.write(ev="xmlrpc", **req, reply={"none": "connection closed"})
        log.write(ev="close", port=port)

    return await asyncio.start_server(handle, listen, port)


class UdpRelay(asyncio.DatagramProtocol):
    """Client-facing UDP socket; a second socket talks to the controller."""

    def __init__(self, target, port, log):
        self.target, self.port, self.log = target, port, log
        self.client = None
        self.up = None

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        self.client = addr
        self.log.write(ev="udp_c2s", port=self.port, n=len(data), head=data[:16].hex())
        if self.up:
            self.up.sendto(data, (self.target, self.port))


class UdpUpstream(asyncio.DatagramProtocol):
    def __init__(self, relay):
        self.relay = relay
        self.seen = {}

    def datagram_received(self, data, addr):
        n = len(data)
        if self.seen.get(n, 0) < 3:  # log the first few packets of each size
            self.seen[n] = self.seen.get(n, 0) + 1
            self.relay.log.write(ev="udp_s2c", port=self.relay.port, n=n, head=data[:16].hex())
        if self.relay.client:
            self.relay.transport.sendto(data, self.relay.client)


class Marker(asyncio.DatagramProtocol):
    def __init__(self, log):
        self.log = log

    def datagram_received(self, data, addr):
        self.log.write(ev="marker", text=data.decode("utf-8", "replace"))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--listen", default="127.0.0.2")
    ap.add_argument("--log", required=True)
    a = ap.parse_args()
    log = Log(a.log)
    loop = asyncio.get_running_loop()
    servers = [await tcp_proxy(a.listen, p, a.target, log) for p in TCP_PORTS]
    # UDP: one socket per port, used both towards the client and the controller
    for p in UDP_PORTS:
        _, relay = await loop.create_datagram_endpoint(lambda p=p: UdpRelay(a.target, p, log),
                                                       local_addr=(a.listen, p))
        up, _ = await loop.create_datagram_endpoint(lambda r=relay: UdpUpstream(r),
                                                    local_addr=("0.0.0.0", 0))
        relay.up = up
    await loop.create_datagram_endpoint(lambda: Marker(log), local_addr=(a.listen, MARKER_PORT))
    log.write(ev="start", target=a.target, listen=a.listen)
    print(f"proxy {a.listen} -> {a.target}, log {a.log}", file=sys.stderr, flush=True)
    await asyncio.gather(*(s.serve_forever() for s in servers))


if __name__ == "__main__":
    asyncio.run(main())
