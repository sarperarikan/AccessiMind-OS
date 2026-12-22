using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

sealed partial class Wizard : Form {
    readonly string scan;
    readonly ComboBox language=Choice(), layout=Choice();
    static readonly string[] layoutIds={"tr","tr:f","us"};
    public string KeyboardLayout {get{return layoutIds[layout.SelectedIndex];}}
    readonly TextBox detected=Readout();
    Action refresh;
    readonly bool originalLanguage=PanelLanguage.English;
    readonly string[] titles={"Dil, klavye ve Linux kullanıcısı","Donanım ve depolama","Geçiş kısayolları","","","Seçimleri gözden geçirin"};
    readonly TableLayoutPanel[] pages=new TableLayoutPanel[6];
    readonly Control[] first=new Control[6];
    readonly Panel host=new Panel { Dock=DockStyle.Fill };
    readonly Label title=new Label { Dock=DockStyle.Top,AutoSize=true,Padding=new Padding(0,0,0,10) };
    readonly Button back=ActionButton("&Geri"), next=ActionButton("İ&leri");
    readonly TextBox name=new TextBox { MaxLength=31 };
    readonly TextBox password=Secret(), repeat=Secret();
    readonly TextBox summary=Readout();
    readonly ComboBox enterMod=Choice(), enterKey=Choice(), leaveMod=Choice(), leaveKey=Choice();
    static readonly uint[] mods={5,12,6,3};
    int page;
    public string UserName {get{return name.Text.Trim();}}
    public string Password {get;private set;}
    public uint EntryMods {get{return mods[enterMod.SelectedIndex];}}
    public uint EntryKey {get{return (uint)(65+enterKey.SelectedIndex);}}
    public uint ExitMods {get{return mods[leaveMod.SelectedIndex];}}
    public uint ExitKey {get{return (uint)(65+leaveKey.SelectedIndex);}}

