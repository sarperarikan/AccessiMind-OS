import { execFile } from "node:child_process";
import { minimalChildEnv } from "../core/scrub";
import { MODIFIER_KEYSYMS, SPECIAL_KEYSYMS } from "./keys";

export function useX11(): boolean {
  return process.platform === "linux" && process.env.OPENDIVE_X11 === "1"
    && process.env.XDG_SESSION_TYPE === "x11" && !!process.env.DISPLAY;
}

function run(command: string, args: string[], input = "", timeout = 2500): Promise<string> {
  return new Promise((resolve, reject) => {
    const child = execFile(command, args, { timeout, env: minimalChildEnv() }, (err, out) => {
      if (err) reject(new Error(command.endsWith("zenity") ? "X11 session not authorized" : "X11 input failed"));
      else resolve(out.trim());
    });
    child.stdin?.on("error", () => reject(new Error("X11 input unavailable")));
    child.stdin?.end(input);
  });
}

const xd = "/usr/bin/xdotool";
const special = new Map<number,string>([
  [MODIFIER_KEYSYMS.ctrl,"Control_L"], [MODIFIER_KEYSYMS.alt,"Alt_L"],
  [MODIFIER_KEYSYMS.shift,"Shift_L"], [MODIFIER_KEYSYMS.super,"Super_L"],
  [SPECIAL_KEYSYMS.enter,"Return"], [0xff09,"Tab"], [0xff1b,"Escape"],
  [0xff08,"BackSpace"], [0xffff,"Delete"], [0xff63,"Insert"],
  [0xff50,"Home"], [0xff57,"End"], [0xff55,"Prior"], [0xff56,"Next"],
  [0xff52,"Up"], [0xff54,"Down"], [0xff51,"Left"], [0xff53,"Right"],
  [0xffe5,"Caps_Lock"], [0xff67,"Menu"], [0xff61,"Print"], [0xff13,"Pause"],
]);
export function xKey(sym: number): string {
  const name = special.get(sym);
  if (name) return name;
  if (sym >= 0xffbe && sym <= 0xffc9) return "F" + (sym - 0xffbd);
  if (sym >= 32 && sym <= 126) {
    const ch = String.fromCharCode(sym);
    if (/[A-Za-z0-9]/.test(ch)) return ch;
    return "U" + sym.toString(16).padStart(4, "0");
  }
  throw new Error("Unsupported X11 key");
}

export class X11Input {
  private closed = false;
  private held = new Set<number>();
  private constructor(readonly width: number, readonly height: number, private readonly enabled: boolean) {}

  static async open(enabled: boolean): Promise<X11Input> {
    const tr = (process.env.LC_ALL || process.env.LC_MESSAGES || process.env.LANG || "").startsWith("tr");
    const text = tr
      ? "OpenDive bu oturumda Linux ekranının tamamını görebilir ve görüntüleri seçili modele gönderebilir. " +
        (enabled ? "Fareyi ve klavyeyi de kontrol edebilir. " : "") + "Özel pencereleri kapatın. Ctrl+Shift+F10 paylaşımı durdurur. İzin verilsin mi?"
      : "OpenDive can see the entire Linux screen and send images to the selected model for this session. " +
        (enabled ? "It can also control the mouse and keyboard. " : "") + "Close private windows. Ctrl+Shift+F10 stops sharing. Allow access?";
    await run("/usr/bin/zenity", ["--question", "--default-cancel", "--title=OpenDive",
      "--text=" + text, "--ok-label=" + (tr ? "İzin ver" : "Allow"),
      "--cancel-label=" + (tr ? "Vazgeç" : "Cancel")], "", 120000);
    const [w,h] = (await run(xd, ["getdisplaygeometry"])).split(/\s+/).map(Number);
    if (!(w > 0 && h > 0)) throw new Error("Unknown X11 geometry");
    return new X11Input(w,h,enabled);
  }

  private async send(args: string[], input = "") {
    if (!this.enabled || this.closed) throw new Error("X11 control not authorized");
    await run(xd, args, input);
  }
  async move(x: number, y: number, relative = false) {
    await this.send([relative ? "mousemove_relative" : "mousemove", "--", String(Math.round(x)), String(Math.round(y))]);
  }
  async button(code: number, down: 0 | 1) {
    const button = [1,3,2][code - 272];
    if (!button) throw new Error("Unknown pointer button");
    if (down) this.held.add(button);
    await this.send([down ? "mousedown" : "mouseup", String(button)]);
    if (!down) this.held.delete(button);
  }
  async scroll(axis: 0 | 1, steps: number) {
    for (let i=0; i<Math.min(30,Math.abs(Math.trunc(steps))); i++) {
      await this.send(["click","--delay","5",String((axis ? 6 : 4) + Number(steps > 0))]);
    }
  }
  async key(symbols: number[]) {
    await this.send(["key", symbols.map(xKey).join("+")]);
  }
  async type(text: string) {
    await this.send(["type","--delay","4","--file","-"], text);
  }
  async close() {
    this.closed = true;
    for (const button of this.held) await run(xd, ["mouseup",String(button)]).catch(() => {});
    this.held.clear();
  }
}
