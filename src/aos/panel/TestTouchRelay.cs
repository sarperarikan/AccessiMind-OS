using System;
using System.Collections.Generic;
class TestTouchRelay {
    static void Main(){
        var events=new List<string>();
        var stream=new TouchRelay.Frames(events.Add);
        stream.Add(1,2,1,false,"[1,0.1,0.2]",0.6);
        if(events.Count!=0)throw new Exception("Split frame");
        stream.Add(1,0,1,false,"[2,0.9,0.2]",0.6);
        if(events.Count!=1 || !events[0].Contains("[[1,0.1,0.2],[2,0.9,0.2]]") || !events[0].Contains("\"aspect\":0.6"))throw new Exception("Hybrid contacts");
        stream.Add(2,2,2,false,"",0.6);
        if(!events[1].Contains("\"contacts\":[]"))throw new Exception("Release");
        stream.Add(3,2,1,false,"[1,0.1,0.2]",0.6);
        stream.Add(4,0,1,false,"",0.6);
        if(!events[2].Contains("\"cancel\":true"))throw new Exception("Missing continuation");
        stream.Add(5,1,1,true,"",1);
        if(!events[3].Contains("\"cancel\":true"))throw new Exception("Palm rejection");
        if(TouchRelay.Normalize(512,0,1024,16)!=0.5 || TouchRelay.Normalize(255,-2,2,8)!=0.25)throw new Exception("Axis");
        Console.WriteLine("PASS contact assembly, release, lost packet, cancel, signed/unsigned axes");
    }
}
