# Akshar · Hindi PDF to EPUB

## Open the converter

Double-click **Hindi PDF to EPUB.cmd** in this folder. It starts the converter on this computer and opens the browser. If it is already running, use [the local app](http://127.0.0.1:8731/). Leave the server running during conversion. Close its console or press Ctrl+C when done. If the default port is busy, the launcher opens the available address printed in the console.

1. Choose or drop one or several PDFs. The browser accepts up to 512 MB per file. Use the command line for larger files.
2. Optionally edit the title and author. If the file is a scan, turn on OCR. For digital books start with OCR off.
3. Click **Convert to EPUB**. Books run one at a time. Download a book using **EPUB**, or use **Download all** to get a ZIP. The thumbnails are read from the actual cover image inside each EPUB.
4. Open **Review** beside a book. It shows original PDF images for any flagged pages or regions. A table retained as an image is a layout choice. A missing glyph, illegible original or OCR draft deserves a closer check.
5. Extract the EPUBs first if you downloaded the ZIP. Submit the EPUB files using [Send to Kindle](https://www.amazon.com/sendtokindle). The converter never uploads a book to Amazon.

## Files and privacy

- The local app runs on the loopback interface. It processes a temporary copy of each selected PDF, then removes the copy after conversion. Your selected originals remain unchanged.
- The five rebuilt books are in [output/books](../output/books). [Hindi books.zip](../output/Hindi%20books.zip) contains just those five EPUBs. Browser conversions go under output/converted in separate folders. Files remain there after the browser closes. The library lists all available results.
- Each EPUB has an HTML review sheet and a JSON report. Page numbers refer to the PDF, including the cover. The JSON includes page routes, imaged regions, unknown font IDs and a source fingerprint.
- New books use the first PDF page for the cover. If that page is a full-page image, the converter keeps the embedded artwork where possible. It renders composite pages for the cover instead of picking a random logo. PDFs starting with a blank page will have a blank cover. OCR preserves the first full-page cover on multi-page books.
- Title and author default to available PDF metadata, then the filename for missing titles. metadata.json holds one fingerprint-specific metadata correction for Devlok, whose source author is blank. Text recovery never depends on the filename or that metadata file.

## What to expect

The normal route recovers mapped Hindi and verifies the shapes of reviewed glyphs in embedded FreeSerif, FreeSerifBold, Lohit-Devanagari, ChanakyaUni, ChanakyaUni-Bold, ArialUnicodeMS and Mangal-Bold subsets. It restores clusters and matras, joins body lines, keeps illustrations, and builds navigable EPUB 3 chapters with Hindi language metadata. Original illustrations, ruled tables, uncertain lines and unsupported pages may stay as images. They keep the printed appearance and do not reflow or support text search.

New legacy fonts, mixed writing orders or source typos can produce plausible wrong words. No spelling model silently rewrites passages. OCR is an opt-in draft using local Hindi and English Tesseract models. OCR can misread names, omit pictures or alter spacing. If recognition fails the confidence and character checks, the original page image is retained. Check the PDF and the intended reading device before relying on a transcription. External links, inline styles, columns, verse and complex note layouts may need manual review.

## Command line and maintenance

The environment in this workspace is ready. To reinstall on Windows with Python 3.13 and uv, run the following from the app folder. Keep the web, tessdata and JSON files together with the Python files.

~~~powershell
uv venv .venv --python 3.13
uv pip install -r requirements.txt
.venv\Scripts\python.exe app.py --open
~~~

The OCR files are from [Tesseract tessdata_best](https://github.com/tesseract-ocr/tessdata_best) with the license in tessdata/LICENSE. A command-line batch can take a folder or multiple PDF paths.

~~~powershell
.venv\Scripts\python.exe convert.py "C:\Books" -o "../output/books"
.venv\Scripts\python.exe convert.py "my-book.pdf" --ocr auto --title "मेरी किताब" --author "लेखक" -o "../output/new"
.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

For reviewed corrections pass --corrections with a UTF-8 JSON file containing source_sha256 copied from the report and a pages object mapping one-based PDF page numbers as strings to replacement text. Each newline starts a paragraph. A replacement substitutes the entire page, including illustrations. Use a different output folder for this workflow.

Every EPUB is reopened to check links, anchors, MIME type, cover metadata and the text round trip. The five delivered books also passed W3C EPUBCheck, recorded in [the validation log](../output/epubcheck.txt). For the development evidence see the [diagnosis](IMPLEMENTATION_PLAN.md) and [visual comparisons](../output/Before%20and%20after.html).


