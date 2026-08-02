/** @type {import('next').NextConfig} */
const path = require('path');

const nextConfig = {
  // Phase 20 (2026-07-06): Use server mode (NOT static export).
  // Reason: webui on port 3000 must proxy /api/* to FastAPI on port 8080
  // (browser sees only port 3000). With static export, rewrites don't work
  // for cross-origin proxies. Server mode + rewrites = clean reverse proxy.
  // output: 'standalone' produces a slim Node server bundle in .next/standalone/
  output: 'standalone',
  
  reactStrictMode: true,
  images: {
    unoptimized: true,
  },
  // Phase 20 (2026-07-06): Reverse-proxy /api/* to FastAPI gateway (port 8080).
  // Browser hits only port 3000 (webui); Next.js rewrites /api/* internally.
  // The source: '/api/:path*' rewrite runs server-side at request time.
  // Note: rewrites are RELATIVE — we use an absolute URL since Next.js runs
  // in same container but different port. Browser never sees this URL.
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${process.env.NEXT_INTERNAL_API_URL || 'http://127.0.0.1:8080'}/api/:path*`,
      },
    ];
  },
  // Phase 18 (2026-07-06): Explicit webpack alias for "@/*" → "./src/*".
  webpack(config) {
    config.resolve = config.resolve || {};
    config.resolve.alias = {
      ...(config.resolve.alias || {}),
      '@': path.resolve(__dirname, 'src'),
    };
    return config;
  },
};

module.exports = nextConfig;
