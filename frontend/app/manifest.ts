import type { MetadataRoute } from "next";
import { brand } from "../components/Brand";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Relaymark",
    short_name: "Relaymark",
    start_url: "/",
    display: "standalone",
    theme_color: brand.blue,
    icons: [
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml" },
      { src: "/apple-touch-icon.png", sizes: "180x180", type: "image/png" },
    ],
  };
}
