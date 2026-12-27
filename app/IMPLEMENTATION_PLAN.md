# Hindi PDF to Kindle EPUB | Findings and proposed implementation

**Implementation approved and completed.** This document records the original diagnosis and proposed test plan. References below to a frozen draft describe the earlier baseline. The delivered version passes the mixed-order regression, the full Kindle-photo passage and all 12 author credits. The five books retain their original cover artwork, with 652 page anchors and 50 internal links. Their review sheets flag 101 pages. External links and intricate styling may still need review. See the [current instructions and limitations](../README.md).

## See the failures first

Open the [print samples and EPUB comparisons](../output/Before%20and%20after.html) for thirteen side-by-side examples and one damaged source heading. The original print is shown above each pair. The text below is drawn from the old EPUB and the previously generated draft, with whitespace collapsed for display. Each example tests one decision the converter must make. These were selected to expose problems rather than to estimate an accuracy rate.

### Whole-passage check from the Kindle photo

The photograph matches the opening of the author biography on Mithak PDF page 5. This sample was supplied after the draft was frozen. The original EPUB already has the damaged text shown on the device. The printed line and the existing draft agree through हालांकि, after allowing for line wrapping.

![Publisher heading, title and opening of the author biography in the PDF](../output/evidence/Mithak-5-printed.png)

| Region | Old EPUB, whitespace collapsed | Printed PDF and frozen draft |
|---|---|---|
| Publisher | पगुइन बु स | पेंगुइन बुक्स |
| Title | िमथक | मिथक |
| Opening | डॉ टर देवद पटनायक ने मेिडकल | डॉक्टर देवदत्त पटनायक ने मेडिकल |
| Following words | साइंस म िश ा-दी ा हािसल की है। हालांिक | साइंस में शिक्षा-दीक्षा हासिल की है। हालांकि |

Four recurring FreeSerif glyphs account for seven missing shapes in this short passage. They also occur **5,576 times** across the Devlok and Mithak PDFs in the same regular font. This is a count of source glyphs, not of verified word repairs.

| Shape | Examples in the photograph | Occurrences in these two PDFs |
|---|---|---:|
| ें (9993) | पेंगुइन, में | 3,743 |
| क् (10328) | बुक्स, डॉक्टर | 982 |
| त्त (10392) | देवदत्त | 251 |
| क्ष (10325) | शिक्षा, दीक्षा | 600 |

There are five separate short-i ordering cases in मिथक, मेडिकल, शिक्षा, हासिल and हालांकि. These keep the vowel in the old file but assign it to the wrong position. A check for missing drawings alone would overlook them. Require the entire passage to match in searchable text, including the hyphen, punctuation and spaces, then check what the Kindle actually displays. The photo establishes the old rendering only.

### Author names and edition-specific spelling

All **12 searchable Hindi credits** for Devdutt Pattanaik across these three PDFs were damaged in the old EPUBs. I checked the glyphs drawn at each occurrence and counted each full name in the old and frozen draft EPUB bodies. Text embedded only in artwork is outside these counts.

| Edition and PDF pages | Old EPUB | Printed spelling | Matches in old → draft |
|---|---|---|---:|
| Devlok, p.3 twice, pp.5 and 130 | देवद पटनायक | देवदत्त पटनायक | 0/4 → 4/4 |
| Mithak, pp.3, 5, 6, 150 and p.153 twice | देवद पटनायक | देवदत्त पटनायक | 0/6 → 6/6 |
| Olympus, p.4 twice | देवद प नायक | देवदत्त पट्टनायक | 0/2 → 2/2 |

**Devlok, printed title page 5**

![देवदत्त पटनायक as printed on Devlok page 5](../output/evidence/Dev-author.png)

**Olympus, printed credit on page 4**

![देवदत्त पट्टनायक as printed on Olympus page 4](../output/evidence/Oly-author.png)

