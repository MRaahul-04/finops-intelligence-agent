import type { NextConfig } from "next";

function trimTrailingSlash(value: string): string {
  return value.replace(/\/+$/, "");
}

function resolveBackendOrigin(): string {
  const configured =
    process.env.FINOPS_BACKEND_URL?.trim() ??
    process.env.NEXT_PUBLIC_API_BASE_URL?.trim() ??
    "http://localhost:8000";
  if (configured.startsWith("http://") || configured.startsWith("https://")) {
    return trimTrailingSlash(configured);
  }
  // Prevent self-rewrite loops when a relative public base is configured.
  return "http://localhost:8000";
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // `npm run typecheck` is the source of truth. This avoids duplicate typecheck
  // worker spawning failures in restricted CI/sandbox environments.
  typescript: {
    ignoreBuildErrors: true,
  },
  experimental: {
    optimizePackageImports: ["lucide-react", "recharts", "motion"],
  },
  async rewrites() {
    const backendOrigin = resolveBackendOrigin();
    return [
      {
        source: "/finops-api/:path*",
        destination: `${backendOrigin}/:path*`,
      },
    ];
  },
};

export default nextConfig;
