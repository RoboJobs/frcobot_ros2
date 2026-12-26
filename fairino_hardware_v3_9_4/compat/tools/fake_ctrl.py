#!/usr/bin/env python3
"""Offline stand-in for a Fairino controller, for tracing the ROS2 stack / SDK.

Nothing is forwarded anywhere. Every XML-RPC request is logged (method and
parameters, with their XML-RPC types) and answered with a configurable
generic reply, so each ROS command can be mapped to the controller calls the
SDK makes without a real controller or simulator.

  20003  XML-RPC: log + reply (default: int 0, or a canned reply per method)
  20004  RT state: valid ROBOT_STATE_PKG (1236 B, SDK 2.3.4 layout) every 8 ms
  8081   non-RT state: replays a captured frame (--frame8081) at 10 Hz
  8080, 8083, 20005: accept and log bytes received
  20006/udp: log
  29999/udp: markers written to the log

    fake_ctrl.py --listen 127.0.0.3 --log calls.jsonl [--frame8081 frame.bin]
"""
import argparse
import json
import socket
import socketserver
import struct
import threading
import time
import xmlrpc.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PKG_SIZE = 1236
LOCK = threading.Lock()
LOGF = None


def log(**rec):
    rec["t"] = round(time.time(), 4)
    with LOCK:
        LOGF.write(json.dumps(rec, default=str) + "\n")
        LOGF.flush()


def xml_types(body):
    """Parameter types as sent on the wire (XML-RPC tags), e.g. ['i4','array[6 double]']."""
    import xml.etree.ElementTree as ET
    out = []

    def typ(v):
        c = list(v)
        if not c:
            return "string"
        t = c[0].tag
        if t == "array":
            data = c[0].find("data")
            items = [typ(x) for x in data.findall("value")] if data is not None else []
            kinds = sorted(set(items))
            return f"array[{len(items)} {'/'.join(kinds)}]"
        return {"int": "i4"}.get(t, t)
    try:
        root = ET.fromstring(body)
        for p in root.iter("param"):
            out.append(typ(p.find("value")))
    except ET.ParseError as e:
        out.append(f"parse-error:{e}")
    return out


class Canned:
    """Replies by method name; default int 0."""

    def __init__(self, path):
        self.r = json.load(open(path)) if path else {}

    def reply(self, method):
        if method in self.r:
            return self.r[method]
        # getters answer [errcode, values...]; an int there aborts the SDK
        if "Get" in method or method.startswith("Compute"):
            return [0]
        return 0


def make_rpc_handler(canned):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            try:
                params, method = xmlrpc.client.loads(body)
            except Exception as e:
                params, method = [], f"<unparsed: {e}>"
            r = canned.reply(method)
            log(ev="xmlrpc", method=method, params=list(params), types=xml_types(body))
            if isinstance(r, dict) and "__fault__" in r:
                out = xmlrpc.client.dumps(xmlrpc.client.Fault(r.get("code", -501), r["__fault__"]),
                                          methodresponse=True).encode()
            else:
                out = xmlrpc.client.dumps((r,), methodresponse=True).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/xml")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
    return H


def state_pkg(cnt, joints):
    b = bytearray(PKG_SIZE)
    struct.pack_into("<HBH", b, 0, 0x5A5A, cnt & 0xFF, PKG_SIZE - 7)
    struct.pack_into("<BBiiB", b, 5, 1, 1, 0, 0, 1)    # program/robot state, codes, mode
    struct.pack_into("<6d", b, 5 + 1 + 1 + 4 + 4 + 1, *joints)
    struct.pack_into("<H", b, PKG_SIZE - 2, sum(b[:PKG_SIZE - 2]) & 0xFFFF)
    return bytes(b)


class Stream(socketserver.BaseRequestHandler):
    period, payload_fn, port = 0.008, None, 0

    def handle(self):
        log(ev="open", port=self.port)
        cnt = 0
        try:
            while True:
                self.request.sendall(self.payload_fn(cnt))
                cnt += 1
                time.sleep(self.period)
        except OSError:
            log(ev="close", port=self.port)


class Sink(socketserver.BaseRequestHandler):
    port = 0

    def handle(self):
        log(ev="open", port=self.port)
        while True:
            d = self.request.recv(65536)
            if not d:
                break
            log(ev="rx", port=self.port, n=len(d), data=d[:200].decode("latin-1"))
        log(ev="close", port=self.port)


class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve(cls, addr):
    s = TS(addr, cls)
    threading.Thread(target=s.serve_forever, daemon=True).start()


def udp_logger(addr, ev):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(addr)

    def run():
        while True:
            d, a = s.recvfrom(65536)
            log(ev=ev, port=addr[1], n=len(d), text=d[:200].decode("utf-8", "replace"))
    threading.Thread(target=run, daemon=True).start()


def main():
    global LOGF
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", default="127.0.0.3")
    ap.add_argument("--log", required=True)
    ap.add_argument("--frame8081")
    ap.add_argument("--canned", help="JSON {method: reply}")
    ap.add_argument("--joints", default="0,-90,90,-90,-90,0")
    a = ap.parse_args()
    LOGF = open(a.log, "a")
    joints = [float(x) for x in a.joints.split(",")]
    L = a.listen

    class RT(Stream):
        period, port = 0.008, 20004
        payload_fn = staticmethod(lambda c: state_pkg(c, joints))
    serve(RT, (L, 20004))
    if a.frame8081:
        frame = open(a.frame8081, "rb").read()

        class NRT(Stream):
            period, port = 0.1, 8081
            payload_fn = staticmethod(lambda c: frame)
        serve(NRT, (L, 8081))
    for p in (8080, 8083, 20005):
        serve(type(f"Sink{p}", (Sink,), {"port": p}), (L, p))
    udp_logger((L, 20006), "udp20006")
    udp_logger((L, 29999), "marker")
    rpc = ThreadingHTTPServer((L, 20003), make_rpc_handler(Canned(a.canned)))
    rpc.daemon_threads = True
    log(ev="start", listen=L)
    print(f"fake controller on {L}, log {a.log}", flush=True)
    rpc.serve_forever()


if __name__ == "__main__":
    main()
