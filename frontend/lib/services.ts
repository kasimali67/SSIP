import { CHECKLISTS } from "@/lib/checklists";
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
    demoFee: 50,
    fields: [
      { key: "fullName", labelKey: "field.fullName", source: "ocr", required: true },
      { key: "dob", labelKey: "field.dob", source: "ocr", required: true },
      { key: "relativeName", labelKey: "field.relativeName", source: "manual", required: true },
      { key: "address", labelKey: "field.address", source: "manual", required: true },
    ],
  },
];

/**
 * "N documents needed" on the service cards: the required items of the service's checklist,
 * which comes from the official pages (lib/checklists.ts), so the count cannot drift.
 */
export function documentsNeeded(id: ServiceId): number {
  return CHECKLISTS[id].required.length;
}

export function getService(id: string): Service | undefined {
  return SERVICES.find((service) => service.id === id);
}
