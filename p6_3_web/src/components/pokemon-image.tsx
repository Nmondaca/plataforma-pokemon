"use client";

import Image from "next/image";
import { useState } from "react";

/**
 * Artwork oficial desde PokeAPI/sprites. Las formas más recientes (megas nuevas) pueden no
 * tener imagen aún en el repo: en ese caso se muestra un placeholder propio.
 */
export function PokemonImage({
  src,
  alt,
  size,
  eager = false,
}: {
  src: string;
  alt: string;
  size: number;
  eager?: boolean;
}) {
  const [failed, setFailed] = useState(false);

  if (failed) {
    return (
      <div
        role="img"
        aria-label={`${alt} (sin imagen)`}
        className="flex items-center justify-center rounded-full bg-zinc-200/70 text-zinc-400 dark:bg-zinc-800 dark:text-zinc-600"
        style={{ width: size * 0.7, height: size * 0.7 }}
      >
        <span className="font-bold" style={{ fontSize: size * 0.3 }}>
          ?
        </span>
      </div>
    );
  }

  return (
    <Image
      src={src}
      alt={alt}
      width={size}
      height={size}
      loading={eager ? "eager" : "lazy"}
      fetchPriority={eager ? "high" : "auto"}
      onError={() => setFailed(true)}
      className="h-auto max-w-full object-contain drop-shadow-sm"
    />
  );
}
