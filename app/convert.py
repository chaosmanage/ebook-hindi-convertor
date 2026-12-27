"""Convert one PDF or a folder into reflowable Hindi EPUBs, entirely locally."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata as ud

import pymupdf as pdf

import epub
from glyphs import trusted
from review import write_review
from recover import (BAD_CODE, BAD_START, HAS_HINDI, classify, combine,
                     continuation, lines_for, report_for, table_regions)

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'tessdata'

def safe_name(s):
    s=re.sub(r'\s*\([^()]*\.\w{2,4}, [^()]*\)$','',s,flags=re.I)
    if len(s)>100:s=re.split(r'\s+\(',s,maxsplit=1)[0]
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]','-',s).strip(' .')[:140].rstrip(' .') or 'Book'

def label(s):
    return ' '.join(BAD_CODE.sub('',s).replace('\u200b','').split())

def content_info(doc):
    sizes=Counter()
    for n in sorted(set(round((len(doc)-1)*i/12) for i in range(13))):
        for s in doc[n].get_texttrace():
            if s['type'] in (0,1):
                sizes[round(s['size'],1)]+=len(s['chars'])
    return sizes.most_common(1)[0][0] if sizes else 12

def bitmap(page,clip=None,dpi=200):
    area=pdf.Rect(clip) if clip else page.rect
    scale=min(dpi/72,3600/max(area.width,area.height,1))
    return page.get_pixmap(matrix=pdf.Matrix(scale,scale),clip=area,colorspace=pdf.csRGB,alpha=False,annots=False)

def rendered(page,clip=None,dpi=200):
    return bitmap(page,clip,dpi).tobytes('jpeg',jpg_quality=94)

def picture(page,im):
    x=im['xref']
    a,b,c,d,*_=im['transform']
    if x and a>0 and d>0 and not b and not c:
        obj=page.parent.extract_image(x)
        if obj and not obj.get('smask') and obj['ext'] in ('jpeg','png') and obj['colorspace'] in (1,3):
            return obj['image']
    return rendered(page,im['bbox'])

def cover_art(page,images):
    """Keep the publisher's full, unmodified cover when possible, including its proportions."""
    if len(images)==1 and not page.rotation:
        box=pdf.Rect(images[0]['bbox'])
        if (box.width>=.95*page.rect.width and box.height>=.95*page.rect.height
            and not page.get_drawings() and not any(s['type'] in (0,1) and s['chars']
                                                    for s in page.get_texttrace())):
            return picture(page,images[0])
    return rendered(page,dpi=220)

def save_image(images,blob,width,alt):
    suffix='png' if blob.startswith(b'\x89PNG') else 'jpg'
    key='img/'+hashlib.sha256(blob).hexdigest()[:24]+'.'+suffix
    images.setdefault(key,blob)
    return (key,max(10,min(100,round(width))),alt)

def run_ocr(page,api,record):
    pix=bitmap(page,dpi=300)
    api.SetImageBytes(pix.samples,pix.width,pix.height,pix.n,pix.stride)
    text=ud.normalize('NFC',api.GetUTF8Text()).strip()
    conf=api.MeanTextConf()
    record['ocr_confidence']=conf
    record['review'].append('OCR requires comparison with print')
    if conf<70 or len(text)<24 or BAD_CODE.search(text) or BAD_START.search(text):
        record['review'].append('OCR rejected, image preserved')
        return []
    return [('p',' '.join(s.split())) for s in re.split(r'\n\s*\n',text) if s.strip()]

def toc_for(doc):
    toc={}
    for level,t,n in doc.get_toc():
        if 0<n<=len(doc) and label(t):toc.setdefault(n,label(t))
    return toc

