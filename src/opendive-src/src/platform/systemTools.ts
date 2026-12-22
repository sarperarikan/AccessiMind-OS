/**
 * Real system backend for the live `system` tool: files, terminal commands,
 * gsettings, desktop windows/apps and clipboard. The core layer validates
 * paths/arguments and applies mode + confirmation gates before calling here.
 */
import { execFile, spawn } from "node:child_process";
import * as fs from "node:fs/promises";
import { accessSync, constants } from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { minimalChildEnv } from "../core/scrub";
import type {
  SystemBackend,
  SystemCommandResult,
  SystemDirEntry,
  SystemWindow,
} from "../core/systemTools";
import { listInstalledApps, spawnLaunch } from "./injector";

const MAX_READ_BYTES = 256 * 1024;
const MAX_LIST_ENTRIES = 400;
const MAX_SEARCH_RESULTS = 100;
const MAX_SEARCH_DEPTH = 8;
const MAX_SEARCH_VISITS = 6000;
const MAX_COMMAND_BUFFER = 512 * 1024;

function resolveUserPath(input: string): string {
  const home = os.homedir();
  const trimmed = input.trim();
  if (trimmed === "~") return home;
  if (trimmed.startsWith("~/")) return path.join(home, trimmed.slice(2));
  return path.isAbsolute(trimmed) ? path.normalize(trimmed) : path.resolve(home, trimmed);
}

interface HelperResult {
  stdout: string;
  stderr: string;
  code: number;
}

function runHelper(
  bin: string,
  args: string[],
  opts: { timeoutMs?: number; input?: string; clipboardOwner?: boolean; env?: Record<string, string | undefined> } = {},
): Promise<HelperResult> {
  return new Promise((resolve, reject) => {
    const child = spawn(bin, args, {
      // A clipboard owner forks and retains stdio until the next selection.
      // Do not let inherited pipes delay the child's close event.
      stdio: [opts.input !== undefined ? "pipe" : "ignore", opts.clipboardOwner ? "ignore" : "pipe", opts.clipboardOwner ? "ignore" : "pipe"],
      env: minimalChildEnv(process.env, opts.env),
    });
    let stdout = "";
    let stderr = "";
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      try {
        child.kill("SIGKILL");
      } catch {
        /* ignore */
      }
      settled = true;
      reject(new Error(`${bin} timed out`));
    }, Math.max(200, opts.timeoutMs ?? 6000));
    timer.unref?.();
    child.stdout?.setEncoding("utf8").on("data", (chunk: string) => {
      stdout = (stdout + chunk).slice(-MAX_COMMAND_BUFFER);
    });
    child.stderr?.setEncoding("utf8").on("data", (chunk: string) => {
      stderr = (stderr + chunk).slice(-MAX_COMMAND_BUFFER);
    });
    child.once("error", (err) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      reject(err);
    });
    child.once("close", (code) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve({ stdout, stderr, code: code ?? 1 });
    });
    if (opts.input !== undefined) {
      child.stdin?.once("error", reject);
      child.stdin?.end(opts.input, "utf8");
    }
  });
}

async function helperOutput(bin: string, args: string[], timeoutMs = 6000): Promise<string> {
  const res = await runHelper(bin, args, { timeoutMs });
  if (res.code !== 0) {
    throw new Error(`${bin} exited ${res.code}${res.stderr.trim() ? `: ${res.stderr.trim().slice(0, 200)}` : ""}`);
  }
  return res.stdout;
}

function firstAvailable(candidates: string[]): string | null {
  const dirs = (process.env.PATH || "").split(":").filter(Boolean);
  for (const bin of candidates) {
    if (bin.includes("/")) {
      try {
        accessSync(bin, constants.X_OK);
        return bin;
      } catch {
        continue;
      }
    }
    for (const dir of dirs) {
      try {
        accessSync(path.join(dir, bin), constants.X_OK);
        return bin;
      } catch {
        /* keep looking */
      }
    }
  }
  return null;
}

function parseWmctrlList(stdout: string): SystemWindow[] {
  const out: SystemWindow[] = [];
  for (const line of stdout.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    // wmctrl -lx: <id> <desktop> <class> <host> <title...>
    const m = /^(0x[0-9a-f]+)\s+(-?\d+)\s+(\S+)\s+(\S+)\s*(.*)$/i.exec(trimmed);
    if (!m) continue;
    out.push({ id: m[1], app: m[3] === "N/A" ? undefined : m[3], title: m[5] || "" });
  }
  return out;
}

