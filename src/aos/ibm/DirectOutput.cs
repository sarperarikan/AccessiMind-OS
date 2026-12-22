using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;

// 11025 Hz mono signed little-endian PCM. Only the worker accesses waveOut.
// Feed transfers ownership of one complete, already edge-tapered utterance.
internal sealed class DirectOutput : IDisposable {
    const int Slots=5, Bytes=220, FadeSamples=55, MaxBytes=32*1024*1024;
    const uint CallbackEvent=0x50000, Done=1;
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
    static readonly uint Size=(uint)Marshal.SizeOf(typeof(Header));
    static readonly int Flags=(int)Marshal.OffsetOf(typeof(Header),"flags");
    static readonly int Length=(int)Marshal.OffsetOf(typeof(Header),"length");
    [DllImport("winmm.dll")] static extern uint waveOutOpen(out IntPtr device,uint id,ref Format format,IntPtr callback,IntPtr instance,uint flags);
    [DllImport("winmm.dll")] static extern uint waveOutPrepareHeader(IntPtr device,IntPtr header,uint size);
    [DllImport("winmm.dll")] static extern uint waveOutWrite(IntPtr device,IntPtr header,uint size);
    [DllImport("winmm.dll")] static extern uint waveOutReset(IntPtr device);
    [DllImport("winmm.dll")] static extern uint waveOutUnprepareHeader(IntPtr device,IntPtr header,uint size);
    [DllImport("winmm.dll")] static extern uint waveOutClose(IntPtr device);

    readonly Queue<byte[]> pending=new Queue<byte[]>();
    readonly AutoResetEvent wake=new AutoResetEvent(false);
    readonly Thread worker;
    readonly byte[] tail=new byte[FadeSamples*2];
    int queuedBytes, offset, inflight, tailBytes;
    bool closed, paused;
    Exception error;

    public DirectOutput() {
        worker=new Thread(Run){ IsBackground=true, Name="IBM TTS PCM", Priority=ThreadPriority.AboveNormal };
        worker.Start();
    }
    void CheckState() {
        if(error!=null)throw new InvalidOperationException("IBM TTS output failed",error);
        if(closed)throw new ObjectDisposedException("DirectOutput");
    }
    public bool Idle {
        get { lock(pending) {
            CheckState();
            return pending.Count==0 && tailBytes==0 && inflight==0;
        }}
    }
    public void Feed(byte[] pcm) {
        if(pcm==null || (pcm.Length&1)!=0)throw new ArgumentException("PCM");
        lock(pending) {
            CheckState();
            if(pcm.Length==0)return;
            if(pending.Count>=2048 || pcm.Length>MaxBytes-queuedBytes)
                throw new InvalidOperationException("PCM queue full");
            pending.Enqueue(pcm);
            queuedBytes+=pcm.Length;
            wake.Set();
        }
    }
    // Complete only the next 5 ms of the current phrase on cancel. Do not reset
    // submitted buffers mid-wave or let another Stop discard the pending fade.
    void Fade() {
        if(offset==0 || tailBytes!=0)return;
        byte[] pcm=pending.Peek();
        tailBytes=Math.Min(tail.Length,pcm.Length-offset);
        for(int i=0;i<tailBytes;i+=2) {
            double gain=(1+Math.Cos(Math.PI*(i+2)/tailBytes))/2;
            int v=(int)Math.Round(BitConverter.ToInt16(pcm,offset+i)*gain);
            tail[i]=unchecked((byte)v);
            tail[i+1]=unchecked((byte)(v>>8));
        }
    }
    public void Stop() {
        lock(pending) {
            CheckState();
            Fade();
            pending.Clear();
            offset=queuedBytes=0;
            paused=false;
            wake.Set();
        }
    }
    public void Pause(bool value) {
        lock(pending) {
            CheckState();
            if(paused==value)return;
            if(value && offset!=0 && tailBytes==0) {
                Fade();
                // Resume with a complementary fade-in over the same 5 ms.
                byte[] pcm=pending.Peek();
                for(int i=0;i<tailBytes;i+=2) {
                    int v=BitConverter.ToInt16(pcm,offset+i)-BitConverter.ToInt16(tail,i);
                    pcm[offset+i]=unchecked((byte)v);
                    pcm[offset+i+1]=unchecked((byte)(v>>8));
                }
            }
            paused=value;
            wake.Set();
        }
    }
    static void Check(uint code) {
        if(code!=0)throw new InvalidOperationException("waveOut "+code);
    }
    int Fill(IntPtr dest) {
        int used=tailBytes;
        if(used!=0)Marshal.Copy(tail,0,dest,used);
        tailBytes=0;
        while(!paused && used<Bytes && pending.Count>0) {
            byte[] pcm=pending.Peek();
            int n=Math.Min(Bytes-used,pcm.Length-offset);
            Marshal.Copy(pcm,offset,IntPtr.Add(dest,used),n);
            offset+=n;
            used+=n;
            if(offset==pcm.Length) {
                queuedBytes-=pending.Dequeue().Length;
                offset=0;
            }
        }
        return used;
    }
    void Run() {
        var buffers=new IntPtr[Slots];
        int prepared=0, head=0;
        IntPtr device=IntPtr.Zero;
        bool opened=false;
        try {
            var fmt=new Format {tag=1,channels=1,rate=11025,average=22050,align=2,bits=16};
            Check(waveOutOpen(out device,uint.MaxValue,ref fmt,wake.SafeWaitHandle.DangerousGetHandle(),IntPtr.Zero,CallbackEvent));
            opened=true;
            for(int i=0;i<Slots;i++) {
                IntPtr h=buffers[i]=Marshal.AllocHGlobal((int)Size+Bytes);
                Marshal.StructureToPtr(new Header {data=IntPtr.Add(h,(int)Size),length=Bytes},h,false);
                Check(waveOutPrepareHeader(device,h,Size));
                prepared++;
            }
            for(;;) {
                int timeout;
                lock(pending) {
                    if(closed)break;
                    while(inflight>0 && (Marshal.ReadInt32(buffers[head],Flags)&Done)!=0) {
                        head=(head+1)%Slots;
                        inflight--;
                    }
                    while(inflight<Slots) {
                        IntPtr h=buffers[(head+inflight)%Slots];
                        int n=Fill(IntPtr.Add(h,(int)Size));
                        if(n==0)break;
                        Marshal.WriteInt32(h,Length,n);
                        Check(waveOutWrite(device,h,Size));
                        inflight++;
                    }
                    timeout=inflight==0?Timeout.Infinite:20;
                }
                wake.WaitOne(timeout);
            }
        } catch(Exception ex) {
            lock(pending)error=ex;
        } finally {
            if(opened)waveOutReset(device);
            for(int i=0;i<Slots;i++) {
                if(buffers[i]==IntPtr.Zero)continue;
                if(i<prepared && waveOutUnprepareHeader(device,buffers[i],Size)!=0)continue;
                Marshal.FreeHGlobal(buffers[i]);
            }
            if(!opened || waveOutClose(device)==0)wake.Dispose();
        }
    }
    public void Dispose() {
        lock(pending) {
            if(closed)return;
            closed=true;
            pending.Clear();
            if(error==null)wake.Set();
        }
        worker.Join(1000);
    }
}
