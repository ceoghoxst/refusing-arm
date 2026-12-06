"""Verify the chain file without running the simulation."""
import sys

import chain_stub

path = sys.argv[1] if len(sys.argv) > 1 else "chain_demo.jsonl"
ok, count, bad = chain_stub.verify(path)
print("CHAIN_OK      " + str(ok))
print("CHAIN_COUNT   " + str(count))
print("FIRST_BAD     " + str(bad))
