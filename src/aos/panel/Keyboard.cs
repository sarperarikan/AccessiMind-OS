using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Forms;

// Keyboard capture is explicit. Automatic pointer routing follows the foreground guest.
sealed class Keyboard : IDisposable {
    delegate IntPtr Callback(int n, IntPtr msg, IntPtr data);
    [DllImport("user32.dll")] static extern IntPtr SetWindowsHookEx(int type,Callback cb,IntPtr mod,uint thread);
    [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string name);
    [DllImport("user32.dll")] static extern bool UnhookWindowsHookEx(IntPtr handle);
    [DllImport("user32.dll")] static extern IntPtr CallNextHookEx(IntPtr h,int n,IntPtr msg,IntPtr data);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [StructLayout(LayoutKind.Sequential)]
    struct Point { public int x,y; }
    [StructLayout(LayoutKind.Sequential)]
    struct Bounds {
        public int left,top,right,bottom;
        public bool Same(Bounds other){
            return left==other.left && top==other.top && right==other.right && bottom==other.bottom;
        }
    }
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr w,out Bounds bounds);
    [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr w,ref Point p);
    [DllImport("user32.dll")] static extern bool GetCursorPos(out Point p);
    [DllImport("user32.dll")] static extern bool SetCursorPos(int x,int y);
    [DllImport("user32.dll")] static extern bool GetClipCursor(out Bounds bounds);
    [DllImport("user32.dll")] static extern bool ClipCursor(ref Bounds bounds);
    [DllImport("user32.dll",EntryPoint="ClipCursor")] static extern bool ClearClip(IntPtr none);
    [DllImport("user32.dll")] static extern int GetSystemMetrics(int metric);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr w);
    Bounds previous,area;
    Point original;
    bool confined;
    // The dedicated pointer bridge disables the native Xephyr mouse to avoid duplicate events.
    public bool DirectPointer {get;set;}
    public Func<bool> SuppressTouchMouse {get;set;}
    public bool TouchCaptured {get{return Active && DirectPointer && confined && !pointerOnly &&
        !lost && !exiting && GetForegroundWindow()==window;}}
    IntPtr mouseHook;
    readonly Callback mouseCallback;
    int lastX,lastY,vertical,horizontal;
    [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point p);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr w,uint flags);
    Func<IntPtr,bool> autoGuest;
    IntPtr observed;
    bool pointerOnly,blocked;
    internal static bool PointerAllowed(IntPtr guest,IntPtr foreground,IntPtr target,bool blocked){
        return guest!=IntPtr.Zero && !blocked && foreground==guest && target==guest;
    }
    bool OverGuest(Point p){
        return PointerAllowed(window,GetForegroundWindow(),GetAncestor(WindowFromPoint(p),2),blocked)
            && p.x>=area.left && p.x<area.right && p.y>=area.top && p.y<area.bottom;
    }
    public void WatchPointer(Func<IntPtr,bool> guest){
        EndPointerOnly();
        autoGuest=guest;observed=IntPtr.Zero;blocked=false;
        if(!Active){
            if(guest!=null)timer.Start();else timer.Stop();
        }
    }
    void EndPointerOnly(){
        if(!pointerOnly)return;
        pointerOnly=false;
        UnhookWindowsHookEx(mouseHook);mouseHook=IntPtr.Zero;
        send("pointer-off");
    }
    void FollowPointer(){
        var current=GetForegroundWindow();
        if(current!=observed){
            EndPointerOnly();
            observed=current;
            blocked=current==IntPtr.Zero || !autoGuest(current);
            if(!blocked)window=current;
        }
        if(blocked || current==IntPtr.Zero)return;
        // Read the client bounds at physical DPI without confining or moving the host cursor.
        var context=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try{
            Point p;
            var origin=new Point();
            Bounds bounds;
            if(IsIconic(window) || !GetClientRect(window,out bounds) || !ClientToScreen(window,ref origin)
               || !GetCursorPos(out p)){EndPointerOnly();return;}
            bounds.left+=origin.x;bounds.right+=origin.x;
            bounds.top+=origin.y;bounds.bottom+=origin.y;
            if(!bounds.Same(area))lastX=lastY=int.MinValue;
            area=bounds;
            if(!OverGuest(p)){EndPointerOnly();return;}
            if(!pointerOnly){
                mouseHook=SetWindowsHookEx(14,mouseCallback,GetModuleHandle(null),0);
                if(mouseHook==IntPtr.Zero){blocked=true;return;}
                lastX=lastY=int.MinValue;vertical=horizontal=0;
                pointerOnly=true;send("pointer-only");
            }
            Position(p);
        }finally{if(context!=IntPtr.Zero)SetThreadDpiAwarenessContext(context);}
    }
    Point anchor,guestPosition;
    // Keep Windows stationary. A suppressed move is relative to the unchanged host cursor.
    internal static int Advance(int position,int incoming,int origin,int min,int limit){
        return Math.Max(min,Math.Min(limit-1,position+incoming-origin));
    }
    void MoveGuest(IntPtr data){
        guestPosition.x=Advance(guestPosition.x,Marshal.ReadInt32(data),anchor.x,area.left,area.right);
        guestPosition.y=Advance(guestPosition.y,Marshal.ReadInt32(data,4),anchor.y,area.top,area.bottom);
    }
    void Position(Point p){
        if(lastX==p.x && lastY==p.y)return;
        if(p.x<area.left || p.x>=area.right || p.y<area.top || p.y>=area.bottom)return;
        lastX=p.x;lastY=p.y;
        send("p "+(p.x-area.left)+" "+(p.y-area.top)+" "+(area.right-area.left)+" "+(area.bottom-area.top));
    }
    void Wheel(int delta,ref int remainder,int positive,int negative){
        remainder+=delta;
        int steps=Math.Min(20,Math.Abs(remainder)/120);
        int button=remainder>0?positive:negative;
        remainder%=120;
        for(int i=0;i<steps;i++){send("m "+button+" 1");send("m "+button+" 0");}
    }
    IntPtr Mouse(int n,IntPtr message,IntPtr data){
        int m=message.ToInt32();
        bool exclusive=Active && DirectPointer && confined && !pointerOnly && !lost;
        if(n>=0 && (exclusive || (pointerOnly && m!=0x200)) && GetForegroundWindow()==window){
            if(exclusive && exiting)return new IntPtr(1);
            // Always release a button that may have been pressed before the gesture.
            if(exclusive && SuppressTouchMouse!=null && SuppressTouchMouse() &&
               m!=0x202 && m!=0x205 && m!=0x208 && m!=0x20c)return new IntPtr(1);
            if(exclusive && m==0x200){
                MoveGuest(data);
                return new IntPtr(1);
            }
            if(pointerOnly){
                var p=new Point{x=Marshal.ReadInt32(data),y=Marshal.ReadInt32(data,4)};
                var context=SetThreadDpiAwarenessContext(new IntPtr(-4));
                try{
                    if(!OverGuest(p)){
                        // A drag may be released outside the guest between timer samples.
                        EndPointerOnly();
                        return CallNextHookEx(mouseHook,n,message,data);
                    }
                    Position(p);
                }finally{if(context!=IntPtr.Zero)SetThreadDpiAwarenessContext(context);}
            }else Position(guestPosition);
            int value=Marshal.ReadInt16(data,10);
            switch(m){
                case 0x201:case 0x202:send("m 1 "+(m==0x201?"1":"0"));break;
                case 0x204:case 0x205:send("m 3 "+(m==0x204?"1":"0"));break;
                case 0x207:case 0x208:send("m 2 "+(m==0x207?"1":"0"));break;
                case 0x20b:case 0x20c:send("m "+(value==1?"8":"9")+" "+(m==0x20b?"1":"0"));break;
                case 0x20a:Wheel(value,ref vertical,4,5);break;
                case 0x20e:Wheel(value,ref horizontal,7,6);break;
            }
            if(exclusive || pointerOnly)return new IntPtr(1);
        }
        return CallNextHookEx(mouseHook,n,message,data);
    }
    bool Pointer(bool enter,bool restore){
        var context=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try{
            Bounds current;
            if(!enter){
                if(confined && GetClipCursor(out current) && area.Same(current)){
                    ClearClip(IntPtr.Zero);
                    if(restore)SetCursorPos(original.x,original.y);
                }
                confined=false;
                return true;
            }
            var origin=new Point();
            if(IsIconic(window) || !GetClientRect(window,out area) || !ClientToScreen(window,ref origin)
               || !GetClipCursor(out previous) || !GetCursorPos(out original))return false;
            // Leave another application's existing pointer restriction intact.
            if(previous.left!=GetSystemMetrics(76) || previous.top!=GetSystemMetrics(77)
                || previous.right-previous.left!=GetSystemMetrics(78)
                || previous.bottom-previous.top!=GetSystemMetrics(79))return false;
            area.left=Math.Max(origin.x,previous.left); area.top=Math.Max(origin.y,previous.top);
            area.right=Math.Min(origin.x+area.right,previous.right);
            area.bottom=Math.Min(origin.y+area.bottom,previous.bottom);
            if(area.right-area.left<100 || area.bottom-area.top<100 || GetForegroundWindow()!=window)return false;
            if(!ClipCursor(ref area))return false;
            confined=true;
            anchor=new Point{x=(area.left+area.right)/2,y=(area.top+area.bottom)/2};
            guestPosition=anchor;
            return SetCursorPos(anchor.x,anchor.y);
        }finally{if(context!=IntPtr.Zero)SetThreadDpiAwarenessContext(context);}
    }
    readonly Callback callback;
    readonly Timer timer=new Timer{Interval=16};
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
        changed=(handle,ev,hwnd,obj,child,thread,time)=>{if(handle==listener && Active && hwnd!=window)lost=true;};callback=Key;mouseCallback=Mouse;send=writer;leave=release;
        timer.Tick+=(s,e)=>{
            if(!Active){if(autoGuest!=null)FollowPointer();return;}
            if(lost || GetForegroundWindow()!=window)Stop(false);
            else if(exiting && (held.Count==0 || ++ticks>=75))Stop(true);
            else if(DirectPointer && !exiting)Position(guestPosition);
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
        // Promote in place so Xephyr doesn't resume native input between modes.
        if(pointerOnly && window!=w)EndPointerOnly();
        observed=IntPtr.Zero;
        window=w;lost=false;exiting=false;ticks=0;
        hook=SetWindowsHookEx(13,callback,GetModuleHandle(null),0);
        if(!Active)return false;
        if(!Pointer(true,false) || GetForegroundWindow()!=window){
            Pointer(false,true);UnhookWindowsHookEx(hook);hook=IntPtr.Zero;EndPointerOnly();return false;
        }
        lastX=lastY=int.MinValue;vertical=horizontal=0;
        if(pointerOnly)pointerOnly=false;
        else if(DirectPointer){
            mouseHook=SetWindowsHookEx(14,mouseCallback,GetModuleHandle(null),0);
            if(mouseHook==IntPtr.Zero){
                Pointer(false,true);UnhookWindowsHookEx(hook);hook=IntPtr.Zero;return false;
            }
        }
        listener=SetWinEventHook(3,3,IntPtr.Zero,changed,0,0,0);timer.Start();return true;
    }
    public void Stop(bool activate){
        if(!Active){EndPointerOnly();return;}
        observed=window;blocked=true;
        if(mouseHook!=IntPtr.Zero){UnhookWindowsHookEx(mouseHook);mouseHook=IntPtr.Zero;}
        if(autoGuest==null)timer.Stop();if(listener!=IntPtr.Zero){UnhookWinEvent(listener);listener=IntPtr.Zero;}UnhookWindowsHookEx(hook);hook=IntPtr.Zero;
        Pointer(false,activate);held.Clear();send("release");leave(activate);
    }
    public void Dispose(){WatchPointer(null);Stop(false);timer.Dispose();}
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