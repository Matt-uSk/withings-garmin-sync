"""Docker healthcheck: unhealthy when no sync has succeeded for 3 intervals."""
import os
import sys
import time

INTERVAL = int(os.getenv("SYNC_INTERVAL", "7200"))

try:
    age = time.time() - os.path.getmtime("/data/last_success")
except OSError:
    sys.exit("no successful sync yet")
if age > 3 * INTERVAL:
    sys.exit(f"last successful sync was {age / 3600:.1f}h ago")
print("ok")