def convert(source,out,*,ocr='off',title=None,author=None,corrections=None,progress=None):
    source=Path(source);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if source.suffix.lower()!='.pdf': raise ValueError('Select a PDF')
    with pdf.open(source) as doc:
        if doc.needs_pass:raise ValueError('Password required. Supply an unlocked copy.')
        if not len(doc):raise ValueError('The PDF is empty')
        with source.open('rb') as fp:
            digest=hashlib.file_digest(fp,'sha256').hexdigest()
        known=ROOT/'metadata.json'
        saved=json.loads(known.read_text('utf8')).get(digest,{}) if known.is_file() else {}
        title=label(title or saved.get('title') or doc.metadata.get('title') or safe_name(source.stem))
        author=label(author or saved.get('author') or doc.metadata.get('author') or '')
        stem=safe_name(source.stem)
        name=out/(stem+'.epub')
        if name.exists():
            old=out/(stem+'.report.json')
            if not old.exists() or json.loads(old.read_text('utf8')).get('source_sha256')!=digest:
                raise FileExistsError(f'Existing EPUB at {name}. Choose another output directory.')
        cache={};approved=trusted();toc=toc_for(doc)
        body=content_info(doc)
        chapters=[];images={};reports=[];cover=None;last=None;api=None
        overrides={}
        if corrections:
            config=json.loads(Path(corrections).read_text(encoding='utf-8-sig'))
            if config.get('source_sha256')!=digest:raise ValueError('Page corrections belong to a different PDF')
            overrides=config['pages']
            for key,text in overrides.items():
                if str(int(key))!=key or not 1<=int(key)<=len(doc) or not text.strip() or BAD_CODE.search(text):
                    raise ValueError('Bad page replacement '+key)
        try:
            for page in doc:
                n=page.number+1
                if progress and (n==len(doc) or n%10==1):progress(f'{source.stem[:30]}  {n}/{len(doc)}')
                rec=report_for(n);reports.append(rec)
                w,h=page.rect.width,page.rect.height
                imlist=page.get_image_info(xrefs=True)
                rec['source_images']=len(imlist)
                if n==1:
                    cover=save_image(images,cover_art(page,imlist),100,'मुखपृष्ठ')[0]
                if n==1 or n in toc or (n==2 and chapters[0].get('cover')) or (not toc and (n==2 or (n-2)%20==0)):
                    heading=toc.get(n,'मुखपृष्ठ' if n==1 and imlist else (title if n<=2 else f'पृष्ठ {n}'))
                    chapters.append(dict(title=heading,first_page=n,blocks=[],pages={},links={}))
                    last=None
                blocks=chapters[-1]['blocks']
                start=len(blocks)
                chapters[-1]['pages'][n]=start
                links=[(pdf.Rect(k['from']),k['page']+1) for k in page.get_links()
                       if k['kind']==pdf.LINK_GOTO and 0<=k.get('page',-1)<len(doc)]
                if str(n) in overrides:
                    for p in overrides[str(n)].splitlines():
                        if p.strip(): blocks.append(('p',ud.normalize('NFC',p.strip())))
                    rec['route']='reviewed replacement'
                    if imlist:rec['review'].append('Page replaced by supplied text, original images excluded')
                    last=None;continue
                lines,problem=lines_for(page,cache,approved,rec)
                if n==1 and len(doc)>1 and ((not lines and imlist) or
                      any(pdf.Rect(im['bbox']).get_area()>=.75*w*h for im in imlist)):
                    rec['route']='cover'
                    chapters[-1]['cover']=True
                    chapters[-1]['title']='मुखपृष्ठ'
                    blocks.append(('cover',(cover,100,'मुखपृष्ठ · '+title)))
                    continue
                if rec['dotted']:rec['review'].append('Check dotted base in source')
                if n in toc and re.fullmatch(r'.*?[-_ ]\d+[-–]\d+',toc[n]) and lines and not problem:
                    heads=[l.text for l in lines[:2] if not l.issues and len(l.text)<=55 and
                           (l.size>1.13*body or abs(l.right+l.x-w)<.08*w)]
                    if heads:chapters[-1]['title']=' · '.join(heads)
                tables=[]
                if lines and not problem:
                    tables=table_regions(page,lines,body)
                    if any(b[1]<a[3] for a,b in zip(tables,tables[1:])):
                        problem='overlapping tables'
                    if tables:
                        rec['tables']=tables
                        rec['review'].append('Ruled table retained as image')
                        rec['route']='text + table image'
                        lines=[line for line in lines if not any(t[1]<line.y<t[3] for t in tables)]
                        imlist=[im for im in imlist if not any(t[1]<=im['bbox'][1] and im['bbox'][3]<=t[3] for t in tables)]
                    if any((im['bbox'][2]-im['bbox'][0])*(im['bbox'][3]-im['bbox'][1])>.83*w*h for im in imlist):
                        problem='full image with overlaid text'
                    elif any(abs(a.y-b.y)<.34*min(a.size,b.size) and a.right+body<b.x for a,b in zip(lines,lines[1:])):
                        problem='possible parallel columns'
                if rec['unknown'] and not any(l for l in lines if not l.issues):
                    problem=problem or 'no reliable text lines'
                if not (lines or tables) or problem or ocr=='all':
                    last=None
                    if problem:rec['review'].append(problem)
                    if ocr=='all' or (ocr=='auto' and (n!=1 or len(doc)==1 or problem) and (imlist or problem or page.get_drawings())):
                        if api is None:
                            from tesserocr import PyTessBaseAPI
                            api=PyTessBaseAPI(path=str(DATA),lang='hin+eng')
                        result=run_ocr(page,api,rec)
                        if result:
                            blocks.extend(result);rec['route']='OCR draft'
                            if imlist:rec['review'].append('OCR text replaces source artwork on this page')
                            continue
                    if not lines and not imlist and not page.get_drawings() and not problem:
                        blocks.append(('blank',None));rec['route']='blank';rec['review'].append('No visible content found')
                        continue
                    rec['route']='page image' if problem or lines else 'illustration or scan'
                    if not problem and n>1:rec['review'].append('Image-only page retained')
                    if n==1:
                        chapters[-1]['cover']=True
                        blocks.append(('cover',(cover,100,'मुखपृष्ठ · '+title)))
                        continue
                    blob=rendered(page)
                    if len(imlist)==1 and not lines and not problem and not page.rotation and not page.get_drawings():
                        box=pdf.Rect(imlist[0]['bbox'])
                        if box.width>=.95*w and box.height>=.95*h:blob=picture(page,imlist[0])
                    value=save_image(images,blob,100,f'मूल पृष्ठ {n}')
                    blocks.append(('plate',value))
                    continue
                classify(lines,w,body)
                left=min((l.x for l in lines),default=0)
                right=max((l.right for l in lines),default=w)
                events=[(l.y,'line',l) for l in lines]+[(im['bbox'][1],'art',im) for im in imlist]
                events.extend((box[1],'table',box) for box in tables)
                for _,event,value in sorted(events,key=lambda e:e[0]):
                    if event=='table':
                        img=save_image(images,rendered(page,value,260),100,f'तालिका, पृष्ठ {n}')
                        blocks.append(('art',img))
                        last=None
                        continue
                    if event=='art':
                        b=pdf.Rect(value['bbox'])
                        img=save_image(images,picture(page,value),100*b.width/(w*.76),f'चित्र, पृष्ठ {n}')
                        blocks.append(('art',img))
                        last=None
                        continue
                    line=value
                    if line.kind=='snippet':
                        img=save_image(images,rendered(page,line.bbox,300),100*(line.right-line.x+8)/(w*.76),f'मूल पंक्ति, पृष्ठ {n}')
                        blocks.append(('snippet',img))
                        rec.setdefault('line_crops',[]).append(list(line.bbox))
                        rec['review'].append(f'y={line.y:.0f} image of line: '+', '.join(line.issues))
                        rec['route']='text + line image'
                        last=None
                        continue
                    dest=next((target for box,target in links if box.y0<=line.y<=box.y1+1
                               and line.x<box.x1 and line.right>box.x0),None)
                    if dest:
                        chapters[-1]['links'][len(blocks)]=dest
                        blocks.append(('p',line.text))
                        last=None
                        continue
                    if last and continuation(last,line,left,right,cross=last_page!=n):
                        if len(blocks)==start:chapters[-1]['pages'][n]=start-1
                        blocks[-1]=(blocks[-1][0],combine(blocks[-1][1],line.text))
                    else:
                        blocks.append((line.kind,line.text))
                    last=line;last_page=n
                if not blocks:raise ValueError(f'No output from page {n}')
        finally:
            if api is not None:api.End()
        if len(reports)!=len(doc) or not all(c['blocks'] for c in chapters):
            raise ValueError('Page coverage or chapter check failed')
        if not toc:
            for c in chapters:
                h=next((v for k,v in c['blocks'] if k=='h2' and len(v)>2),None)
                if h:c['title']=h
        audit=dict(source=source.name,source_sha256=digest,title=title,author=author,pages=len(doc),
                   recovered=sum(r['recovered'] for r in reports),
                   unmapped=sum(sum(r['unknown'].values()) for r in reports),
                   routes=dict(Counter(r['route'] for r in reports)),
                   review_pages=[r['page'] for r in reports if r['review']],
                   page_details=reports)
        text=' '.join(v for c in chapters for k,v in c['blocks'] if k in ('p','center','h2','bold'))
        if BAD_CODE.search(text):raise ValueError('Invalid Unicode in output')
        audit['hindi_characters']=len(HAS_HINDI.findall(text))
        audit['unattached_signs']=len(BAD_START.findall(text))
        audit['warnings']=[]
        if not audit['hindi_characters']:
            audit['warnings'].append('No reflowable Devanagari detected. Check for scans or legacy fonts.')
        if len(audit['review_pages']):audit['warnings'].append('Review page list before relying on the text.')
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            temp=Path(tmp)/'book.epub'
            audit.update(epub.write_book(temp,title,author,chapters,images,cover))
            audit['cover_page']=1
            audit['cover_sha256']=hashlib.sha256(images[cover]).hexdigest()
            if audit['page_targets']!=len(doc):raise ValueError('Missing page anchor')
            check=Path(tmp)/'review.html'
            write_review(check,doc,audit)
            report=Path(tmp)/'report.json'
            report.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
            os.replace(temp,name)
            os.replace(report,out/(stem+'.report.json'))
            os.replace(check,out/(stem+'.review.html'))
        return name,audit

