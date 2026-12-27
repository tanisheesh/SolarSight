import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV === "development";

function policy(directives: Record<string, string>): string {
  return Object.entries(directives)
    .map(([name, value]) => `${name} ${value}`)
    .join("; ");
}

// Next.js puts small inline scripts into every static page. A nonce would need
// a server render per request, so 'unsafe-inline' stays for scripts and styles.
const sitePolicy = {
  "default-src": "'self'",
  "script-src": `'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src": "'self' 'unsafe-inline'",
  "img-src": "'self' data: blob:",
  "font-src": "'self'",
  // The background map. MapLibre draws it in a worker that it starts from a blob.
  "connect-src": "'self' https://tiles.openfreemap.org",
  "worker-src": "'self' blob:",
  "object-src": "'none'",
  "base-uri": "'self'",
  "form-action": "'self'",
  "frame-ancestors": "'none'",
};

// The API reference is one pinned script from a CDN, checked by its hash.
const apiDocsPolicy = {
  ...sitePolicy,
  "script-src": "https://cdn.jsdelivr.net/npm/@scalar/ 'unsafe-inline'",
  "font-src": "'self' data:",
};

const apiUrl = process.env.API_URL;

// The other security headers are in vercel.json. This one is here so that the
// browser tests run with it too.
const nextConfig: NextConfig = {
  poweredByHeader: false,
  // On Vercel, vercel.json sends /api to the Python service before Next.js sees it.
  rewrites: async () =>
    apiUrl ? [{ source: "/api/:path*", destination: `${apiUrl}/api/:path*` }] : [],
  headers: async () => [
    {
      source: "/(.*)",
      headers: [{ key: "Content-Security-Policy", value: policy(sitePolicy) }],
    },
    {
      source: "/api-docs",
      headers: [{ key: "Content-Security-Policy", value: policy(apiDocsPolicy) }],
    },
  ],
};

export default nextConfig;