**Cause.** One drawing carries the entire त्त sequence (त + ् + त). Its glyph ID is 4647 in FreeSerifBold, 10392 in FreeSerif and 7275 in ArialUnicodeMS. Losing it leaves देवद. In Olympus a second drawing, ArialUnicodeMS 7349, carries ट्ट (ट + ् + ट). Its loss leaves प नायक. This accounts for 14 missing drawings within the 12 names. They are already counted in the wider audit.

**Separate Kindle library issue.** The original Devlok PDF author field is blank and its old EPUB creator is Unknown. The draft's English creator, Devdutt Pattanaik, was supplied manually. The other two old EPUBs already list the author in English although their Hindi credits are damaged. A correct library entry cannot validate the printed text.

**Proposed check after approval.** Compare names in the title page, author biography, copyright and other credits with each edition's printed forms. Verify EPUB creator metadata separately. Require the 12 full searchable matches above, including both spellings. Preserve डॉ. or other titles when printed. Flag conflicts and missing author data. Never globally replace देवद because it is also part of words such as देवदासी and देवदूत.

### Additional examples

| PDF page | Old EPUB | Intended reading, also present in the draft | Why this matters |
|---|---|---|---|
| Ruskin 13 | मने िपताजी | मैंने पिताजी | Recover ैं as a pair. Encode प before ि even though the sign appears on its left |
| Devlok 49 | उ ह िमल गई । इसका या मतलब है? | उन्हें मिल गई। इसका क्या मतलब है? | A single gap can hide a half letter. या is a real word but the printed word is क्या |
| Mithak 13 | जो एक समूह के लोग के िलए | जो एक समूह के लोगों के लिए | A dropped ों silently changes the grammatical form of a valid noun |
| Olympus 13 | िवन ता क अपे ा रखी गयी। चच सभी मत | विनम्रता की अपेक्षा रखी गयी। चर्च सभी मतों | Decode म्र, ी, क्ष, reph, and ों independently |
| Ulata 48 | ऐसे श द आपक वा य क िलए अ छ ह गे। | ऐसे शब्द आपके स्वास्थ्य के लिए अच्छे होंगे। | Restore the conjuncts before segmenting words. स्वास्थ्य needs several component shapes |
| Olympus 77 | ज ब इिडपस अपने िपता के | जब इडिपस अपने पिता के | A decorative initial belongs to the paragraph below the title and art |
| Mithak 58 | र नाकर राह का डकैत और ह यारा था। | रत्नाकर राह का डकैत और हत्यारा था। | The same त् participates in two different conjuncts |
| Ruskin 14 | लहर क सरसराहट क ऊपर | लहरों की सरसराहट के ऊपर | Two identical broken क tokens require different vowels. A search-and-replace will corrupt at least one |
| Ulata 6 | एक स चा स न पु ष | एक सच्चा सज्जन पुरुष | Rejoin a split च् + च and reconstruct the separate ज्ज and रु forms. Preserve भगवान् शिव as two words |
| Devlok 10 | भारतीय पौरािणक सं कृित | भारतीय पौराणिक संस्कृति | A vowel can be in the wrong position **inside** an otherwise intact word |
| Mithak 34 | ओढे़ | ओढ़े | The nukta belongs to ढ before the vowel. Unicode normalization by itself cannot fix the original ordering |

**Example of the decision process.** In Devlok p.49 the regular extraction shows उᇳहᆿ and िमल. The old EPUB drops the unrecognized drawings, leaving उ ह and िमल. The printed line is below.

![Original printed line from Devlok p.49](../output/evidence/Dev-49.png)

The visible word उन्हें requires उ + न् + ह + े + ं. Both missing shapes are present in the PDF. They can be recovered from the verified font. For मिल the vowel already exists but the source lists it before म. Move it after म in the text and let the reader position it visually. The two operations require different evidence.

**Where guessing would fail.** Ulata p.35 really contains two empty boxes after पे. This is the original heading.

![Damaged PDF heading](../output/evidence/Ula-35.png)

