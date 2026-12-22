using System;
using System.IO;
using System.Threading;
using System.Runtime.InteropServices;

// Host announcements remain independent of WSLg audio. Never interrupt unrelated NVDA speech.
internal static class Announce
{
    static readonly object Gate = new object();
    static readonly AutoResetEvent Changed = new AutoResetEvent(false);
    static string pending;
    static Thread worker;
    static dynamic voice;
    static IntPtr module;
    delegate int Test();
    delegate int Speak([MarshalAs(UnmanagedType.LPWStr)] string text);
    static Test running;
    static Speak speak;
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode)]
    static extern IntPtr LoadLibraryEx(string path, IntPtr file, uint flags);
    [DllImport("kernel32.dll", ExactSpelling=true, CharSet=CharSet.Ansi)]
    static extern IntPtr GetProcAddress(IntPtr handle, string name);

    public static void Say(string text)
    {
        if(String.IsNullOrWhiteSpace(text)) return;
        lock(Gate) {
            pending=text;
            if(worker==null) {
                worker=new Thread(Loop){IsBackground=true,Name="AccessiMind speech"};
                worker.SetApartmentState(ApartmentState.STA);
                worker.Start();
            }
            Changed.Set();
        }
    }
    public static void Stop()
    {
        lock(Gate) {
            pending=null;
            if(worker!=null) Changed.Set();
        }
    }
    static bool Controller()
    {
        foreach(var dir in new[]{Environment.SpecialFolder.ProgramFiles,Environment.SpecialFolder.ProgramFilesX86}) {
            var root=Environment.GetFolderPath(dir);
            if(String.IsNullOrEmpty(root))continue;
            foreach(var name in new[]{"nvdaControllerClient64.dll",@"x64\nvdaControllerClient.dll","nvdaControllerClient.dll"}) {
                var path=Path.Combine(root,"NVDA",name);
                if(!File.Exists(path))continue;
                module=LoadLibraryEx(path,IntPtr.Zero,0x900);
                if(module==IntPtr.Zero)continue;
                var test=GetProcAddress(module,"nvdaController_testIfRunning");
                var say=GetProcAddress(module,"nvdaController_speakText");
                if(test==IntPtr.Zero || say==IntPtr.Zero)continue;
                running=(Test)Marshal.GetDelegateForFunctionPointer(test,typeof(Test));
                speak=(Speak)Marshal.GetDelegateForFunctionPointer(say,typeof(Speak));
                return true;
            }
        }
        return false;
    }
    static object CreateVoice(bool english)
    {
        dynamic v=Activator.CreateInstance(Type.GetTypeFromProgID("SAPI.SpVoice",true));
        try {
            dynamic tokens=v.GetVoices(english?"Language=409":"Language=41F","");
            if(tokens.Count>0)v.Voice=tokens.Item(0);
        }catch(Exception){} // Default voice when the requested token cannot load.
        return v;
    }
    static void Loop()
    {
        bool nvda=false, voiceEnglish=false;
        try{nvda=Controller();}catch(Exception){}
        while(Changed.WaitOne()) {
            string text;
            lock(Gate){text=pending;}
            try {
                if(text==null) {
                    if(voice!=null)voice.Speak("",19);
                    continue;
                }
                if(nvda && running()==0 && speak(text)==0)continue;
            }catch(Exception){nvda=false;}
            try {
                if(voice==null || voiceEnglish!=PanelLanguage.English){
                    if(voice!=null)voice.Speak("",19);
                    voiceEnglish=PanelLanguage.English;
                    voice=CreateVoice(voiceEnglish);
                }
                lock(Gate){if(text!=pending)continue;}
                voice.Speak(text,19); // Async, purge own previous status, plain text.
            }catch(Exception){voice=null;} // Visible status remains available in the panel.
        }
    }
}