    static Button ActionButton(string text){
        return new Button {Text=text,AutoSize=true,Padding=new Padding(6,4,6,4)};
    }
    static TextBox Secret(){
        return new TextBox {UseSystemPasswordChar=true,MaxLength=511};
    }
    static TextBox Readout(){
        return new TextBox {Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Height=124,WordWrap=true};
    }
    static ComboBox Choice(){
        return new ComboBox {DropDownStyle=ComboBoxStyle.DropDownList};
    }
    void Add(int index,string label,Control item){
        var pane=pages[index];
        int row=pane.RowCount++;
        pane.RowStyles.Add(item is ComboBox?new RowStyle(SizeType.Absolute,item.PreferredSize.Height+10):new RowStyle(SizeType.AutoSize));
        var caption=new Label {Text=label,AutoSize=true,Anchor=AnchorStyles.Left,TabIndex=2*row};
        item.TabIndex=2*row+1;
        item.Tag=caption;
        item.AccessibleName=label.Replace("&","");
        item.Anchor=AnchorStyles.Left|AnchorStyles.Right;
        pane.Controls.Add(caption,0,row);
        pane.Controls.Add(item,1,row);
        if(first[index]==null)first[index]=item;
    }
    void Note(int index,string text){
        var pane=pages[index];
        int row=pane.RowCount++;
        pane.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        var hint=new Label{Text=text,AutoSize=true,Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right,UseMnemonic=false,TabIndex=row*2,Padding=new Padding(0,6,0,8)};
        pane.Controls.Add(hint,0,row);
        pane.SetColumnSpan(hint,2);
    }
    void ButtonRow(int index,string text,Action action){
        var pane=pages[index];
        int row=pane.RowCount++;
        var button=ActionButton(text);
        pane.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        button.TabIndex=row*2;
        button.Click+=(s,e)=>action();
        pane.Controls.Add(button,0,row);
        pane.SetColumnSpan(button,2);
    }
    public Wizard(string scanSummary,string savedName,uint entryMods,uint entryKey,uint exitMods,uint exitKey){
        scan=scanSummary??"";
        Font=new Font("Segoe UI",11);
        AutoScaleMode=AutoScaleMode.Font;
        StartPosition=FormStartPosition.CenterScreen;
        MinimumSize=new Size(420,320);
        ClientSize=new Size(720,520);
        Padding=new Padding(14);
        MaximizeBox=true;
        host.TabIndex=0;
        var nav=new FlowLayoutPanel {Dock=DockStyle.Bottom,AutoSize=true,TabIndex=1,WrapContents=true};
        var cancel=ActionButton("&Vazgeç");
        cancel.DialogResult=DialogResult.Cancel;
        CancelButton=cancel;
        AcceptButton=next;
        nav.Controls.AddRange(new Control[]{back,next,cancel});
        Controls.AddRange(new Control[]{host,nav,title});
        for(int i=0;i<pages.Length;i++){
            var panel=new TableLayoutPanel{Dock=DockStyle.Fill,AutoScroll=false,ColumnCount=2,Visible=false};
            panel.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,38));
            panel.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,62));
            pages[i]=panel;
            host.Controls.Add(panel);
        }
        name.Text=Account.Valid(savedName??"")?savedName:"reader";
        language.Items.AddRange(new object[]{"Türkçe","English"});
        language.SelectedIndex=PanelLanguage.English?1:0;
        Add(0,"&Dil / Language",language);
        Add(0,"Linux klavye dü&zeni",layout);
        layout.AccessibleDescription="Dil değiştiğinde önerilen klavye seçilir. İsterseniz farklı bir düzen seçin.";
        SetLayouts(PanelLanguage.KeyboardLayout);
        Note(0,"Mevcut hesabınızı seçin veya yeni bir Linux kullanıcı adı girin. Küçük İngilizce harfle başlayın. Rakam, alt çizgi ve kısa çizgi de kullanabilirsiniz. En fazla 31 karakter girin.");
        Add(0,"&Kullanıcı adı",name);
        Add(0,"Yeni &parola (isteğe bağlı)",password);
        Add(0,"Parolayı &tekrarlayın",repeat);
        Note(0,"Boş bırakırsanız mevcut parola değişmez. Yeni hesapta parolayla oturum açma kapalı kalır. WSL açılırken Linux parolası sorulmaz.");
        password.AccessibleDescription="Mevcut parolayı korumak için boş bırakın.";
        detected.Text=scan;
        Add(1,"&Algılanan sistem ve önerilen profil",detected);
        ButtonRow(1,"İşlemci, &bellek ve depolama ayarları",()=>Hardware.Show(this));
        ButtonRow(1,"Windows &çalma aygıtları",()=>AudioDevices(0));
        ButtonRow(1,"Windows &mikrofon ve kayıt aygıtları",()=>AudioDevices(1));
        Note(1,"Otomatik ayarlarla ilerleyebilirsiniz. Ek klasör, masaüstü açıldığında bağlanır. Ortak WSL ayarları WSL tamamen kapatılıp açılınca uygulanır. Burada ayrıca kaydedilen donanım ayarları iptal edilse de korunur.");
        foreach(var c in new[]{enterMod,leaveMod})c.Items.AddRange(new object[]{"Alt+Shift","Windows+Shift","Ctrl+Shift","Ctrl+Alt"});
        foreach(var c in new[]{enterKey,leaveKey})for(char k='A';k<='Z';k++)c.Items.Add(k.ToString());
        SetChord(enterMod,enterKey,entryMods,entryKey,0);
        SetChord(leaveMod,leaveKey,exitMods,exitKey,1);
        Add(2,"Linux’a geçiş &tuşları",enterMod);
        Add(2,"Linux’a geçiş &harfi",enterKey);
        Add(2,"Windows’a dönüş t&uşları",leaveMod);
        Add(2,"Windows’a dönüş h&arfi",leaveKey);
        ButtonRow(2,"Varsayılan &kısayolları geri yükle",()=>{
            SetChord(enterMod,enterKey,5,71,0);
            SetChord(leaveMod,leaveKey,12,71,1);
            enterMod.Focus();
        });
        Note(2,"Linux’a geçiş için Alt+Shift+G, Windows’a dönüş için Windows+Shift+G önerilir. Ctrl+Alt, AltGr ile çakışabilir. Windows kısayol çakışması açılışta algılanırsa sihirbaza dönüp seçiminizi değiştirebilirsiniz.");
        AddFirstRun();
        Add(SummaryPage,"Başlatma &özeti",summary);
        summary.Height=230;
        Note(SummaryPage,"Değiştirmek için Geri düğmesini kullanın. Linux’u başlat düğmesiyle hesap ve kısayol seçimlerinizi uygulayın.");
        back.Click+=(s,e)=>ShowPage(page-1);
        next.Click+=(s,e)=>Advance();
        refresh=PanelLanguage.Bind(this);
        language.SelectedIndexChanged+=(s,e)=>{
            PanelLanguage.English=language.SelectedIndex==1;
            SetLayouts(PanelLanguage.English?"us":"tr");
            RefreshLanguage();
            ShowPage(0);
        };
        Shown+=(s,e)=>{RefreshLanguage();ShowPage(0);};
        FormClosing+=(s,e)=>{if(DialogResult!=DialogResult.OK)PanelLanguage.English=originalLanguage;};
        FormClosed+=(s,e)=>{password.Clear();repeat.Clear();};
    }
    void SetLayouts(string selected){
        layout.Items.Clear();
        layout.Items.AddRange(new object[]{PanelLanguage.T("Türkçe Q"),PanelLanguage.T("Türkçe F"),PanelLanguage.T("İngilizce (ABD)")});
        layout.SelectedIndex=Array.IndexOf(layoutIds,selected);
    }
    void RefreshLanguage(){
        refresh();
        TranslateFirstRun();
        detected.Text=PanelLanguage.Scan(scan);
        foreach(var pane in pages)foreach(Control item in pane.Controls){
            if(item.Tag==null || !(item is ComboBox || item is TextBox))continue;
            item.AccessibleName=((Label)item.Tag).Text.Replace("&","");
        }
    }
    static void SetChord(ComboBox modifier,ComboBox key,uint m,uint k,int fallback){
        var i=Array.IndexOf(mods,m);
        modifier.SelectedIndex=i<0?fallback:i;
        key.SelectedIndex=k>=65 && k<=90?(int)k-65:6;
    }
    void AudioDevices(int index){
        try{Process.Start(Path.Combine(Environment.SystemDirectory,"control.exe"),"mmsys.cpl,,"+index);}
        catch(Exception){MessageBox.Show(this,PanelLanguage.T("Windows ses paneli açılamadı. Windows Ayarları içindeki Ses bölümünü kullanın."),Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);}
    }
    void ShowPage(int target){
        pages[page].Visible=false;
        page=target;
        title.Text=(page+1)+" / "+pages.Length+"   "+PanelLanguage.T(titles[page]);
        Text="AccessiMind OS • "+title.Text;
        back.Enabled=page>0;
        next.Text=page==SummaryPage?PanelLanguage.T("&Linux’u başlat"):PanelLanguage.T("İ&leri");
        if(page==WifiPage)RefreshNetwork();
        if(page==SummaryPage){
            summary.Text=PanelLanguage.T("Dil   ")+language.Text+"\r\n"+
                PanelLanguage.T("Linux klavye düzeni   ")+layout.Text+"\r\n"+
                PanelLanguage.T("Linux kullanıcısı   ")+UserName+"\r\n"+
                (password.TextLength==0?PanelLanguage.T("Yeni parola atanmayacak."):PanelLanguage.T("Linux parolası ayarlanacak."))+
                PanelLanguage.T("\r\nLinux’a geçiş   ")+enterMod.Text+"+"+enterKey.Text+
                PanelLanguage.T("\r\nWindows’a dönüş   ")+leaveMod.Text+"+"+leaveKey.Text+AccessibilitySummary()+
                PanelLanguage.T("\r\n\r\nSistem taraması\r\n")+PanelLanguage.Scan(scan);
            summary.Select(0,0);
        }
        pages[page].Visible=true;
        pages[page].AutoScroll=true;
        first[page].Focus();
    }
    void Error(Control target,string message){
        MessageBox.Show(this,message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);
        target.Focus();
    }
    static bool Reserved(uint m,uint k){return m==12 && (k=='L' || k=='S');}
    void Advance(){
        if(page==0){
            if(!Account.Valid(UserName)){Error(name,PanelLanguage.T("Geçerli bir Linux kullanıcı adı girin. root ve nobody kullanılamaz."));return;}
            if(password.Text!=repeat.Text){Error(repeat,PanelLanguage.T("Parolalar eşleşmiyor. İkinci parolayı tekrar girin."));return;}
            if(!Account.ValidPassword(password.Text)){Error(password,PanelLanguage.T("Parola iki nokta veya satır sonu içeremez. En fazla 511 UTF-8 bayt kullanın."));return;}
        }
        if(page==2){
            if(EntryMods==ExitMods && EntryKey==ExitKey){Error(leaveMod,PanelLanguage.T("Geçiş ve dönüş kısayolları farklı olmalı."));return;}
            if(Reserved(EntryMods,EntryKey)||Reserved(ExitMods,ExitKey)){
                Error(Reserved(EntryMods,EntryKey)?enterKey:leaveKey,PanelLanguage.T("Windows sistem kısayoluyla çakışıyor. Başka bir harf seçin."));return;
            }
        }
        if(page<SummaryPage){ShowPage(page+1);return;}
        Password=password.Text;
        DialogResult=DialogResult.OK;
    }
    protected override void Dispose(bool disposing){
        if(disposing)Password=null;
        base.Dispose(disposing);
    }
}
