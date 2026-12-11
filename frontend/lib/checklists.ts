/**
 * Document checklists per service, taken item by item from the official public pages in
 * backend/data/kb/ (the same text the assistant answers from; fetched 2026-12-10/11).
 * Nothing here is invented: every item and every "accepts" example is in the cited page.
 * - Ration card: Ahmedabad Collectorate, "new ration card" (Gujarati page; the Gujarati
 *   wording below follows it).
 * - PAN: Income Tax e-Filing help, Instant e-PAN (prerequisites).
 * - Aadhaar update (address): UIDAI, update page + List IV of acceptable documents.
 * - Voter ID: ECI Form 6 guidelines and electoral-roll FAQ (Q41). The list of age and
 *   residence documents is printed in Form 6 itself, which is not in the knowledge base, so
 *   no examples are listed for those two items.
 *
 * Hindi text, and Gujarati/English text not copied from the page: TODO native review.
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

export interface ChecklistSource {
  title: string;
  url: string;
}

export interface Checklist {
  serviceId: ServiceId;
  /** Official pages the items come from (also in backend/data/kb/<service>/). */
  sources: ChecklistSource[];
  required: ChecklistItem[];
  optional: ChecklistItem[];
}

export const CHECKLISTS: Record<ServiceId, Checklist> = {
  "pan-apply": {
    serviceId: "pan-apply",
    sources: [
      {
        title: "Instant e-PAN (Income Tax e-Filing help)",
        url: "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/instant-e-pan",
      },
    ],
    required: [
      {
        id: "aadhaar",
        title: { en: "A valid Aadhaar number", hi: "मान्य आधार नंबर", gu: "માન્ય આધાર નંબર" },
        // The app's identity check is the Aadhaar sandbox record (document_type "aadhaar").
        fromIdentityPhoto: true,
      },
      {
        id: "mobile",
        title: {
          en: "A mobile number linked to that Aadhaar (for the OTP)",
          hi: "उसी आधार से जुड़ा मोबाइल नंबर (OTP के लिए)",
          gu: "એ જ આધાર સાથે જોડાયેલો મોબાઇલ નંબર (OTP માટે)",
        },
      },
      {
        id: "digilocker",
        title: {
          en: "A DigiLocker account (it can be created during the e-PAN steps)",
          hi: "डिजीलॉकर खाता (e-PAN के दौरान भी बनाया जा सकता है)",
          gu: "ડિજીલોકર ખાતું (e-PAN દરમિયાન પણ બનાવી શકાય)",
        },
      },
    ],
    optional: [],
  },
  "ration-card": {
    serviceId: "ration-card",
    sources: [{ title: "નવું રેશન કાર્ડ મેળવવા બાબત (Collectorate Ahmedabad)", url: "https://ahmedabad.gujarat.gov.in/new-ration-card" }],
    required: [
      {
        id: "residence",
        title: { en: "Proof of residence", hi: "निवास का प्रमाण", gu: "રહેઠાણનો પુરાવો" },
      },
      {
        id: "old-card-or-affidavit",
        title: {
          en: "Cancelled ration card or name-deletion certificate; if you never had a ration card, an affidavit (form 82)",
          hi: "रद्द कराया गया राशन कार्ड या नाम हटाने का प्रमाणपत्र; अगर पहले कभी राशन कार्ड नहीं था तो शपथपत्र (नमूना 82)",
          gu: "રદ કરાવેલ રેશનકાર્ડ અથવા નામ કમી કર્યાનું પ્રમાણપત્ર; અગાઉ કોઈ રેશન કાર્ડ ન હોય તો સોગંદનામું (નમુના ૮૨)",
        },
      },
    ],
    optional: [
      {
        id: "salary",
        title: {
          en: "Salary certificate from your employer (if you have a job)",
          hi: "नियोक्ता से वेतन प्रमाणपत्र (अगर आप नौकरी करते हैं)",
          gu: "નોકરી કરતા હોય તો સંસ્થાના પગારની વિગત સહિતનું પ્રમાણપત્ર",
        },
      },
      {
        id: "pan",
        title: { en: "PAN proof (if you pay income tax)", hi: "पैन का प्रमाण (अगर आप आयकर भरते हैं)", gu: "ઈન્કમટેક્ષ ભરતા હોય તો PAN નો પુરાવો" },
      },
      {
        id: "sales-tax",
        title: {
          en: "Sales tax number proof (if you pay sales tax)",
          hi: "बिक्री कर नंबर का प्रमाण (अगर आप बिक्री कर भरते हैं)",
          gu: "સેલ્સટેક્ષ ભરતા હોય તો સેલ્સટેક્ષ નંબરનો પુરાવો",
        },
      },
      {
        id: "landless-labourer",
        title: {
          en: "Certificate of being a landless farm labourer (if it applies)",
          hi: "भूमिहीन खेत मज़दूर होने का प्रमाणपत्र (अगर लागू हो)",
          gu: "જમીન વિહોણા ખેત મજુર હોય તો તે અંગેનો દાખલો",
        },
      },
      {
        id: "gas",
        title: {
          en: "Gas agency receipt (if you have a gas connection)",
          hi: "गैस एजेंसी की रसीद (अगर गैस कनेक्शन है)",
          gu: "ગેસ જોડાણ ધરાવતા હોય તો ગેસ એજન્સીની પહોંચ",
        },
      },
      {
        id: "other-state",
        title: {
          en: "Details of your earlier residence (if you lived in another state before)",
          hi: "पहले के निवास का विवरण (अगर आप पहले दूसरे राज्य में रहते थे)",
          gu: "બહારના રાજ્યમાં અગાઉ રહેતા હોય તો ત્યાંના રહેઠાણની વિગત",
        },
      },
    ],
  },
  "aadhaar-update": {
    serviceId: "aadhaar-update",
    sources: [
      { title: "Updating Data on Aadhaar (UIDAI)", url: "https://uidai.gov.in/en/updating-data-on-aadhaar" },
      {
        title: "List of Acceptable Documents for Enrolment and Update (UIDAI)",
        url: "https://uidai.gov.in/images/commdoc/List_of_Supporting_Document_for_Aadhaar_Enrolment_and_Update.pdf",
      },
    ],
    required: [
      {
        id: "address",
        title: {
          en: "Proof of address with your name and address",
          hi: "पते का प्रमाण, जिसमें आपका नाम और पता हो",
          gu: "સરનામાનો પુરાવો, જેમાં તમારું નામ અને સરનામું હોય",
        },
        accepts: {
          en: "Electricity, water, gas or phone bill (not older than 3 months), Property tax receipt (not older than 1 year), Rent or lease agreement, Indian passport, Ration card, Voter ID card, Bank or post office passbook",
          hi: "बिजली, पानी, गैस या फ़ोन बिल (3 महीने से पुराना नहीं), संपत्ति कर रसीद (1 साल से पुरानी नहीं), किराया या लीज़ अनुबंध, भारतीय पासपोर्ट, राशन कार्ड, मतदाता पहचान पत्र, बैंक या डाकघर पासबुक",
          gu: "વીજળી, પાણી, ગેસ કે ફોન બિલ (3 મહિનાથી જૂનું નહીં), મિલકત વેરાની પહોંચ (1 વર્ષથી જૂની નહીં), ભાડા કે લીઝ કરાર, ભારતીય પાસપોર્ટ, રેશન કાર્ડ, મતદાર ઓળખપત્ર, બેંક કે પોસ્ટ ઓફિસ પાસબુક",
        },
      },
    ],
    optional: [
      {
        id: "mobile",
        title: {
          en: "Mobile number registered with Aadhaar (only to update online)",
          hi: "आधार में दर्ज मोबाइल नंबर (सिर्फ़ ऑनलाइन अपडेट के लिए)",
          gu: "આધારમાં નોંધાયેલ મોબાઇલ નંબર (ફક્ત ઓનલાઇન અપડેટ માટે)",
        },
      },
    ],
  },
  "voter-id": {
    serviceId: "voter-id",
    sources: [
      { title: "Guidelines for filling Form 6 (ECI)", url: "https://voters.eci.gov.in/guidelines/Form-6_en.pdf" },
      { title: "Electoral roll FAQ (ECI)", url: "https://www.eci.gov.in/Documents/Final-ER-FAQ.pdf" },
    ],
    required: [
      {
        id: "photo",
        title: {
          en: "A recent passport-size colour photograph (4.5 × 3.5 cm, white background)",
          hi: "हाल की पासपोर्ट साइज़ रंगीन फ़ोटो (4.5 × 3.5 सेमी, सफ़ेद पृष्ठभूमि)",
          gu: "તાજેતરનો પાસપોર્ટ સાઇઝ રંગીન ફોટો (4.5 × 3.5 સેમી, સફેદ પૃષ્ઠભૂમિ)",
        },
      },
      {
        id: "age",
        title: {
          en: "Self-attested copy of an age proof listed in Form 6",
          hi: "फ़ॉर्म 6 में दिए गए किसी आयु प्रमाण की स्व-सत्यापित प्रति",
          gu: "ફોર્મ 6માં આપેલા કોઈ ઉંમરના પુરાવાની સ્વ-પ્રમાણિત નકલ",
        },
      },
      {
        id: "residence",
        title: {
          en: "Self-attested copy of a proof of residence listed in Form 6 (in your, your parents' or spouse's name)",
          hi: "फ़ॉर्म 6 में दिए गए किसी निवास प्रमाण की स्व-सत्यापित प्रति (आपके, माता-पिता या पति/पत्नी के नाम पर)",
          gu: "ફોર્મ 6માં આપેલા કોઈ રહેઠાણના પુરાવાની સ્વ-પ્રમાણિત નકલ (તમારા, માતા-પિતા કે પતિ/પત્નીના નામે)",
        },
      },
    ],
    optional: [
      {
        id: "aadhaar",
        title: {
          en: "Aadhaar number (asked for in Form 6; you can say you do not have one)",
          hi: "आधार नंबर (फ़ॉर्म 6 में पूछा जाता है; न हो तो यह लिख सकते हैं)",
          gu: "આધાર નંબર (ફોર્મ 6માં પૂછાય છે; ન હોય તો એમ લખી શકો)",
        },
      },
    ],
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
