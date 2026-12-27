"""Logical equivalents of visual glyphs in the reviewed font subsets.
R is a post-base reph, not the letter R. No font binaries are embedded.
"""
import hashlib
import io
import json
from pathlib import Path
from fontTools.ttLib import TTFont

REPH = "\ue001"
# Only these outline-verified glyphs encode a mapped short i in the
# reviewed visual subsets. A font name or a U+093F alone is insufficient.
PREBASE = {
    'FreeSerifBold': (1790, '99aaf0efd79056d3d1779185'),
    'FreeSerif': (1836, '8d461df91171cdfc3859b2b3'),
    'Lohit-Devanagari': (113, 'e458e4403e91538b7d2181a3'),
    'ArialUnicodeMS': (1439, 'a52176aa8481207bfb08a58d'),
    'ChanakyaUni-Bold': (484, 'dfbe072166ff26df12c0060c'),
    'ChanakyaUni': (484, 'e620a5014a10e3f1a75e3043'),
}

class FontMap(dict):
    prebase_id = None
def table(data):
    out = {}
    for spec in data.split():
        g, value = spec.split('=')
        for key in g.split(','):
            assert int(key) not in out
            out[int(key)] = value.replace('R', REPH)
    return out

FREE = table("""
9991=ेR 9993=ें 9994=ैं 9999=R 10000=्य 10002=R 10324=ईं 10325=क्ष 10326=ज्ञ 10327=हृ
10328=क् 10329=ख् 10330=ग् 10331=घ् 10332=च् 10333=ज् 10336=ण् 10337=त् 10338=थ्
10339=ध् 10340=न् 10341=प् 10342=फ् 10343=ब् 10344=भ् 10345=म् 10346=य् 10347=ल्
10349=व् 10350=श् 10351=ष् 10352=स् 10353=क़् 10356=ज़् 10357=फ़्
10392=त्त 10396=द्द 10397=द्ध 10402=द्य 10403=द्व 10426=ह्न 10427=ह्म 10428=ह्य 10429=ह्ल
10430=ह्व 10431=क्ष् 10485=रु 10486=रू 10528=ों 10529=ौं 10530=ेंR
""")
BOLD = table("""
4540=R 4543=ें 4544=ैं 4579=ईं 4580=क्ष 4581=ज्ञ
4583=क् 4584=ख् 4585=ग् 4586=घ् 4587=च् 4588=ज् 4591=ण् 4592=त् 4593=थ् 4594=ध्
4595=न् 4596=प् 4597=फ् 4598=ब् 4600=म् 4601=य् 4602=ल् 4604=व् 4605=श् 4606=ष्
4607=स् 4611=ज़् 4647=त्त 4652=द्ध 4658=द्व 4682=ह्म 4686=क्ष् 4740=रु 4741=रू
""")
LOHIT = table("""
217,260,283=ि 218=ें 221=ैं 224=R 227=्र 228=श्र 230=त्त 233=क् 234=ख् 235=ग्
238=च् 240=ज् 243=ट् 245=ड् 248=त् 249=थ् 252=न् 255=फ् 258=म् 262=ल्
265=व् 266=श् 267=ष् 268=स् 273=ज़् 278=क्ष् 290=ी 297=ू 301=क्र 303=ग्र
307=द्र 308=प्र 309=फ्र 310=ब्र 315=ह्र 318=क्त 347=द्ध 353=द्व 367=ह्म 375=रू 380=थ्र 385=ों
""")
CH = table("""
122=ओं 167=क् 168=ख् 169=ग् 170=घ् 172=च् 174=ज् 177=ट् 179=ड् 181=ण् 182=त्
183=थ् 185=ध् 186=न् 187=प् 188=फ् 189=ब् 190=भ् 191=म् 195=ल् 198=व् 199=श्
201=ष् 202=स् 209=च् 213=ञ् 216=ड् 219=त् 221=द् 223=न् 228=म्
256=क्र 259=ग्र 260=घ्र 263=ज्र 265=त्र 268=द्र 271=प्र 272=फ्र 273=ब्र 274=भ्र
275=म्र 278=व्र 279=श्र 281=स्र 283=हृ 285=ट्र 287=ड्र 329=शृ 344=च्च 359=त्त 360=त्त्
370=द्य 371=दृ 401=क्ष् 402=क्ष 404=ज्ञ 418=ड़ू 423=रु 424=हु 425=रू 426=हू
483,485=ि 487=ी 489,490=ु 493,494=ू 498=ृ 518,519=े 521,522=ै
528,529=ं 531,532=ँ 547,548=ीं 549=ीR 567=ें 570=ेR 573=ेंR 576=ैं 585=ों
586=ोR 587=ोंR 588=ौं 595,596,597=R 598,599=ंR 606=् 642=्र
645=क्क 647=क्त 649=क्ल 650=क्व 660=ज्ज 662=ज्व 663=ञ्च 665=ट्ट 666=ट्ठ
668=ड्ड 669=ड्ढ 673=द्द 674=द्ध 677=द्भ 679=द्व 680=न्न 683=प्त 684=ल्ल 686=श्च
687=श्ल 689=श्व 690=स्त्र 691=स्न 692=ष्ट 695=ष्ठ 697=ह्न 700=ह्म 703=ह्ल 705=ट्व 707=ष्ट्र
""")
# 7410..12 and 7414..18 are contextual alternatives. The corresponding
# anusvara and reph occur *separately* in the drawing stream.
ARIAL = table("""
6943=आ़ 6979=क्ष 6980=ज्ञ 6981=R 6989=क् 6991=ग् 6994=च् 6996=ज् 6999=ट् 7001=ड्
7003=ण् 7004=त् 7005=थ् 7006=द् 7007=ध् 7008=न् 7009=प् 7010=फ् 7011=ब्
7014=य् 7016=ल् 7018=व् 7019=श् 7020=ष् 7021=स् 7022=ह् 7023=क्ष् 7032=ज़्
7059=क्र 7061=ग्र 7062=घ्र 7066=ज्र 7069=ट्र 7071=ड्र 7074=त्र 7075=थ्र 7076=द्र
7079=प्र 7080=फ्र 7081=ब्र 7082=भ्र 7083=म्र 7087=व्र 7088=श्र 7090=स्र 7091=ह्र
7142=त्र् 7195=ु 7263=हु 7264=हू 7265=हृ 7271=रु 7272=रू 7275=त्त 7276=त्त्
7277=ीं 7278=ीR 7286=ें 7287=ेR 7288=ेंR 7289=ैं 7290=ैR 7298=ों 7299=ोR
7300=ोंR 7301=ौं 7304=ंR 7306=ईं 7309=एं 7312=ओं 7331=क्न 7332=क्व 7333=क्क
7334=क्त 7336=ग्न 7340=च्च 7343=ज्ज 7349=ट्ट 7350=ट्ठ 7351=ट्य 7354=ड्ढ 7355=ड्ड
7357=ड्य 7360=त्न 7362=द्न 7363=द्घ 7364=द्ग 7367=द्व 7373=द्ध 7374=द्द 7377=द्म
7378=द्य 7382=न्न 7384=प्न 7385=प्त 7390=व्य 7391=श्च 7393=श्व 7395=श्ल 7396=श्न
7397=ष्ट 7398=ष्ट्र 7399=ष्ठ 7401=स्न 7403=स्त्र 7404=ह्म 7405=ह्य
7407,7408,7410,7411,7412,7414,7415,7416,7418=ि 7409=ी 7413=ीं 7417=ीR
""")
MANGAL = table("219=न् 230=श् 233=ह् 287=त्र 294=ब्र 302=श्र 551=ी 581=ें 585=ों")
MAPS = {'FreeSerif':FREE, 'FreeSerifBold':BOLD, 'ChanakyaUni':CH, 'ChanakyaUni-Bold':CH,
        'Lohit-Devanagari':LOHIT, 'ArialUnicodeMS':ARIAL, 'Mangal-Bold':MANGAL}

