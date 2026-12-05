/** Display-only first localization stage. Keep section keys, callbacks,
 * deep links, and stored values in their original stable form.
 * Language is stored independently; Arabic rendering requires the Amiri face
 * until a fallback font path has been physically qualified.
 */
export type SettingsLanguage = "ar" | "en";
export const SETTINGS_LANGUAGE_KEY = "display.interfaceLanguage";
export function normalizeSettingsLanguage(value: string): SettingsLanguage {
  return value === "en" ? "en" : "ar";
}

const ARABIC_LABELS: Readonly<Record<string, string>> = Object.freeze({
  "Interface language": "لغة الواجهة",
  "Brightness": "السطوع",
  "Auto minimum": "الحد الأدنى",
  "Auto maximum": "الحد الأعلى",
  "Auto light curve": "منحنى السطوع",
  "Screen timeout": "مهلة الشاشة",
  "Enable lock screen": "قفل الشاشة",
  "Wake into last app": "استئناف آخر تطبيق",
  "Display mode": "وضع العرض",
  "App switcher position": "موضع مبدل التطبيقات",
  "Depth": "العمق",
  "Status bar position": "موضع شريط الحالة",
  "Status bar visibility": "ظهور شريط الحالة",
  "Border": "الحدود",
  "Time format": "تنسيق الوقت",
  "Temperature unit": "وحدة الحرارة",
  "Distance unit": "وحدة المسافة",
  "Display new notifications": "عرض الإشعارات الجديدة",
  "Transcription Provider": "مزود تحويل الكلام",
  "Rotation": "التدوير",
  "Preview color": "لون المعاينة",
  "Preview scaling": "تحجيم المعاينة",
  "Touch mirror": "محاكاة اللمس",
  "Phone input style": "أسلوب إدخال الهاتف",
  "Watch remote control": "التحكم بالساعة",
  "Watch can unlock glasses": "فتح النظارة بالساعة",
  "Vibrate on input": "الاهتزاز عند الإدخال",
  "Sound effects": "المؤثرات الصوتية",
  "Mirror assistant to watch": "عرض المساعد على الساعة",
  "Faceclaw statistics": "إحصاءات Faceclaw",
  "Suspend EvenHub when screen off": "إيقاف EvenHub عند إطفاء الشاشة",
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

export function settingsDisplayLabel(key: string, font: object, language: SettingsLanguage = "ar"): string {
  if (language === "en" || !("path" in font) || typeof font.path !== "string" ||
      !font.path.endsWith("/Amiri-Regular.ttf")) return key;
  return Object.prototype.hasOwnProperty.call(ARABIC_LABELS, key) ? ARABIC_LABELS[key]! : key;
}

/** Known enum presentation values only; never translate an arbitrary user string. */
const ARABIC_VALUES: Readonly<Record<string,string>> = Object.freeze({
  "Auto": "تلقائي",
  "Never": "أبدا",
  "Off": "إيقاف",
  "Until dismissed": "حتى الإغلاق",
  "5s": "5 ث",
  "15s": "15 ث",
  "30s": "30 ث",
  "1m": "1 د",
  "1min": "1 د",
  "3m": "3 د",
  "12-hour": "12 ساعة",
  "24-hour": "24 ساعة",
  "Celsius": "مئوية",
  "Fahrenheit": "فهرنهايت",
  "Kilometers": "كيلومتر",
  "Miles": "ميل",
  "Left": "يسار",
  "Right": "يمين",
  "Top": "أعلى",
  "Bottom": "أسفل",
  "Popup": "نافذة منبثقة",
  "With app switcher": "مع مبدل التطبيقات",
  "In app switcher": "في مبدل التطبيقات",
  "Always": "دائما",
  "All around": "حول النافذة",
  "Status line": "خط الحالة",
  "None": "بلا",
  "Band · Top": "شريط أعلى",
  "Band · High": "شريط مرتفع",
  "Band · Middle": "شريط وسط",
  "Band · Low": "شريط منخفض",
  "Band · Bottom": "شريط أسفل",
  "Tall": "عرض طويل",
  "Full Screen": "ملء الشاشة",
  "Auto-Rotate": "تدوير تلقائي",
  "Always Portrait": "عمودي دائما",
  "Always Landscape": "أفقي دائما",
  "Green": "أخضر",
  "White": "أبيض",
  "Raw": "خام",
  "Scaled": "محجم",
  "Ring": "الخاتم",
  "Icon": "أيقونة",
  "Percentage": "نسبة مئوية",
  "Stacked": "مكدس",
  "Stacked percentage": "نسبة مكدسة",
  "Dense": "مكثف"
});
export function settingsDisplayValue(value: string, font: object, language: SettingsLanguage): string {
  if (language === "en" || !("path" in font) || typeof font.path !== "string" || !font.path.endsWith("/Amiri-Regular.ttf")) return value;
  return Object.prototype.hasOwnProperty.call(ARABIC_VALUES,value) ? ARABIC_VALUES[value]! : settingsDisplayLabel(value,font,language);
}
