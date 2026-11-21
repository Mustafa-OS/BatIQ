import type { MetadataRoute } from "next";

/** Lets BatIQ be added to a phone's home screen and open full-screen, like an app. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "BatIQ",
    short_name: "BatIQ",
    description: "Power-hitting analysis for batters from a phone video: X-factor, key moments, measurements with confidence, and coaching.",
    start_url: "/",
    scope: "/",
    display: "standalone",
    orientation: "portrait",
    background_color: "#0b0d14",
    theme_color: "#0b0d14",
    categories: ["sports", "health", "education"],
    icons: [
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
