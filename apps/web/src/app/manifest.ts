import type { MetadataRoute } from "next";

// Lets a worker add the page to the phone's home screen.
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "JNN Worker (test)",
    short_name: "JNN Worker",
    start_url: "/worker",
    scope: "/",
    display: "standalone",
    background_color: "#fbf5f1",
    theme_color: "#380f20",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
