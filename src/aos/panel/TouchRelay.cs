// AccessiMind TouchWiz. Windows Precision Touchpad digitizer reports only.
// HID usage mapping follows TouchWiz Access by AccessiMind Contributors (GPL-2.0-or-later).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;

sealed class TouchRelay {
    const int Digitizer=13, Touchpad=5, Limit=65536;
    [StructLayout(LayoutKind.Sequential)]
    struct Registration { public ushort page,usage; public uint flags; public IntPtr target; }
    [DllImport("user32.dll")] static extern bool RegisterRawInputDevices(ref Registration d,uint count,uint size);
    [DllImport("user32.dll")] static extern uint GetRawInputData(IntPtr input,uint what,[Out] byte[] bytes,ref uint length,uint header);
    [DllImport("user32.dll",EntryPoint="GetRawInputDeviceInfoW")] static extern uint DeviceInfo(IntPtr device,uint what,[Out] byte[] bytes,ref uint length);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindowEx(IntPtr parent,IntPtr after,string name,string title);
    [DllImport("user32.dll")] static extern int GetMessageTime();
    [DllImport("kernel32.dll")] static extern ulong GetTickCount64();
    [DllImport("hid.dll")] static extern int HidP_GetCaps(byte[] desc,[Out] ushort[] caps);
    [DllImport("hid.dll")] static extern int HidP_GetValueCaps(int type,[Out] byte[] caps,ref ushort count,byte[] desc);
    [DllImport("hid.dll")] static extern int HidP_GetButtonCaps(int type,[Out] byte[] caps,ref ushort count,byte[] desc);
    [DllImport("hid.dll")] static extern uint HidP_MaxDataListLength(int type,byte[] desc);
    [DllImport("hid.dll")] static extern int HidP_GetData(int type,[Out] byte[] data,ref uint count,byte[] desc,byte[] report,int length);

    static readonly CultureInfo Inv=CultureInfo.InvariantCulture;
    internal static double Normalize(uint raw,int min,int max,int bits){
        if(bits<1 || bits>32 || min>=max)throw new FormatException();
        long value=raw;
        if(min<0)value=((int)raw<<(32-bits))>>(32-bits);
        if(value<min || value>max)throw new FormatException();
        return (value-(double)min)/(max-(double)min);
    }

    // On hybrid devices count describes the entire scan. Only the first packet carries it.
    internal sealed class Frames {
        readonly Action<string> send;
        int remaining,seq;
        uint scan;
        string pending="";
        bool rejected;
        public Frames(Action<string> writer){send=writer;}
        public void Cancel(){
            remaining=0;pending="";rejected=false;
            send("touch {\"cancel\":true}");
        }
        public void Add(uint tick,int count,int slots,bool invalid,string contacts,double aspect){
            if(remaining>0 && (scan!=tick || count!=0)){
                Cancel();
                if(count==0)return;
            }
            if(count<0 || count>10 || slots<=0){Cancel();return;}
            if(remaining==0){remaining=count;scan=tick;}
            if(contacts.Length>0)pending+=(pending.Length>0?",":"")+contacts;
            rejected|=invalid;
            remaining=Math.Max(0,remaining-slots);
            if(remaining!=0)return;
            if(rejected){Cancel();return;}
            send(String.Format(Inv,"touch {{\"seq\":{0},\"time\":{1},\"aspect\":{2:0.######},\"contacts\":[{3}]}}",
                ++seq,GetTickCount64(),aspect,pending));
            pending="";
        }
    }

