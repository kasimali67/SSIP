import { ChatInterface } from "@/components/chat/ChatInterface";
import { GlassCard } from "@/components/enigma/GlassCard";
import { TelemetryBar } from "@/components/enigma/TelemetryBar";

export default function Home() {
  return (
    <div className="min-h-screen bg-[var(--ed-obsidian)] text-[var(--ed-text)]">
      <TelemetryBar />

      <main className="mx-auto max-w-7xl px-4 py-8">
        <section className="mb-8 text-center">
          <h1 className="text-3xl font-bold tracking-tight">
            EnigmaDoc AI Command Centre
          </h1>
          <p className="mt-2 text-[var(--ed-text-dim)]">
            Document ingestion, multilingual assistance, and execution state for
            the Stage 1 demo sandbox.
          </p>
        </section>

        <div className="grid gap-6 lg:grid-cols-3">
          <GlassCard title="Document Ingestion">
            <p className="text-sm text-[var(--ed-text-dim)]">
              Drag-and-drop documents for OCR extraction, field verification,
              and DigiLocker cross-check.
            </p>
            <ul className="mt-4 space-y-2 text-sm text-[var(--ed-text-dim)]">
              <li>· In-memory OCR preprocessing</li>
              <li>· Confidence-scored editable fields</li>
              <li>· Last-4 ID masking</li>
            </ul>
          </GlassCard>

          <div className="flex flex-col gap-3">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-[var(--ed-text-dim)]">
              Assistant
            </h2>
            <ChatInterface />
          </div>

          <GlassCard title="Execution State">
            <p className="text-sm text-[var(--ed-text-dim)]">
              Latest automation worker status and portal bridge telemetry.
            </p>
            <div className="mt-4 space-y-2 font-mono text-xs text-[var(--ed-text-dim)]">
              <div className="rounded-lg border border-[var(--ed-border)] p-3">
                <span className="text-[var(--ed-emerald)]">●</span> worker:
                awaiting_human
              </div>
              <div className="rounded-lg border border-[var(--ed-border)] p-3">
                <span className="text-[var(--ed-emerald)]">●</span> portal:
                /mock-uidai.html
              </div>
            </div>
          </GlassCard>
        </div>
      </main>
    </div>
  );
}