function quoteGvariantValue(value: string): string {
  const v = value.trim();
  if (/^(?:true|false|-?\d+(?:\.\d+)?)$/i.test(v)) return v;
  if (/^(?:'[\s\S]*'|"[\s\S]*"|\[[\s\S]*\]|\([\s\S]*\)|@[a-z]+ )/.test(v)) return v;
  return `'${v.replace(/\\/g, "\\\\").replace(/'/g, "\\'")}'`;
}

export function settingQuery(schema: string, key: string): string[] {
  if (key === "list-schemas") return ["list-schemas"];
  if (key === "list-keys") return ["list-keys", schema];
  return ["get", schema, key];
}

function isMateX11(): boolean {
  return !!process.env.DISPLAY && /(^|:)mate(:|$)/i.test(process.env.XDG_CURRENT_DESKTOP || "");
}

// Marco exposes managed windows via libwnck. The target is always argv data,
// never executable code. Wnck.close sends a normal request so save prompts work.
export const mateWindowsScript = String.raw`
import json, sys, time
import gi
gi.require_version("Wnck", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gtk, Gdk, GdkX11, Wnck
screen = Wnck.Screen.get_default()
if not screen:
    sys.exit("No X11 window manager available")
screen.force_update()
windows = [w for w in reversed(screen.get_windows_stacked())
           if w.get_window_type() in (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG, Wnck.WindowType.UTILITY)]
def app(w):
    return w.get_class_group_name() or w.get_class_instance_name() or ""
op = sys.argv[1]
if op == "list":
    print(json.dumps([dict(id=str(w.get_xid()), title=w.get_name()[:512], app=app(w)[:128])
                      for w in windows[:100]]))
    sys.exit(0)
target = sys.argv[2].strip().casefold()
matches = [w for w in windows if target in (str(w.get_xid()), hex(w.get_xid()))]
if not matches and target and not target.isdecimal() and not target.startswith("0x"):
    matches = [w for w in windows if target in (w.get_name().casefold(), app(w).casefold())]
if len(matches) != 1:
    sys.exit("Ambiguous or missing window. Use list_windows and supply a unique window ID.")
window = matches[0]
stamp = GdkX11.x11_get_server_time(Gdk.get_default_root_window())
if op == "focus":
    workspace = window.get_workspace()
    if workspace and workspace != screen.get_active_workspace():
        workspace.activate(stamp)
    window.activate(stamp)
elif op == "close":
    window.close(stamp)
else:
    sys.exit("Unknown window action")
deadline = time.monotonic() + 1.5
while time.monotonic() < deadline:
    while Gtk.events_pending():
        Gtk.main_iteration()
    screen.force_update()
    if op == "focus" and screen.get_active_window() == window:
        sys.exit(0)
    if op == "close" and window not in screen.get_windows():
        sys.exit(0)
    time.sleep(.04)
sys.exit("Window still open. Check for a save dialog." if op == "close" else "Window did not receive focus.")
`;

function mateWindows(op: "list" | "focus" | "close", target = ""): Promise<string> {
  return helperOutput("/usr/bin/python3", ["-I", "-c", mateWindowsScript, op, target]);
}

