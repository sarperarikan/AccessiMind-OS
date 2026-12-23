using System;
class TestKeyboard {
    static void Check(int vk,int scan,bool extended,int expected){
        if(Keyboard.Code(vk,scan,extended)!=expected)throw new Exception("Mapping "+vk);
    }
    static void CheckCapture(){
        const System.Reflection.BindingFlags f=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic;
        var t=typeof(Keyboard);
        var sent=new System.Collections.Generic.List<string>();
        var k=new Keyboard(sent.Add,delegate(bool b){});
        var area=t.GetField("area",f);
        var bounds=area.GetValue(k);
        bounds.GetType().GetField("right").SetValue(bounds,1920);
        bounds.GetType().GetField("bottom").SetValue(bounds,1200);
        area.SetValue(k,bounds);
        k.DirectPointer=true;
        t.GetField("window",f).SetValue(k,t.GetMethod("GetForegroundWindow",f|System.Reflection.BindingFlags.Static).Invoke(null,null));
        t.GetField("hook",f).SetValue(k,new IntPtr(1));
        t.GetField("confined",f).SetValue(k,true);
        var data=System.Runtime.InteropServices.Marshal.AllocHGlobal(32);
        try{
            for(int i=0;i<32;i+=4)System.Runtime.InteropServices.Marshal.WriteInt32(data,i,0);
            System.Runtime.InteropServices.Marshal.WriteInt32(data,0,37);
            System.Runtime.InteropServices.Marshal.WriteInt32(data,4,21);
            System.Runtime.InteropServices.Marshal.WriteInt16(data,10,120);
            foreach(int m in new[]{0x200,0x201,0x202,0x204,0x205,0x207,0x208,0x20a,0x20b,0x20c,0x20e}){
                var result=(IntPtr)t.GetMethod("Mouse",f).Invoke(k,new object[]{0,new IntPtr(m),data});
                if(result==IntPtr.Zero)throw new Exception("Windows received captured mouse event "+m);
            }
            string expected="p 37 21 1920 1200,m 1 1,m 1 0,m 3 1,m 3 0,m 2 1,m 2 0,m 4 1,m 4 0,m 9 1,m 9 0,m 7 1,m 7 0";
            if(string.Join(",",sent)!=expected)throw new Exception("Guest event mismatch");
            t.GetField("lost",f).SetValue(k,true);
            t.GetMethod("Mouse",f).Invoke(k,new object[]{0,new IntPtr(0x201),data});
            if(string.Join(",",sent)!=expected)throw new Exception("Guest received after focus lost");
        }finally{
            t.GetField("hook",f).SetValue(k,IntPtr.Zero);
            t.GetField("confined",f).SetValue(k,false);
            System.Runtime.InteropServices.Marshal.FreeHGlobal(data);
            k.Dispose();
        }
    }
    static void Main(){
        CheckCapture();
        if(Keyboard.Advance(150,105,100,0,200)!=155 || Keyboard.Advance(1,80,100,0,200)!=0 ||
           Keyboard.Advance(198,120,100,0,200)!=199)throw new Exception("Relative pointer");
        Console.WriteLine("PASS 11 exclusive mouse events and relative movement");
        Check(91,91,true,133);
        Check(92,92,true,134);
        Check(71,34,false,42);
        Check(71,0,false,42);
        Check(160,42,false,50);
        Check(161,54,false,62);
        Check(45,82,true,118);
        Check(45,82,false,90);
        Check(13,28,true,104);
        Check(13,28,false,36);
        Check(165,56,true,108);
        Check(0,23,false,31);
        Check(0,40,false,48);
        Check(0,26,false,34);
        Check(0,27,false,35);
        Check(0,39,false,47);
        Check(0,51,false,59);
        Check(0,52,false,60);
        var keys=new System.Collections.Generic.HashSet<int>();
        foreach(int[] scenario in new[]{new[]{64,50,5},new[]{134,62,12},new[]{105,62,6},new[]{37,64,3},new[]{133,62,12}}){
            keys.Clear();keys.Add(scenario[0]);keys.Add(scenario[1]);
            if(Keyboard.Mods(keys)!=scenario[2])throw new Exception("Modifier mapping");
        }
        var guest=new IntPtr(1);
        var other=new IntPtr(2);
        foreach(var top in new[]{guest,other,IntPtr.Zero})
        foreach(var under in new[]{guest,other,IntPtr.Zero})
        foreach(var blocked in new[]{true,false}){
            bool allowed=Keyboard.PointerAllowed(guest,top,under,blocked);
            if(allowed!=(top==guest && under==guest && !blocked))throw new Exception("Pointer isolation");
        }
        if(Keyboard.PointerAllowed(IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,false))throw new Exception("No guest");
        Console.WriteLine("PASS 18 mappings, 5 chords and 19 pointer routes");
    }
}