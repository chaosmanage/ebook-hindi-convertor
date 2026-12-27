"""Page reconstruction from PDF glyphs and geometry. No language model or network."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import re
import unicodedata as ud
from glyphs import identify, REPH

CONS = r'[क-हक़-य़ॸ-ॿ]़?'
CLUSTER = rf'{CONS}(?:्[\u200c\u200d]?{CONS})*'
SHORT_I = re.compile(rf'ि({CLUSTER})')
REPH_AFTER = re.compile(rf'({CLUSTER}्?[\u093a-\u093c\u093e-\u094c\u094e\u094f\u0900-\u0903]*){REPH}')
BAD_START = re.compile(r'(?<![\u0900-\u097f\u200c\u200d])[\u0900-\u0903\u093a-\u093c\u093e-\u094f\u0951-\u0957\u0962\u0963]')
HAS_HINDI = re.compile('[\u0900-\u097f]')
BAD_CODE = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ue000-\uf8ff\ufffd\ufffe\uffff]')
END = re.compile(r"""[।॥!?…:.]['’”»")\]]*$""")
PUNC = re.compile(r'\s+([,।॥!?;:])')
JOIN_DOT = re.compile(r'(?<=[क-हक़-य़]) *◌(?=[ा-ौ्ःं़])')
TWO_VOWELS = re.compile('[ा-ौ][ा-्]')
ODD_SIGNS = re.compile(r'[ंँः][ा-्]|्[ा-्]|[ि-ौ]़|[ंँ][ंँ]|[अ-औ][ा-ौ]')
@dataclass
class Line:
    x: float
    y: float
    right: float
    size: float
    text: str
    bold: bool = False
    issues: list = field(default_factory=list)
    kind: str = 'p'
    bbox: tuple = ()

def logical(raw):
    # Defer both operations until the entire visual run has been assembled.
    raw = SHORT_I.sub(r'\1ि',raw)
    raw = REPH_AFTER.sub(r'र्\1',raw)
    return raw

def clean_dots(text):
    # An artificial dotted base after a split font run can be joined if
    # it is attached to a real base. Retain unresolved cases for review.
    text = re.sub(r'्◌्','्',text)
    text = re.sub(r'(?<=[क-ह]) +ि◌(?=[क-ह])','ि',text)
    text = re.sub(r'([क-ह])ं◌([ुू])',r'\1\2ं',text)
    text = re.sub(r'([क-ह]ी)◌ं',r'\1ं',text)
    return JOIN_DOT.sub('', text)

def decode(spans, maps, report):
    segments=[]; problems=[]; prev_end=None; prev_size=None; prev_x=None
    for idx,s in enumerate(spans):
        # Some PDF generators paint a space and reset the cursor to the
        # very same x. It has no visual width. Limit to split conjuncts.
        if (idx and idx+1<len(spans) and len(s['chars'])==1 and s['chars'][0][0]==32
            and segments and segments[-1][1] and segments[-1][1][-1].endswith('्')
            and abs(spans[idx+1]['chars'][0][2][0]-s['chars'][0][2][0]) < .06*s['size']):
            continue
        face=s['font']
        mapping=maps.get(face,{})
        prebase=getattr(mapping,'prebase_id',None)
        visual=bool(mapping) or prebase is not None
        buf=[]
        for cp,gid,point,bbox in s['chars']:
            if cp in (65533,0):
                if gid in mapping:
                    ch=mapping[gid]
                    report['recovered']+=1
                else:
                    ch='�'
                    problems.append(f'{face} glyph {gid}')
                    report['unknown'][f'{face}/{gid}']+=1
            elif cp==0x93f and visual:
                # Protect logical i inside an otherwise damaged run, including
                # virtual characters from a multi-code-point ToUnicode entry.
                if gid==prebase and (prev_x is None or point[0]>=prev_x-.15*s['size']):
                    ch='ि'
                else:
                    ch='\ue002'
            elif face.startswith('Wingdings'):
                ch='◆'
            else:
                ch=chr(cp)
            if (prev_end is not None and point[0]-prev_end > 0.30*min(s['size'],prev_size)
                and not ch.isspace() and ch[:1] not in 'ंँःाीुूृेैॉोौ्।,;:!?'+REPH
                and (not buf or not buf[-1].endswith('्'))):
                buf.append(' ')
            buf.append(ch)
            prev_end=bbox[2]
            prev_size=s['size']
            # A zero-width overlay (e.g. the ू in यूनिवर्सिटी) can start
            # further right than the next glyph. It isn't a base character.
            prev_x=point[0] if bbox[2]-point[0]>.15*s['size'] and re.fullmatch(CONS,ch) else None
        if segments and segments[-1][0]==visual:
            segments[-1][1].extend(buf)
        else:
            segments.append((visual,buf))
    tokens=[]
    for visual,buf in segments:
        raw=''.join(buf)
        if visual:
            if '◌' in raw:
                report['dotted']+=raw.count('◌')
                raw=clean_dots(raw)
            raw=logical(raw).replace('\ue002','ि')
        tokens.append(raw)
    text=''.join(tokens)
    if '◌' in text:
        text=clean_dots(text)
    text=' '.join(text.split())
    if any(v for v,_ in segments):
        # These broken sources sometimes split a conjunct across real spaces.
        # Keep legitimate word-final viramas, such as भगवान् शिव.
        text=re.sub(r'च् +च','च्च',text)
        text=re.sub(r'ष् +([टठ])',r'ष्\1',text)
        text=text.replace('षड् य','षड्य').replace('अाे','ओ').replace('अा','आ').replace('ाे','ो').replace('ेा','ो')
        text=re.sub(r'([क-ह])([ा-ौ])़',r'\1़\2',text)
    text=PUNC.sub(r'\1',text)
    if '◌' in text: problems.append('unresolved dotted base')
    if REPH in text: problems.append('unresolved reph')
    if BAD_START.search(text): problems.append('unattached sign')
    if TWO_VOWELS.search(text): problems.append('two dependent vowels')
    elif ODD_SIGNS.search(text): problems.append('ambiguous sign sequence in PDF')
    if BAD_CODE.search(text): problems.append('unmapped code')
    return ud.normalize('NFC',text),sorted(set(problems))

def group_spans(spans):
    # Preserve the painter's order inside each run, including negative advances.
    # Only reorder whole lines. Floating initials have a lower baseline.
    groups=[]
    for s in spans:
        x,y=s['chars'][0][2]
        if groups:
            prev=groups[-1][-1]
            if abs(y-prev['chars'][0][2][1])<max(1.8,.22*min(s['size'],prev['size'])) and x>=prev['chars'][0][2][0]-2:
                groups[-1].append(s)
                continue
        groups.append([s])
    groups.sort(key=lambda g:(round(g[0]['chars'][0][2][1],1),g[0]['chars'][0][2][0]))
    return groups

def attach_initials(lines,report):
    # A drop cap can extend down to the SECOND baseline. Find the highest
    # indented line beside it, even if the cap was painted before the title.
    for cap in list(lines):
        if len(cap.text)>6 or cap.issues or not HAS_HINDI.search(cap.text):continue
        candidates=[l for l in lines if l is not cap and cap.size>1.48*l.size
                    and -.25*l.size<=l.x-cap.right<=.66*l.size
                    and -.53*l.size<=cap.y-l.y<=1.65*l.size and l.right>cap.right+2*l.size]
        if not candidates:continue
        target=min(candidates,key=lambda l:l.y)
        target.x=cap.x
        target.text=cap.text+target.text
        lines.remove(cap)
        report['dropcaps']+=1

def lines_for(page,cache,approved,report):
    spans=[s for s in page.get_texttrace() if s['type'] in (0,1) and s['chars'] and s.get('opacity',1)>0]
    if not spans:return [],None
    if page.rotation or any(abs(s['dir'][1])>.05 or s['dir'][0]<0 for s in spans):
        return [],'rotated content'
    maps=identify(page.parent,page,cache,approved)
    # A known typeface with a real Unicode mapping can already be logical.
    # Only activate visual mode for fonts with evidence of broken mapping.
    broken={s['font'] for s in spans if any(c[0] in (0,65533) for c in s['chars'])}
    for face in list(maps):
        if face not in broken and not any(s['font']==face and any(c[0]==0x93f for c in s['chars']) for s in spans):
            maps.pop(face)
    groups=group_spans(spans)
    out=[]
    for row in groups:
        text,issues=decode(row,maps,report)
        if not text: continue
        weights=Counter()
        bold=0
        for s in row:
            n=sum(c[0]!=32 for c in s['chars'])
            weights[round(s['size'],1)]+=n
            if 'Bold' in s['font'] or s['flags']&16:bold+=n
        size=weights.most_common(1)[0][0]
        x,y=row[0]['chars'][0][2]
        right=max(s['bbox'][2] for s in row)
        line=Line(x,y,right,size,text,bold>weights.total()*.6,issues)
        out.append(line)
    attach_initials(out,report)
    if not out:return [],None
    if sum(bool(l.issues) for l in out)>max(2,len(out)*.16):
        return out,'multiple uncertain lines'
    # A font may map to printable Latin letters even when the drawing is Hindi.
    s=''.join(l.text for l in out)
    if any(re.search(r'krut[iy]|chanakya(?!uni)|devlys|shusha|walkman-chanakya|aps-dv|shivaji',sp['font'],re.I)
           and not any(0x900<=c[0]<=0x97f for c in sp['chars']) for sp in spans):
        return out,'legacy Hindi font'
    if len(s)>150 and not HAS_HINDI.search(s) and sum(0xc0<=ord(c)<0x900 for c in s)>len(s)*.10:
        return out,'unrecognized encoding or script'
    return out,None

def classify(lines,width,body):
    for i,line in enumerate(lines):
        center=abs((line.right+line.x)-width)<width*.08 and line.right-line.x<width*.63
        if line.size>body*1.14 and len(line.text)<140:
            line.kind='h2'
        elif center and len(line.text)<65:
            line.kind='center'
        elif line.bold:
            line.kind='bold'
        if line.issues:
            top=line.y-1.08*line.size
            bot=line.y+.38*line.size
            if i and lines[i-1].y<line.y:
                top=max(top,lines[i-1].y+.23*lines[i-1].size)
            if i<len(lines)-1 and lines[i+1].y>line.y:
                bot=min(bot,lines[i+1].y-.88*lines[i+1].size)
            line.bbox=(max(0,line.x-4),min(line.y-.72*line.size,top),min(width,line.right+4),max(line.y+.22*line.size,bot))
            line.kind='snippet'

def table_regions(page,lines,body):
    """Adjacent horizontal cell borders identify ruled tables including continuations."""
    width=page.rect.width
    bars=defaultdict(set)
    for path in page.get_drawings():
        r=path['rect']
        if path['type']=='f' and r.height<1.2 and r.width>15:
            bars[round(r.y0,1)].add((int(r.x0),int(r.x1)))
    bars={y:cells for y,cells in bars.items() if len(cells)>1 and sum(b-a for a,b in cells)>width*.62}
    if not bars:return []
    # Separate successive tables when a paragraph or a caption intervenes.
    groups=[]
    for y in sorted(bars):
        if not groups:
            groups.append([y])
            continue
        prev=groups[-1][-1]
        prose=any(prev<l.y<y and (l.text.startswith('तालिका') or
                  (l.right-l.x>width*.67 and l.size>=body*.96 and len(l.text)>46)) for l in lines)
        if y-prev>body*6 and (prose or bars[y]!=bars[prev]) and not (len(bars)==3 and len(groups[-1])==2):
            groups.append([])
        groups[-1].append(y)
    regions=[]
    for group in groups:
        top,bottom=group[0],group[-1]
        if len(group)==1:
            top=0
        if len(group)==2 and bottom-top<4*body:
            bottom=page.rect.height
        if len(group)>2 and bottom>page.rect.height*.86:
            bottom=page.rect.height
        inside=[l for l in lines if top<l.y<bottom]
        if not inside:continue
        if not top:top=max(0,min(l.y-1.3*l.size for l in inside))
        if bottom==page.rect.height:bottom=min(bottom,max(l.y+.55*l.size for l in inside))
        cells=[c for y in group for c in bars[y]]
        left=min([a for a,b in cells]+[l.x for l in inside])
        right=max([b for a,b in cells]+[l.right for l in inside])
        regions.append((max(0,left-3),max(0,top-2),min(width,right+3),min(page.rect.height,bottom+3)))
    return regions

def continuation(a,b,left,right,cross=False):
    if not a or a.kind!=b.kind or b.kind not in ('p','bold'):return False
    if abs(a.size-b.size)>1.15:return False
    if not cross and (b.y-a.y>1.46*a.size or b.y-a.y<.65*a.size): return False
    if b.x-left>0.46*b.size and b.x-a.x>0.38*b.size: return False
    if b.x-left>0.48*b.size and END.search(a.text):return False
    if b.text.startswith(('“','‘‘','‘','"','•','◆')) and END.search(a.text):return False
    if a.right<right-1.4*a.size and END.search(a.text):return False
    if a.right<right-5*a.size:return False
    return True

def combine(a,b):
    if a.endswith('\u00ad'):return a[:-1]+b
    if a.endswith(('-', '‑','/','\u200d')) or b.startswith(('।','॥',',','?','!','”','’')):return a+b
    return a+' '+b

def report_for(n):
    return dict(page=n,recovered=0,unknown=Counter(),dropcaps=0,dotted=0,review=[],route='text')

