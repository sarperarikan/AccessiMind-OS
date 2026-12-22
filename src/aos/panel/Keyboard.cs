using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Forms;

// Active only for an explicitly selected, foreground WSLg desktop.
sealed class Keyboard : IDisposable {
    delegate IntPtr Callback(int n, IntPtr msg, IntPtr data);
    [DllImport("user32.dll")] static extern IntPtr SetWindowsHookEx(int type,Callback cb,IntPtr mod,uint thread);
    [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string name);
    [DllImport("user32.dll")] static extern bool UnhookWindowsHookEx(IntPtr handle);
    [DllImport("user32.dll")] static extern IntPtr CallNextHookEx(IntPtr h,int n,IntPtr msg,IntPtr data);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    readonly Callback callback;
    readonly Timer timer=new Timer{Interval=40};
    readonly Action<string> send;
    readonly Action<bool> leave;
    readonly HashSet<int> held=new HashSet<int>();
    IntPtr hook,window;
    bool exiting,lost;
    public uint ExitMods=12, ExitKey=71;
    public bool Idle {get{return Active && !lost && !exiting && held.Count==0 && GetForegroundWindow()==window;}}
    internal static uint Mods(HashSet<int> keys){
        return (keys.Contains(64)||keys.Contains(108)?1u:0u) |
            (keys.Contains(37)||keys.Contains(105)?2u:0u) |
            (keys.Contains(50)||keys.Contains(62)?4u:0u) |
            (keys.Contains(133)||keys.Contains(134)?8u:0u);
    }
    delegate void WindowEvent(IntPtr hook,uint ev,IntPtr hwnd,int obj,int child,uint thread,uint time);
    [DllImport("user32.dll")]static extern IntPtr SetWinEventHook(uint first,uint last,IntPtr module,WindowEvent callback,uint pid,uint tid,uint flags);
    [DllImport("user32.dll")]static extern bool UnhookWinEvent(IntPtr handle);
    readonly WindowEvent changed;
    IntPtr listener;
    int ticks;
    public bool Active {get{return hook!=IntPtr.Zero;}}
    public Keyboard(Action<string> writer,Action<bool> release){
        changed=(handle,ev,hwnd,obj,child,thread,time)=>{if(handle==listener && Active && hwnd!=window)lost=true;};callback=Key;send=writer;leave=release;
        timer.Tick+=(s,e)=>{
            if(lost || GetForegroundWindow()!=window)Stop(false);
            else if(exiting && (held.Count==0 || ++ticks>=30))Stop(true);
        };
    }
    public static bool Guest(IntPtr w){
        int pid;
        GetWindowThreadProcessId(w,out pid);
        try{using(var p=Process.GetProcessById(pid))return p.ProcessName=="msrdc" || p.ProcessName=="msrdcapp";}
        catch{return false;}
    }
    public bool Start(IntPtr w){
        if(Active || !Guest(w) || GetForegroundWindow()!=w)return false;
        window=w;lost=false;exiting=false;ticks=0;
        hook=SetWindowsHookEx(13,callback,GetModuleHandle(null),0);
        if(!Active)return false;
        listener=SetWinEventHook(3,3,IntPtr.Zero,changed,0,0,0);timer.Start();return true;
    }
    public void Stop(bool activate){
        if(!Active)return;
        timer.Stop();if(listener!=IntPtr.Zero){UnhookWinEvent(listener);listener=IntPtr.Zero;}UnhookWindowsHookEx(hook);hook=IntPtr.Zero;
        held.Clear();send("release");leave(activate);
    }
    public void Dispose(){Stop(false);timer.Dispose();}
    public static int Code(int vk,int scan,bool ext){
        switch(vk){
            case 0x5b:return 133; case 0x5c:return 134; case 0x5d:return 135;
            case 0x13:return 127; case 0x2c:return 107;
            case 0x90:return 77; case 0x91:return 78;
            case 0xa0:return 50; case 0xa1:return 62;
            case 0xa2:return 37; case 0xa3:return 105;
            case 0xa4:return 64; case 0xa5:return 108;
            case 0xad:return 121;case 0xae:return 122;case 0xaf:return 123;
            case 0xb0:return 171;case 0xb1:return 173;case 0xb2:return 174;case 0xb3:return 172;
            case 0xa6:return 166;case 0xa7:return 167;
        }
        if(vk>=124 && vk<=135)return vk-124+191;
        if(ext || scan==0){
            switch(vk){
                case 13:return ext?104:36; case 17:return ext?105:37;case 18:return ext?108:64;
                case 33:return 112;case 34:return 117;case 35:return 115;case 36:return 110;
                case 37:return 113;case 38:return 111;case 39:return 114;case 40:return 116;
                case 45:return 118;case 46:return 119;case 111:return 106;
            }
        }
        if(!ext && scan>0 && scan<=88)return scan+8;
        if(vk>=112 && vk<=121)return vk-112+67;
        if(vk==122 || vk==123)return vk-122+95;
        if(vk>=65 && vk<=90)return new int[]{38,56,54,40,26,41,42,43,31,44,45,46,58,57,32,33,24,27,39,28,30,55,25,53,29,52}[vk-65];
        return 0;
    }
    IntPtr Key(int n,IntPtr msg,IntPtr data){
        if(n>=0 && Active && GetForegroundWindow()!=window)lost=true;
        if(n>=0 && Active && !lost){
            int vk=Marshal.ReadInt32(data),scan=Marshal.ReadInt32(data,4),flags=Marshal.ReadInt32(data,8);
            bool down=(flags&128)==0;
            if(vk==0xa2 && scan==0x21d)return (IntPtr)1;
            int code=Code(vk,scan,(flags&1)!=0);
            if(code!=0){
                if(!down && !held.Remove(code) && !exiting)return CallNextHookEx(hook,n,msg,data);
                if(exiting)return (IntPtr)1;
                if(down && vk==ExitKey && Mods(held)==ExitMods){
                    held.Add(code);exiting=true;send("release");return (IntPtr)1;
                }
                if(down && code==22 && (held.Contains(37)||held.Contains(105)) && held.Contains(64))return (IntPtr)1;
                if(down && !held.Add(code))return (IntPtr)1; // XKB owns auto-repeat
                send((down?"d":"u")+code);
                return (IntPtr)1;
            }
        }
        return CallNextHookEx(hook,n,msg,data);
    }
}