/** Placeholders que forman parte del "static shell" mientras llegan los datos. */

export function GridSkeleton({ count = 12 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6" aria-busy>
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="h-52 animate-pulse rounded-2xl bg-zinc-200/70 dark:bg-zinc-800/70" />
      ))}
    </div>
  );
}

export function FiltersSkeleton() {
  return <div className="h-10 animate-pulse rounded-lg bg-zinc-200/70 dark:bg-zinc-800/70" />;
}

export function DetailSkeleton() {
  return (
    <div className="flex flex-col gap-6" aria-busy>
      <div className="h-64 animate-pulse rounded-3xl bg-zinc-200/70 dark:bg-zinc-800/70" />
      <div className="grid gap-6 md:grid-cols-2">
        <div className="h-56 animate-pulse rounded-2xl bg-zinc-200/70 dark:bg-zinc-800/70" />
        <div className="h-56 animate-pulse rounded-2xl bg-zinc-200/70 dark:bg-zinc-800/70" />
      </div>
    </div>
  );
}
