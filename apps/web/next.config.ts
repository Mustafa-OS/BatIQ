import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false,
  // A phone on the same Wi-Fi opens the dev server by this computer's LAN address,
  // which Next blocks unless it is listed here, e.g. BATIQ_DEV_ORIGINS=192.168.1.20.
  allowedDevOrigins: (process.env.BATIQ_DEV_ORIGINS ?? "").split(",").map((s) => s.trim()).filter(Boolean),
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
