"""Local browser UI. Run python app.py --open or double-click the launcher."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import re
import secrets
import shutil
import tempfile
import urllib.parse as url
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import zipfile
from convert import convert, safe_name, ROOT

HERE=ROOT/'web'
OUT=ROOT.parent/'output'
PORT=8731
MAX_SIZE=512*1024*1024

def info(job,book,audit):
    job.update(title=audit['title'],author=audit['author'],size=book.stat().st_size,
        cover=audit.get('cover_image'),
        pages=audit['pages'],recovered=audit['recovered'],unknown=audit['unmapped'],
        flags=len(audit['review_pages']),percent=100,ocrPages=audit['routes'].get('OCR draft',0),
        hindi=audit['hindi_characters'],status='ready')

class Library:
    def __init__(self,root):
        self.root=Path(root)
        self.jobs={}
        self.files={}
        # MuPDF jobs must not run concurrently in threads.
        self.pool=concurrent.futures.ThreadPoolExecutor(max_workers=1)
        for folder in (root/'books',root/'converted'):
            if not folder.is_dir():continue
            for report in sorted(folder.rglob('*.report.json'),key=lambda f:f.stat().st_mtime):
                if report.is_symlink():continue
                try:
                    audit=json.loads(report.read_text('utf8'))
                    book=report.with_name(report.name[:-12]+'.epub')
                    if not book.is_file() or not book.with_suffix('.review.html').is_file():continue
                    if not book.resolve().is_relative_to(root.resolve()):continue
                    key=secrets.token_hex(10)
                    job={'id':key,'name':audit['source']}
                    info(job,book,audit)
                    self.files[key]=book
                    self.jobs[key]=job
                except (OSError, ValueError, KeyError, TypeError):continue

    def queue(self,source,options):
        key=secrets.token_hex(10)
        job={'id':key,'name':source.name,'status':'queued','percent':0}
        self.jobs[key]=job
        self.pool.submit(self.process,key,source,options)
        return key

    def process(self,key,source,options):
        job=self.jobs[key]
        def progress(msg):
            m=re.search(r'(\d+)/(\d+)$',msg)
            if m:
                n,total=map(int,m.groups())
                job.update(pages=total,page=n,percent=min(98,round(98*n/total)))
        job.update(status='working')
        try:
            target=self.root/'converted'/key
            book,audit=convert(source,target,progress=progress,**options)
            self.files[key]=book
            info(job,book,audit)
        except Exception as exc:
            job.update(error=str(exc).replace(str(source),source.name)[:320] or 'Could not read this PDF.',status='error')
        finally:
            source.unlink(missing_ok=True)
            try:source.parent.rmdir()
            except OSError:pass

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def ok_host(self):
        local='127.0.0.1:'+str(self.server.server_port)
        return (self.headers.get('Host')==local and self.headers.get('Origin','http://'+local)=='http://'+local
                and self.headers.get('Sec-Fetch-Site','none') in ('none','same-origin'))

    def emit(self,data,kind='application/json',status=200,download=None):
        if isinstance(data,(dict,list)):
            data=json.dumps(data,ensure_ascii=False).encode()
        is_file=isinstance(data,Path)
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length',str(data.stat().st_size if is_file else len(data)))
        if download:self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+url.quote(download,safe=''))
        self.end_headers()
        try:
            if is_file:
                with data.open('rb') as f:shutil.copyfileobj(f,self.wfile,1024*128)
            else:self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass

    def do_GET(self):
        if not self.ok_host():return self.send_error(403)
        lib=self.server.library
        req=url.urlsplit(self.path)
        static={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),
                '/style.css':('style.css','text/css; charset=utf-8'),'/mark.svg':('mark.svg','image/svg+xml')}
        if req.path in static:
            file,typ=static[req.path]
            return self.emit(HERE/file,typ)
        if req.path=='/api/health':return self.emit({'app':'akshar','version':1})
        if req.path=='/api/jobs':return self.emit([v.copy() for v in reversed(list(lib.jobs.values()))])
        if req.path=='/api/bundle':
            ids=list(dict.fromkeys(url.parse_qs(req.query).get('id',[])))
            if not ids or any(i not in lib.files for i in ids):return self.send_error(404)
            with tempfile.TemporaryDirectory() as tmp:
                dest=Path(tmp)/'Hindi books.zip'
                with zipfile.ZipFile(dest,'w') as z:
                    for index,key in enumerate(ids,1):
                        p=lib.files[key]
                        z.write(p,f'{index:02} {p.name}')
                return self.emit(dest,'application/zip',download=dest.name)
        m=re.fullmatch(r'/book/([0-9a-f]{20})/(epub|review|report|cover)',req.path)
        if m and m[1] in lib.files:
            book=lib.files[m[1]]
            if m[2]=='cover':
                art=lib.jobs[m[1]].get('cover') or ''
                if not re.fullmatch(r'img/[a-f0-9]{24}\.(jpg|png)',art) or not book.is_file():
                    return self.send_error(404)
                with zipfile.ZipFile(book) as z:
                    return self.emit(z.read('EPUB/'+art),'image/png' if art.endswith('.png') else 'image/jpeg')
            p,typ={'epub':(book,'application/epub+zip'),
                  'review':(book.with_suffix('.review.html'),'text/html; charset=utf-8'),
                  'report':(book.with_suffix('.report.json'),'application/json')}[m[2]]
            if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(lib.root.resolve()):
                return self.emit(p,typ,download=None if m[2]=='review' else p.name)
        return self.send_error(404)

    def do_POST(self):
        if not self.ok_host() or self.headers.get('X-Akshar')!='local':return self.send_error(403)
        if self.path!='/api/jobs':return self.send_error(404)
        try:size=int(self.headers.get('Content-Length','0'))
        except ValueError:size=0
        if not 0<size<=MAX_SIZE:return self.emit({'error':'Choose a PDF up to 512 MB.'},status=413)
        filename=url.unquote(self.headers.get('X-File',''))
        if not filename.lower().endswith('.pdf'):
            return self.emit({'error':'Select a PDF file.'},status=400)
        stem=safe_name(Path(filename).stem)
        if re.fullmatch(r'(CON|PRN|AUX|NUL|COM\d|LPT\d)(\..*)?',stem,re.I):stem='Book_'+stem
        if len(stem)>104:stem=stem[:104]
        options={'ocr':'auto' if self.headers.get('X-OCR')=='1' else 'off'}
        for key in ['title','author']:
            value=url.unquote(self.headers.get('X-'+key,'')).strip()
            if value:options[key]=value[:250]
        folder=Path(tempfile.mkdtemp(prefix='akshar-'))
        source=folder/(stem+'.pdf')
        try:
            self.connection.settimeout(120)
            with source.open('xb') as f:
                left=size
                while left:
                    data=self.rfile.read(min(1024*256,left))
                    if not data:raise ValueError('The upload was interrupted.')
                    f.write(data)
                    left-=len(data)
            with source.open('rb') as f:
                if b'%PDF-' not in f.read(1024):raise ValueError('This file does not contain a PDF header.')
            key=self.server.library.queue(source,options)
            self.emit({'id':key},status=202)
        except (ValueError,OSError) as e:
            source.unlink(missing_ok=True)
            folder.rmdir()
            self.emit({'error':str(e)[:180]},status=400)

def create_server(port=PORT,root=OUT):
    http=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    http.library=Library(root)
    return http

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=PORT)
    p.add_argument('--open',action='store_true')
    args=p.parse_args()
    try:server=create_server(args.port)
    except OSError:
        base=f'http://127.0.0.1:{args.port}/'
        try:
            with urllib.request.urlopen(base+'api/health',timeout=1) as res:
                if json.load(res).get('app')=='akshar':
                    if args.open:webbrowser.open(base)
                    print('Already running at '+base)
                    return
        except Exception:pass
        server=create_server(0)
    address=f'http://127.0.0.1:{server.server_port}/'
    print('Hindi PDF to EPUB  |  '+address,flush=True)
    print('Keep this window open while converting. Press Ctrl+C to stop.',flush=True)
    if args.open:webbrowser.open(address)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        server.server_close()
        server.library.pool.shutdown(wait=True)
if __name__=='__main__':main()