def signatures(data, ids):
    """Hash unhinted expanded contours, so a different font revision cannot reuse an ID blindly."""
    font = TTFont(io.BytesIO(data), lazy=True)
    # Reviewed subsets contain only the painted contours. A complete font
    # with a Unicode cmap may already encode logical text, so leave it alone.
    if 'glyf' not in font or 'cmap' in font:
        return {}
    glyphs = font['glyf']
    order = font.getGlyphOrder()
    result = {}
    for gid in ids:
        if not 0 < gid < len(order):
            continue
        points, ends, flags = glyphs[order[gid]].getCoordinates(glyphs)
        if points:
            payload = (font['head'].unitsPerEm,list(points),list(ends),list(flags))
            result[gid] = hashlib.sha256(repr(payload).encode('ascii')).hexdigest()[:24]
    return result

def trusted():
    return json.loads(Path(__file__).with_name('outlines.json').read_text('utf8'))

def identify(doc, page, cache, approved):
    """Resolve only unambiguous font resources. Cache by document xref."""
    found = {}
    for x, ext, typ, base, *rest in page.get_fonts():
        face = base.split('+')[-1]
        if face not in MAPS:
            continue
        if x not in cache:
            matches = FontMap()
            try:
                ids=set(MAPS[face])
                if face in PREBASE: ids.add(PREBASE[face][0])
                for gid, fp in signatures(doc.extract_font(x)[3],ids).items():
                    if PREBASE.get(face)==(gid,fp):
                        matches.prebase_id=gid
                    if fp in approved.get(face,{}).get(str(gid),[]):
                        matches[gid] = MAPS[face][gid]
            except Exception:
                # Unreadable font programs take the same review route as unknown fonts.
                matches = FontMap()
            cache[x] = matches
        if face in found and (found[face] != cache[x] or
                getattr(found[face],'prebase_id',None)!=getattr(cache[x],'prebase_id',None)):
            found[face] = {}
        else:
            found[face] = cache[x]
    return found

