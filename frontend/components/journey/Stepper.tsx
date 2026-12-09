import { Check } from "lucide-react";

const STEPS = ["Service", "Details", "Payment", "Processing", "Receipt"];

export function Stepper({ current }: { current: number }) {
  return (
    <ol className="flex items-center gap-2">
      {STEPS.map((label, index) => {
        const step = index + 1;
        const done = step < current;
        const active = step === current;
        return (
          <li key={label} className="flex flex-1 items-center gap-2">
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${
                active || done
                  ? "bg-blue-600 text-white"
                  : "bg-slate-200 text-slate-500"
              }`}
            >
              {done ? <Check className="h-4 w-4" /> : step}
            </span>
            <span
              className={`hidden text-sm sm:block ${
                active ? "font-semibold text-slate-900" : "text-slate-500"
              }`}
            >
              {label}
            </span>
            {index < STEPS.length - 1 ? (
              <span className="h-px flex-1 bg-slate-200" />
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
