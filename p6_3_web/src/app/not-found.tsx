import Link from "next/link";

export default function NotFound() {
  return (
    <div className="flex flex-col items-center gap-4 py-24 text-center">
      <p className="font-mono text-6xl font-bold text-zinc-300 dark:text-zinc-700">404</p>
      <h1 className="text-2xl font-semibold">No encontramos ese Pokémon</h1>
      <p className="text-zinc-500">Revisa el nombre o número, o vuelve a la Pokédex.</p>
      <Link href="/" className="rounded-lg bg-red-600 px-4 py-2 font-medium text-white hover:bg-red-700">
        Volver a la Pokédex
      </Link>
    </div>
  );
}
