import { ArrowLeft, BookOpenCheck, Check, FileText, FlaskConical, Languages, ListChecks, Mic, SendHorizontal, Volume2 } from "lucide-react";

/**
 * Static picture of the chat answer screen (Gujarati, specimen content) for the
 * desktop hero. Decorative: aria-hidden + inert; the caption below it says it is an example.
 * TODO native review: Gujarati UI strings copied from the approved mockup (docs/design/mockup.html).
 * The example answer follows the official "new ration card" page (Ahmedabad Collectorate) in
 * backend/data/kb/ration-card/, so the picture shows an answer the app can really give.
 */
export function HeroPhone() {
  return (
    <div className="phone-frame" aria-hidden inert>
      <div lang="gu" className="flex h-[760px] flex-col text-ink">
        <div className="flex h-11 items-center justify-between px-7 pt-1 text-[0.9375rem] font-bold">
          <span lang="en">9:41</span>
          <span className="flex gap-1.5">
            <span className="block h-2.5 w-4 rounded-sm bg-ink" />
            <span className="block h-2.5 w-6 rounded-sm border-2 border-ink" />
          </span>
        </div>
        <div className="flex items-center gap-2 border-y border-accent-line bg-accent-soft px-4 py-2 text-caption font-medium">
          <FlaskConical className="size-5 shrink-0 text-accent-ink" />
          <span>ડેમો · સરકારી વેબસાઇટ નથી · કોઈ પૈસા લેવાતા નથી</span>
        </div>
        <div className="flex min-h-16 items-center gap-2 border-b border-line bg-surface px-4 py-2">
          <span className="grid size-12 place-items-center rounded-tile">
            <ArrowLeft className="size-6" />
          </span>
          <div className="mr-auto leading-tight">
            <p className="text-[1.0625rem] font-bold">પ્રશ્ન પૂછો</p>
            <p className="text-caption font-medium text-muted">જવાબ ફક્ત સત્તાવાર નિયમોમાંથી</p>
          </div>
          <span className="inline-flex h-12 items-center gap-1.5 rounded-full border border-primary-line bg-primary-soft pl-2.5 pr-3 text-small font-bold text-primary">
            <Languages className="size-5" />
            ગુજ
          </span>
        </div>

        <div className="relative flex-1 overflow-hidden">
          <div className="flex flex-col gap-4 px-4 pb-28 pt-6">
            <p className="ml-12 rounded-[20px_20px_6px_20px] bg-primary px-4 py-3 text-body text-white">
              નવું રેશન કાર્ડ મેળવવા કયા પુરાવા જોઈએ?
            </p>
            <div className="rounded-[6px_20px_20px_20px] border border-line bg-surface p-4 shadow-1">
              <p className="flex items-center gap-2 text-small font-bold text-primary">
                <BookOpenCheck className="size-5" />
                સત્તાવાર નિયમોમાંથી જવાબ
              </p>
              <p className="mt-2">આ પુરાવાઓની પ્રમાણિત નકલ જોઈએ:</p>
              <ul className="mt-2 grid gap-2">
                {[
                  ["રહેઠાણનો પુરાવો", "1"],
                  ["રદ કરાવેલ રેશનકાર્ડ અથવા નામ કમી કર્યાનું પ્રમાણપત્ર", "1"],
                  ["અગાઉ કાર્ડ ન હોય તો સોગંદનામું (નમુના ૮૨)", "1"],
                ].map(([text, ref]) => (
                  <li key={text} className="flex items-start gap-2.5">
                    <Check className="mt-1 size-5 shrink-0 text-primary" />
                    <span>
                      {text}
                      <sup className="ml-0.5 text-[0.75em] font-extrabold text-primary">{ref}</sup>
                    </span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-small text-muted">સ્ત્રોત</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {["નવું રેશન કાર્ડ (કલેક્ટર કચેરી, અમદાવાદ)"].map((label, index) => (
                  <span key={label} className="inline-flex min-h-12 items-center gap-1.5 rounded-full border border-primary-line bg-primary-soft px-3.5 text-caption font-semibold text-primary">
                    <b className="font-extrabold">{index + 1}</b>
                    <FileText className="size-4" />
                    {label}
                  </span>
                ))}
              </div>
              <div className="-mx-4 -mb-4 mt-4 flex gap-1 border-t border-line px-2 py-1 text-caption font-semibold text-muted">
                <span className="inline-flex min-h-12 items-center gap-1.5 px-2.5"><Volume2 className="size-5" />સાંભળો</span>
                <span className="ml-auto inline-flex min-h-12 items-center gap-1.5 px-2.5"><ListChecks className="size-5" />યાદી બનાવો</span>
              </div>
            </div>
          </div>
          <div className="absolute inset-x-0 bottom-0 flex items-center gap-2 border-t border-line bg-white/[.96] px-4 pb-7 pt-3">
            <span className="flex min-h-[52px] flex-1 items-center rounded-full border border-line-strong bg-bg px-4 text-[1.0625rem] text-muted">
              પ્રશ્ન લખો અથવા બોલો…
            </span>
            <span className="grid size-[52px] place-items-center rounded-full border border-primary-line bg-primary-soft text-primary">
              <Mic className="size-6" />
            </span>
            <span className="grid size-[52px] place-items-center rounded-full bg-primary text-white">
              <SendHorizontal className="size-6" />
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
