using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Net;
using System.Web.Script.Serialization;
using System.Collections.Generic;

internal static class Bridge {
    static readonly JavaScriptSerializer Json=new JavaScriptSerializer{ MaxJsonLength=16777216, RecursionLimit=64 };
    static readonly Encoding Utf8=new UTF8Encoding(false,true);

    static HttpWebResponse Request(byte[] payload=null) {
        var req=(HttpWebRequest)WebRequest.Create("http://127.0.0.1:11434"+(payload==null?"/api/tags":"/v1/chat/completions"));
        req.Proxy=null;
        req.AllowAutoRedirect=false;
        req.Timeout=req.ReadWriteTimeout=payload==null?2500:120000;
        req.ServicePoint.Expect100Continue=false;
        if(payload!=null){
            req.Method="POST";
            req.ContentType="application/json";
            req.ContentLength=payload.Length;
            using(var s=req.GetRequestStream())s.Write(payload,0,payload.Length);
        }
        var res=(HttpWebResponse)req.GetResponse();
        if(res.StatusCode!=HttpStatusCode.OK){res.Dispose();throw new IOException();}
        return res;
    }
    static Dictionary<string,object> LocalModels(){
        var result=new Dictionary<string,object>(StringComparer.Ordinal);
        using(var res=Request())
        using(var stream=res.GetResponseStream())
        using(var data=new MemoryStream()){
            byte[] b=new byte[8192];
            int n;
            while((n=stream.Read(b,0,b.Length))>0){
                if(data.Length+n>2097152)throw new IOException();
                data.Write(b,0,n);
            }
            var tags=Json.Deserialize<Dictionary<string,object>>(Utf8.GetString(data.ToArray()));
            foreach(Dictionary<string,object> m in (System.Collections.IEnumerable)tags["models"]){
                string id=m["name"] as string;
                if(String.IsNullOrEmpty(id) || id.IndexOf("cloud",StringComparison.OrdinalIgnoreCase)>=0
                    || m.ContainsKey("remote_model") || m.ContainsKey("remote_host")
                    || !Regex.IsMatch(id,@"\A[A-Za-z0-9][A-Za-z0-9._/:-]{0,255}\z"))continue;
                result[id]=new {name=id,model=id};
            }
        }
        return result;
    }
    static void Reply(BinaryWriter w,int status,object obj){
        byte[] bytes=Utf8.GetBytes(Json.Serialize(obj));
        w.Write((ushort)status);w.Write((byte)0);
        w.Write(bytes.Length);w.Write(bytes);w.Write(0);w.Flush();
    }
    static void Exchange(BinaryWriter w,int op,byte[] body){
        bool started=false;
        try {
            var local=LocalModels();
            if(op==1){Reply(w,200,new {models=local.Values});return;}
            if(op==2){
                var items=new List<object>();
                foreach(string id in local.Keys)items.Add(new {id=id,@object="model",owned_by="ollama"});
                Reply(w,200,new {@object="list",data=items});return;
            }
            var chat=Json.Deserialize<Dictionary<string,object>>(Utf8.GetString(body));
            object raw;
            string idText=chat.TryGetValue("model",out raw)?raw as string:null;
            if(String.IsNullOrEmpty(idText) || !local.ContainsKey(idText)){
                Reply(w,403,new {error="Select an installed local model by its full name."});return;
            }
            // Canonicalize once, stripping unknown directives and credentials.
            var payload=new Dictionary<string,object>{{"model",idText}};
            foreach(string name in new[]{"messages","tools","tool_choice","stream","stream_options","temperature","max_tokens","max_completion_tokens","top_p","stop","response_format","seed","parallel_tool_calls"}){
                if(chat.TryGetValue(name,out raw))payload[name]=raw;
            }
            // The step planner needs structured output within its 512-token budget.
            if(idText=="gemma4:e2b")payload["reasoning_effort"]="none";
            using(var res=Request(Utf8.GetBytes(Json.Serialize(payload))))
            using(var s=res.GetResponseStream()){
                started=true;
                w.Write((ushort)200);w.Write((byte)(res.ContentType.StartsWith("text/event-stream")?1:0));
                w.Flush();
                byte[] block=new byte[8192];
                int n;
                while((n=s.Read(block,0,block.Length))>0){
                    w.Write(n);w.Write(block,0,n);w.Flush();
                }
            }
        }catch(Exception){
            if(!started)Reply(w,502,new {error="Local Ollama request failed."});
        }finally{
            if(started){w.Write(0);w.Flush();}
        }
    }
    static int Main(string[] args){
        if(args.Length!=2 || !Regex.IsMatch(args[0],@"\A[a-z][a-z0-9_-]{0,30}\z") || args[0]=="root")return 2;
        try {
            using(var owner=Process.GetProcessById(int.Parse(args[1]))){
                owner.EnableRaisingEvents=true;
                owner.Exited+=(s,e)=>Environment.Exit(0);
                if(owner.HasExited)return 0;
                string code;
                using(var file=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("relay")))
                    code="import base64;exec(base64.b64decode('"+Convert.ToBase64String(Utf8.GetBytes(file.ReadToEnd()))+"'))";
                var info=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"wsl.exe"),
                    "-d AccessiMind-OS --cd / -u "+args[0]+" -e /usr/bin/python3 -I -c \""+code+"\""){
                    UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,RedirectStandardOutput=true};
                using(var child=Process.Start(info)){
                    var reader=new BinaryReader(child.StandardOutput.BaseStream);
                    var writer=new BinaryWriter(child.StandardInput.BaseStream);
                    for(;;){
                        int op=reader.ReadByte();
                        int size=reader.ReadInt32();
                        if(op<1||op>3||size<0||size>16777216)return 3;
                        byte[] data=reader.ReadBytes(size);
                        if(data.Length!=size)return 3;
                        Exchange(writer,op,data);
                    }
                }
            }
        }catch(Exception){return 1;}
    }
}

