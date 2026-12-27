"""Offline corpus audit. Count glyphs in the drawing stream, without dumping book text."""
import argparse
from collections import Counter, defaultdict
import io, json, posixpath, re, zipfile
from pathlib import Path
from urllib.parse import unquote
import pymupdf as pdf
from fontTools.ttLib import TTFont
from lxml import etree as ET

def metrics(s):
    return dict(dev_chars=len(re.findall('[\u0900-\u097f]', s)), virama=s.count('्'),
                i_sign=s.count('ि'), dangling=len(re.findall(r'(?<![\u0900-\u097f\u200c\u200d])[\u0900-\u0903\u093a-\u093c\u093e-\u094f\u0951-\u0957\u0962\u0963]',s)),
                anusvara=s.count('ं'), nukta=s.count('़'), replacement=s.count('�'))

def epub(path):
    parser=ET.XMLParser(resolve_entities=False,no_network=True)
    with zipfile.ZipFile(path) as z:
        read=lambda n:ET.fromstring(z.read(n),parser=parser)
        opf=read('META-INF/container.xml').find('.//{*}rootfile').get('full-path')
        pkg=read(opf)
        items={i.get("id"):i.get("href") for i in pkg.find('{*}manifest')}
        texts=[]; imgs=0
        for ref in pkg.find('{*}spine'):
            name=posixpath.normpath(posixpath.join(posixpath.dirname(opf),unquote(items[ref.get("idref")])))
            root=read(name)
            body=root.find('.//{*}body')
            if body is not None: texts.append(''.join(body.itertext()))
            imgs+=len(root.xpath('//*[local-name()="img" or local-name()="image"]'))
        return dict(language=pkg.findtext('.//{*}language'),title=pkg.findtext('.//{*}title'),spine=len(texts),images=imgs,
            fonts=sum(p.endswith(('.ttf','.otf','.woff')) for p in z.namelist()),**metrics('\n'.join(texts)))

def audit(path):
    counts=defaultdict(Counter); examples={}; page_counts=[]; font_refs={}; chars=[]; images=0; blank=[]; pics=[]
    with pdf.open(path) as doc:
        for p in doc:
            for x,_,_,base,*_ in p.get_fonts(): font_refs[base.split('+')[-1]]=x
            errors=size=0
            im=p.get_image_info()
            images+=len(im)
            for span in p.get_texttrace():
                if span['type'] not in (0,1): continue
                face=span['font']
                for cp,gid,point,box in span['chars']:
                    size+=1; chars.append(chr(cp))
                    if cp in (65533,0):
                        counts[face][gid]+=1; errors+=1
                        examples.setdefault((face,gid),(p.number+1,point,span['size']))
            if not size: (pics if im else blank).append(p.number+1)
            page_counts.append(errors)
        glyphs={}
        for face,ct in counts.items():
            x=font_refs.get(face)
            names=[]
            if x:
                data=doc.extract_font(x)[3]
                if data: names=TTFont(io.BytesIO(data)).getGlyphOrder()
            glyphs[face]={g:dict(count=ct[g],name=names[g] if 0<=g<len(names) else '',sample=examples[face,g]) for g in sorted(ct)}
        return dict(pages=len(doc),outlines=len(doc.get_toc()),images=images,image_only=pics,no_text_or_images=blank,
           drawn=len(chars),unmapped=sum(page_counts),pages_affected=sum(bool(c) for c in page_counts),
           distinct_per_font=sum(map(len,counts.values())),unmapped_per_page=page_counts,
           raw=metrics(''.join(chars)),glyphs=glyphs)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path,nargs='?',default=Path('Need to be fixed'))
    ap.add_argument('--out',type=Path,default=Path('output/diagnosis.json'))
    a=ap.parse_args()
    info={}
    for path in sorted(a.directory.iterdir()):
        if path.suffix.lower() not in ('.epub','.pdf'): continue
        rec=epub(path) if path.suffix.lower()=='.epub' else audit(path)
        info[path.name]=rec
        print(path.stem[:8],path.suffix,{k:v for k,v in rec.items() if k not in ['title','glyphs','unmapped_per_page']})
    a.out.parent.mkdir(exist_ok=True,parents=True)
    a.out.write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')