The old EPUB has सोने का पे. The draft preserves a line image. A clean bookmark, index or repeated heading can supply a candidate for review, but the damaged print alone cannot establish the text.

## What the broader checks found

The full [glyph inventory](../output/Glyph%20inventory.csv) lists **456 distinct font and ID pairs**, including all the uncommon shapes. It gives per-book counts and one source coordinate per affected book. The 20 most frequent account for 40,210 occurrences. **88 pairs appear only once.** Reviewing only the common words would miss them. Counts for each page and the provisional font evidence are in [the audit data](../output/diagnosis.json).

| Provisional class of missing PDF shape | Occurrences | Required test |
|---|---:|---|
| Combined vowel and nasal mark | 22,528 | Distinguish ैं, ें, ों, ीं, etc. Check whether the dot is already present separately |
| Half consonant or terminal halant | 19,487 | Preserve both word-internal clusters and genuine endings such as महान् |
| Conjunct or below-base र | 12,060 | Expand ligatures such as क्ष, ज्ञ, त्र, श्र, स्त्र, द्ध, द्व into their full character sequences |
| Alternate single shape | 10,736 | Recover positional vowel and nasal variants without doubling them |
| Reph alone or combined with another sign | 5,118 | Place र् before the affected cluster. Distinguish क्र from र्क |
| Alternate short-i shape | 4,263 | Choose the complete base cluster, handle different widths and avoid duplicate dots or reph |
| Other composite | 3,657 | Confirm shapes such as रु, रू, हु, हू, हृ instead of assuming one code point per drawing |
| No supported mapping | 62 | Preserve 57 Gujarati draws on Devlok p.131 and five missing shapes on Ulata pp.35, 79 and 106 |

The categories above partition the 77,911 originally unmapped occurrences by the tentative meaning of their shapes. The assignments themselves need validation. **77,849 lookups succeeded in the draft. This number says nothing about word accuracy or whether a given line had to be kept as an image.**

### Spacing and content loss

For each boundary between surviving Devanagari characters, the audit took eight surviving characters on either side. It matched a boundary only when that 16-character context occurred exactly once in each source. This allowed comparison even when words had vanished or lines moved. The analysis found 772,908 matched boundaries.

| Book | A run of unmapped shapes became whitespace | A run vanished entirely | New whitespace with no intervening PDF character |
|---|---:|---:|---:|
| Devlok | 5,221 | 1,550 | 3,311 |
| Mithak | 5,997 | 1,484 | 3,736 |
| Olympus | 9,424 | 1,137 | 3,747 |
| Ruskin | 1,376 | 920 | 634 |
| Ulata | 4,687 | 2,048 | 1,621 |
| Total | 26,705 | 7,139 | 13,049 |

The first two columns count **runs**, each possibly containing several glyphs. The third includes legitimate PDF line wraps and geometric spacing. It is a review signal. None of these counts should be added to the missing-glyph count. Geometry and the printed crop must decide whether a boundary is genuine.

### Other checks across all five original EPUBs

- All five have the **same frequency for each surviving Devanagari code point** as their respective PDF traces. Only Devlok preserves the exact sequence of those code points. Layout changes reorder text in the others. Drawing order can itself be wrong, as with a decorative initial.
- **18,217** of 23,268 unattached mark starts are short i. There are **6,081** adjacent dependent-vowel pairs and **1,385** spaces before a danda. A visual-order sequence can trigger more than one check. Counts overlap.
- There are 58 dotted-circle bases in the original EPUBs. Most occur in Ulata, including broken font runs around ब्रह्मा. Inspect the neighboring glyphs before removing a dotted base. Olympus has 41 Vedic stress marks U+0952, sometimes near punctuation or names. Check their printed role before deleting any. No joiner or non-joiner controls were found in the original EPUB bodies, so these books cannot validate joiner handling.
- All 175 old spine documents have a file-import path in the HTML title. All five are EPUB 2. Devlok has English package metadata and no Hindi document tags. No old EPUB embeds a font. These facts affect presentation, but the character-level evidence already establishes content loss.
- The PDF link inventory includes 50 internal and 15 external links. The prototype generates chapter navigation but does not reconstruct all inline links, note returns, italics, list semantics, or table cells. These are open fidelity items. Olympus uses range labels such as Olympus-1-10 for bookmarks, so a usable chapter list needs heading evidence.

