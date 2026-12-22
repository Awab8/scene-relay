"""Obtain the two build-time redistributables and check their pinned hashes."""
from pathlib import Path
import urllib.request
import hashlib
import zipfile
import os
os.chdir(Path(__file__).resolve().parent)
def obtain(name,url,sha):
    path=Path(name)
    data=path.read_bytes() if path.exists() else urllib.request.urlopen(url,timeout=90).read()
    if hashlib.sha256(data).hexdigest().lower()!=sha.lower():
        raise ValueError('Unexpected digest for '+name)
    if not path.exists():path.write_bytes(data)
    print('Checked',name)
obtain('python.zip','https://www.python.org/ftp/python/3.14.5/python-3.14.5-embed-amd64.zip','BA6BD811C4EEDB19195CF275770EF127E893D63701E24152606E2CB76F6D876A')
obtain('webview.zip','https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.3650.58/microsoft.web.webview2.1.0.3650.58.nupkg','911A472128C82AC8BAA0C486C23342CC9DD6E7DC50D754E676726642CA065C60')
with zipfile.ZipFile('webview.zip') as sdk:
    for name in ('Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll'):
        Path(name).write_bytes(sdk.read('lib/net462/'+name))
Path('../outputs').mkdir(exist_ok=True)
