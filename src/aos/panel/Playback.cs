using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;

// Mono PCM, 22050 Hz, signed 16-bit little endian. One Push per 20 ms.
sealed class Playback : IDisposable {
    const int Bytes = 882, Slots = 4, Pending = 8;
    const uint CallbackEvent = 0x50000, HeaderDone = 1;
    [StructLayout(LayoutKind.Sequential, Pack=2)]
    struct Format {
        public ushort tag, channels;
        public uint rate, average;
        public ushort align, bits, extra;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Header {
        public IntPtr data;
        public uint length, recorded;
        public IntPtr user;
        public uint flags, loops;
        public IntPtr next, reserved;
    }
    static readonly uint Size = (uint)Marshal.SizeOf(typeof(Header));
    static readonly int Flags = (int)Marshal.OffsetOf(typeof(Header), "flags");

    [DllImport("winmm.dll")] static extern uint waveOutOpen(out IntPtr device, uint id, ref Format f, IntPtr callback, IntPtr instance, uint flags);
    [DllImport("winmm.dll")] static extern uint waveOutPrepareHeader(IntPtr device, IntPtr header, uint size);
    [DllImport("winmm.dll")] static extern uint waveOutWrite(IntPtr device, IntPtr header, uint size);
    [DllImport("winmm.dll")] static extern uint waveOutReset(IntPtr device);
    [DllImport("winmm.dll")] static extern uint waveOutUnprepareHeader(IntPtr device, IntPtr header, uint size);
    [DllImport("winmm.dll")] static extern uint waveOutClose(IntPtr device);

    readonly Queue<byte[]> queue = new Queue<byte[]>(Pending);
    readonly AutoResetEvent wake = new AutoResetEvent(false);
    readonly Thread worker;
    readonly Action<string> status;
    volatile bool stopped;

    public Playback(Action<string> status) {
        this.status = status;
        worker = new Thread(Run) { IsBackground = true, Name = "AccessiMind Playback" };
        worker.Start();
    }
    public void Push(byte[] pcm) {
        if (pcm == null || pcm.Length != Bytes || stopped) return;
        lock (queue) {
            if (stopped) return;
            // Drop stale speech instead of building up latency.
            if (queue.Count == Pending) queue.Dequeue();
            queue.Enqueue((byte[])pcm.Clone());
            wake.Set();
        }
    }
    static void Check(uint code) {
        if (code != 0) throw new InvalidOperationException(PanelLanguage.T("Windows ses hatasÄ± ") + code);
    }
    void Run() {
        IntPtr device = IntPtr.Zero;
        var buffers = new IntPtr[Slots];
        int prepared = 0;
        bool opened = false;
        string error = null;
        try {
            // Leave the device free until the first packet arrives.
            wake.WaitOne();
            if (stopped) return;
            var f = new Format { tag=1, channels=1, rate=22050, average=44100, align=2, bits=16 };
            Check(waveOutOpen(out device, uint.MaxValue, ref f, wake.SafeWaitHandle.DangerousGetHandle(), IntPtr.Zero, CallbackEvent));
            opened = true;
            for (int i=0; i<Slots; i++) {
                IntPtr h = buffers[i] = Marshal.AllocHGlobal((int)Size + Bytes);
                Marshal.StructureToPtr(new Header { data=IntPtr.Add(h,(int)Size), length=Bytes }, h, false);
                Check(waveOutPrepareHeader(device, h, Size));
                prepared++;
            }
            int slot=0;
            bool primed=false;
            var busy = new bool[Slots];
            while (!stopped) {
                IntPtr h = buffers[slot];
                if (busy[slot] && (Marshal.ReadInt32(h, Flags) & HeaderDone)==0) {
                    wake.WaitOne(50);
                    continue;
                }
                byte[] packet;
                // Allow one extra frame on a cold start. The broker emits 20 ms
                // frames in bursts and suppresses long stretches of silence.
                lock (queue) {
                    if (!primed && queue.Count==1) {
                        wake.Reset();
                        packet=null;
                    } else packet=queue.Count>0 ? queue.Dequeue() : null;
                }
                if (packet==null) {
                    if (!wake.WaitOne(25)) {
                        lock(queue) primed=queue.Count>0;
                        if (!primed && !stopped) wake.WaitOne();
                    }
                    continue;
                }
                primed=true;
                Marshal.Copy(packet, 0, IntPtr.Add(h,(int)Size), Bytes);
                Check(waveOutWrite(device, h, Size));
                busy[slot]=true;
                slot=(slot+1)%Slots;
            }
        } catch (Exception ex) {
            error = PanelLanguage.T("Ses Ã§Ä±kÄ±ÅŸÄ± aÃ§Ä±lamadÄ± veya kesildi. ") + ex.Message;
        } finally {
            lock (queue) { stopped=true; queue.Clear(); }
            if (opened) waveOutReset(device);
            for (int i=0;i<Slots;i++) {
                if (buffers[i]==IntPtr.Zero) continue;
                // Never free a buffer still owned by a driver.
                if (i<prepared && waveOutUnprepareHeader(device,buffers[i],Size)!=0) continue;
                Marshal.FreeHGlobal(buffers[i]);
            }
            if (opened) waveOutClose(device);
            wake.Dispose();
        }
        if (error!=null && status!=null) {
            try { status(error); } catch (InvalidOperationException) { }
        }
    }
    public void Dispose() {
        lock (queue) {
            if (!stopped) { stopped=true; wake.Set(); }
        }
        if (worker!=Thread.CurrentThread) worker.Join(1000);
    }
}
