import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from lxml import etree as ET
import pymupdf as pdf

from convert import convert
from glyphs import MAPS, REPH, trusted, FontMap
from recover import logical, decode, report_for, clean_dots, BAD_START, ODD_SIGNS
from examples import EXAMPLES, pair

def paragraphs(path):
    with ZipFile(path) as z:
        return [''.join(p.itertext()) for name in z.namelist() if name.startswith('EPUB/c')
                for p in ET.fromstring(z.read(name)).findall('.//{*}p')]

class Clusters(unittest.TestCase):
    def test_mixed_unicode_and_prebase(self):
        mapping=FontMap(MAPS['FreeSerif'])
        mapping.prebase_id=1836
        chars=[]
        for j,c in enumerate('शिव िशव'):
            gid=1836 if j==4 else 1
            chars.append((ord(c),gid,(10*j,20),(10*j,0,10*j+10,20)))
        spans=[dict(font='FreeSerif',size=12,chars=chars)]
        self.assertEqual(decode(spans,{'FreeSerif':mapping},report_for(1)),('शिव शिव',[]))

    def test_visual(self):
        for raw,expected in [('िक','कि'),('ित्र','त्रि'),('िक्ष','क्षि'),('पिरवार','परिवार'),
                             ('िक़','क़ि'),('िद्वतीय','द्वितीय'),('िस्\u200dथ','स्\u200dथि'),
                             ('चच'+REPH,'चर्च'),('धािम'+REPH+'क','धार्मिक'),('वषों'+REPH,'वर्षों')]:
            with self.subTest(raw=raw):self.assertEqual(logical(raw),expected)
    def test_preserve_true_spaces(self):
        raw='भगवान् शिव सच् चा बूढे़'
        face='ChanakyaUni'
        span=dict(font=face,size=12,chars=[(ord(c),1,(i,12),(i,0,i+1,12)) for i,c in enumerate(raw)])
        self.assertEqual(decode([span],{face:MAPS[face]},report_for(1)),('भगवान् शिव सच्चा बूढ़े',[]))
        self.assertEqual(clean_dots('ब्रह्म ◌ाजी'),'ब्रह्माजी')
    def test_outlines(self):
        fingerprints=trusted()
        for face,gids in fingerprints.items():
            for gid in gids:self.assertIn(int(gid),MAPS[face])
        self.assertEqual(MAPS['FreeSerif'][10528],'ों')
        self.assertEqual(MAPS['ArialUnicodeMS'][6979],'क्ष')
        self.assertEqual(MAPS['ChanakyaUni'][402],'क्ष')
    def test_unknown_is_flagged(self):
        normal=dict(font='Unrecognized',size=12,chars=[(65533,402,(0,10),(0,0,10,10))])
        report=report_for(1)
        value,issues=decode([normal],{},report)
        self.assertIn('�',value)
        self.assertTrue(issues)
        self.assertEqual(report['unknown']['Unrecognized/402'],1)
    def test_audit(self):
        self.assertTrue(BAD_START.search(' िक'))
        self.assertTrue(ODD_SIGNS.search('बूढे़'))
        self.assertFalse(ODD_SIGNS.search('बूढ़े'))
        self.assertFalse(BAD_START.search('किताबें और उन्हें'))

