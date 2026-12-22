using System;
using System.IO;
using System.Text;
using System.Runtime.InteropServices;

// x86 host only. Keep the proprietary library in its installed NVDA profile.
internal static class Eci
{
    internal const int SampleRate = 11025;
    const int Samples = 4096;
    static readonly object gate = new object();
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr LoadLibraryEx(string file, IntPtr reserved, uint flags);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern IntPtr GetProcAddress(IntPtr library, string name);
    [DllImport("kernel32.dll")]
    static extern bool IsDBCSLeadByteEx(int codePage, byte value);
    static readonly IntPtr module;

    static Eci()
    {
        string file = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            @"nvda\addons\IBMTTS\synthDrivers\ibmtts\ECI.DLL");
        // Restrict dependency resolution to the engine directory and System32.
        module = LoadLibraryEx(file, IntPtr.Zero, 0x100 | 0x800);
        if (module == IntPtr.Zero) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    }

    delegate int Single(int handle);
    delegate int Param(int handle, int parameter, int value);
    delegate int VoiceParam(int handle, int voice, int parameter, int value);
    delegate int Buffer(int handle, int samples, IntPtr address);
    delegate int Callback(int handle, int message, int count, IntPtr data);
    delegate void Register(int handle, Callback callback, IntPtr data);
    delegate int Add(int handle, byte[] text);

    static T Bind<T>(string name) where T : class
    {
        IntPtr address = GetProcAddress(module, name);
        if (address == IntPtr.Zero) throw new EntryPointNotFoundException(name);
        return (T)(object)Marshal.GetDelegateForFunctionPointer(address, typeof(T));
    }

    static int Percent(int value) { return Math.Max(0, Math.Min(100, value)); }

    internal static byte[] Render(string text, int rate, int pitch, int volume, string voice)
    {
        int dialect, codePage = 1252;
        switch (voice)
        {
            case "en_GB": dialect = 0x10001; break;
            case "es_ES": dialect = 0x20000; break;
            case "es_MX": dialect = 0x20001; break;
            case "fr_FR": dialect = 0x30000; break;
            case "fr_CA": dialect = 0x30001; break;
            case "de_DE": dialect = 0x40000; break;
            case "it_IT": dialect = 0x50000; break;
            case "zh_CN": dialect = 0x60000; codePage = 936; break;
            case "pt_BR": dialect = 0x70000; break;
            case "ja_JP": dialect = 0x80000; codePage = 932; break;
            case "fi_FI": dialect = 0x90000; break;
            case "ko_KR": dialect = 0xA0000; codePage = 949; break;
            default: dialect = 0x10000; break;
        }
        if (string.IsNullOrWhiteSpace(text)) return new byte[0];
        if (text.Length > 4096) throw new ArgumentOutOfRangeException("text");
        byte[] input = Encoding.GetEncoding(codePage).GetBytes(text + "\0");
        // Never allow document text to become embedded ECI control commands.
        for (int i = 0; i < input.Length - 1; i++)
        {
            // A double-byte character can contain 0x60 as a trail byte.
            if (codePage != 1252 && IsDBCSLeadByteEx(codePage, input[i])) i++;
            else if (input[i] < 32 || input[i] == 96) input[i] = 32;
        }

        lock (gate)
        using (MemoryStream output = new MemoryStream())
        {
            byte[] pcm = new byte[Samples * 2];
            bool overflow = false;
            Callback callback = delegate(int h, int msg, int count, IntPtr data) {
                if (msg != 0) return 1;
                if (count < 0 || count > Samples || output.Length > 16 * 1024 * 1024)
                {
                    overflow = true;
                    return 2;
                }
                output.Write(pcm, 0, count * 2);
                return 1;
            };
            Single delete = Bind<Single>("eciDelete");
            int engine = Bind<Single>("eciNewEx")(dialect);
            if (engine == 0) throw new InvalidOperationException("eciNewEx");
            GCHandle pin = GCHandle.Alloc(pcm, GCHandleType.Pinned);
            try
            {
                Bind<Register>("eciRegisterCallback")(engine, callback, IntPtr.Zero);
                Bind<Param>("eciSetParam")(engine, 5, 1);
                VoiceParam set = Bind<VoiceParam>("eciSetVoiceParam");
                set(engine, 0, 6, 40 + Percent(rate) * 116 / 100);
                set(engine, 0, 2, Percent(pitch));
                set(engine, 0, 7, Percent(volume));
                if (Bind<Buffer>("eciSetOutputBuffer")(engine, Samples, pin.AddrOfPinnedObject()) == 0 ||
                    Bind<Add>("eciAddText")(engine, input) == 0 ||
                    Bind<Single>("eciSynthesize")(engine) == 0 ||
                    Bind<Single>("eciSynchronize")(engine) == 0 || overflow)
                    throw new InvalidOperationException("ECI synthesis");
                return output.ToArray();
            }
            finally
            {
                delete(engine);
                pin.Free();
                GC.KeepAlive(callback);
            }
        }
    }
}

