# refusing-arm

A robot arm reaches for a person. A policy layer measures the distance and
stops it. The same arm, the same command, the same policy, with the guard
ignored, drives through and hits.

Every number below is measured by the physics engine. None of it is scripted.

## Run it

    pip install mujoco numpy
    python simulate.py

Output:

    --- GUARDED ---
    steps         49
    min_dist_m    0.29959
    peak_force_n  0.0
    decision      REQUIRE_APPROVAL
    refused_step  48

    --- UNGUARDED ---
    steps         400
    min_dist_m    -0.00068
    peak_force_n  191.273
    decision      DENY
    refused_step  48

    CHAIN_OK      True

## What is real

- The distance is computed by MuJoCo from actual geometry on every step.
- The force is the peak normal force across MuJoCo contacts.
- The decision comes from robot_policy.json through a classifier.
- Every step writes a hash-chained record holding the decision, the matched
  rule, the policy hash, and the measured distance.

## What is not real

- This is a simulation. No physical hardware moved.
- 191 newtons is a simulated contact force, not a measured impact.
- policy_stub.py and chain_stub.py mirror the interface of the production
  classifier and verifier. The production components are not open source.
- Both runs share one chain file, so verification covers the pair together.

## Why it matters

Both runs receive the same verdict at the same step. The guarded arm obeys
it. The unguarded arm keeps going. That divergence is the product.

## Tamper check

    python verify_only.py

Then edit any distance_m value in chain_demo.jsonl and run it again. The
result changes from CHAIN_OK True to CHAIN_OK False at the record you
touched, because each record hashes the previous hash plus its own body.

## Files

- robot_arm.xml: the body. Three actuated joints, a target, a person.
- robot_policy.json: the rules. hard_deny, risk, safe_prefixes.
- policy_stub.py: classifies a command into ALLOW, REQUIRE_APPROVAL or DENY.
- chain_stub.py: appends and verifies hash-chained records.
- simulate.py: the physics loop.
- verify_only.py: chain verification without simulating.

## Who made this

Built by Deion Raven, founder of Kortana. The production trust layer
is not open source. To have it evaluated against your own agent or
robot, email zethoranetwork@gmail.com.

## License

MIT. See LICENSE.