def inputs(paths):
    for src in paths:
        if src.is_dir():
            yield from sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower()=='.pdf')
        else:yield src

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='+',type=Path)
    parser.add_argument('-o','--output',type=Path,default=ROOT.parent/'output'/'books')
    parser.add_argument('--ocr',choices=['off','auto','all'],default='off')
    parser.add_argument('--title')
    parser.add_argument('--author')
    parser.add_argument('--corrections',type=Path)
    opt=parser.parse_args()
    paths=list(inputs(opt.paths))
    if not paths:parser.error('No PDF files found')
    if len(paths)>1 and (opt.title or opt.author or opt.corrections):parser.error('Use overrides with one document at a time')
    if len({safe_name(p.stem).casefold() for p in paths})<len(paths):parser.error('Duplicate output filenames. Choose separate output directories.')
    errors=0
    for path in paths:
        try:
            name,audit=convert(path,opt.output,ocr=opt.ocr,title=opt.title,author=opt.author,corrections=opt.corrections)
            print(f"{name.name[:36]}  {audit['pages']} pages, {audit['recovered']} recovered, {audit['routes']}, {len(audit['review_pages'])} to review",flush=True)
            for warning in audit['warnings']:print('  '+warning)
        except Exception as exc:
            errors+=1
            print(f'Failed {path.name}: {exc}',file=sys.stderr)
    return int(bool(errors))

if __name__=='__main__':
    sys.exit(main())

