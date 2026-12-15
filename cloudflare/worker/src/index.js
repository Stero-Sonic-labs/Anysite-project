/**
 * Optional reverse proxy in front of the Render origin.
 *
 * Purpose: cache only static assets at the edge, so repeat visitors do not wait on a
 * free instance in Singapore. Everything else is proxied straight through, untouched.
 *
 * Safety rules, in order of importance:
 *   1. Cache ONLY GET requests for /static/... that carry no Cookie and no Authorization.
 *   2. Never cache a response that sets a cookie or is not 200.
 *   3. Everything else (pages, /api/*, login, signup, dashboard, admin, sitemap) is
 *      passed through verbatim: method, query string, body, cookies and headers kept.
 *   4. No clever rewriting. If a rule is not certain to be safe, it proxies.
 */

const STATIC_PREFIXES = ["/static/"];
// Icons and the manifest are fixed files served by the app at the root.
const STATIC_FILES = [
  "/favicon.ico", "/favicon.svg", "/favicon-16x16.png", "/favicon-32x32.png",
  "/apple-touch-icon.png", "/android-chrome-192x192.png", "/android-chrome-512x512.png",
  "/site.webmanifest",
];

const CACHE_TTL_SECONDS = 86400;

function isCacheableRequest(request, url) {
  if (request.method !== "GET") return false;
  // Session-bearing requests are never served from a shared cache.
  if (request.headers.get("Cookie")) return false;
  if (request.headers.get("Authorization")) return false;
  if (url.search) return false; // query strings can carry user intent; stay out of it
  return STATIC_PREFIXES.some((p) => url.pathname.startsWith(p)) ||
         STATIC_FILES.includes(url.pathname);
}

function upstreamRequest(request, target) {
  const headers = new Headers(request.headers);
  headers.delete("host");          // let fetch set the correct Host for the origin
  headers.delete("cf-connecting-ip");
  headers.delete("cf-ray");
  return new Request(target, {
    method: request.method,
    headers,
    body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
    redirect: "manual",
  });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const target = new URL(env.ORIGIN + url.pathname + url.search);

    if (!isCacheableRequest(request, url)) {
      return fetch(upstreamRequest(request, target));   // verbatim pass-through
    }

    const cache = caches.default;
    const cacheKey = new Request(target.toString(), { method: "GET" });
    const hit = await cache.match(cacheKey);
    if (hit) {
      const response = new Response(hit.body, hit);
      response.headers.set("X-Edge-Cache", "HIT");
      return response;
    }

    const upstream = await fetch(upstreamRequest(request, target));
    // Only a plain, successful, cookieless response may enter the shared cache.
    if (upstream.status !== 200 || upstream.headers.get("Set-Cookie")) {
      return upstream;
    }

    const body = await upstream.clone().arrayBuffer();
    const headers = new Headers(upstream.headers);
    headers.set("Cache-Control", `public, max-age=${CACHE_TTL_SECONDS}`);
    ctx.waitUntil(cache.put(cacheKey, new Response(body, {
      status: upstream.status,
      headers,
    })));

    const response = new Response(body, { status: upstream.status, headers });
    response.headers.set("X-Edge-Cache", "MISS");
    return response;
  },
};
