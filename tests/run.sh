#!/bin/sh
# runs the example and compares it with the stored report
cd "$(dirname "$0")/.." || exit 2
( python3 multitail.py web=web.log job=worker.log -n 3
) 2>&1 | diff - tests/expected.txt && echo ok
