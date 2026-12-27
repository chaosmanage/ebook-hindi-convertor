"""A small EPUB 3.0 writer and local round-trip verifier."""
import datetime as dt
from html import escape
import posixpath
from pathlib import Path
import uuid
import zipfile
from lxml import etree as ET

CSS = """@charset "UTF-8";
body {margin: 0 3%; padding: 0; line-height: 1.55; text-align: left;}
p {margin: 0; padding: 0; text-indent: 1.15em; hyphens: none;}
p:first-of-type, h2 + p, .art + p, .center, .bold, .first {text-indent: 0;}
p.bold {font-weight: bold; margin: .8em 0 .25em;}
h2 {text-align: center; font-size: 1.32em; line-height: 1.5; margin: 1.1em 0 .6em;}
.center {text-align:center; margin: .55em 0;}
.art {text-align: center; margin: .8em 0; break-inside: avoid;}
img {height: auto; max-width: 100%; max-height: 95vh;}
.plate {margin: 0 auto; text-align: center; break-before: page; break-after: page;}
.cover {text-align: center; margin: 0; padding: 0; line-height: 0;}
.cover img {object-fit:contain; max-height:98vh;}
.snippet {margin:.15em 0; text-align:left;}
li {margin:.45em 0;}
"""
CONTAINER = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""

def xhtml(title,body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
        'lang="hi" xml:lang="hi"><head><title>'+escape(title)+'</title>'
        '<link rel="stylesheet" type="text/css" href="style.css"/></head><body>\n'+body+'\n</body></html>')

def write_book(target,title,author,chapters,images,cover):
    manifest=['<item id="css" href="style.css" media-type="text/css"/>',
              '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>']
    spine=[];nav=[];expected=[]
    targets={n:f'c{i:03}.xhtml#page-{n}' for i,c in enumerate(chapters) for n in c['pages']}
    standalone=bool(chapters[0].get('cover'))
    if cover not in images:raise ValueError('Missing cover artwork')
    cover_id='im'+str(list(images).index(cover))
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml',CONTAINER)
        z.writestr('EPUB/style.css',CSS)
        for index,(path,blob) in enumerate(images.items()):
            mime='image/png' if path.endswith('.png') else 'image/jpeg'
            prop=' properties="cover-image"' if path==cover else ''
            manifest.append(f'<item id="im{index}" href="{path}" media-type="{mime}"{prop}/>')
            z.writestr('EPUB/'+path,blob,compress_type=zipfile.ZIP_STORED)
        for index,chapter in enumerate(chapters):
            key=f'c{index:03}'
            label=escape(chapter['title'])
            manifest.append(f'<item id="{key}" href="{key}.xhtml" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="{key}"/>')
            nav.append(f'<li><a href="{key}.xhtml">{label}</a></li>')
            body=[]
            anchors={}
            for n,block in chapter['pages'].items():
                anchors.setdefault(block,[]).append(n)
            for pos,(kind,value) in enumerate(chapter['blocks']):
                for n in anchors.get(pos,[]):
                    body.append(f'<span id="page-{n}"></span>')
                if kind in ('cover','plate','art','snippet'):
                    path,width,alt=value
                    semantic=' epub:type="cover"' if kind=='cover' else ''
                    body.append(f'<div class="{kind}"{semantic}><img src="{path}" style="width:{width}%" alt="{escape(alt)}"/></div>')
                elif kind=='h2':
                    body.append(f'<h2>{escape(value)}</h2>')
                    expected.append(value)
                elif kind=='blank':
                    body.append('<div aria-label="रिक्त पृष्ठ">&#160;</div>')
                else:
                    cls='' if kind=='p' else ' class="'+kind+'"'
                    rendered=escape(value)
                    dest=targets.get(chapter['links'].get(pos))
                    if dest:rendered=f'<a href="{dest}">{rendered}</a>'
                    body.append(f'<p{cls}>{rendered}</p>')
                    expected.append(value)
            z.writestr('EPUB/'+key+'.xhtml',xhtml(chapter['title'],'\n'.join(body)))
        landmarks=('<nav epub:type="landmarks" hidden="hidden"><h2>पुस्तक</h2><ol>'
                   '<li><a epub:type="cover" href="c000.xhtml">मुखपृष्ठ</a></li></ol></nav>') if standalone else ''
        z.writestr('EPUB/nav.xhtml',xhtml('अनुक्रम','<nav epub:type="toc"><h1>अनुक्रम</h1><ol>'+''.join(nav)+'</ol></nav>'+landmarks))
        now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        author_tag=f'<dc:creator>{escape(author)}</dc:creator>' if author else ''
        opf=f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0" xml:lang="hi">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">urn:uuid:{uuid.uuid4()}</dc:identifier>
