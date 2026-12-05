/** Arabic edition UI text policy. Explicit visual-order callers remain unchanged. */
import { shapeArabic, toVisualOrder, stripDirectionMarks } from "./rtl-text";

export const ARABIC_UI_FONT = "Amiri-Regular.ttf";
const ARABIC_LETTERS = /[\u0621-\u063a\u0641-\u064a\u0671\u067e\u0686\u0698\u06a9\u06af\u06c0\u06cc]/;
const PRESENTATION_FORMS = /[\ufb50-\ufdff\ufe70-\ufefc]/;

/** Distinguish logical Arabic from pre-shaped visual runs. */
export function isLogicalArabicLine(line: string): boolean {
  return ARABIC_LETTERS.test(line) && !PRESENTATION_FORMS.test(line);
}

/** Only ordinary logical Arabic lines. Existing EvenHub/teleprompter paths
 * may already provide shaped visual order; never reverse those a second time.
 * Mixed raw/presentation-form input is left alone rather than guessing.
 */
export function prepareArabicUiText(text: string): string {
  return text.split("\n").map(line =>
    isLogicalArabicLine(line)
      ? stripDirectionMarks(toVisualOrder(shapeArabic(line)))
      : line
  ).join("\n");
}

/** Probe actual native metrics, never assume a point size equals line height. */
export function chooseArabicUiSize(preferred: number, allowed: (size: number) => boolean): number | null {
  for (let size = Math.min(16, Math.floor(preferred)); size >= 8; size--) {
    if (allowed(size)) return size;
  }
  return null;
}
