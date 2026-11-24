"use client";

/** Límite de error de toda la app: típicamente, la API de P6.2 no está disponible. */
export default function Error({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="flex flex-col items-center gap-4 py-24 text-center">
      <h1 className="text-2xl font-semibold">No se pudieron cargar los datos</h1>
      <p className="max-w-md text-zinc-500">
        La API no respondió. Verifica que esté levantada (docker compose up -d en la raíz de P6).
      </p>
      <button
        type="button"
        onClick={reset}
        className="rounded-lg bg-red-600 px-4 py-2 font-medium text-white hover:bg-red-700"
      >
        Reintentar
      </button>
    </div>
  );
}
