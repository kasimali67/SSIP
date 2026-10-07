"use client";

import { useRouter } from "next/navigation";
import { CircleCheck } from "lucide-react";

import { Stepper } from "@/components/journey/Stepper";
import { Button } from "@/components/ui/button";
import { getApplication } from "@/lib/applicationStore";
import { getService } from "@/lib/services";

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-sm">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium">{value}</span>
    </div>
  );
}

export default function ReceiptPage() {
  const router = useRouter();
  const application = getApplication();
  const service = getService(application.serviceId);
  const applicantName = application.fields.fullName ?? "Applicant";

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <Stepper current={5} />

      <div className="mt-8 rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <CircleCheck className="h-8 w-8 text-green-600" />
          <h1 className="text-xl font-semibold">Payment Successful (Demo)</h1>
        </div>

        <div className="mt-6 space-y-3 rounded-lg bg-slate-50 p-4">
          <Row label="Reference ID" value={application.refId ?? "—"} />
          <Row label="Citizen Name" value={applicantName} />
          <Row
            label="Service Requested"
            value={service?.name ?? application.serviceId}
          />
          <Row label="Amount Paid" value="₹50" />
        </div>

        <p className="mt-6 text-sm text-slate-500">
          Demo acknowledgement — not a government document.
        </p>

        <div className="mt-4 flex gap-3">
          <Button onClick={() => window.print()}>Print / Save PDF</Button>
          <Button variant="outline" onClick={() => router.push("/")}>
            Return to Home
          </Button>
        </div>
      </div>
    </main>
  );
}
