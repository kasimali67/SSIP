/**
 * Document checklists per service, taken item by item from the procedure notes in
 * backend/data/checklists/*.md (the same files the assistant answers from). Nothing here is
 * invented: required items are the numbered lists, and the one optional item comes from
 * ration-card-renewal.md. These are still demo checklists; Phase 7 replaces them with
 * official public pages.
 *
 * Hindi and Gujarati text: TODO native review.
 */
import type { Lang } from "@/lib/i18n/dictionaries";
import type { ServiceId } from "@/lib/services";

export type LocalizedText = Record<Lang, string>;

export interface ChecklistItem {
  id: string;
  title: LocalizedText;
  /** Documents accepted for this item (any one of them). */
  accepts?: LocalizedText;
  /** Ticked automatically once an identity document was read and confirmed on /upload or in the chat. */
  fromIdentityPhoto?: boolean;
}

export interface Checklist {
  serviceId: ServiceId;
  /** Source file in backend/data/checklists/. */
  source: string;
  required: ChecklistItem[];
  optional: ChecklistItem[];
}

export const CHECKLISTS: Record<ServiceId, Checklist> = {
  "pan-apply": {
    serviceId: "pan-apply",
    source: "checklists/pan-apply.md",
    required: [
      {
        id: "identity",
        title: { en: "Proof of identity", hi: "पहचान का प्रमाण", gu: "ઓળખનો પુરાવો" },
        accepts: {
          en: "Aadhaar card, Voter ID, Passport, Driving licence",
          hi: "आधार कार्ड, मतदाता पहचान पत्र, पासपोर्ट, ड्राइविंग लाइसेंस",
          gu: "આધાર કાર્ડ, મતદાર ઓળખપત્ર, પાસપોર્ટ, ડ્રાઇવિંગ લાઇસન્સ",
        },
        fromIdentityPhoto: true,
      },
      {
        id: "address",
        title: { en: "Proof of address", hi: "पते का प्रमाण", gu: "સરનામાનો પુરાવો" },
        accepts: {
          en: "Electricity bill, Water bill, Bank statement (last 3 months), Aadhaar card",
          hi: "बिजली बिल, पानी बिल, बैंक स्टेटमेंट (पिछले 3 महीने), आधार कार्ड",
          gu: "વીજળી બિલ, પાણી બિલ, બેંક સ્ટેટમેન્ટ (છેલ્લા 3 મહિના), આધાર કાર્ડ",
        },
      },
      {
        id: "dob",
        title: { en: "Proof of date of birth", hi: "जन्म तिथि का प्रमाण", gu: "જન્મ તારીખનો પુરાવો" },
        accepts: {
          en: "Birth certificate, 10th marksheet, Aadhaar card",
          hi: "जन्म प्रमाण पत्र, 10वीं की मार्कशीट, आधार कार्ड",
          gu: "જન્મ પ્રમાણપત્ર, ધોરણ 10ની માર્કશીટ, આધાર કાર્ડ",
        },
      },
    ],
    optional: [],
  },
  "ration-card": {
    serviceId: "ration-card",
    source: "checklists/ration-card.md",
    required: [
      {
        id: "head-proof",
        // Both are needed (the source lists them together), so they are not an "any one of" list.
        title: {
          en: "Head of family: Aadhaar card and a passport-size photograph",
          hi: "परिवार के मुखिया का आधार कार्ड और पासपोर्ट साइज़ फ़ोटो",
          gu: "કુટુંબના વડાનું આધાર કાર્ડ અને પાસપોર્ટ સાઇઝ ફોટો",
        },
        fromIdentityPhoto: true,
      },
      {
        id: "address",
        title: { en: "Proof of address", hi: "पते का प्रमाण", gu: "સરનામાનો પુરાવો" },
        accepts: {
          en: "Electricity bill, Gas connection passbook, Tax receipt",
          hi: "बिजली बिल, गैस कनेक्शन पासबुक, कर रसीद",
          gu: "વીજળી બિલ, ગેસ કનેક્શન પાસબુક, વેરાની પાવતી",
        },
      },
      {
        id: "income",
        title: { en: "Proof of income", hi: "आय का प्रमाण", gu: "આવકનો પુરાવો" },
        accepts: {
          en: "Income certificate issued by the Mamlatdar",
          hi: "मामलतदार द्वारा जारी आय प्रमाण पत्र",
          gu: "મામલતદાર દ્વારા આપેલ આવકનો દાખલો",
        },
      },
      {
        id: "members",
        title: { en: "Aadhaar cards of all family members", hi: "परिवार के सभी सदस्यों के आधार कार्ड", gu: "કુટુંબના બધા સભ્યોના આધાર કાર્ડ" },
      },
    ],
    optional: [
      {
        id: "existing-card",
        title: {
          en: "Your existing ration card (only when renewing)",
          hi: "आपका मौजूदा राशन कार्ड (केवल नवीनीकरण के समय)",
          gu: "તમારું હાલનું રેશન કાર્ડ (ફક્ત રિન્યુઅલ વખતે)",
        },
      },
    ],
  },
  "aadhaar-update": {
    serviceId: "aadhaar-update",
    source: "checklists/aadhaar-update.md",
    required: [
      {
        id: "address",
        title: { en: "Proof of address", hi: "पते का प्रमाण", gu: "સરનામાનો પુરાવો" },
        accepts: {
          en: "Registered rent agreement, Utility bill (less than 3 months old), Bank passbook",
          hi: "पंजीकृत किराया अनुबंध, उपयोगिता बिल (3 महीने से कम पुराना), बैंक पासबुक",
          gu: "નોંધાયેલ ભાડા કરાર, યુટિલિટી બિલ (3 મહિનાથી ઓછું જૂનું), બેંક પાસબુક",
        },
      },
      {
        id: "identity",
        title: { en: "Proof of identity", hi: "पहचान का प्रमाण", gu: "ઓળખનો પુરાવો" },
        accepts: { en: "PAN card, Passport, Voter ID", hi: "पैन कार्ड, पासपोर्ट, मतदाता पहचान पत्र", gu: "પાન કાર્ડ, પાસપોર્ટ, મતદાર ઓળખપત્ર" },
        fromIdentityPhoto: true,
      },
    ],
    optional: [],
  },
  "voter-id": {
    serviceId: "voter-id",
    source: "checklists/voter-id.md",
    required: [
      {
        id: "age",
        title: { en: "Proof of age (18 or older)", hi: "आयु का प्रमाण (18 वर्ष या अधिक)", gu: "ઉંમરનો પુરાવો (18 કે તેથી વધુ)" },
        accepts: {
          en: "Birth certificate, 10th marksheet, PAN card",
          hi: "जन्म प्रमाण पत्र, 10वीं की मार्कशीट, पैन कार्ड",
          gu: "જન્મ પ્રમાણપત્ર, ધોરણ 10ની માર્કશીટ, પાન કાર્ડ",
        },
      },
      {
        id: "residence",
        title: { en: "Proof of residence", hi: "निवास का प्रमाण", gu: "રહેઠાણનો પુરાવો" },
        accepts: {
          en: "Utility bill, Indian passport, Bank passbook",
          hi: "उपयोगिता बिल, भारतीय पासपोर्ट, बैंक पासबुक",
          gu: "યુટિલિટી બિલ, ભારતીય પાસપોર્ટ, બેંક પાસબુક",
        },
      },
      {
        id: "photo",
        title: { en: "A recent passport-size colour photograph", hi: "हाल की पासपोर्ट साइज़ रंगीन फ़ोटो", gu: "તાજેતરનો પાસપોર્ટ સાઇઝ રંગીન ફોટો" },
      },
    ],
    optional: [],
  },
};

export const STORAGE_PREFIX = "enigmadoc.checklist.";

/** Ticks the person set by hand, kept on this device only. */
export function loadTicks(serviceId: ServiceId): string[] {
  try {
    const parsed: unknown = JSON.parse(window.localStorage.getItem(STORAGE_PREFIX + serviceId) ?? "[]");
    return Array.isArray(parsed) ? parsed.filter((item): item is string => typeof item === "string") : [];
  } catch {
    return [];
  }
}

export function saveTicks(serviceId: ServiceId, ticks: string[]): void {
  try {
    window.localStorage.setItem(STORAGE_PREFIX + serviceId, JSON.stringify(ticks));
  } catch {
    /* storage full or blocked: ticks just are not remembered */
  }
}

/** WhatsApp share link (wa.me/?text=) with the checklist in the chosen language. */
export function whatsappShareUrl(lines: string[]): string {
  return `https://wa.me/?text=${encodeURIComponent(lines.join("\n"))}`;
}
