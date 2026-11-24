import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";

import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "Pokédex · P6", template: "%s · Pokédex P6" },
  description: "Pokédex web construida sobre la API de P6.2 (datos de PokéAPI).",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-zinc-50 text-zinc-900 dark:bg-zinc-950 dark:text-zinc-100">
        <header className="sticky top-0 z-10 border-b border-zinc-200 bg-white/85 backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/85">
          <nav className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
            <Link href="/" className="flex items-center gap-2 font-bold">
              <span
                aria-hidden
                className="inline-block h-5 w-5 rounded-full border-[3px] border-zinc-900 bg-gradient-to-b from-red-500 from-50% to-white to-50% dark:border-zinc-100"
              />
              Pokédex
            </Link>
            <Link href="/types" className="text-sm text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-white">
              Tabla de tipos
            </Link>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">{children}</main>
        <footer className="border-t border-zinc-200 py-6 text-center text-xs text-zinc-500 dark:border-zinc-800">
          Datos de{" "}
          <a href="https://pokeapi.co" className="underline">
            PokéAPI
          </a>
          . Pokémon y sus nombres son marcas de Nintendo, Game Freak y The Pokémon Company.
          Proyecto no comercial de aprendizaje.
        </footer>
      </body>
    </html>
  );
}
