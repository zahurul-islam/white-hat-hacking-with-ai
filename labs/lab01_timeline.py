"""Chapter 1: rebuild a published intrusion timeline and check the headline against it.
Times (UTC) are from Sysdig's write-up of the 10 May 2026 intrusion."""
from datetime import datetime
first, last = datetime(2026, 5, 10, 18, 23, 45), datetime(2026, 5, 10, 19, 32, 23)
total = (last - first).total_seconds(); print(f"first to last command: {total/60:.1f} minutes")
print("headline 'in under one hour' supported by the timeline:", total < 3600)
print(f"12 secret reads in 22 s = one every {22/11:.1f} s, spread over 11 source addresses")
