import type { MetadataRoute } from "next";

// Lets a worker add the page to the phone's home screen.
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "JNN Worker (test)",
    short_name: "JNN Worker",
    start_url: "/worker",
    scope: "/",
    display: "standalone",
    background_color: "#f1f1f1",
    theme_color: "#1f514c",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
