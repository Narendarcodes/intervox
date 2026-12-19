import type { NextConfig } from "next";

// The browser only talks to this origin; /api is proxied to FastAPI (works through one SSH tunnel).
const api = process.env.API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/:path*` }];
  },
};

export default nextConfig;
