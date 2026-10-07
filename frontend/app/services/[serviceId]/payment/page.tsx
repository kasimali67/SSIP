"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";

import { Stepper } from "@/components/journey/Stepper";
import { Button } from "@/components/ui/button";
import { getApplication, saveApplication } from "@/lib/applicationStore";
import { getService } from "@/lib/services";

const METHODS = ["UPI", "Card", "Net Banking"];

export default function PaymentPage() {
  const params = useParams<{ serviceId: string }>();
  const router = useRouter();
  const service = getService(params.serviceId);
  const application = getApplication();
  const [method, setMethod] = useState<string>("UPI");
  const [paying, setPaying] = useState(false);

  if (!service) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-8">
        <p>Service not found.</p>
      </main>
    );
  }

  const serviceId = service.id;
  const applicantName = application.fields.fullName ?? "Applicant";

  const pay = () => {
    setPaying(true);
    window.setTimeout(() => {
      saveApplication({
        ...application,
        serviceId,
        paymentStatus: "paid",
        step: 4,
      });
      router.push(`/services/${serviceId}/processing`);
    }, 1500);
  };

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <Stepper current={3} />

      <div className="mt-8 rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
        <h1 className="text-xl font-semibold">Secure checkout · Test mode</h1>

        <div className="mt-4 space-y-2 rounded-lg bg-slate-50 p-4">
          <div className="flex justify-between text-sm">
            <span className="text-slate-500">Service</span>
            <span className="font-medium">{service.name}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-slate-500">Applicant</span>
            <span className="font-medium">{applicantName}</span>
          </div>
          <div className="flex justify-between text-sm font-semibold">
            <span>Demo Fee</span>
            <span>₹50</span>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-3">
          {METHODS.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setMethod(item)}
              className={`rounded-lg border p-3 text-sm font-medium ${
                method === item
                  ? "border-blue-600 bg-blue-50 text-blue-700"
                  : "border-slate-300 text-slate-600"
              }`}
            >
              {item}
            </button>
          ))}
        </div>

        <Button className="mt-4 w-full" onClick={pay} disabled={paying}>
          {paying ? "Processing…" : "Pay ₹50 (Demo)"}
        </Button>
      </div>
    </main>
  );
}
