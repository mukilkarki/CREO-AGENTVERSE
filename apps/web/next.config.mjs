const API_URL = process.env.API_URL || "http://localhost:8000";

/** The browser only talks to this origin; /api/v1 is proxied to FastAPI so the session cookie stays first-party. */
export default {
  experimental: { proxyTimeout: 125_000 },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API_URL}/api/v1/:path*` }];
  },
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Frame-Options", value: "DENY" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "same-origin" },
      ],
    }];
  },
};
