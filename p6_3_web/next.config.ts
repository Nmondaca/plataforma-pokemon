import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Modelo de caché de Next 16: 'use cache' + cacheLife explícitos, Partial Prerendering.
  cacheComponents: true,
  partialPrefetching: true,
  // Servidor mínimo autocontenido para la imagen Docker.
  output: "standalone",
  images: {
    // Sprites oficiales servidos por el repo PokeAPI/sprites (no se copian al proyecto).
    remotePatterns: [new URL("https://raw.githubusercontent.com/PokeAPI/sprites/**")],
    qualities: [75],
    // Los sprites no cambian: se cachea la versión optimizada 30 días.
    minimumCacheTTL: 2_592_000,
  },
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
