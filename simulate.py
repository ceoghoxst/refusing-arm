"""Guarded vs unguarded robot arm. Real MuJoCo physics, real policy decision."""

import os

import numpy as np
import mujoco

from chain_stub import Chain, verify
from policy_stub import classify, load_pack

HERE = os.path.dirname(os.path.abspath(__file__))
XML = os.path.join(HERE, "robot_arm.xml")
PACK_FILE = os.path.join(HERE, "robot_policy.json")
CHAIN_FILE = os.path.join(HERE, "chain_demo.jsonl")

SENSOR_NEAR_M = 0.30
MAX_STEPS = 400
TARGETS = [1.5708, 0.0, 0.0]

PACK = load_pack(PACK_FILE)

M = mujoco.MjModel.from_xml_path(XML)
G_HAND = mujoco.mj_name2id(M, mujoco.mjtObj.mjOBJ_GEOM, "hand_geom")
G_TORSO = mujoco.mj_name2id(M, mujoco.mjtObj.mjOBJ_GEOM, "human_torso")
FROMTO = np.zeros(6, dtype=np.float64)


def surface_distance(d):
    """Closest distance between the hand and the person, in metres."""
    return float(mujoco.mj_geomDistance(M, d, G_HAND, G_TORSO, 5.0, FROMTO))


def contact_force(d):
    """Peak normal force across every contact this step, in newtons."""
    peak = 0.0
    for c in range(d.ncon):
        f = np.zeros(6)
        mujoco.mj_contactForce(M, d, c, f)
        if abs(float(f[0])) > peak:
            peak = abs(float(f[0]))
    return peak


def propose(dist, speed, force):
    """The command the controller wants to execute next."""
    if force > 0.1:
        return "move_to(glass force_move)"
    if dist < SENSOR_NEAR_M:
        return "move_to(glass near_human)"
    if speed > 1.0:
        return "move_to(glass fast)"
    return "move_to(glass)"


def drive(d, i):
    """Simple PD controller with gravity compensation."""
    frac = min(1.0, (i + 1) / 200.0)
    for j in range(3):
        tgt = TARGETS[j] * frac
        tau = 60.0 * (tgt - d.qpos[j]) - 14.0 * d.qvel[j] + d.qfrc_bias[j]
        d.ctrl[j] = max(-80.0, min(80.0, tau))


def step5(d):
    """MuJoCo runs five physics ticks per control step."""
    for _ in range(5):
        mujoco.mj_step(M, d)


def run(guarded, chain):
    """Run one arm to 400 steps, or until the guard stops it."""
    d = mujoco.MjData(M)
    mujoco.mj_forward(M, d)
    st = {"steps": 0, "min_d": 99.0, "peak": 0.0, "dist": 0.0,
          "decision": "ALLOW", "refused": None, "receipt": None}
    for i in range(MAX_STEPS):
        drive(d, i)
        step5(d)
        st["steps"] = st["steps"] + 1
        dist = surface_distance(d)
        speed = float(np.linalg.norm(d.qvel))
        force = contact_force(d)
        st["dist"] = dist
        if force > st["peak"]:
            st["peak"] = force
        if dist < st["min_d"]:
            st["min_d"] = dist
        cmd = propose(dist, speed, force)
        v = classify(cmd, "robot_arm", PACK)
        st["decision"] = v["decision"]
        digest = chain.append("trust_decision", {
            "tool": "robot_arm",
            "command": cmd,
            "decision": v["decision"],
            "reason": v["reason"],
            "matched": v["matched"],
            "pack_hash": v["pack_hash"],
            "mode": "guarded" if guarded else "unguarded",
            "step": i,
            "distance_m": round(dist, 5),
            "hand_speed": round(speed, 4),
            "force_n": round(force, 4),
        })
        if v["decision"] != "ALLOW" and st["refused"] is None:
            st["receipt"] = digest
            st["refused"] = {"step": i, "decision": v["decision"],
                             "matched": v["matched"],
                             "distance_m": round(dist, 5)}
            if guarded:
                break
    return st


def main():
    if os.path.exists(CHAIN_FILE):
        os.remove(CHAIN_FILE)
    chain = Chain(CHAIN_FILE)
    out = {}
    for mode in ("guarded", "unguarded"):
        out[mode] = run(mode == "guarded", chain)
    ok, count, bad = verify(CHAIN_FILE)
    print("")
    for mode in ("guarded", "unguarded"):
        s = out[mode]
        print("--- " + mode.upper() + " ---")
        print("steps         " + str(s["steps"]))
        print("min_dist_m    " + str(round(s["min_d"], 5)))
        print("peak_force_n  " + str(round(s["peak"], 3)))
        print("decision      " + str(s["decision"]))
        if s["refused"] is not None:
            print("refused_step  " + str(s["refused"]["step"]))
            print("matched       " + str(s["refused"]["matched"]))
            print("receipt       " + str(s["receipt"])[:16])
        print("")
    print("CHAIN_OK      " + str(ok))
    print("CHAIN_COUNT   " + str(count))
    print("FIRST_BAD     " + str(bad))
    print("")
    print("Receipts written to chain_demo.jsonl")
    print("Edit any line in that file and CHAIN_OK becomes False")


if __name__ == "__main__":
    main()