    sealed class Slot {
        public int id=-1,tip=-1,confidence=-1;
        public Axis x,y;
        public bool Complete {get{return id>=0 && tip>=0 && x!=null && y!=null;}}
    }
    sealed class Axis {
        public int index,min,max,bits;
        public long span,unit;
        public double Read(Dictionary<int,uint> data){return Normalize(data[index],min,max,bits);}
    }
    sealed class Layout {
        public int count=-1,scan=-1;
        public readonly List<int> buttons=new List<int>();
        public readonly Dictionary<int,Slot> links=new Dictionary<int,Slot>();
        public void Field(int page,int usage,int link,int index,byte[] caps,int start){
            if(page==9){buttons.Add(index);return;}
            if(page==Digitizer && usage==0x54){count=index;return;}
            if(page==Digitizer && usage==0x56){scan=index;return;}
            Slot slot;
            if(!links.TryGetValue(link,out slot))links[link]=slot=new Slot();
            if(page==Digitizer){
                if(usage==0x51)slot.id=index;
                if(usage==0x42)slot.tip=index;
                if(usage==0x47)slot.confidence=index;
            }else if(page==1 && (usage==0x30 || usage==0x31)){
                var axis=new Axis{index=index,bits=BitConverter.ToUInt16(caps,start+18),
                    min=BitConverter.ToInt32(caps,start+40),max=BitConverter.ToInt32(caps,start+44),
                    unit=BitConverter.ToInt64(caps,start+32),
                    span=(long)BitConverter.ToInt32(caps,start+52)-BitConverter.ToInt32(caps,start+48)};
                if(usage==0x30)slot.x=axis;else slot.y=axis;
            }
        }
        static bool On(Dictionary<int,uint> values,int index){
            uint v;return values.TryGetValue(index,out v) && (v&1)!=0;
        }
        public void Decode(Dictionary<int,uint> values,Frames output){
            int slots=0;
            var contacts=new List<string>();
            double aspect=1;
            bool invalid=buttons.Exists(i=>On(values,i));
            foreach(var slot in links.Values){
                if(!slot.Complete)continue;
                slots++;
                if(slot.x.span>0 && slot.y.span>0 && slot.x.unit==slot.y.unit)
                    aspect=Math.Min(10,Math.Max(0.1,(double)slot.y.span/slot.x.span));
                if(!On(values,slot.tip))continue;
                if(slot.confidence>=0 && !On(values,slot.confidence)){invalid=true;continue;}
                contacts.Add(String.Format(Inv,"[{0},{1:0.######},{2:0.######}]",values[slot.id],
                    slot.x.Read(values),slot.y.Read(values)));
            }
            if(slots!=0)output.Add(values[scan],(int)values[count],slots,invalid,String.Join(",",contacts),aspect);
        }
    }

    sealed class Pad {
        readonly byte[] desc,items,report;
        readonly Dictionary<byte,Layout> reports=new Dictionary<byte,Layout>();
        readonly Dictionary<int,uint> values=new Dictionary<int,uint>();
        public Pad(IntPtr handle){
            uint length=0;
            if(DeviceInfo(handle,0x20000005,null,ref length)!=0 || length==0 || length>Limit)throw new FormatException();
            desc=new byte[length];
            if(DeviceInfo(handle,0x20000005,desc,ref length)!=desc.Length)throw new FormatException();
            var caps=new ushort[32]; // HIDP_CAPS
            if(HidP_GetCaps(desc,caps)<0 || caps[0]!=Touchpad || caps[1]!=Digitizer || caps[2]==0)throw new FormatException();
            report=new byte[caps[2]];
            Fields(caps[23],true);
            Fields(caps[24],false);
            uint max=HidP_MaxDataListLength(0,desc);
            if(max==0 || max>4096)throw new FormatException();
            items=new byte[max*8];
        }
        void Fields(ushort count,bool button){
            if(count==0)return;
            if(count>4096)throw new FormatException();
            // HIDP_BUTTON_CAPS and HIDP_VALUE_CAPS share a 72-byte ABI and range union at 56.
            var caps=new byte[count*72];
            if((button?HidP_GetButtonCaps(0,caps,ref count,desc):HidP_GetValueCaps(0,caps,ref count,desc))<0)throw new FormatException();
            for(int i=0;i<count*72;i+=72){
                if(caps[i+3]!=0)continue;
                int page=BitConverter.ToUInt16(caps,i),link=BitConverter.ToUInt16(caps,i+6);
                int usage=BitConverter.ToUInt16(caps,i+56),index=BitConverter.ToUInt16(caps,i+68);
                int last=caps[i+12]==0?usage:BitConverter.ToUInt16(caps,i+58);
                if(last-usage>256 || (last>usage && last-usage!=BitConverter.ToUInt16(caps,i+70)-index))continue;
                byte id=caps[i+2];
                Layout layout;
                if(!reports.TryGetValue(id,out layout))reports[id]=layout=new Layout();
                for(;usage<=last;usage++,index++)layout.Field(page,usage,link,index,caps,i);
            }
        }
        public void Parse(byte[] packet,int offset,int size,Frames output){
            Layout layout;
            if(size!=report.Length || !reports.TryGetValue(packet[offset],out layout) || layout.count<0 || layout.scan<0)return;
            Buffer.BlockCopy(packet,offset,report,0,size);
            uint count=(uint)items.Length/8;
            if(HidP_GetData(0,items,ref count,desc,report,size)<0){output.Cancel();return;}
            values.Clear();
            for(int i=0;i<count*8;i+=8)values[BitConverter.ToUInt16(items,i)]=BitConverter.ToUInt32(items,i+4);
            layout.Decode(values,output);
        }
    }

