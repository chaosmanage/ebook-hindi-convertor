"""Windows picker and drag-and-drop entry point."""
import os
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
import sys
import tkinter as tk
from tkinter import filedialog, ttk
from convert import ROOT, convert, inputs, safe_name

def run():
    if sys.platform=='win32':
        import ctypes
        try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:pass
    win=tk.Tk()
    win.title('Hindi PDF to EPUB')
    win.configure(bg='#f6f5f0')
    win.option_add('*Font','{Segoe UI} 10')
    win.columnconfigure(0,weight=1)
    win.rowconfigure(0,weight=1)
    frame=tk.Frame(win,padx=28,pady=24,bg='#f6f5f0')
    frame.grid(sticky='nsew')
    frame.columnconfigure(0,weight=1)
    frame.rowconfigure(6,weight=1)
    def label(text,row,**opts):
        obj=tk.Label(frame,text=text,bg='#f6f5f0',fg='#153f38',anchor='w',justify='left',**opts)
        obj.grid(row=row,column=0,sticky='ew',pady=3)
        return obj
    label('Hindi PDF to EPUB',0,font=('Segoe UI',19,'bold'))
    label('Choose one or more books. Processing stays on this computer.',1)
    tools=tk.Frame(frame,bg='#f6f5f0')
    tools.grid(row=2,column=0,sticky='ew',pady=(15,9))
    output=tk.StringVar(value=str(ROOT.parent/'output'/'books'))
    ocr=tk.BooleanVar(value=False)
    def choose():
        paths=filedialog.askopenfilenames(title='Select Hindi books',filetypes=[('PDF books','*.pdf')])
        if paths:start(paths)
    def directory():
        dest=filedialog.askdirectory(title='Choose output folder')
        if dest:output.set(dest)
    def show():
        dest=Path(output.get())
        dest.mkdir(parents=True,exist_ok=True)
        os.startfile(str(dest))
    go=tk.Button(tools,text='Choose PDFs and convert',command=choose,bg='#175b4d',fg='white',
                 activebackground='#19483f',activeforeground='white',relief='flat',padx=15,pady=7)
    go.pack(side='left')
    folder=ttk.Button(tools,text='Change folder',command=directory)
    folder.pack(side='left',padx=10)
    ttk.Button(tools,text='Open output',command=show).pack(side='right')
    label('',3,textvariable=output,wraplength=560,font=('Segoe UI',9))
    option=tk.Checkbutton(frame,text='Try offline OCR on scans and unreadable pages (drafts need review)',
        variable=ocr,bg='#f6f5f0',fg='#203734',anchor='w',activebackground='#f6f5f0')
    option.grid(row=4,column=0,sticky='ew',pady=6)
    status=label('Ready',5,font=('Segoe UI',10,'bold'))
    log=tk.Text(frame,width=70,height=10,relief='flat',wrap='word',padx=12,pady=12,
                state='disabled',bg='white',fg='#153f38',font=('Segoe UI',10))
    log.grid(row=6,column=0,sticky='nsew')
    label('Each EPUB has a page report in the same folder. Re-running replaces your generated copy.',7,
          wraplength=560,font=('Segoe UI',9))
    events=Queue()
    def append(text):
        log.config(state='normal')
        log.insert('end',text+'\n')
        log.see('end')
        log.config(state='disabled')
    def worker(paths,dest,mode):
        failed=0
        try:
            files=list(inputs(map(Path,paths)))
            if not files:raise ValueError('No PDF files in the selected folder.')
            if len({safe_name(p.stem).casefold() for p in files})!=len(files):
                raise ValueError('Two books have the same output name. Use separate folders.')
            for path in files:
                try:
                    name,a=convert(path,dest,ocr=mode,progress=lambda s:events.put(('status',s)))
                    pages=', '.join(str(p) for p in a['review_pages'][:18])
                    if len(a['review_pages'])>18:pages+=' …'
                    events.put(('log',f"{name.name}\n{a['pages']} pages · {a['recovered']:,} glyphs recovered"
                        + ('\nCheck pages '+pages if pages else '\nNo automated flags')
                        + ('\nNo reflowable Hindi detected.' if not a['hindi_characters'] else '')+'\n'))
                except Exception as exc:
                    failed+=1
                    events.put(('log',f'{path.name}\n{exc}\n'))
        except Exception as exc:
            failed+=1
            events.put(('log',str(exc)))
        finally:
            events.put(('done','Finished. Check the log for errors.' if failed else 'Finished'))
    def poll():
        try:
            while True:
                key,value=events.get_nowait()
                if key=='log':append(value)
                else:status.config(text=value)
                if key=='done':
                    for obj in (go,folder,option):obj.config(state='normal')
                    return
        except Empty:pass
        win.after(140,poll)
    def start(paths):
        for obj in (go,folder,option):obj.config(state='disabled')
        status.config(text='Inspecting PDFs…')
        Thread(target=worker,args=(paths,Path(output.get()),'auto' if ocr.get() else 'off'),daemon=False).start()
        poll()
    if len(sys.argv)>1:win.after(150,lambda:start(sys.argv[1:]))
    if os.environ.get('HINDI_EPUB_SMOKE_TEST')=='1':
        win.withdraw()
        win.after(150,win.destroy)
    win.mainloop()

if __name__=='__main__':run()

