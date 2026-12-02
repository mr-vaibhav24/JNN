import type { NextConfig } from "next";

const dev = process.env.NODE_ENV !== "production";
// Next.js needs inline scripts. A stricter rule (nonces) is checked in JNN-036.
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' blob: data:",
  `connect-src 'self'${dev ? " ws:" : ""}`,
  "object-src 'none'",
  "base-uri 'none'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=(self)" },
  { key: "Strict-Transport-Security", value: "max-age=31536000" },
];

const config: NextConfig = {
  poweredByHeader: false,
  headers: async () => [
    { source: "/:path*", headers: securityHeaders },
    // The secret link must not be passed on to other sites.
    { source: "/approve/:path*", headers: [{ key: "Referrer-Policy", value: "no-referrer" }] },
  ],
  // The browser talks to one address only; the website passes API calls on.
  rewrites: async () => [
    { source: "/api/v1/:path*", destination: `${process.env.JNN_API_URL ?? "http://127.0.0.1:8000"}/api/v1/:path*` },
  ],
};

export default config;