### Counterexamples and remaining risks

| Observation | What still needs to happen after approval |
|---|---|
| A synthetic mixed-order test turned correct शिव into शवि when told the run was visual. The clean native Unicode test passed | Decide order using local evidence, test the two modes separately, preserve ambiguous runs for comparison, and require idempotence. Nine of ten preliminary tests passed. The mixed-order failure remains open |
| Devlok p.60 prints नामलिया without the expected gap. Devlok p.13 prints समहिता. Restoring Unicode exposes these strings in the draft | Separate transcription from proofreading. Offer नाम लिया or संहिता only for a human decision with surrounding context |
| Olympus p.19 still has सि कंदर॒ in the draft | Flag unusual gaps and Vedic marks within names even when the letters form renderable clusters |
| Ulata p.35 has missing source shapes. A word can be absent or unreadable even in the printed PDF | Keep a facsimile and ask for a correction only where no corroborating source exists |
| A table, page scan or uncertain line may look correct as an image | Report the amount of non-reflowable content. Prevent hidden text loss from artificially improving error metrics |
| Unfamiliar fonts can map to plausible Latin or Hindi Unicode with no replacement symbols | Compare source crops against independent recognition on a sample of each new font and layout. Treat disagreement as a review trigger |
| A digital input can have an invisible OCR layer, separate accent drawings, wrong reading order or missing whitespace | Inspect rendering mode, page geometry, duplicate text, baseline overlap, rotated text, columns, footnotes, and image overlays before selecting a route |

### How much has actually been verified

The draft ZIPs passed local structural validation and [EPUBCheck](../output/epubcheck.txt). The output has zero detected unattached mark starts in its searchable text. It retains some content visually, including **37 line images, 38 table regions, 14 originally image-only pages and one Gujarati page**. The reports flag **101 pages** for review, including illustrations, tables, dotted-base repairs and uncertain lines. None of those flags means every word on the page is wrong.

An independent navigation check stripped everything except Devanagari after normalization and looked for each PDF bookmark label with at least five remaining characters anywhere in the corresponding EPUB body. The old files matched **13 of 68** and the drafts **67 of 68**. The unmatched label is मुखपृष्ठ. Olympus has no eligible Hindi bookmark labels. A contents page alone can account for a match, so this is a limited sanity check.

**What has not been established** includes independent word or grapheme accuracy, correct rendering on the target Kindle, sound handling of every unseen font, and absence of meaning-changing substitutions. No individual checked sample can certify an entire book.

The [page audit](../output/Page%20audit.csv) accounts for all 652 pages. Filter **Review flag** to **Yes** for the 101 flagged pages. A No only means the draft did not report an issue. On each page the number of successful lookups plus unknown shapes reconciles with the original missing-glyph count.

| Book | Pages flagged | Pages with a line preserved as an image | Pages with table images |
|---|---:|---|---:|
| Devlok | 7 | 39, 52, 87, 103, 127 | 0 |
| Mithak | 38 | 116 | 35 |
| Olympus | 28 | 12, 16, 19, 36, 41, 117, 123, 130, 148, 151, 156, 165, 170, 171, 173, 174, 180, 184, 192 | 1 |
| Ruskin Bond | 1 | 28 | 0 |
| Ulata Latka Raja | 27 | 20, 26, 35, 79, 84, 106 | 0 |

## Measurement method and baseline

The inputs are five digital PDFs with illustrations and five earlier conversions. The audit counts painted text glyphs with MuPDF's drawing trace and reads only the body of each EPUB spine document. It excludes HTML titles such as the converter's input path. Inspection used small samples from selected pages, outline names, font tables and contact sheets of the distinct missing shapes. Page numbers count from the first PDF page.

