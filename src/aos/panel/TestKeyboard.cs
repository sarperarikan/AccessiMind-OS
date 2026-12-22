using System;
class TestKeyboard {
    static void Check(int vk,int scan,bool extended,int expected){
        if(Keyboard.Code(vk,scan,extended)!=expected)throw new Exception("Mapping "+vk);
    }
    static void Main(){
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
        Console.WriteLine("PASS 18 mappings and 5 chords");
    }
}