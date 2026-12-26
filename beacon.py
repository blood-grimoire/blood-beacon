#!/usr/bin/env python3
"""Independent cross-check for Blood Beacon.

A second implementation in Python of the render. It runs the Blood
binary against the court's Blood Mock (the recorded fixture),
against a denying policy, and against the live XRPL testnet node
with a control this script fetches itself.

The live comparison rules, stated in the open: build_version,
network_id, server_state, and load_factor must match the control
exactly. The validated (seq, hash) pair the spell reports must
verify against a control ledger read at that sequence.
s.altnet.rippletest.net is a cluster: two calls can land on
different backends (hostid CURD and GUN both answered during this
check's first run), so hostid and complete_ledgers are
cluster-variant and are observed, not compared. Peers, uptime,
io latency, and the last-close facts are volatile between two
calls and are not compared; the chapter says so.

Usage: python3 beacon.py check
Every line must read AGREE.
"""

import json
import os
import subprocess
import sys
import time
import urllib.request

for _k in list(os.environ):
    if "proxy" in _k.lower():
        del os.environ[_k]
os.environ["NO_PROXY"] = "*"

HERE = os.path.dirname(os.path.abspath(__file__))
MOCK = os.path.join(HERE, "..", "blood-mock", "blood_mock")
SPELL = os.path.join(HERE, "blood_beacon")
PORT = 8911
NODE = "http://s.altnet.rippletest.net:51234/"


def beacon_line(info) -> str:
    vl = info["validated_ledger"]
    return (f"BEACON build_version={info['build_version']} hostid={info['hostid']} "
            f"network_id={info.get('network_id', 0)} server_state={info['server_state']} "
            f"peers={info['peers']} load_factor={info['load_factor']} "
            f"io_latency_ms={info['io_latency_ms']} complete_ledgers={info['complete_ledgers']} "
            f"uptime={info['uptime']} validated_seq={vl['seq']} validated_hash={vl['hash']} "
            f"last_close_s={info['last_close']['converge_time_s']} "
            f"proposers={info['last_close']['proposers']}")


def rpc(body_obj, url=NODE):
    req = urllib.request.Request(url, data=json.dumps(body_obj).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def run_spell(args):
    return subprocess.run([SPELL] + args, capture_output=True, text=True, timeout=60)


def report(name, ok, detail=""):
    print(f"{'AGREE' if ok else 'DISAGREE'} {name}")
    if not ok and detail:
        print(f"  {detail}")
    return ok


def kv(line):
    return dict(p.split("=", 1) for p in line.split(" ") if "=" in p)


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "check":
        print("usage: python3 beacon.py check")
        return 2
    results = []
    recorded = json.load(open(os.path.join(HERE, "fixtures", "recorded-server-info.json")))
    info = recorded["result"]["info"]
    want_line = beacon_line(info)

    server = subprocess.Popen([MOCK, os.path.join(HERE, "fixtures", "mock-server-info.json"), str(PORT)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        line = server.stdout.readline().strip()
        assert line == f"MOCK listening on 127.0.0.1:{PORT} fixtures=1", line
        time.sleep(0.2)
        lab_url = f"http://127.0.0.1:{PORT}/"
        proc = run_spell(["fixtures/policy-lab.txt", lab_url])
        lines = proc.stdout.splitlines()
        ok = (proc.returncode == 0 and len(lines) == 2 and lines[0] == want_line
              and kv(lines[1]).get("node") == lab_url
              and kv(lines[1]).get("ledger_index") == str(info["validated_ledger"]["seq"])
              and kv(lines[1]).get("validated") == "true")
        results.append(report("lab fixture beacon", ok, f"stdout={proc.stdout!r}"))
        proc = run_spell(["fixtures/policy-deny.txt", lab_url])
        results.append(report("deny before wire",
                              proc.stdout == f"DENY rule=cleartext_http url={lab_url}\n"
                              and proc.returncode == 1,
                              f"exit={proc.returncode} stdout={proc.stdout!r}"))
    finally:
        server.kill()

    proc = run_spell(["fixtures/policy-testnet.txt"])
    lines = proc.stdout.splitlines()
    if proc.returncode != 0 or len(lines) != 2:
        results.append(report("live testnet beacon", False, f"stdout={proc.stdout!r} exit={proc.returncode}"))
    else:
        got = kv(lines[0][len("BEACON "):])
        control = rpc({"method": "server_info", "params": [{}]})["result"]["info"]
        stable = ["build_version", "server_state"]
        ok = all(got[k] == str(control[k]) for k in stable)
        ok = ok and got["network_id"] == str(control.get("network_id", 0))
        ok = ok and got["load_factor"] == str(control["load_factor"])
        seq = int(got["validated_seq"])
        led = rpc({"method": "ledger", "params": [{"ledger_index": seq}]})["result"]
        ok = ok and led["ledger_hash"] == got["validated_hash"]
        ok = ok and kv(lines[1]).get("ledger_index") == str(seq)
        results.append(report("live testnet beacon", ok,
                              f"got={got} control_seq={control['validated_ledger']['seq']}"))

    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