| Book | PDF pages | Affected pages | Unmapped / drawn glyphs | Rate | Distinct font and ID pairs | Stray mark starts in old EPUB |
|---|---:|---:|---:|---:|---:|---:|
| Devlok | 131 | 127 | 13,279 / 247,690 | 5.36% | 114 | 4,220 |
| Mithak | 153 | 148 | 13,457 / 245,483 | 5.48% | 115 | 5,236 |
| Olympus | 206 | 197 | 26,750 / 363,728 | 7.35% | 119 | 7,552 |
| Ruskin Bond | 35 | 34 | 6,200 / 76,429 | 8.11% | 112 | 1,610 |
| Ulata Latka Raja | 127 | 124 | 18,225 / 185,433 | 9.83% | 158 | 4,650 |
| Total | 652 | 630 | 77,911 / 1,118,763 | 6.96% | | 23,268 |

A missing shape can encode multiple characters. A mark at the start of a token is suspicious, and this count misses errors within a word. Neither count measures word accuracy. The denominator includes spaces and punctuation. The missing count includes 57 Gujarati glyphs on Devlok's last page and five .notdef occurrences in Ulata. See diagnose.py and output/diagnosis.json.

Every old EPUB has zero U+FFFD placeholders, yet its count of Devanagari code points, viramas, anusvaras and short-i signs matches the retrievable part of the corresponding PDF trace exactly. Only one virama survives in the entire old Ruskin Bond body and 34 in Olympus. Changing the reading font cannot restore discarded text. Use the old EPUBs as negative controls and the printed page as the reference.

## Failure modes

| Symptom | Evidence | Action |
|---|---|---|
| A consonant disappears or becomes an internal space | Devlok p.49 has उ ह and या for उन्हें and क्या in context. FreeSerif glyph 10340 draws न्, 10328 draws क् | Decode before deciding where a word ends. Preserve real spaces |
| Half forms, conjuncts and rakar disappear | Olympus p.13 has अपे ा for अपेक्षा. ArialUnicodeMS 6979 is क्ष. ChanakyaUni 402 also draws क्ष | Expand the whole shape into logical Unicode. Never use one global ID table |
| Combined vowels and nasal marks disappear | Mithak p.13 has लोग for लोगों and ह for हैं in context. FreeSerif 10528 carries ों, 9994 carries ैं | Recover combined marks, even if the damaged result is also a word |
| Short i precedes the consonant | Ruskin p.13 has मने िपताजी for मैंने पिताजी. Words like िक and पिरवार remain wrong after substitution | Move the sign after the entire cluster, including the halant chain and nukta, only on verified visual-order input |
| The r sound moves or vanishes | Olympus p.13 has चच for चर्च. Reph can share a glyph with a vowel or nasal mark | Attach reph to the start of the affected cluster, keeping rakar separate |
| Symbols and unrelated scripts appear | Plain extraction produces उᇳहᆿ and नहȣ. Font IDs can masquerade as Unicode | Inspect the glyph trace and embedded outlines |
| False gaps, drop caps, titles and captions | Olympus p.77 has a detached initial. Some plates occupy whole pages. Paragraphs can cross pages | Use baseline, size, indent, real spaces, relative image position, and bookmarks |
| The source itself is defective or outside the supported script | Ulata p.35 has a missing glyph in the PDF. Devlok p.131 uses Gujarati. The old Devlok package declares English | Flag ambiguous content and preserve a facsimile. Set Hindi metadata and keep genuine English text |

## Implementation order and acceptance criteria

**Approval checkpoint completed.** The mixed-order failure is now covered by regression tests that distinguish the short-i glyph from a logical Unicode sign. Independent accuracy on unseen books is still unknown.

