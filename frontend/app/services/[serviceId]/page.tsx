"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";

import { ChatInterface } from "@/components/chat/ChatInterface";
import { Stepper } from "@/components/journey/Stepper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { saveApplication, type ApplicationState } from "@/lib/applicationStore";
import { getService } from "@/lib/services";

export default function ServiceDetailsPage() {
  const params = useParams<{ serviceId: string }>();
  const router = useRouter();
  const service = getService(params.serviceId);
  const [fields, setFields] = useState<Record<string, string>>({});

  if (!service) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-8">
        <p>Service not found.</p>
      </main>
    );
  }

  const updateField = (key: string, value: string) => {
    setFields((current) => ({ ...current, [key]: value }));
  };

  const proceedToPayment = () => {
    const application: ApplicationState = {
      serviceId: service.id,
      fields,
      step: 3,
      paymentStatus: "pending",
      workerStatus: "idle",
      refId: null,
    };
    saveApplication(application);
    router.push(`/services/${service.id}/payment`);
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <header className="border-b border-[#E2E8F0] bg-white px-4 py-4">
        <div className="mx-auto max-w-6xl">
          <h1 className="text-xl font-bold">{service.name}</h1>
          <div className="mt-3">
            <Stepper current={2} />
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl gap-6 px-4 py-6 lg:grid-cols-2">
        <section>
          <h2 className="mb-3 font-semibold">Assistant</h2>
          <ChatInterface />
        </section>

        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <h2 className="mb-3 font-semibold">Your details</h2>

          <div className="mb-4 rounded-xl border-2 border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
            Document upload (OCR) — demo drop zone
          </div>

          <div className="space-y-3">
            {service.fields.map((field) => (
              <div key={field.key} className="space-y-1">
                <Label htmlFor={field.key}>
                  {field.label}
                  {field.required ? <span className="text-red-500"> *</span> : null}
                </Label>
                <Input
                  id={field.key}
                  value={fields[field.key] ?? ""}
                  inputMode={field.inputMode}
                  onChange={(event) => updateField(field.key, event.target.value)}
                />
              </div>
            ))}
          </div>

          <Button className="mt-4 w-full" onClick={proceedToPayment}>
            Proceed to Payment
          </Button>
        </section>
      </main>
    </div>
  );
}
