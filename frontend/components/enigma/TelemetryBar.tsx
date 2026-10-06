const PILLS = [
  "AI CORE: ONLINE",
  "PIPELINE: IN-MEMORY",
  "TARGET: DEMO SANDBOX",
];

export function TelemetryBar() {
  return (
    <header className="border-b border-[var(--ed-border)] bg-[var(--ed-panel)] px-4 py-3">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
        <span className="font-semibold tracking-tight text-[var(--ed-text)]">
          EnigmaDoc AI
        </span>
        <div className="flex flex-wrap gap-2">
          {PILLS.map((pill) => (
            <span
              key={pill}
              className="inline-flex items-center gap-2 rounded-full border border-[var(--ed-border)] px-3 py-1 font-mono text-xs text-[var(--ed-text-dim)]"
            >
              <span className="h-2 w-2 animate-pulse rounded-full bg-[var(--ed-emerald)]" />
              {pill}
            </span>
          ))}
        </div>
      </div>
    </header>
  );
}
