using System;
using System.Drawing;
using System.Windows.Forms;

// Keep a single button and handler per action. The native tree exposes levels,
// selection and expanded state to UI Automation even in high contrast.
internal sealed class Navigation {
    readonly FlowLayoutPanel commands;
    readonly TextBox log;
    readonly TreeView tree=new TreeView{Dock=DockStyle.Left,HideSelection=false,ShowNodeToolTips=true,TabIndex=1};
    readonly Button toggle=new Button{AutoSize=true,Dock=DockStyle.Top,TabIndex=0,TextAlign=ContentAlignment.MiddleLeft};
    readonly GroupBox panel=new GroupBox{Dock=DockStyle.Fill,TabIndex=2};
    readonly ImageList images=new ImageList{ColorDepth=ColorDepth.Depth32Bit};
    readonly string[,] groups={
        {"Oturum","Session","\uE7E8"},
        {"Erişilebilirlik","Accessibility","\uE776"},
        {"Donanım ve ses","Hardware and audio","\uE767"},
        {"Uygulamalar","Applications","\uE71D"},
        {"Klavye","Keyboard","\uE765"},
        {"Dosya paylaşımı","File sharing","\uE8B7"},
        {"Pano","Clipboard","\uE77F"},
        {"Yardım","Help","\uE897"}
    };
    static string T(string tr,string en){return PanelLanguage.English?en:tr;}
    bool open=true;
    Control previous;
    TreeNode current;
    public int Group;

    public Navigation(Form owner,FlowLayoutPanel commands,TextBox log){
        this.commands=commands;this.log=log;
        log.TabIndex=3;log.Dock=DockStyle.Bottom;
        panel.Controls.Add(commands);
        owner.Controls.Add(panel);owner.Controls.Add(tree);owner.Controls.Add(toggle);owner.Controls.Add(log);
        for(int i=0;i<groups.GetLength(0);i++)tree.Nodes.Add(new TreeNode(groups[i,0],i,i));
        tree.ImageList=images;
        tree.AfterSelect+=(s,e)=>Display(e.Node);
        tree.NodeMouseDoubleClick+=(s,e)=>{if(e.Node.Parent!=null)Activate(e.Node);};
        tree.KeyDown+=(s,e)=>{
            if(e.KeyCode!=Keys.Enter && e.KeyCode!=Keys.Space)return;
            e.SuppressKeyPress=true;
            Activate(tree.SelectedNode);
        };
        toggle.Click+=(s,e)=>{previous=toggle;Show(!open);};
        owner.Resize+=(s,e)=>Resize(owner);
        owner.SystemColorsChanged+=(s,e)=>Icons();
        owner.FontChanged+=(s,e)=>{Icons();Resize(owner);};
        owner.Disposed+=(s,e)=>images.Dispose();
        Icons();Resize(owner);
    }
    void Icons(){
        int side=Math.Min(96,Math.Max(18,tree.Font.Height));
        images.Images.Clear();images.ImageSize=new Size(side,side);
        tree.ItemHeight=side+10;
        using(var font=new Font("Segoe MDL2 Assets",side*.8f,GraphicsUnit.Pixel)){
            for(int i=0;i<groups.GetLength(0);i++){
                using(var bmp=new Bitmap(side,side)){
                    using(var g=Graphics.FromImage(bmp)){
                        g.Clear(SystemColors.Window);
                        TextRenderer.DrawText(g,groups[i,2],font,new Rectangle(0,0,side,side),
                            SystemColors.WindowText,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPadding);
                    }
                    var handle=images.Handle;
                    images.Images.Add(bmp);
                }
            }
        }
    }
    void Resize(Form owner){
        int width=owner.ClientSize.Width;
        tree.Width=Math.Min(width/2,tree.Font.Height*16);
        log.Height=Math.Min(owner.ClientSize.Height/3,log.Font.Height*6);
        int max=Math.Max(110,width-(open?tree.Width:0)-64);
        foreach(Button b in commands.Controls)b.MaximumSize=new Size(max,0);
    }
    public void Add(Button b){
        commands.Controls.Add(b);
        TreeNode node=new TreeNode("",Group,Group){Tag=b};
        tree.Nodes[Group].Nodes.Add(node);
        b.Tag=node;
        b.TextChanged+=(s,e)=>Caption(node);
        b.EnabledChanged+=(s,e)=>Caption(node);
        Caption(node);
    }
    void Caption(TreeNode node){
        Button b=(Button)node.Tag;
        node.Text=b.Text.Replace("&","")+(b.Enabled?"":T(" (kullanılamıyor)"," (unavailable)"));
        node.ToolTipText=node.Text;
    }
    public void Translate(){
        for(int i=0;i<tree.Nodes.Count;i++){
            tree.Nodes[i].Text=groups[i,PanelLanguage.English?1:0];
            foreach(TreeNode node in tree.Nodes[i].Nodes)Caption(node);
        }
        tree.AccessibleName=T("Denetim menüsü","Control menu");
        tree.AccessibleDescription=T("Sağ okla açın, sol okla daraltın. Enter ile çalıştırın. F6 ile bölüm değiştirin.",
            "Right expands, left collapses. Enter activates. F6 switches sections.");
        Title();
        if(tree.SelectedNode==null)tree.SelectedNode=tree.Nodes[0];
        Display(tree.SelectedNode);
    }
    void Title(){
        toggle.Text=open?T("&Menüyü gizle (Alt+M, F6)","Hide &menu (Alt+M, F6)"):T("&Menüyü aç (Alt+M)","Open &menu (Alt+M)");
    }
    void Display(TreeNode node){
        if(node==null)return;
        TreeNode root=node.Parent??node;
        panel.Text=root.Text;
        if(current==root)return;
        current=root;
        commands.SuspendLayout();
        foreach(Button b in commands.Controls)b.Visible=((TreeNode)b.Tag).Parent==root;
        commands.ResumeLayout(true);
        commands.AutoScrollPosition=Point.Empty;
    }
    void Activate(TreeNode node){
        if(node==null)return;
        if(node.Parent==null){node.Toggle();return;}
        Button b=(Button)node.Tag;
        if(b.Enabled)b.PerformClick();
    }
    public void FocusCommand(Button b){
        TreeNode node=(TreeNode)b.Tag;
        tree.SelectedNode=node.Parent;Display(node);
        b.Focus();
    }
    void Show(bool visible){
        open=visible;tree.Visible=visible;Title();Resize(toggle.FindForm());
        if(visible){tree.Focus();tree.SelectedNode.EnsureVisible();}
        else if(previous is Button && previous.Tag is TreeNode && previous.Enabled)FocusCommand((Button)previous);
        else if(previous!=null && previous.CanFocus)previous.Focus();
        else toggle.Focus();
    }
    public bool Key(Keys keys){
        if(keys==(Keys.Alt|Keys.M)){
            if(tree.Focused)Show(false);
            else{previous=toggle.FindForm().ActiveControl;Show(true);}
            return true;
        }
        if(keys==Keys.Escape && tree.Focused){Show(false);return true;}
        if(keys!=Keys.F6 && keys!=(Keys.Shift|Keys.F6))return false;
        bool back=keys!=Keys.F6;
        if(tree.Focused && back || panel.ContainsFocus && !back){log.Focus();return true;}
        if(tree.Focused || log.Focused && back){
            if(panel.SelectNextControl(null,true,true,true,false))return true;
            if(!back){log.Focus();return true;}
        }
        if(!tree.Focused)previous=toggle.FindForm().ActiveControl;
        Show(true);return true;
    }
}
