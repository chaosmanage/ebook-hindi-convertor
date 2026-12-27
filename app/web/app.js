'use strict';
const $=id=>document.getElementById(id);
let pending=[],sending=false,lastState='',timer;
function el(tag,cls,value){
  const node=document.createElement(tag);
  if(cls)node.className=cls;
  if(value!==undefined)node.textContent=value;
  return node;
}
function icon(id){
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),use=document.createElementNS(ns,'use');
  use.setAttribute('href','#'+id);svg.setAttribute('aria-hidden','true');svg.append(use);return svg;
}
function size(n){return n<1048576?Math.ceil(n/1024)+' KB':(n/1048576).toFixed(1)+' MB'}
function error(s){$('error').hidden=!s;$('error').textContent=s}
function row(title,sub,ico){
  const node=el('div','row'),details=el('div','details'),badge=el('div','thumb'),name=el('div','title',title);
  badge.append(icon(ico));name.title=title;details.append(name,el('div','sub',sub));node.append(badge,details);
  return node;
}
function select(list){
  if(sending)return;
  const skipped=[];
  for(const file of list){
    if(!/\.pdf$/i.test(file.name)||file.size>512*1024**2||!file.size){skipped.push(file.name);continue}
    if(!pending.some(p=>p.file.name===file.name&&p.file.size===file.size))pending.push({file,title:'',author:''});
  }
  error(skipped.length?'Select nonempty PDFs under 512 MB. Skipped '+skipped.join(', '):'');
  renderQueue();
}
function renderQueue(){
  $('pending').hidden=!pending.length;
  $('convert').textContent=pending.length>1?'Convert '+pending.length+' books':'Convert to EPUB';
  $('queue').replaceChildren();
  for(const item of pending){
    const box=el('div','queueItem'),node=row(item.file.name,size(item.file.size),'file');
    const remove=el('button','close','×');remove.setAttribute('aria-label','Remove '+item.file.name);
    remove.onclick=()=>{pending=pending.filter(v=>v!==item);renderQueue()};node.append(remove);
    const options=el('details'),field=el('div','field');
    options.append(el('summary','','Edit title and author'));
    for(const key of ['title','author']){
      const input=el('input');input.type='text';input.value=item[key];input.maxLength=250;
      input.placeholder=(key==='title'?'Title':'Author')+' · use PDF if empty';
      input.setAttribute('aria-label',key);input.oninput=()=>item[key]=input.value;field.append(input);
    }
    options.append(field);box.append(node,options);$('queue').append(box);
  }
}
$('pick').onclick=()=>$('files').click();
$('files').onchange=e=>{select(e.target.files);e.target.value=''};
$('clear').onclick=()=>{pending=[];renderQueue();error('')};
$('ocr').onchange=()=>{$('hint').textContent=$('ocr').checked?'Hindi + English · Check OCR drafts against the original.':'Off by default. Unreadable pages stay as images.'};
$('help').onclick=()=>$('tips').showModal();
for(const type of ['dragover','drop'])window.addEventListener(type,e=>e.preventDefault());
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('dragging')};
$('drop').ondragleave=()=>$('drop').classList.remove('dragging');
$('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('dragging');select(e.dataTransfer.files)};
$('convert').onclick=async()=>{
  if(sending||!pending.length)return;
  sending=true;error('');
  const list=pending.slice(),failed=[],skipped=[];
  for(const ctrl of document.querySelectorAll('#pick,#pending button,#pending input,#ocr'))ctrl.disabled=true;
  for(const [i,item] of list.entries()){
    $('convert').textContent='Adding '+(i+1)+' of '+list.length+'…';
    try{
      const res=await fetch('/api/jobs',{method:'POST',headers:{
        'X-Akshar':'local','X-File':encodeURIComponent(item.file.name),'X-OCR':$('ocr').checked?'1':'0',
        'X-Title':encodeURIComponent(item.title),'X-Author':encodeURIComponent(item.author)
      },body:item.file});
      if(!res.ok)throw Error((await res.json()).error||'Upload failed');
      await refresh();
    }catch(e){failed.push(item.file.name+' · '+e.message);skipped.push(item)}
  }
  sending=false;pending=skipped;renderQueue();
  for(const ctrl of document.querySelectorAll('#pick,#pending button,#pending input,#ocr'))ctrl.disabled=false;
  error(failed.join(' / '));refresh();
};
function display(jobs){
  $('jobs').replaceChildren();$('count').textContent=jobs.length;
  if(!jobs.length)$('jobs').append(el('p','empty','Converted EPUBs and review pages will appear here.'));
  const ids=[];
  for(const job of jobs){
    let sub,ready=job.status==='ready';
    if(ready){
      ids.push(job.id);
      sub=[job.author,job.pages+(job.pages===1?' page':' pages'),size(job.size),job.ocrPages?'OCR draft':'',
        !job.hindi?'No searchable Hindi detected':'', job.unknown?job.unknown+' unmatched glyphs':''].filter(Boolean).join(' · ');
    }else if(job.status==='error')sub='Couldn’t convert · '+job.error;
    else sub=job.status==='queued'?'Waiting to convert…':job.page?'Converting page '+job.page+' of '+job.pages:'Inspecting PDF…';
    const node=row(job.title||job.name,sub,ready?'book':'file');
    if(ready){
      if(job.cover){
        const art=el('img','cover');
        art.alt='';art.src='/book/'+job.id+'/cover';art.loading='lazy';
        art.onerror=()=>{art.hidden=true};
        node.querySelector('.thumb').append(art);
      }
      const links=el('div','links');
      const report=el('a','',job.flags?'Review '+job.flags+(job.flags===1?' page':' pages'):'View report');
      report.href='/book/'+job.id+'/review';report.target='_blank';report.rel='noopener';
      const dl=el('a','download','EPUB');dl.prepend(icon('down'));dl.href='/book/'+job.id+'/epub';dl.download='';
      dl.setAttribute('aria-label','Download EPUB for '+job.title);
      links.append(report,dl);node.append(links);
    }else if(job.status!=='error'){
      const progress=el('progress');progress.max=100;
      if(job.percent)progress.value=job.percent;
      node.querySelector('.details').append(progress);
    }
    $('jobs').append(node);
  }
  $('all').hidden=ids.length<2;
  $('all').href='/api/bundle?'+ids.map(id=>'id='+id).join('&');$('all').download='Hindi books.zip';
}
async function refresh(){
  clearTimeout(timer);
  try{
    const r=await fetch('/api/jobs',{cache:'no-store'});
    if(!r.ok)throw Error();
    const list=await r.json(),state=JSON.stringify(list);
    if($('error').textContent.startsWith('Local converter disconnected'))error('');
    if(state!==lastState){lastState=state;display(list)}
    timer=setTimeout(refresh,list.some(j=>['working','queued'].includes(j.status))?750:9000);
  }catch(e){
    error('Local converter disconnected. Launch Hindi PDF to EPUB again to reconnect.');
    timer=setTimeout(refresh,4000);
  }
}
refresh();
