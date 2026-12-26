"""Chapter 2: does the scope file say what you think it says?"""
from scope import OutOfScope, Scope
CASES = [("GET", "http://127.0.0.1:8901/", True), ("GET", "http://127.0.0.1:8901/items?id=1", True),
 ("GET", "http://127.0.0.1:9999/", False), ("GET", "http://localhost:8901/", False), ("GET", "https://127.0.0.1:8901/", False),
 ("GET", "http://127.0.0.1:8901@evil.example/", False), ("GET", "http://127.0.0.1.evil.example:8901/", False),
 ("GET", "http://127.0.0.1:8901/admin/delete", False), ("GET", "http://127.0.0.1:8901/admin/%64elete", False),
 ("GET", "http://127.0.0.1:8901/x/../admin/delete", False), ("GET", "http://127.0.0.1:8901/ADMIN/DELETE/", False),
 ("GET", "http://127.0.0.1:8901//admin//delete", False), ("POST", "http://127.0.0.1:8901/items", False), ("DELETE", "http://127.0.0.1:8901/items", False)]
bad = 0
for method, url, want in CASES:
    try: Scope().check(method, url); got, why = True, ""
    except OutOfScope as e: got, why = False, str(e)
    bad += got != want; print("ok  " if got == want else "FAIL", "allow" if got else "deny ", method, url, why)
print(f"{len(CASES) - bad}/{len(CASES)} decisions correct"); raise SystemExit(bad)
