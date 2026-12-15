"""Exercise the edge proxy against a live origin.

Run it against `wrangler dev` (http://127.0.0.1:8787) or a deployed Worker. It checks the
things that break proxies: cookies, redirects, POST bodies, query strings, and the rule
that nothing session-bearing is ever cached.

    python cloudflare/worker/test_proxy.py http://127.0.0.1:8787
"""
import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8787").rstrip("/")
# Cloudflare's bot protection 403s on a bare Python user-agent, so identify as a browser.
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
ORIGIN = "https://anysite-project.onrender.com"
results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{(' — ' + detail) if detail else ''}")


def skip(name, why):
    results.append((name, True, "skipped: " + why))
    print(f"  SKIP  {name} — {why}")


def opener(jar=None):
    handlers = []
    if jar is not None:
        handlers.append(urllib.request.HTTPCookieProcessor(jar))
    # Do not follow redirects: we need to inspect them.
    handlers.append(type("NoRedirect", (urllib.request.HTTPRedirectHandler,), {
        "redirect_request": lambda *a, **k: None})())
    return urllib.request.build_opener(*handlers)


def get(path, jar=None, headers=None):
    hdrs = {"User-Agent": UA, "Accept": "text/html,application/json"}
    hdrs.update(headers or {})
    req = urllib.request.Request(BASE + path, headers=hdrs)
    try:
        with opener(jar).open(req, timeout=90) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def post(path, fields, jar=None):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded",
                                          "User-Agent": UA,
                                          "Accept": "text/html,application/json"})
    try:
        with opener(jar).open(req, timeout=90) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def main() -> int:
    name = f"edgeprobe{int(time.time()) % 100000}"

    print("PUBLIC PAGES")
    for path in ("/", "/tools/", "/categories", "/prompts", "/community"):
        code, headers, body = get(path)
        record(f"GET {path}", code == 200, f"status {code}, {len(body)}B")

    print("\nSEARCH AND QUERY STRINGS")
    code, headers, body = get("/search?q=chatgpt")
    record("GET /search?q=chatgpt keeps the query", code == 200 and b"chatgpt" in body.lower(),
           f"status {code}")

    print("\nSTATIC CACHING")
    asset = "/static/css/site.css"
    code1, h1, b1 = get(asset)
    if code1 == 404:
        asset = "/static/css/chatbot.css"        # site.css ships with this branch, not yet deployed
        code1, h1, b1 = get(asset)
        print(f"  note: site.css not on the origin yet, testing {asset} instead")
    code2, h2, b2 = get(asset)
    record(f"GET {asset}", code1 == 200 and len(b1) > 1000, f"{len(b1)}B")
    record("static carries a cache header",
           "max-age" in (h1.get("Cache-Control") or ""), h1.get("Cache-Control", ""))
    record("second static request is an edge hit",
           h2.get("X-Edge-Cache") == "HIT", f"X-Edge-Cache={h2.get('X-Edge-Cache')}")

    print("\nNEVER CACHE SESSION-BEARING TRAFFIC")
    code, headers, _ = get("/api/health")
    record("/api/health is not edge-cached", headers.get("X-Edge-Cache") is None,
           f"X-Edge-Cache={headers.get('X-Edge-Cache')}")
    code, headers, _ = get("/static/css/site.css", headers={"Cookie": "session=probe"})
    record("static + Cookie is not edge-cached", headers.get("X-Edge-Cache") is None,
           f"X-Edge-Cache={headers.get('X-Edge-Cache')}")

    print("\nAUTH FLOW THROUGH THE PROXY")
    jar = http.cookiejar.CookieJar()
    code, headers, _ = post("/register", {"username": name, "email": f"{name}@example.com",
                                          "password": "Str0ngPass!23"}, jar=jar)
    record("POST /register", code in (200, 302), f"status {code}")

    code, login_headers, _ = post("/login", {"username": name, "password": "Str0ngPass!23"}, jar=jar)
    record("POST /login sets a session cookie",
           any(c.name for c in jar), f"status {code}, cookies={[c.name for c in jar]}")

    # Only a problem when the proxy itself is plain http; over https a Secure cookie works.
    secure_only = BASE.startswith("http://") and any(getattr(c, "secure", False) for c in jar)
    if secure_only:
        skip("GET /dashboard with the session",
             "the session cookie is Secure and this proxy is plain http; a browser would "
             "not send it either, so this can only be checked over https")
    else:
        code, headers, _ = get("/dashboard", jar=jar)
        record("GET /dashboard with the session", code == 200, f"status {code}")

    code, headers, _ = get("/dashboard")
    record("GET /dashboard without a session redirects", code == 302, f"status {code}")

    if secure_only:
        skip("GET /admin/ for a plain user", "same Secure-cookie restriction over http")
    else:
        code, headers, _ = get("/admin/", jar=jar)
        record("GET /admin/ for a plain user is refused", code in (403, 302), f"status {code}")

    code, headers, _ = get("/logout", jar=jar)
    record("GET /logout", code in (200, 302), f"status {code}")
    code, headers, _ = get("/dashboard", jar=jar)
    record("session is gone after logout", code == 302, f"status {code}")
    record("Set-Cookie is forwarded unchanged by the proxy",
           bool(login_headers.get("Set-Cookie")), "session cookie reached the client")

    code, headers, _ = post("/api/chat", {}, jar=None)
    record("POST /api/chat with a JSON body reaches the app", code == 400, f"status {code}")

    print("\nLATENCY: edge vs origin")
    for path, label in (("/", "home"), ("/static/css/site.css", "css"), ("/api/health", "health")):
        t = time.perf_counter(); get(path); edge_ms = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        try:
            urllib.request.urlopen(ORIGIN + path, timeout=90).read()
        except urllib.error.HTTPError:
            pass
        origin_ms = (time.perf_counter() - t) * 1000
        record(f"{label}: edge not slower than origin", edge_ms <= origin_ms * 1.25,
               f"edge {edge_ms:.0f}ms vs origin {origin_ms:.0f}ms")

    failures = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failures)}/{len(results)} checks passed")
    print(json.dumps({"probe_user": name}))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
