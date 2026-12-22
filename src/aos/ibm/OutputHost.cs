using System;
using System.IO;
using System.Diagnostics;

internal static partial class Host {
    static void Taper(byte[] pcm) {
        int frames=pcm.Length/2, width=Math.Min(44,frames/2);
        for(int i=0;i<width;i++){
            double gain=(1-Math.Cos(Math.PI*i/width))/2;
            Scale(pcm,2*i,gain);
            Scale(pcm,2*(frames-i-1),gain);
        }
    }
    static void Scale(byte[] pcm,int offset,double gain) {
        short sample=(short)Math.Round(BitConverter.ToInt16(pcm,offset)*gain);
        pcm[offset]=(byte)sample;
        pcm[offset+1]=(byte)(sample>>8);
    }
    static int Output(Process child) {
        DirectOutput device=null;
        var reply=child.StandardInput.BaseStream;
        try {
            string line;
            while((line=child.StandardOutput.ReadLine())!=null){
                byte result=2;
                try {
                    if(line=="X"){
                        if(device!=null)device.Dispose();
                        device=null;
                        result=1;
                    }else{
                        if(device==null)device=new DirectOutput();
                        if(line.StartsWith("F ")){
                            byte[] pcm=Speak(line.Substring(2));
                            if(pcm.Length==0)throw new InvalidDataException();
                            Taper(pcm);
                            device.Feed(pcm);
                        }else if(line.StartsWith("B ")){
                            int ms=int.Parse(line.Substring(2));
                            if(ms<0 || ms>10000)throw new InvalidDataException();
                            if(ms>0)device.Feed(new byte[(ms*Eci.SampleRate/1000)*2]);
                        }else if(line=="S")device.Stop();
                        else if(line=="P" || line=="R")device.Pause(line=="P");
                        else if(line!="Q")throw new InvalidDataException();
                        result=device.Idle?(byte)1:(byte)0;
                    }
                }catch(Exception){result=2;}
                reply.WriteByte(result);
                reply.Flush();
            }
            return 0;
        }finally{if(device!=null)device.Dispose();}
    }
}