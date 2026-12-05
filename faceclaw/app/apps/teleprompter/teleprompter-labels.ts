import { type SettingsLanguage } from "../../ui/dashboard/settings-labels";
/** Only fixed interface strings, never script content, names or recognizer text. */
const labels:Readonly<Record<string,string>>=Object.freeze({
  "Teleprompter":"الملقن", "Browse for a script...":"استعراض نص...",
  "Clear recent scripts":"مسح النصوص الأخيرة", "Pick a text file (.txt, .md)":"اختر ملف نص (.txt, .md)",
  "Could not read":"تعذرت قراءة", "Pause voice tracking":"إيقاف التتبع الصوتي مؤقتا",
  "Resume voice tracking":"استئناف التتبع الصوتي", "Restart from the top":"البدء من الأعلى",
  "Listening":"استماع", "Paused":"متوقف مؤقتا",
  "Scroll lines":"عدد أسطر التقليب", "Reading anchor":"موضع القراءة",
  "top":"أعلى", "third":"الثلث الأول", "middle":"الوسط"
});
export function teleprompterLabel(key:string,font:object,language:SettingsLanguage):string {
  if(language!=="ar"||!("path" in font)||typeof font.path!=="string"||!font.path.endsWith("/Amiri-Regular.ttf")) return key;
  return Object.prototype.hasOwnProperty.call(labels,key)?labels[key]!:key;
}
