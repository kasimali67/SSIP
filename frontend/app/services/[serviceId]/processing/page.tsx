"use client";

import { useEffect } from "react";
import { useParams, useRouter } from "next/navigation";

import { Stepper } from "@/components/journey/Stepper";
import { getApplication, saveApplication } from "@/lib/applicationStore";

function generateRefId(): string {
  const suffix = Math.random().toString(16).slice(2, 6).toUpperCase();
  return `DEMO-2026-${suffix}`;
}

export default function ProcessingPage() {
  const params = useParams<{ serviceId: string }>();
  const router = useRouter();

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const application = getApplication();
      saveApplication({
        ...application,
        serviceId: params.serviceId,
        refId: generateRefId(),
        step: 5,
        workerStatus: "complete",
      });
      router.push(`/services/${params.serviceId}/receipt`);
    }, 3000);

    return () => window.clearTimeout(timer);
  }, [params.serviceId, router]);

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <Stepper current={4} />
      <div className="mt-8 text-center">
        <p className="text-lg font-medium">
          Dispatching secure automation worker…
        </p>
        <p className="mt-2 text-sm text-slate-500">
          This usually takes a few seconds.
        </p>
      </div>
    </main>
  );
}
