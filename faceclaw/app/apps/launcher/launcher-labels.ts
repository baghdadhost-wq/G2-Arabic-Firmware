import { type SettingsLanguage } from "../../ui/dashboard/settings-labels";
/** Built-in app IDs only; user folders and installed app names are unchanged. */
const labels: Readonly<Record<string,string>> = Object.freeze({
  "ai-chat":"المساعد", "timer":"المؤقت", "calculator":"الحاسبة", "terminal":"الطرفية",
  "t3code":"البرمجة", "files":"الملفات", "music":"الموسيقى", "nightscout":"Nightscout",
  "health":"الصحة", "transcribe":"تحويل الكلام", "translate":"الترجمة",
  "teleprompter":"الملقن", "microphones":"الميكروفونات", "notifications":"الإشعارات",
  "calendar":"التقويم", "weather":"الطقس", "navigate":"الملاحة", "compass":"البوصلة",
  "roam":"التجوال", "blocks":"المكعبات", "minesweeper":"كاسحة الألغام",
  "freecell":"الورق", "pinball":"الكرة", "flappy":"الطائر",
  "developer":"المطور", "evenhub":"EvenHub", "glanceboard":"نظرة سريعة", "settings":"الإعدادات"
});
export function launcherDisplayLabel(id:string, original:string, font:object, language:SettingsLanguage):string {
  if(language !== "ar" || !("path" in font) || typeof font.path!=="string" ||
      !font.path.endsWith("/Amiri-Regular.ttf")) return original;
  return Object.prototype.hasOwnProperty.call(labels,id) ? labels[id]! : original;
}
