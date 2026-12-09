export type ServiceFieldSource = "ocr" | "manual";

export interface ServiceField {
  key: string;
  label: string;
  source: ServiceFieldSource;
  required: boolean;
  inputMode?: "text" | "numeric";
}

export interface Service {
  id: string;
  name: string;
  department: string;
  summary: string;
  demoFee: number;
  fields: ServiceField[];
}

export const SERVICES: Service[] = [
  {
    id: "pan-apply",
    name: "New PAN Card",
    department: "Income Tax Department",
    summary: "Apply for a new Permanent Account Number.",
    demoFee: 50,
    fields: [
      { key: "fullName", label: "Full name", source: "ocr", required: true },
      { key: "fatherName", label: "Father's name", source: "manual", required: true },
      { key: "dob", label: "Date of birth", source: "ocr", required: true },
      { key: "mobile", label: "Mobile number", source: "manual", required: true, inputMode: "numeric" },
      { key: "address", label: "Address", source: "manual", required: true },
    ],
  },
  {
    id: "aadhaar-update",
    name: "Aadhaar Details Update",
    department: "Unique Identification Authority of India",
    summary: "Update address or identity details in Aadhaar.",
    demoFee: 50,
    fields: [
      { key: "fullName", label: "Full name", source: "ocr", required: true },
      { key: "dob", label: "Date of birth", source: "ocr", required: true },
      { key: "address", label: "Address", source: "manual", required: true },
      { key: "mobile", label: "Mobile number", source: "manual", required: true, inputMode: "numeric" },
    ],
  },
  {
    id: "ration-card",
    name: "Ration Card Update",
    department: "Food and Civil Supplies Department",
    summary: "Apply for or update a household ration card.",
    demoFee: 50,
    fields: [
      { key: "fullName", label: "Head of family name", source: "ocr", required: true },
      { key: "familyMembers", label: "Number of family members", source: "manual", required: true, inputMode: "numeric" },
      { key: "address", label: "Address", source: "manual", required: true },
      { key: "mobile", label: "Mobile number", source: "manual", required: true, inputMode: "numeric" },
    ],
  },
  {
    id: "voter-id",
    name: "Voter ID Registration",
    department: "Election Commission of India",
    summary: "Register as a new voter.",
    demoFee: 50,
    fields: [
      { key: "fullName", label: "Full name", source: "ocr", required: true },
      { key: "dob", label: "Date of birth", source: "ocr", required: true },
      { key: "relativeName", label: "Relative's name", source: "manual", required: true },
      { key: "address", label: "Address", source: "manual", required: true },
    ],
  },
];

export function getService(id: string): Service | undefined {
  return SERVICES.find((service) => service.id === id);
}
