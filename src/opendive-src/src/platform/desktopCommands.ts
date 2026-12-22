import { createConnection } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";

const pages = new Map([
  ["wifi", "wi-fi|wifi|kablosuz ağ|kablosuz internet|wireless"],
  ["network", "internet|ağ|ağ ve internet|network"],
  ["bluetooth", "bluetooth"], ["printers", "windows yazıcı|windows printers"],
  ["display", "windows ekran|windows display"], ["sound", "windows ses|windows sound"],
  ["microphone", "windows mikrofon|windows microphone"],
]);
export const hardwareSocket = join(homedir(), ".cache/accessimind-os/hardware.sock");
export function hardwarePage(target: string) {
  return [...pages.keys()].find(key => target === "windows-" + key);
}
export function requestHardware(page: string, socketPath = hardwareSocket): Promise<void> {
  const tr = /^tr/i.test(process.env.LC_ALL || process.env.LC_MESSAGES || process.env.LANG || "");
  if (!pages.has(page)) throw new Error(tr ? "Ayar sayfası desteklenmiyor" : "Unsupported settings page");
  return new Promise((resolve, reject) => {
    const socket = createConnection(socketPath);
    let reply = "";
    const finish = (error?: string) => {
      socket.destroy();
      if (error) reject(new Error(error)); else resolve();
    };
    socket.setTimeout(63000, () => finish((tr ? "Windows yanıt vermedi" : "Windows timed out")));
    socket.on("error", () => finish((tr ? "Windows paneline erişilemiyor" : "Panel unavailable")));
    socket.on("connect", () => socket.write(page + "\n"));
    socket.on("data", chunk => {
      reply += chunk.toString();
      if (reply.length > 32) finish(tr ? "Geçersiz yanıt" : "Invalid response");
      else if (reply.includes("\n")) {
        if (reply.trim() === "ok") finish();
        else finish(reply.trim() === "denied" ? (tr ? "Windows onayı reddedildi" : "Denied") : (tr ? "Windows ayarları açılamadı" : "Settings unavailable"));
      }
    });
    socket.on("end", () => finish((tr ? "Windows bağlantısı kapandı" : "Disconnected")));
  });
}
const aliases = new Set(("ayarlar|sistem ayarları|denetim merkezi|kontrol merkezi|erişilebilirlik ayarları|ses ayarları|mikrofon ayarları|klavye ayarları|klavye kısayolları|ekran ayarları|fare ayarları|görünüm ayarları|terminal|uçbirim|dosyalar|dosya yöneticisi|dosya gezgini|chrome|tarayıcı|web tarayıcısı|firefox|not defteri|metin düzenleyici|libre office|libreoffice|ofis|writer|kelime işlemci|calc|hesap tablosu|impress|sunum|mağaza|uygulama mağazası|uygulama marketi|dil ayarları").split("|"));
const normalize = (s: string) => s.trim().replace(/[‑–]/g,"-").replace(/İ/g,"i").toLowerCase().replace(/\s+/g," ").replace(/[.!]$/,"");
const launch = (target:string) => ({op:"launch_app",target} as const);
function settings(target:string, host:boolean) {
  if (/^(?:ayarlar|sistem ayarları|işletim sistemi ayarları|denetim masası|system settings|settings)$/.test(target)) return "matecc";
  if (!host) {
    if (/^(?:windows-(wifi|network)|(?:wi-fi|wifi|ağ|kablosuz ağ|kablosuz internet|internet|ağ ve internet|wireless|network) (?:ayarları|settings)|gnome-control-center (?:network|wifi)|nm-connection-editor)$/.test(target)) return "nm-connection-editor";
    if (/^(?:bluetooth (?:settings|ayarları)|windows-bluetooth)$/.test(target)) return "blueman-manager";
    if (/^(?:yazıcı ayarları|yazıcılar|printers|printer settings)$/.test(target)) return "system-config-printer";
    if (/^(?:sürücüler|donanım ve sürücüler|donanım raporu|drivers|hardware report)$/.test(target)) return "accessimind-hardware";
    return;
  }
  for (const [key,terms] of pages)
    if (new RegExp("^(?:" + terms + ") (?:ayarları(?:nı|na)?|settings)$").test(target)) return "windows-" + key;
}
export function desktopCommand(text:string, catalog?: () => {name:string;id:string}[], hasHost = true) {
  const phrase = normalize(text);
  if (!hasHost && /^(?:sürücüleri göster|show drivers)$/.test(phrase)) return launch("accessimind-hardware");
  if (/^(?:ayarlar|sistem ayarları|işletim sistemi ayarları|settings|system settings)$/.test(phrase)) return launch("matecc");
  if (/^(?:uygulamaları listele|sistem araçları|list apps|list applications)$/.test(phrase)) return {op:"list_apps"} as const;
  if (/^(?:pencereleri listele|açık pencereleri göster|list windows)$/.test(phrase)) return {op:"list_windows"} as const;
  if (/^(?:sistem ayarlarını listele|ayarları listele|list settings)$/.test(phrase))
    return {op:"get_setting",schema:"org.mate",key:"list-schemas"} as const;
  const match = /^(?:open |launch )(.+)$|^(.+) (?:aç|başlat|git)$/.exec(phrase);
  if (!match) return null;
  const target = (match[1] || match[2])
    .replace(/^terminali$/,"terminal").replace(/^(tarayıcı|mağaza)yı$/,"$1")
    .replace(/^(kontrol merkezi|denetim merkezi|dosya yöneticisi|uygulama mağazası|metin düzenleyici|not defteri)n[iı]$/,"$1").replace(/['’]y?[iıuü]$/,"").replace(/ayarları(?:nı|na)$/,"ayarları").replace(/^(ayarlar|dosyalar)ı$/,"$1");
  const host = settings(target, hasHost);
  if (host) return launch(host);
  if (target === "settings" || target === "system settings") return launch("matecc");
  if (aliases.has(target)) return launch(target);
  const hits = catalog?.().filter(a => normalize(a.name) === target || normalize(a.id) === target);
  return hits?.length === 1 ? launch(hits[0].id) : null;
}
export function mateCall(args: Record<string,unknown>, host:boolean) {
  const name = args.op === "launch_app" ? args.target : args.op === "run_command" ? args.command : null;
  if (typeof name !== "string") return args;
  const page = settings(normalize(name), host);
  if (page) return launch(page);
  if (host) {
    if (name === "gnome-control-center wifi") return launch("windows-wifi");
    if (["nm-connection-editor","nmtui","gnome-control-center network"].includes(name)) return launch("windows-network");
  }
  if (["mate-control-center","gnome-control-center"].includes(name)) return launch("matecc");
  return args;
}
