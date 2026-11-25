#!/usr/bin/env python3
"""コマンドを実行し、子プロセスのピークRSS (ru_maxrss) を末尾に表示する。"""
import resource
import subprocess
import sys
import time

t0 = time.time()
rc = subprocess.call(sys.argv[1:])
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
print(f"WALL_SEC {time.time() - t0:.2f}")
print(f"PEAK_RSS_KB {ru.ru_maxrss}")
sys.exit(rc)
