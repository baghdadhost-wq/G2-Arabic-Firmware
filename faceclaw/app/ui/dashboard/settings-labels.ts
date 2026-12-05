/** Display-only first localization stage. Keep section keys, callbacks,
 * deep links, and stored values in their original stable form.
 * Arabic is enabled for the Arabic edition's actual Amiri UI font;
 * other faces retain the English labels until independent locale support.
 */
const ARABIC_LABELS: Readonly<Record<string, string>> = Object.freeze({
  "Display": "الشاشة",
  "Customization": "التخصيص",
  "Notifications": "الإشعارات",
  "Voice": "الصوت",
  "Assistant": "المساعد",
  "API Keys": "مفاتيح API",
  "Phone display": "شاشة الهاتف",
  "Watch": "الساعة",
  "Keyboard": "لوحة المفاتيح",
  "Developer": "المطور",
  "Privacy": "الخصوصية",
  "About": "حول",
  "Quit": "خروج",
  "Disconnect from glasses": "قطع اتصال النظارة",
  "Privacy policy": "سياسة الخصوصية",
  "License": "الترخيص",
  "Acknowledgements": "شكر وتقدير",
});

export function settingsDisplayLabel(key: string, font: object): string {
  if (!("path" in font) || typeof font.path !== "string" ||
      !font.path.endsWith("/Amiri-Regular.ttf")) return key;
  return Object.prototype.hasOwnProperty.call(ARABIC_LABELS, key) ? ARABIC_LABELS[key]! : key;
}
