from pathlib import Path as P
import zipfile,hashlib,os,sys,subprocess,base64,io
os.chdir(P(__file__).resolve().parent)
def data(n):return base64.b64encode(P(n).read_bytes()).decode()
def html():
    return P('ui.html').read_text('utf8').replace('INTERDATA',data('inter.woff2')).replace('MANROPEDATA',data('manrope.woff2')).replace('SCRIPTGOESHERE',P('ui.js').read_text('utf8'))
def pack():
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        def write(name,data):
            t=zipfile.ZipInfo(name,date_time=(2026,12,22,0,0,0))
            z.writestr(t,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
        with zipfile.ZipFile('python.zip') as p:
            for name in p.namelist():
                if name not in ('pythonw.exe','_remote_debugging.pyd','pyexpat.pyd','_ssl.pyd','_sqlite3.pyd','_wmi.pyd','_ctypes.pyd','_tkinter.pyd','winsound.pyd','libssl-3.dll','sqlite3.dll','_socket.pyd'):write(name,p.read(name))
        with zipfile.ZipFile('webview.zip') as web:
            for key in ['lib/net462/Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.WinForms.dll','runtimes/win-x64/native/WebView2Loader.dll','LICENSE.txt','NOTICE.txt']:
                write(('WebView2-' if key.endswith('txt') else '')+P(key).name,web.read(key))
        for fname in ['relay.py','scenecompare.py','verifyvar.py','varindex.py','inter-LICENSE.txt','manrope-LICENSE.txt']:write(fname,P(fname).read_bytes())
        write('index.html',html().encode('utf8'))
    return buf.getvalue()
if __name__=='__main__':
    raw=pack()
    P('payload.zip').write_bytes(raw)
    P('hash.cs').write_text('static class Build {public const string Id="'+hashlib.sha256(raw).hexdigest()[:18]+'";}',encoding='utf8')
    qa='-qa' in sys.argv
    csc=r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    args=[csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/win32icon:Relay.ico','/win32manifest:app.manifest','/resource:payload.zip,runtime','/reference:Microsoft.Web.WebView2.Core.dll','/reference:Microsoft.Web.WebView2.WinForms.dll','/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll','/reference:System.Web.Extensions.dll','/out:'+('RelayQA.exe' if qa else '../outputs/Scene Relay.exe'),'Host.cs','hash.cs']
    if qa:args.insert(1,'/define:QA')
    subprocess.run(args,check=True)
