import { STORAGE_PREFIX as CHECKLIST_PREFIX } from "@/lib/checklists";
import { LANGUAGE_STORAGE_KEY } from "@/lib/LanguageContext";
import { TEXT_SIZE_STORAGE_KEY } from "@/lib/textSize";
import { TRACKER_KEY } from "@/lib/tracker";

/**
 * "Reset demo" (demo profile only): forget everything this app stored in the browser
 * (language, text size, checklist ticks, the application in progress, read document
 * fields) and reload the home page, so the next run starts at the language picker.
 */
export function resetDemo(): void {
  try {
    window.sessionStorage.clear(); // tab-scoped: only this app's application and verification data
    const keys = Array.from({ length: window.localStorage.length }, (_, index) => window.localStorage.key(index));
    for (const key of keys) {
      if (
        key &&
        (key === LANGUAGE_STORAGE_KEY || key === TEXT_SIZE_STORAGE_KEY || key === TRACKER_KEY || key.startsWith(CHECKLIST_PREFIX))
      ) {
        window.localStorage.removeItem(key);
      }
    }
  } catch {
    /* storage unavailable: the reload below still resets in-memory state */
  }
  window.location.assign("/");
}