export function createPlatformSystemBackend(): SystemBackend {
  const gio = () => firstAvailable(["gsettings"]);
  const wmctrl = () => firstAvailable(["wmctrl"]);
  const xdotool = () => firstAvailable(["xdotool"]);

  return {
    home: os.homedir(),

    async readFile(input) {
      const file = resolveUserPath(input);
      const stat = await fs.stat(file);
      if (!stat.isFile()) throw new Error(`${input} is not a file`);
      if (stat.size > MAX_READ_BYTES) {
        const handle = await fs.open(file, "r");
        try {
          const buf = Buffer.alloc(MAX_READ_BYTES);
          await handle.read(buf, 0, MAX_READ_BYTES, 0);
          return `${buf.toString("utf8")}\n[truncated: first ${MAX_READ_BYTES} of ${stat.size} bytes]`;
        } finally {
          await handle.close();
        }
      }
      return fs.readFile(file, "utf8");
    },

    async writeFile(input, content, opts) {
      const file = resolveUserPath(input);
      const stat = await fs.stat(file).catch(() => null);
      if (stat?.isDirectory()) throw new Error(`${input} is a directory`);
      if (opts?.append) await fs.appendFile(file, content, { encoding: "utf8", mode: 0o600 });
      else await fs.writeFile(file, content, { encoding: "utf8", mode: 0o600 });
    },

    async listDir(input) {
      const dir = resolveUserPath(input);
      const entries = await fs.readdir(dir, { withFileTypes: true });
      const out: SystemDirEntry[] = [];
      for (const entry of entries.slice(0, MAX_LIST_ENTRIES)) {
        const full = path.join(dir, entry.name);
        const stat = await fs.stat(full).catch(() => null);
        out.push({
          name: entry.name,
          type: entry.isDirectory() ? "dir" : stat?.isFile() ? "file" : "other",
          ...(stat?.isFile() ? { size: stat.size } : {}),
        });
      }
      out.sort((a, b) => (a.type === b.type ? a.name.localeCompare(b.name) : a.type === "dir" ? -1 : 1));
      return out;
    },

    async searchFiles(query, root, maxResults) {
      const wanted = query.trim().toLowerCase();
      const limit = Math.min(MAX_SEARCH_RESULTS, Math.max(1, maxResults ?? 30));
      const start = resolveUserPath(root || os.homedir());
      const results: string[] = [];
      let visits = 0;
      const walk = async (dir: string, depth: number): Promise<void> => {
        if (results.length >= limit || depth > MAX_SEARCH_DEPTH || visits >= MAX_SEARCH_VISITS) return;
        let entries: import("node:fs").Dirent[];
        try {
          entries = await fs.readdir(dir, { withFileTypes: true });
        } catch {
          return;
        }
        for (const entry of entries) {
          if (results.length >= limit || visits >= MAX_SEARCH_VISITS) return;
          visits += 1;
          if (entry.name === ".git" || entry.name === "node_modules" || entry.name === ".cache") continue;
          const full = path.join(dir, entry.name);
          if (entry.name.toLowerCase().includes(wanted)) results.push(full);
          if (entry.isDirectory() && !entry.isSymbolicLink()) await walk(full, depth + 1);
        }
      };
      await walk(start, 0);
      return results;
    },

    async mkdir(input) {
      await fs.mkdir(resolveUserPath(input), { recursive: true });
    },

    async movePath(from, to) {
      await fs.rename(resolveUserPath(from), resolveUserPath(to));
    },

    async copyPath(from, to) {
      const src = resolveUserPath(from);
      const dest = resolveUserPath(to);
      await fs.cp(src, dest, { recursive: true, errorOnExist: true, force: false });
    },

    async deletePath(input) {
      await fs.rm(resolveUserPath(input), { recursive: true, force: false });
    },

    async runCommand(command, cwd, timeoutMs): Promise<SystemCommandResult> {
      const workdir = resolveUserPath(cwd || "~");
      const timeout = timeoutMs ?? 30_000;
      const shell = process.platform === "win32" ? "cmd.exe" : "/bin/sh";
      const args = process.platform === "win32" ? ["/d", "/s", "/c", command] : ["-lc", command];
      return new Promise((resolve) => {
        execFile(
          shell,
          args,
          {
            cwd: workdir,
            timeout,
            maxBuffer: MAX_COMMAND_BUFFER * 2,
            encoding: "utf8",
            env: minimalChildEnv(process.env, { OPENDIVE_SYSTEM_TOOL: "1" }),
          },
          (err, stdout, stderr) => {
            const cleanOut = String(stdout || "").slice(-MAX_COMMAND_BUFFER);
            let cleanErr = String(stderr || "").slice(-MAX_COMMAND_BUFFER);
            let code = 0;
            if (err) {
              const rawCode = (err as NodeJS.ErrnoException & { code?: number | string }).code;
              if (typeof rawCode === "number") code = rawCode;
              else if ((err as { killed?: boolean }).killed) {
                code = 124;
                cleanErr = `${cleanErr}${cleanErr ? "\n" : ""}timed out after ${timeout} ms`.trim();
              } else {
                code = 1;
                if (!cleanErr) cleanErr = err.message;
              }
            }
            resolve({ code, stdout: cleanOut, stderr: cleanErr });
          },
        );
      });
    },

    async getSetting(schema, key) {
      const bin = gio();
      if (!bin) throw new Error("gsettings is not available on this system");
      const result = (await helperOutput(bin, settingQuery(schema, key))).trim();
      if (key === "list-schemas") {
        return result.split(/\r?\n/).filter(id => id === schema || id.startsWith(schema + ".")).sort().join("\n");
      }
      return result;
    },

    async setSetting(schema, key, value) {
      const bin = gio();
      if (!bin) throw new Error("gsettings is not available on this system");
      await helperOutput(bin, ["set", schema, key, quoteGvariantValue(value)]);
    },

    async listWindows() {
      if (isMateX11()) return JSON.parse(await mateWindows("list")) as SystemWindow[];
      const wm = wmctrl();
      if (wm) {
        const out = await helperOutput(wm, ["-lx"]);
        return parseWmctrlList(out);
      }
      const xd = xdotool();
      if (xd) {
        const ids = (await helperOutput(xd, ["search", "--onlyvisible", "--name", ""])).split(/\s+/).filter(Boolean);
        const out: SystemWindow[] = [];
        for (const id of ids.slice(0, 80)) {
          const title = (await helperOutput(xd, ["getwindowname", id]).catch(() => "")).trim();
          out.push({ id, title });
        }
        return out;
      }
      throw new Error("wmctrl/xdotool are not installed; window listing is unavailable");
    },

    async focusWindow(window) {
      if (isMateX11()) {
        await mateWindows("focus", window);
        return;
      }
      if (!/^(?:0x[0-9a-f]+|[0-9]+)$/i.test(window)) throw new Error("Use a numeric ID from list_windows");
      const wm = wmctrl();
      if (wm) {
        await helperOutput(wm, ["-i", "-a", window]);
        return;
      }
      const xd = xdotool();
      if (xd) {
        await helperOutput(xd, ["windowactivate", "--sync", window]);
        return;
      }
      throw new Error("wmctrl/xdotool are not installed; window focus is unavailable");
    },

    async closeWindow(window) {
      if (isMateX11()) {
        await mateWindows("close", window);
        return;
      }
      if (!/^(?:0x[0-9a-f]+|[0-9]+)$/i.test(window)) throw new Error("Use a numeric ID from list_windows");
      const wm = wmctrl();
      if (wm) {
        await helperOutput(wm, ["-i", "-c", window]);
        return;
      }
      const xd = xdotool();
      if (xd) {
        await helperOutput(xd, ["windowclose", window]);
        return;
      }
      throw new Error("wmctrl/xdotool are not installed; window close is unavailable");
    },

    async listApps(query) {
      return listInstalledApps(query || "")
        .map((app) => ({ name: app.name, id: app.id, ...(app.running ? { running: true } : {}) }));
    },

    async launchApp(target) {
      const res = await spawnLaunch(target);
      if (!res.ok) throw new Error(res.error || `could not launch ${target}`);
    },

    async clipboardRead() {
      if (process.platform === "darwin") return helperOutput("pbpaste", []);
      if (process.platform === "win32") {
        return helperOutput("powershell.exe", ["-NoProfile", "-Command", "Get-Clipboard -Raw"], 8000);
      }
      const wl = isMateX11() ? null : firstAvailable(["wl-paste"]);
      if (wl) {
        try {
          return await helperOutput(wl, ["--no-newline"]);
        } catch {
          /* fall through to X11 */
        }
      }
      const xclip = firstAvailable(["xclip"]);
      if (xclip) return helperOutput(xclip, ["-selection", "clipboard", "-o"]);
      const xsel = firstAvailable(["xsel"]);
      if (xsel) return helperOutput(xsel, ["--clipboard", "--output"]);
      throw new Error("no clipboard helper available (install wl-clipboard or xclip)");
    },

    async clipboardWrite(text) {
      if (process.platform === "darwin") {
        const res = await runHelper("pbcopy", [], { input: text });
        if (res.code !== 0) throw new Error(res.stderr.trim() || "pbcopy failed");
        return;
      }
      if (process.platform === "win32") {
        const res = await runHelper(
          "powershell.exe",
          ["-NoProfile", "-Command", "[Console]::In.ReadToEnd() | Set-Clipboard"],
          { input: text, timeoutMs: 8000 },
        );
        if (res.code !== 0) throw new Error(res.stderr.trim() || "Set-Clipboard failed");
        return;
      }
      const wl = isMateX11() ? null : firstAvailable(["wl-copy"]);
      if (wl) {
        const res = await runHelper(wl, [], { input: text, clipboardOwner: true });
        if (res.code === 0) return;
      }
      const xclip = firstAvailable(["xclip"]);
      if (xclip) {
        const res = await runHelper(xclip, ["-selection", "clipboard"], { input: text, clipboardOwner: true });
        if (res.code === 0) {
          const current = await helperOutput(xclip, ["-selection", "clipboard", "-o"]);
          if (current !== text) throw new Error("Clipboard verification failed");
          return;
        }
      }
      const xsel = firstAvailable(["xsel"]);
      if (xsel) {
        const res = await runHelper(xsel, ["--clipboard", "--input"], { input: text });
        if (res.code === 0) return;
      }
      throw new Error("no clipboard helper available (install wl-clipboard or xclip)");
    },
  };
}