class Processing(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.path=self.folder/'हिन्दी.pdf'
    def test_native_unicode_and_roundtrip(self):
        text='मैंने पिताजी को किताब दी। क्या तुम्हें हिन्दी पसंद है?'
        with pdf.open() as d:
            p=d.new_page()
            p.insert_font(fontname='hinditest',fontbuffer=pdf.Font(script=9).buffer)
            p.insert_text((30,60),text,fontname='hinditest',fontsize=13)
            d.save(self.path)
        name,a=convert(self.path,self.folder)
        self.assertEqual(a['routes'],{'text':1})
        self.assertEqual(paragraphs(name),[text])
        self.assertTrue(a['verified'])
    def test_scan_and_reviewed_page(self):
        with pdf.open() as d:
            p=d.new_page(width=130,height=160)
            pm=pdf.Pixmap(pdf.csRGB,pdf.IRect(0,0,80,80),False)
            pm.clear_with(230)
            p.insert_image(p.rect,stream=pm.tobytes())
            d.save(self.path)
        name,a=convert(self.path,self.folder)
        self.assertEqual(a['routes'],{'illustration or scan':1})
        self.assertTrue(a['warnings'])
        self.assertEqual(a['images'],1)
        review=self.folder/'check.json'
        config={'source_sha256':hashlib.sha256(self.path.read_bytes()).hexdigest(),'pages':{'1':'सत्यापित पाठ।'}}
        review.write_text(json.dumps(config))
        name,a=convert(self.path,self.folder,corrections=review)
        self.assertEqual(paragraphs(name),['सत्यापित पाठ।'])
        config['source_sha256']='bad'
        review.write_text(json.dumps(config))
        with self.assertRaises(ValueError):convert(self.path,self.folder,corrections=review)
    def test_no_overwrite_unrelated_epub(self):
        with pdf.open() as d:
            d.new_page()
            d.save(self.path)
        target=self.path.with_suffix('.epub')
        target.write_bytes(b'retain')
        with self.assertRaises(FileExistsError):convert(self.path,self.folder)
        self.assertEqual(target.read_bytes(),b'retain')

@unittest.skipUnless(Path('Need to be fixed').is_dir() and Path('output/books').is_dir(),'local corpus absent')
class BookExamples(unittest.TestCase):
    def test_kindle_photo_passage(self):
        old,new=pair('Mit')
        self.assertIn('पगुइन बु स िमथक डॉ टर देवद पटनायक ने मेिडकल साइंस म िश ा-दी ा हािसल की है। हालांिक',old)
        self.assertIn('पेंगुइन बुक्स मिथक डॉक्टर देवदत्त पटनायक ने मेडिकल साइंस में शिक्षा-दीक्षा हासिल की है। हालांकि',new)

    def test_author_credits(self):
        for prefix,expected,number in [('Dev','देवदत्त पटनायक',4),('Mit','देवदत्त पटनायक',6),('Oly','देवदत्त पट्टनायक',2)]:
            self.assertEqual(pair(prefix)[1].count(expected),number)

    def test_initials_in_two_baselines(self):
        text=pair('Oly')[1]
        self.assertIn('ज़ियुस को टाइटंस की',text)
        self.assertIn('सिकंदर॒ (Alexander)',text)
        self.assertNotIn('ज़िलेकिन',text)
        self.assertIn('ओलिम्पस',text)

    def test_cover_and_destinations(self):
        total=0
        for source in Path('Need to be fixed').glob('*.pdf'):
            if source.name[:3] not in ('Dev','Mit','Oly','Rus','Ula'):continue
            path=next(Path('output/books').glob(source.name[:3]+'*.epub'))
            with pdf.open(source) as doc, ZipFile(path) as z:
                opf=ET.fromstring(z.read('EPUB/package.opf'))
                items={item.get('id'):item for item in opf.find('{*}manifest')}
                cover,=opf.findall('.//{*}item[@properties="cover-image"]')
                self.assertEqual(opf.find('.//{*}meta[@name="cover"]').get('content'),cover.get('id'))
                original=doc.extract_image(doc[0].get_image_info(xrefs=True)[0]['xref'])['image']
                self.assertEqual(z.read('EPUB/'+cover.get('href')),original)
                spine=[items[r.get('idref')].get('href') for r in opf.find('{*}spine')]
                roots=[ET.fromstring(z.read('EPUB/'+name)) for name in spine]
                self.assertEqual(roots[0].xpath('//@src'),[cover.get('href')])
                self.assertFalse(''.join(roots[0].find('{*}body').itertext()).strip())
                self.assertEqual([i for r in roots for i in r.xpath('//@id')],[f'page-{n}' for n in range(1,len(doc)+1)])
                total+=sum(len(r.findall('.//{*}a')) for r in roots)
        self.assertEqual(total,50)

    def test_old_and_new_text(self):
        books={key:pair(key) for key in {e[0] for e in EXAMPLES}}
        for key,n,_,old,new,*rest in EXAMPLES:
            with self.subTest(key=key,page=n):
                self.assertIn(old,books[key][0])
                if new:self.assertIn(new,books[key][1])
    def test_whole_output(self):
        for name in Path('output/books').glob('*.epub'):
            text=' '.join(paragraphs(name))
            self.assertNotRegex(text,r'[\ufffd\ue001◌]')
            self.assertIsNone(BAD_START.search(text))
            self.assertIsNone(ODD_SIGNS.search(text))
            info=json.loads(name.with_suffix('.report.json').read_text('utf8'))
            self.assertEqual([r['page'] for r in info['page_details']],list(range(1,info['pages']+1)))

if __name__=='__main__':unittest.main()

