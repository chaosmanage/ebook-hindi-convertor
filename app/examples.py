from pathlib import Path
import zipfile,json,re,unicodedata as ud
from lxml import etree as ET
def read_text(p):
 with zipfile.ZipFile(p) as z:
  import posixpath
  base=ET.fromstring(z.read("META-INF/container.xml")).find('.//{*}rootfile').get("full-path")
  m=ET.fromstring(z.read(base))
  items={i.get("id"):i.get("href") for i in m.find('{*}manifest')}
  text=[]
  for r in m.find('{*}spine'):
   name=posixpath.normpath(posixpath.join(posixpath.dirname(base),items[r.get('idref')]))
   body=ET.fromstring(z.read(name)).find('{*}body')
   if body is not None:text.append(''.join(body.itertext()))
  return ' '.join(' '.join(text).split())
def pair(prefix):
 return [read_text(next(Path(path).glob(prefix+'*.epub'))) for path in ('Need to be fixed','output/books')]

import pymupdf as pdf
from html import escape
import base64

EXAMPLES=[
("Rus",13,(271,89,408,107),"मने िपताजी को सोनो का तोहफा","मैंने पिताजी को सोनो का तोहफा",
 "Short i and missing nasal vowel","ChanakyaUni 576 draws ैं. Reinsert both signs in मैंने. Place the pre-base ि after प in the character stream. The reader draws it on the left."),
("Dev",49,(128,70,387,90),"कौरव थे, उ ह िमल गई । इसका या मतलब है?","कौरव थे, उन्हें मिल गई। इसका क्या मतलब है?",
 "Half letters and false word breaks","Recover न्, ें and क् in the bold font. Restore मिल and attach the danda. The old या is itself a valid word, so spelling checks alone miss the error."),
("Mit",13,(188,69,372,89),"जो एक समूह के लोग के िलए","जो एक समूह के लोगों के लिए",
 "A real word lost its ending","FreeSerif 10528 represents ों as one shape. Restoring it gives लोगों. Reorder ि only inside the affected cluster in लिए."),
("Oly",13,(173,70,383,86.5),"िवन ता क अपे ा रखी गयी। चच सभी मत","विनम्रता की अपेक्षा रखी गयी। चर्च सभी मतों",
 "Conjuncts, long i and reph","Decode म्र, ी and क्ष. Move the post-base reph to the start of the final cluster in चर्च. Restore the missing ों in मतों."),
("Ula",48,(140,89,343,109),"ऐसे श द आपक वा य क िलए अ छ ह गे।","ऐसे शब्द आपके स्वास्थ्य के लिए अच्छे होंगे।",
 "Several missing shapes in one phrase","Rebuild ब्, स्, स् + थ् + य, च्, and vowel marks from separate glyphs. Preserve boundaries between actual words."),
("Oly",77,(69,304,197,330),"ज ब इिडपस अपने िपता के","जब इडिपस अपने पिता के",
 "Detached decorative initial","Match the oversized ज to the first body line by position and size. Join it to ब, leaving the preceding chapter heading and illustration separate."),
("Mit",58,(82,70,245,84.5),"र नाकर राह का डकैत और ह यारा था।","रत्नाकर राह का डकैत और हत्यारा था।",
 "Two lost half forms","Both blanks hide त्. Join it to न in रत्नाकर and to य in हत्यारा. Keep the spaces around राह का डकैत."),
("Rus",14,(177,70,301,90),"लहर क सरसराहट क ऊपर","लहरों की सरसराहट के ऊपर",
 "Same damaged token, different repairs","The first क needs ी and the second needs े. ChanakyaUni uses different glyphs for each. A global replacement of क would fail."),
("Ula",6,(337,181,445,200),"एक स चा स न पु ष","एक सच्चा सज्जन पुरुष",
 "An actual space within a conjunct","The source splits च् from च. Close this narrowly defined gap. Restore ज्ज and रु from the underlying glyphs. Preserve legitimate word-final halants such as भगवान् शिव."),
("Dev",10,(69,219,215,239),"भारतीय पौरािणक सं कृित","भारतीय पौराणिक संस्कृति",
 "Misplaced vowels inside words","Move ि from before ण and त to logical order. Recover स् in संस्कृति. A detector looking only at the first character of each word misses this."),
("Ula",35,(242,68,372,103),"सोने का पे",None,
 "A source defect stays visible","The PDF draws two missing-glyph boxes. The EPUB keeps the heading as an image and flags PDF page 35. Substituting a likely word would add text the printed heading cannot confirm.")
]
NAMES=dict(Dev='Devlok',Mit='Mithak',Oly='Olympus',Rus='Ruskin Bond',Ula='Ulata Latka Raja')
def build():
    root=Path('output/evidence')
    root.mkdir(exist_ok=True,parents=True)
    books={k:pair(k) for k in NAMES}
    cards=[]
    for i,(code,n,box,old,new,topic,reason) in enumerate(EXAMPLES,1):
        a,b=books[code]
        if old not in a or (new and new not in b):
            raise ValueError((code,n,old in a,new and new in b))
        with pdf.open(next(Path('Need to be fixed').glob(code+'*.pdf'))) as d:
            clip=d[n-1].get_pixmap(matrix=pdf.Matrix(3.5,3.5),clip=pdf.Rect(box),alpha=False)
            png=clip.tobytes('png')
            (root/f'{code}-{n}.png').write_bytes(png)
        report=json.loads(next(Path('output/books').glob(code+'*.report.json')).read_text('utf8'))
        if not new and 'line image' not in report['page_details'][n-1]['route']:
            raise ValueError('Missing image fallback')
        encoded=base64.b64encode(png).decode()
        after=escape(new) if new else 'Original line image retained'
        cards.append(f'''<article data-book="{code}">
        <div class="tag">{i:02} &nbsp; / &nbsp; {NAMES[code]} &nbsp; · &nbsp; PDF p. {n}</div>
        <h2>{topic}</h2>
        <div class="labels">Printed PDF</div>
        <div class="sample"><img src="data:image/png;base64,{encoded}" alt="Source excerpt from page {n}" style="width:{(box[2]-box[0])*2:.1f}px"></div>
        <div class="compare">
        <div class="bad"><div class="labels">Old EPUB</div><div class="hindi" lang="hi">{escape(old)}</div></div>
        <div class="good"><div class="labels">Rebuilt EPUB</div><div class="hindi" lang="hi">{after}</div></div>
        </div><p>{escape(reason)}</p></article>''')
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Hindi conversion | Evidence from five books</title>
    <style>
    * {box-sizing:border-box} body {background:#f4f3ed;color:#1c3533;margin:0;font:16px/1.55 system-ui,sans-serif}
    main {max-width:950px;margin:auto;padding:42px 18px}
    h1 {font:600 clamp(30px,5vw,50px)/1.05 Georgia;margin:12px 0}
    h2 {font-size:22px;line-height:1.3;margin:10px 0 20px}
    article {background:white;padding:clamp(15px,4vw,32px);margin:20px 0;border:1px solid #dfdfd8;border-radius:14px;break-inside:avoid}
    .labels,.tag {font-size:12px;text-transform:uppercase;font-weight:700;letter-spacing:1px}.tag{color:#146554}
    .hindi {font:23px/1.7 "Nirmala UI","Noto Sans Devanagari",sans-serif;margin-top:8px}
    .sample {padding:6px 0 12px} img {max-width:100%;vertical-align:middle}
    .compare {display:grid;grid-template-columns:1fr 1fr;gap:8px}.compare>div{padding:16px;border-radius:9px}
    .bad {background:#fbefea;color:#7d3022}.good {background:#e5f4ec;color:#144f41}
    article p{margin-bottom:0} select {color:inherit;font:inherit;border:1px solid #acb9b1;background:white;border-radius:8px;padding:8px}
    @media(max-width:600px){.compare{grid-template-columns:1fr}}
    @media print{body{background:white}select,label{display:none}main{padding:0}article{margin:12px 0;padding:12px}}
    </style><main><div class="tag">Hindi PDF to EPUB &nbsp; / &nbsp; Conversion audit</div>
    <h1>What changed on the page?</h1>
    <p>Ten before-and-after excerpts and one damaged heading. Each printed sample is rendered directly from the PDF. Both text columns were checked against the EPUB bodies after collapsing whitespace. Use the printed sample to judge the result.</p>
    <label>Show <select onchange="document.querySelectorAll('article').forEach(a=>a.hidden=!!this.value &amp;&amp; a.dataset.book!==this.value)"><option value="">All five books</option>'''
    html+=''.join(f'<option value="{k}">{v}</option>' for k,v in NAMES.items())
    html+='</select></label>'+''.join(cards)+'''<p>These examples were selected for specific failure modes. They do not measure word accuracy across the books. Images retain the printed appearance but cannot resize like text.</p></main></html>'''
    Path('output/Before and after.html').write_text(html,encoding='utf8')
if __name__=='__main__':build()

