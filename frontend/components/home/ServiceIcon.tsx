import { IdCard, MapPin, Vote, Wheat, type LucideIcon } from "lucide-react";

import type { ServiceIcon } from "@/lib/services";

export const SERVICE_ICONS: Record<ServiceIcon, LucideIcon> = {
  "id-card": IdCard,
  "map-pin": MapPin,
  wheat: Wheat,
  vote: Vote,
};
