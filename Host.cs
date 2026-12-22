using System;
using System.IO;
using System.Text;
using System.Drawing;
using System.Reflection;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.IO.Compression;
using System.Web.Script.Serialization;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("Scene Relay")]
[assembly: AssemblyProduct("Scene Relay")]
[assembly: AssemblyDescription("Offline scene comparison and package inspection for VaM")]
[assembly: AssemblyVersion("1.0.0.0")]

static class Entry {
    public static readonly string Base = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "SceneRelay");
    public static readonly string Bin = Path.Combine(Base,"Runtime",Build.Id);
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] static extern IntPtr LoadLibrary(string name);
    [STAThread]
    static void Main() {
        try {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.ThreadException+=(s,a)=>Show(a.Exception);
            Prepare();
            AppDomain.CurrentDomain.AssemblyResolve += delegate(object s,ResolveEventArgs ev){
                string name=new AssemblyName(ev.Name).Name;
                if(name=="Microsoft.Web.WebView2.Core" || name=="Microsoft.Web.WebView2.WinForms")
                    return Assembly.LoadFrom(Path.Combine(Bin,name+".dll"));
                return null;
            };
            if(LoadLibrary(Path.Combine(Bin,"WebView2Loader.dll"))==IntPtr.Zero) throw new Exception("The WebView2 loader could not be started.");
            Run();
        } catch(Exception e){Show(e);}
    }
    public static void Show(Exception e){
#if QA
        File.AppendAllText("qa-log.txt",e.ToString()+"\r\n"); Environment.Exit(3);
#else
        MessageBox.Show(e.GetBaseException().Message,"Scene Relay",MessageBoxButtons.OK,MessageBoxIcon.Error);
#endif
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static void Run(){ Application.Run(new Studio()); }
    static void Prepare(){
        if(File.Exists(Path.Combine(Bin,"index.html")))return;
        string stage=Bin+"."+Guid.NewGuid().ToString("N");
        Directory.CreateDirectory(stage);
        using(Stream payload=Assembly.GetExecutingAssembly().GetManifestResourceStream("runtime"))
        using(ZipArchive z=new ZipArchive(payload,ZipArchiveMode.Read)){
            z.ExtractToDirectory(stage);
        }
        try{Directory.Move(stage,Bin);}catch(IOException){if(!File.Exists(Path.Combine(Bin,"index.html")))throw;}
    }
}
class Studio:Form {
    WebView2 web = new WebView2();
    Process worker;
    JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength=Int32.MaxValue };
    bool closed,copying,allowed=true;
    [DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr hwnd,int attr,ref int val,int size);
    public Studio(){
        Text="Scene Relay";Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);StartPosition=FormStartPosition.CenterScreen;
        BackColor=Color.FromArgb(16,17,21);AutoScaleMode=AutoScaleMode.Dpi;
        Rectangle bounds=Screen.PrimaryScreen.WorkingArea;
        MinimumSize=new Size(Math.Min(bounds.Width,1010),Math.Min(bounds.Height,680));
        Size=new Size(Math.Min(bounds.Width-26,1510),Math.Min(bounds.Height-32,950));
        if(bounds.Width<1480 || bounds.Height<840)WindowState=FormWindowState.Maximized;
        web.Dock=DockStyle.Fill;web.DefaultBackgroundColor=BackColor;Controls.Add(web);
        int enabled=1;DwmSetWindowAttribute(Handle,20,ref enabled,4);
        Shown+=Initialize;
        FormClosing+=(s,e)=>{if(copying && e.CloseReason==CloseReason.UserClosing){e.Cancel=true;MessageBox.Show(this,"Please allow the copy to finish before closing.","Scene Relay");return;}closed=true;try{if(worker!=null&&!worker.HasExited){worker.StandardInput.Close();if(!worker.WaitForExit(300))worker.Kill();}}catch{}};
    }
    async void Initialize(object sender,EventArgs e){
        try{
            var opt=new CoreWebView2EnvironmentOptions("--disable-background-networking");
            var environment=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Entry.Base,"View"),opt);
            await web.EnsureCoreWebView2Async(environment);
            var core=web.CoreWebView2;
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.AreBrowserAcceleratorKeysEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            core.Settings.IsZoomControlEnabled=false;
            core.Settings.IsWebMessageEnabled=true;
            core.Settings.AreHostObjectsAllowed=false;
            core.NewWindowRequested+=(s,ev)=>ev.Handled=true;
            core.NavigationStarting+=(s,ev)=>{if(!allowed)ev.Cancel=true;allowed=false;};
            core.WebMessageReceived+=(s,ev)=>{
                string message=ev.WebMessageAsJson;
                BeginInvoke((Action)delegate{if(!closed)Receive(message);});
            };
            web.AllowExternalDrop=false;
            StartWorker();
            core.NavigateToString(File.ReadAllText(Path.Combine(Entry.Bin,"index.html"),Encoding.UTF8));
#if QA
            for(int i=0;i<1800;i++){
                await Task.Delay(100);
                if(await core.ExecuteScriptAsync("document.querySelectorAll('.node').length>0")=="true")break;
            }
            File.WriteAllText("qa-live.txt",await core.ExecuteScriptAsync("document.body.innerText"));
            using(var fs=File.Create("qa-native.png"))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,fs);
            await core.ExecuteScriptAsync("document.querySelectorAll('.nav button')[1].click()");
            await Task.Delay(800);
            File.AppendAllText("qa-live.txt",await core.ExecuteScriptAsync("document.body.innerText.slice(0,520)"));
            await core.ExecuteScriptAsync("document.querySelectorAll('.nav button')[2].click()");
            await Task.Delay(500);
            File.AppendAllText("qa-live.txt",await core.ExecuteScriptAsync("document.body.innerText.slice(0,220)"));
            Close();