1. **Route each page.** Distinguish native Unicode, known broken rendering fonts, unknown fonts, mixed content and image-only pages. Check actual outlines before trusting numeric IDs. Keep the originals untouched.
2. **Recover logical text.** Build reusable mappings from glyph names, outlines and small context samples. Expand conjuncts and combined signs. Restore i and reph around complete clusters. Preserve legitimate Unicode, punctuation, nukta, ZWJ and ZWNJ. Avoid spelling prediction and bulk substitutions that could change names or meaning.
3. **Reconstruct reading flow.** Identify lines and headings geometrically. Join wrapped lines, distinguish dialogue and paragraph breaks, keep covers, illustrations and captions in sequence. Preserve bookmarks as linked navigation. Avoid inserting page numbers into prose.
4. **Protect uncertain pages.** Preserve the visible page by default for scans and unknown mappings. Offer local Hindi plus English OCR as an explicit review path. Permit reviewed page replacements. Keep a per-page record of the chosen route and diagnostics.
5. **Package and reopen.** Write UTF-8 EPUB 3 with hi language, a spine, navigation, scalable styles and responsive images. Check the ZIP, XML, targets, references, page coverage, and text round trip. Run [W3C EPUBCheck](https://www.w3.org/publishing/epubcheck/docs/installation/) and compare old and new results on the same metrics.
6. **Test by failure mode.** Use short examples from all three primary font families, plus a clean Unicode PDF, an unknown mapping, real-space and conjunct controls, image-only pages, and missing source text. Include cases where valid-looking Hindi changes meaning. Check chapter transitions and illustrations. Review flagged pages before claiming publication quality.
7. **Kindle acceptance.** Open the result at small and large sizes in [Kindle Previewer](https://kdp.amazon.com/en_US/help/topic/G202131170), then check the personal document on the intended device via [Send to Kindle](https://www.amazon.com/sendtokindle). Test search, selection, navigation, half forms, vowels, page turns and illustration scaling. This step requires the reader's device or account. Local EPUB validation alone cannot certify Amazon's rendering.

## How a release would be evaluated

| Risk | Required evidence before calling an output ready |
|---|---|
| Wrong mapping or duplicated sign | Check each distinct shape against print, including the 88 singletons. Label uncertain forms. Exercise embedded variants, multiple code points per glyph, and one code point painted with multiple glyphs |
| Silent character change | Use independently transcribed excerpts from each font and layout. Test clean logical text, visual order and mixed runs. Require exact NFC-equivalent output on approved reference passages. Test that an already corrected string survives a second pass |
| Wrong words or spacing | Compare both grapheme clusters and whitespace-sensitive words. Include minimal pairs such as क → की versus क → के, लोगों versus लोग, and correctly spelled names. Keep source typos in a separate proofreading list |
| Layout or skipped material | Match passages across page turns and paragraph boundaries. Account separately for tables, captions, footnotes, emphasis, verse, superscript numbers, alt text and links. Label every non-reflowable region |
| Novel input | Test born-digital Hindi, legacy ASCII-like fonts, raster scans, skew, embedded OCR layers, mixed Hindi and English, double columns and vertical or rotated content. Hold back unseen publishers from rule development |
| Misleading accuracy result | Report characters and words changed against reference text, the fraction of content preserved only as images, and all unresolved regions. Exclude no failed page from reporting. A book with unreviewed ambiguous passages remains a draft |
| Kindle conversion | Require EPUB integrity checks and actual viewing at small and large type sizes. Search for the repaired Hindi phrases, copy text back out, and inspect page breaks, conjuncts, chapter links and scaled tables |

## Scaling beyond these books

For each new input, inspect a small list of distinct unknown shapes and their positions. Review each shape once per verified font version, add a mapping and a regression example, then rerun affected PDFs. For legacy encodings with plausible but wrong text, compare snippets against the rendered page. For OCR, build a separately transcribed held-out set from several publishers and track grapheme and word errors before accepting automated replacements. These books form a development corpus. They cannot establish accuracy on unseen publishers.

The safe guarantee is traceability and visible fallback. An arbitrary PDF can omit a character even in print or contain only a damaged scan. Establishing the author's intended spelling in those cases requires another source.