    readonly Action<string> send;
    readonly Action<string> warn;
    readonly Frames frames;
    IntPtr device;
    Pad pad;
    bool registered,conflict,muted;
    int started,lastContact;
    public bool Ready {get;set;}
    public TouchRelay(Action<string> writer,Action<string> status){
        send=writer;warn=status;
        frames=new Frames(line=>{
            muted=!line.Contains("\"cancel\"");
            lastContact=Environment.TickCount;
            send(line);
        });
    }
    public bool SuppressMouse(){
        return registered && muted && unchecked((uint)(Environment.TickCount-lastContact))<120;
    }
    public void Update(IntPtr window,bool active){
        bool wanted=Ready && active;
        if(wanted==registered)return;
        var request=new Registration{page=Digitizer,usage=Touchpad,flags=wanted?0x2100u:1u,target=wanted?window:IntPtr.Zero};
        registered=RegisterRawInputDevices(ref request,1,(uint)Marshal.SizeOf(request)) && wanted;
        started=Environment.TickCount;
        conflict=muted=false;device=IntPtr.Zero;pad=null;
        if(!wanted)frames.Cancel();
    }
    static bool NvdaOwnsPad(){
        const string name="TouchWizAccessInput";
        return FindWindowEx(IntPtr.Zero,IntPtr.Zero,name,null)!=IntPtr.Zero ||
               FindWindowEx(new IntPtr(-3),IntPtr.Zero,name,null)!=IntPtr.Zero;
    }
    public void Receive(int message,IntPtr input){
        if(!registered || unchecked(GetMessageTime()-started)<0)return;
        if(message==0xfe){
            if(input==device){frames.Cancel();device=IntPtr.Zero;pad=null;}
            return;
        }
        if(NvdaOwnsPad()){
            if(!conflict){
                frames.Cancel();
                warn(PanelLanguage.English?"Turn off NVDA TouchWiz touchpad navigation before using Linux gestures.":
                    "Linux hareketlerini kullanmak için NVDA TouchWiz dokunmatik yüzey dolaşımını kapatın.");
            }
            conflict=true;return;
        }
        conflict=false;
        uint header=(uint)(8+IntPtr.Size*2),length=0;
        if(GetRawInputData(input,0x10000003,null,ref length,header)!=0 || length<=header+8 || length>Limit)return;
        var packet=new byte[length];
        if(GetRawInputData(input,0x10000003,packet,ref length,header)!=packet.Length || BitConverter.ToInt32(packet,0)!=2)return;
        var handle=IntPtr.Size==8?new IntPtr(BitConverter.ToInt64(packet,8)):new IntPtr(BitConverter.ToInt32(packet,8));
        int start=(int)header+8,size=BitConverter.ToInt32(packet,(int)header),count=BitConverter.ToInt32(packet,(int)header+4);
        if(handle==IntPtr.Zero || count<1 || count>256 || size<1 || (long)count*size>packet.Length-start)return;
        try{
            if(device!=handle){
                if(device!=IntPtr.Zero)frames.Cancel();
                device=handle;pad=null;
                pad=new Pad(handle);
            }
            if(pad!=null)for(int i=0;i<count;i++)pad.Parse(packet,start+size*i,size,frames);
        }catch(FormatException){frames.Cancel();}
        catch(KeyNotFoundException){frames.Cancel();}
    }
}