#endif
        }catch(Exception ex){Entry.Show(ex);Close();}
    }
    void StartWorker(){
        var pi=new ProcessStartInfo(Path.Combine(Entry.Bin,"python.exe"),"-I -B -u relay.py \""+Entry.Base+"\"");
        pi.WorkingDirectory=Entry.Bin;pi.UseShellExecute=false;pi.CreateNoWindow=true;
        pi.RedirectStandardInput=true;pi.RedirectStandardOutput=true;pi.RedirectStandardError=true;
        pi.StandardOutputEncoding=Encoding.UTF8;pi.StandardErrorEncoding=Encoding.UTF8;
        worker=Process.Start(pi);
        Task.Run((Action)ReadReplies);
    }
    void ReadReplies(){
        try{
            string line;
            while((line=worker.StandardOutput.ReadLine())!=null){
                string value=line;
                BeginInvoke((Action)delegate{
                    if(closed)return;
                    if(copying && value.IndexOf(",\"progress\":",StringComparison.Ordinal)<0)copying=false;
                    web.CoreWebView2.PostWebMessageAsJson(value);
                });
            }
            if(closed)return;
            string error=worker.StandardError.ReadToEnd();
            if(!closed)BeginInvoke((Action)delegate{
                copying=false;
                Entry.Show(new Exception("The local scene reader stopped. Please reopen Scene Relay.\n"+error));
                Close();
            });
        }catch(Exception ex){if(!closed)Entry.Show(ex);}
    }
    void Reply(int id,object result,string error){
        web.CoreWebView2.PostWebMessageAsJson(json.Serialize(new {id=id,data=result,error=error}));
    }
    void Receive(string line){
        int id=0;
        try{
            var item=json.Deserialize<Dictionary<string,object>>(line);
            id=(int)item["id"];
            string cmd=(string)item["cmd"];
            var args=(Dictionary<string,object>)item["args"];
            string path;
            switch(cmd){
                case "copy":
                    Clipboard.SetText((string)args["text"]);Reply(id,true,null);return;
                case "folder":
                    Reply(id,Picker.Open(Handle,(string)args["title"]),null);return;
                case "reveal":
                    path=Path.GetFullPath((string)args["path"]);
                    if(!File.Exists(path)&&!Directory.Exists(path))throw new IOException("This item is no longer on disk.");
                    Process.Start(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe"),(Directory.Exists(path)?"":"/select,")+"\""+path+"\"");
                    Reply(id,true,null);return;
                case "save":
                    using(var d=new SaveFileDialog()){
                        d.Title="Save report";d.FileName=Path.GetFileName((string)args["name"]);d.RestoreDirectory=true;d.OverwritePrompt=true;
                        d.InitialDirectory=Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
                        string ext=Path.GetExtension(d.FileName)==".json"?".json":".txt";
                        d.Filter="Report (*"+ext+")|*"+ext;
                        if(d.ShowDialog(this)==DialogResult.OK){
                            if(!d.FileName.EndsWith(ext,StringComparison.OrdinalIgnoreCase))throw new IOException("Choose a report file ending in "+ext);
                            for(DirectoryInfo dir=new FileInfo(d.FileName).Directory;dir!=null;dir=dir.Parent){
                                if(Directory.Exists(Path.Combine(dir.FullName,"AddonPackages")))throw new IOException("Save the report outside your VaM installations.");
                            }
                            File.WriteAllText(d.FileName,(string)args["text"],new UTF8Encoding(true));Reply(id,true,null);
                        }else Reply(id,false,null);
                    }
                    return;
            }
            if(cmd=="kit")copying=true;
            var bytes=Encoding.UTF8.GetBytes(line+"\n");
            var io=worker.StandardInput.BaseStream;io.Write(bytes,0,bytes.Length);io.Flush();
        }catch(Exception ex){copying=false;Reply(id,null,ex.Message);}
    }
}
static class Picker{
    [ComImport,Guid("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7")] class Dialog{}
    [ComImport,InterfaceType(ComInterfaceType.InterfaceIsIUnknown),Guid("42F85136-DB7E-439C-85F1-E4075D135FC8")]
    interface IFileDialog{
        [PreserveSig]int Show(IntPtr parent);
        void Unused1();void Unused2();void Unused3();void Unused4();void Unused5();
        void SetOptions(uint opts);void GetOptions(out uint opts);
        void Unused6();void Unused7();void Unused8();void Unused9();void Unused10();void Unused11();
        void SetTitle([MarshalAs(UnmanagedType.LPWStr)]string title);
        void Unused12();void Unused13();void GetResult(out IShellItem item);
    }
    [ComImport,InterfaceType(ComInterfaceType.InterfaceIsIUnknown),Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE")]
    interface IShellItem{
        void Unused1();void Unused2();void GetDisplayName(uint format,out IntPtr name);
    }
    public static string Open(IntPtr parent,string title){
        var dialog=(IFileDialog)new Dialog();
        try{
            uint opts;dialog.GetOptions(out opts);dialog.SetOptions(opts|0x20u|0x40u|0x800u|0x08u);
            dialog.SetTitle(title);int hr=dialog.Show(parent);
            if(hr==unchecked((int)0x800704C7))return null;
            Marshal.ThrowExceptionForHR(hr);
            IShellItem result;dialog.GetResult(out result);
            try{
                IntPtr p;result.GetDisplayName(0x80058000,out p);
                try{return Marshal.PtrToStringUni(p);}finally{Marshal.FreeCoTaskMem(p);}
            }finally{Marshal.FinalReleaseComObject(result);}
        }finally{Marshal.FinalReleaseComObject(dialog);}
    }
}