<dc:title>{escape(title)}</dc:title>{author_tag}<dc:language>hi</dc:language>
<meta name="cover" content="{cover_id}"/>
<meta property="dcterms:modified">{now}</meta></metadata>
<manifest>{''.join(manifest)}</manifest><spine>{''.join(spine)}</spine></package>'''
        z.writestr('EPUB/package.opf',opf)
    result=verify(target,expected)
    result['page_targets']=len(targets)
    result['internal_links']=sum(len(c['links']) for c in chapters)
    return result

def verify(path,expected=None):
    def check(ok,message):
        if not ok: raise ValueError(message)
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        check(z.testzip() is None,'ZIP checksum failed')
        check(names[0]=='mimetype' and z.getinfo('mimetype').compress_type==0 and z.read('mimetype')==b'application/epub+zip','Bad EPUB signature')
        check(len(names)==len(set(names)),'Duplicate ZIP entry')
        files={}
        for name in names:
            if name.endswith(('.xhtml','.opf','.xml')):
                files[name]=ET.fromstring(z.read(name),ET.XMLParser(resolve_entities=False,no_network=True))
                for attr in files[name].xpath('//@href | //@src'):
                    target,_,fragment=attr.partition('#')
                    resolved=posixpath.normpath(posixpath.join(posixpath.dirname(name),target))
                    check(resolved in names,'Broken link '+attr)
                    if fragment:
                        dest=ET.fromstring(z.read(resolved),ET.XMLParser(resolve_entities=False,no_network=True))
                        check(bool(dest.xpath('//*[@id=$value]',value=fragment)),'Broken anchor '+attr)
        opf=files['EPUB/package.opf']
        items={n.get('id'):n.get('href') for n in opf.find('{*}manifest')}
        spine=[items[n.get('idref')] for n in opf.find('{*}spine')]
        check(spine and files['EPUB/nav.xhtml'].find('.//{*}nav').xpath('.//@href')==spine,'Missing nav link')
        art=opf.findall('.//{*}item[@properties="cover-image"]')
        check(len(art)==1 and art[0].get('media-type') in ('image/jpeg','image/png'),'Invalid cover')
        check(opf.find('.//{*}meta[@name="cover"]').get('content')==art[0].get('id'),'Cover metadata mismatch')
        cover_path=art[0].get('href')
        check(len(z.read('EPUB/'+cover_path))>0,'Cover has no data')
        if len(files['EPUB/nav.xhtml'].findall('.//{*}nav'))>1:
            check(files['EPUB/'+spine[0]].xpath('//@src')==[cover_path],'First page must contain the front cover')
        actual=[]
        for name in spine:
            root=files['EPUB/'+name]
            actual.extend(''.join(tag.itertext()) for tag in root.find('{*}body') if ET.QName(tag).localname in ('h2','p'))
        if expected is not None: check(actual==expected,'EPUB text round trip failed')
        return dict(spine_items=len(spine),text_blocks=len(actual),images=sum(p.startswith('EPUB/img/') for p in names),
                    cover_image=cover_path,text_characters=sum(map(len,actual)),verified=True)

