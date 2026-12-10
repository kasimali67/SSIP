import type { TranslationKey } from "@/lib/i18n/dictionaries";

export type ServiceFieldSource = "ocr" | "manual";

export interface ServiceField {
  key: string;
  /** Translation key of the field label. */
  labelKey: TranslationKey;
  source: ServiceFieldSource;
  required: boolean;
  inputMode?: "text" | "numeric";
}

export type ServiceId = "pan-apply" | "aadhaar-update" | "ration-card" | "voter-id";
export type ServiceIcon = "id-card" | "map-pin" | "wheat" | "vote";

export interface Service {
  id: ServiceId;
  icon: ServiceIcon;
  /**
   * Documents a citizen needs, counted from the procedure checklists in
   * backend/data/checklists/ (PAN 3, Aadhaar update 2, ration card 4, voter ID 3).
   */
  documentsNeeded: number;
  /** Shown only as "Fee (demo, not charged)". No money is ever charged. */
  demoFee: number;
  fields: ServiceField[];
}

/** Name, short description and issuing authority come from the dictionaries: service.<id>.name|sub|authority. */
export const serviceKeys = (id: ServiceId) =>
  ({
    name: `service.${id}.name`,
    sub: `service.${id}.sub`,
    authority: `service.${id}.authority`,
  }) as const satisfies Record<string, TranslationKey>;

export const SERVICES: Service[] = [
  {
    id: "pan-apply",
    icon: "id-card",
    documentsNeeded: 3,
    demoFee: 50,
    fields: [
      { key: "fullName", labelKey: "field.fullName", source: "ocr", required: true },
      { key: "fatherName", labelKey: "field.fatherName", source: "manual", required: true },
      { key: "dob", labelKey: "field.dob", source: "ocr", required: true },
      { key: "mobile", labelKey: "field.mobile", source: "manual", required: true, inputMode: "numeric" },
      { key: "address", labelKey: "field.address", source: "manual", required: true },
    ],
  },
  {
    id: "ration-card",
    icon: "wheat",
    documentsNeeded: 4,
    demoFee: 50,
    fields: [
      { key: "fullName", labelKey: "field.headOfFamily", source: "ocr", required: true },
      { key: "familyMembers", labelKey: "field.familyMembers", source: "manual", required: true, inputMode: "numeric" },
      { key: "address", labelKey: "field.address", source: "manual", required: true },
      { key: "mobile", labelKey: "field.mobile", source: "manual", required: true, inputMode: "numeric" },
    ],
  },
  {
    id: "aadhaar-update",
    icon: "map-pin",
    documentsNeeded: 2,
    demoFee: 50,
    fields: [
      { key: "fullName", labelKey: "field.fullName", source: "ocr", required: true },
      { key: "dob", labelKey: "field.dob", source: "ocr", required: true },
      { key: "address", labelKey: "field.address", source: "manual", required: true },
      { key: "mobile", labelKey: "field.mobile", source: "manual", required: true, inputMode: "numeric" },
    ],
  },
  {
    id: "voter-id",
    icon: "vote",
    documentsNeeded: 3,
    demoFee: 50,
    fields: [
      { key: "fullName", labelKey: "field.fullName", source: "ocr", required: true },
      { key: "dob", labelKey: "field.dob", source: "ocr", required: true },
      { key: "relativeName", labelKey: "field.relativeName", source: "manual", required: true },
      { key: "address", labelKey: "field.address", source: "manual", required: true },
    ],
  },
];

export function getService(id: string): Service | undefined {
  return SERVICES.find((service) => service.id === id);
}
