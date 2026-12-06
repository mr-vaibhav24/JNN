import type { NextConfig } from "next";

// The rules for scripts are in src/proxy.ts.
const securityHeaders = [
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=(self)" },
  { key: "Strict-Transport-Security", value: "max-age=31536000" },
];

const config: NextConfig = {
  poweredByHeader: false,
  output: process.env.JNN_STANDALONE ? "standalone" : undefined, // the Docker image
  headers: async () => [
    { source: "/:path*", headers: securityHeaders },
    // The secret link must not be passed on to other sites.
    { source: "/approve/:path*", headers: [{ key: "Referrer-Policy", value: "no-referrer" }] },
  ],
  // The browser talks to one address only; the website passes API calls on.
  rewrites: async () => [
    { source: "/api/v1/:path*", destination: `${process.env.JNN_API_URL ?? "http://127.0.0.1:8000"}/api/v1/:path*` },
    // A ward's own short link, to share: /W144 is the page of ward 144.
    { source: "/W:no(\\d{1,3})", destination: "/ward/:no" },
    { source: "/w:no(\\d{1,3})", destination: "/ward/:no" },
    { source: "/voice/:path*", destination: `${process.env.JNN_VOICE_URL ?? "http://127.0.0.1:8001"}/voice/:path*` },
  ],
};

export default config;
