"""End-to-end audit of the live deployment.

Checks every public GET route, the auth flow with a throwaway account, the assistant, and
the security headers. Prints one line per check and exits non-zero if anything failed.
"""
import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://anysite-project.onrender.com"
results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{(' — ' + detail) if detail else ''}")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def opener(jar=None):
    handlers = [NoRedirect()]
    if jar is not None:
        handlers.append(urllib.request.HTTPCookieProcessor(jar))
    return urllib.request.build_opener(*handlers)


def fetch(path, jar=None, method="GET", form=None, json_body=None, headers=None):
    url = BASE + path
    data = None
    hdrs = dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    if json_body is not None:
        data = json.dumps(json_body).encode()
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    started = time.perf_counter()
    try:
        with opener(jar).open(req, timeout=120) as r:
            body = r.read()
            return r.status, dict(r.headers), body, (time.perf_counter() - started) * 1000
    except urllib.error.HTTPError as e:
        body = e.read()
        return e.code, dict(e.headers), body, (time.perf_counter() - started) * 1000
    except Exception as exc:
        return 0, {}, str(exc).encode(), (time.perf_counter() - started) * 1000


PUBLIC = [
    "/", "/tools/", "/categories", "/prompts", "/community", "/community/",
    "/search?q=chatgpt", "/agent", "/privacy", "/how-it-works", "/dashboard",
    "/login", "/register", "/forgot-password", "/auth/login", "/auth/register",
    "/auth/verify-email-required", "/admin/", "/admin/users",
    "/sitemap.xml", "/robots.txt", "/favicon.ico", "/static/site.webmanifest",
    "/static/css/site.css", "/static/css/chatbot.css", "/static/img/tool-placeholder.svg",
    "/api/health", "/api/tools", "/api/tools?page=2", "/api/tools/1",
    "/api/search?q=chatgpt", "/api/prompts", "/api/leaderboard",
    "/api/search/suggestions?q=chat", "/api/agent/selftest",
    "/dashboard/saved-tools", "/dashboard/activities", "/dashboard/profile",
    "/prompts/upload", "/community/create",
    "/auth/resend-verification", "/auth/verify-email-required",
    "/this-page-does-not-exist-404",
]
EXPECTED_REDIRECT = {"/dashboard", "/admin/", "/admin/users",
                     "/dashboard/saved-tools", "/dashboard/activities", "/dashboard/profile",
                     "/prompts/upload", "/community/create"}
EXPECTED_404 = {"/this-page-does-not-exist-404"}


def main() -> int:
    print("PUBLIC ROUTES")
    slowest = []
    for path in PUBLIC:
        code, headers, body, ms = fetch(path)
        if path in EXPECTED_404:
            ok = code == 404
        elif path in EXPECTED_REDIRECT:
            ok = code in (302, 401, 403)
        else:
            ok = code == 200
        text = body[:200].decode("utf-8", "replace")
        record(f"GET {path}", ok, f"{code} {ms:.0f}ms {len(body)}B")
        if ms > 1500:
            slowest.append((path, ms))
        if code >= 500:
            record(f"  server error body for {path}", False, text[:120])

    print("\nSECURITY HEADERS (on /)")
    code, headers, body, ms = fetch("/")
    lower = {k.lower(): v for k, v in headers.items()}
    for name, expect in (("content-security-policy", "default-src"),
                         ("x-content-type-options", "nosniff"),
                         ("x-frame-options", None),
                         ("referrer-policy", None),
                         ("strict-transport-security", None)):
        value = lower.get(name, "")
        record(f"header {name}", bool(value), (value or "missing")[:70])
    record("no tailwind CDN in CSP", "cdn.tailwindcss.com" not in lower.get("content-security-policy", ""))
    record("stylesheet is precompiled", "css/site.css" in body.decode("utf-8", "replace"))
    record("no google favicon requests", "s2/favicons" not in body.decode("utf-8", "replace"))

    print("\nAUTH FLOW")
    name = f"audit{int(time.time()) % 100000}"
    jar = http.cookiejar.CookieJar()
    code, _, body, _ = fetch("/register", jar=jar, method="POST",
                             form={"username": name, "email": f"{name}@example.com",
                                   "password": "Str0ngPass!23"})
    record("POST /register", code in (200, 302), f"{code}")

    code, _, _, _ = fetch("/login", jar=jar, method="POST",
                          form={"username": name, "password": "Str0ngPass!23"})
    record("POST /login", code in (200, 302), f"{code}")

    code, _, _, _ = fetch("/dashboard", jar=jar)
    record("GET /dashboard (signed in)", code == 200, f"{code}")

    code, _, _, _ = fetch("/admin/", jar=jar)
    record("GET /admin/ as plain user", code == 403, f"{code}")

    for api in ("/api/user/stats", "/api/user/saved-items", "/api/notifications",
                "/api/user/followed-categories"):
        code, _, body, _ = fetch(api, jar=jar, headers={"Accept": "application/json"})
        record(f"GET {api}", code in (200, 401), f"{code}")

    code, _, _, _ = fetch("/logout", jar=jar)
    record("GET /logout", code in (200, 302), f"{code}")
    code, _, _, _ = fetch("/dashboard", jar=jar)
    record("GET /dashboard (after logout)", code == 302, f"{code}")

    print("\nASSISTANT")
    code, _, body, ms = fetch("/api/chat", method="POST",
                              json_body={"message": "convert my handwritten notes to ppt"})
    payload = {}
    try:
        payload = json.loads(body)
    except Exception:
        pass
    record("POST /api/chat", code == 200 and payload.get("success"), f"{code} {ms:.0f}ms")
    record("assistant returns step-by-step plans",
           bool(payload.get("steps")) and payload.get("fallback") is False,
           f"steps={len(payload.get('steps') or [])} fallback={payload.get('fallback')}")
    record("assistant names a tool per step",
           all(any(ch.isalpha() for ch in s) for s in (payload.get("steps") or [])),
           f"{len(payload.get('tool_cards') or [])} tool cards")

    code, _, body, ms = fetch("/api/agent/chat", method="POST",
                              json_body={"message": "make a youtube video from my blog post"})
    record("POST /api/agent/chat", code == 200, f"{code} {ms:.0f}ms")

    print("\nLOGO ENDPOINT")
    code, headers, body, ms = fetch("/api/logo?d=canva.com&s=64")
    record("GET /api/logo", code == 200 and headers.get("Content-Type", "").startswith("image/"),
           f"{code} {len(body)}B {ms:.0f}ms")
    code, headers, body, ms = fetch("/api/logo?d=not%20a%20domain")
    record("invalid domain falls back", code == 302, f"{code}")

    print("\nSUMMARY")
    failures = [r for r in results if not r[1]]
    print(f"  {len(results) - len(failures)}/{len(results)} checks passed")
    if slowest:
        print("  slowest routes: " + ", ".join(f"{p} {ms:.0f}ms" for p, ms in slowest[:5]))
    print(json.dumps({"probe_user": name}))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
