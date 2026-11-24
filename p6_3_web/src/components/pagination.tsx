import Link from "next/link";

/** Paginación con enlaces reales (funciona sin JavaScript y conserva los filtros). */
export function Pagination({
  page,
  totalPages,
  params,
}: {
  page: number;
  totalPages: number;
  params: Record<string, string>;
}) {
  if (totalPages <= 1) return null;

  const href = (p: number) => {
    const qs = new URLSearchParams(params);
    if (p > 1) qs.set("page", String(p));
    else qs.delete("page");
    const s = qs.toString();
    return s ? `/?${s}` : "/";
  };

  const linkClass =
    "rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800";
  const disabledClass =
    "rounded-lg border border-zinc-200 px-4 py-2 text-sm text-zinc-300 dark:border-zinc-800 dark:text-zinc-700";

  return (
    <nav aria-label="Paginación" className="flex items-center justify-center gap-3">
      {page > 1 ? (
        <Link href={href(page - 1)} className={linkClass}>
          ← Anterior
        </Link>
      ) : (
        <span className={disabledClass}>← Anterior</span>
      )}
      <span className="text-sm text-zinc-500">
        Página {page} de {totalPages}
      </span>
      {page < totalPages ? (
        <Link href={href(page + 1)} className={linkClass}>
          Siguiente →
        </Link>
      ) : (
        <span className={disabledClass}>Siguiente →</span>
      )}
    </nav>
  );
}
