"""Focused detail-editor tests with synthetic journals and local storage faults."""
from pathlib import Path
source=Path(__file__).with_name('ideas783.py').read_text()
exec(source[:source.index('\nwith sync_playwright() as pw:')],globals())

def setup(p):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('a',[node('child')]),node('b')],{b:'done'},
  {a:{tags:['Work'],subtasks:[{text:'Same',done:false},{text:'Same',done:true},{text:'Third',done:false}]},b:{tags:['Work','Target'],subtasks:[]},child:{tags:['Work'],subtasks:[]}});
 openIdeaDetail('a');
 window.field=kind=>[...document.querySelectorAll('[data-detail-field]')].find(el=>el.dataset.detailField===kind);
 window.tool=(type,kind)=>[...document.querySelectorAll('[data-detail-'+type+']')].find(el=>el.dataset['detail'+type[0].toUpperCase()+type.slice(1)]===kind);
 }""")
 p.wait_for_timeout(350)

def picker(p,c):
 setup(p)
 check(p.locator('[data-choice-tag=Target]').count()==1)
 check(not p.locator('[data-choice-tag=Work]').count())
 p.locator('#idea-new-tag-input').fill('tar')
 check(p.locator('[data-choice-tag=Target]').count()==1)
 p.locator('[data-choice-tag=Target]').tap()
 check(ev(p,"getIdeaMeta('a').tags.join()==='Work,Target'&&q('#idea-new-tag-input').value===''"))
 p.locator('#idea-new-tag-input').fill('work');p.locator('#idea-add-tag-btn').click()
 check(ev(p,"getIdeaMeta('a').tags.join()==='Work,Target'"))
 p.locator('#idea-new-tag-input').fill('NEW')
 p.locator('#idea-new-tag-input').evaluate("el=>el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,bubbles:true}))")
 check(ev(p,"!getIdeaMeta('a').tags.includes('NEW')"))
 p.locator('#idea-new-tag-input').press('Enter')
 check(ev(p,"getIdeaMeta('a').tags.includes('NEW')&&allIdeaTags().includes('NEW')"))
 p.locator('[data-tag-edit=Work]').click();p.locator('[data-tag-edit=Target]').click()
 check(p.locator('[data-detail-field=tagRename]').input_value()=='Target')
 p.locator('[data-detail-cancel=tagRename]').click()
 return 'Existing tags can be selected and searched, assigned tags hidden, case-equivalent additions reuse labels, IME protected'

def rename(p,c):
 setup(p)
 ev(p,"()=>{setAiEnabled(true);ideaTagFilter=['Work','Target'];renderIdeaBank(q('#ibank-inner'));window.revision=S.aiSourceRevision}")
 p.locator('[data-tag-edit=Work]').click();p.locator('[data-detail-field=tagRename]').fill('Target')
 check('усіх ідеях' in p.locator('.idea-tag-rename-caption').inner_text())
 p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.join()==='Target')&&ideaTagFilter.join()==='Target'&&!allIdeaTags().includes('Work')&&S.aiSourceRevision===revision&&ideaStatus('b')==='done'"))
 p.locator('[data-tag-edit=Target]').click();p.locator('[data-detail-field=tagRename]').fill('CANCELLED');p.locator('[data-detail-cancel=tagRename]').click()
 check(ev(p,"allIdeaTags().join()==='Target'"))
 return 'Rename is global across root/child and status tabs, merges labels and selected filters, cancel and AI sources unchanged'

def steps(p,c):
 setup(p)
 ids=ev(p,"getIdeaMeta('a').subtasks.map(x=>x.id)")
 check(len(set(ids))==3)
 p.locator('[data-step-edit="'+ids[1]+'"]').click()
 edit=p.locator('[data-detail-field="step-edit:'+ids[1]+'"]');edit.fill('Changed\nsecond line')
 p.locator('[data-step-delete="'+ids[0]+'"]').click()
 check(edit.input_value()=='Changed\nsecond line')
 p.locator('[data-detail-save="step-edit:'+ids[1]+'"]').click()
 check(ev(p,"ids=>{const s=getIdeaMeta('a').subtasks;return s.length===2&&s[0].id===ids[1]&&s[0].text==='Changed\\nsecond line'&&s[0].done&&s[1].id===ids[2]}",ids))
 p.locator('[data-step-edit="'+ids[2]+'"]').click();p.locator('[data-detail-field="step-edit:'+ids[2]+'"]').fill('Discard')
 p.locator('[data-detail-field="step-edit:'+ids[2]+'"]').press('Escape')
 check(ev(p,"ideaDetailId==='a'&&getIdeaMeta('a').subtasks[1].text==='Third'"))
 return 'Duplicate steps have separate stable IDs, deleting neighbor preserves editor target, text/done/order retained and Escape cancels only editor'

def drafts(p,c):
 setup(p)
 step=ev(p,"getIdeaMeta('a').subtasks[0].id")
 p.locator('[data-step-edit="'+step+'"]').click();p.locator('[data-detail-field="step-edit:'+step+'"]').fill('')
 p.locator('#idea-new-tag-input').fill('NEW_TAG');p.locator('#idea-add-tag-btn').click()
 check(p.locator('[data-detail-field="step-edit:'+step+'"]').input_value()=='')
 p.locator('[data-detail-field="step-edit:'+step+'"]').fill('UNSAVED_STEP')
 p.locator('[data-tag-edit=Work]').click();p.locator('[data-detail-field=tagRename]').fill('UNSAVED_TAG')
 p.locator('#idea-new-subtask-input').fill('UNSAVED_NEW_STEP')
 p.locator('#idea-detail-text-view').click();p.locator('#idea-edit-textarea').fill('UNSAVED_TITLE')
 ev(p,"()=>{closeIdeaDetail();openIdeaDetail('b')}")
 p.locator('[data-tag-edit=Work]').click();p.locator('[data-detail-field=tagRename]').fill('Renamed')
 p.locator('[data-detail-save=tagRename]').click()
 ev(p,"()=>{closeIdeaDetail();openIdeaDetail('a')}")
 check(p.locator('[data-detail-field=tagRename]').input_value()=='UNSAVED_TAG')
 check('Renamed' in p.locator('.idea-tag-rename-caption').inner_text())
 check(p.locator('[data-detail-field="step-edit:'+step+'"]').input_value()=='UNSAVED_STEP')
 check(p.locator('#idea-new-subtask-input').input_value()=='UNSAVED_NEW_STEP' and p.locator('#idea-edit-textarea').input_value()=='UNSAVED_TITLE')
 check(ev(p,"async()=>!JSON.stringify(await buildFullExportObj()).includes('UNSAVED')"))
 p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('UNSAVED_TAG'))"))
 return 'Empty and typed step drafts, title and new-step drafts survive metadata changes/close, cross-idea global rename retargets pending draft, drafts excluded from export'

def failures(p,c):
 setup(p)
 ids=ev(p,"getIdeaMeta('a').subtasks.map(x=>x.id)")
 p.locator('[data-step-edit="'+ids[1]+'"]').click();field=p.locator('[data-detail-field="step-edit:'+ids[1]+'"]');field.fill('Retry text')
 ev(p,"""()=>{window.disk=localStorage.getItem(SK);window.write=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return write.call(this,k,v)}}""")
 p.locator('[data-detail-save="step-edit:'+ids[1]+'"]').click()
 check(field.input_value()=='Retry text' and ev(p,"localStorage.getItem(SK)===disk&&getIdeaMeta('a').subtasks[1].text==='Same'"))
 ev(p,"()=>{Storage.prototype.setItem=write;q('#err-dlg .ob-next')?.click()}")
 p.locator('[data-detail-save="step-edit:'+ids[1]+'"]').click()
 check(ev(p,"getIdeaMeta('a').subtasks[1].text==='Retry text'"))
 p.locator('[data-tag-edit=Work]').click();p.locator('[data-detail-field=tagRename]').fill('RETRY_TAG')
 ev(p,"()=>{window.disk=localStorage.getItem(SK);Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return write.call(this,k,v)}}")
 p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"localStorage.getItem(SK)===disk&&['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('Work'))"))
 check(p.locator('[data-detail-field=tagRename]').input_value()=='RETRY_TAG')
 ev(p,"()=>{Storage.prototype.setItem=write;q('#err-dlg .ob-next')?.click()}")
 p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('RETRY_TAG'))"))
 return 'Failed step save and global rename roll back fully, typed fields survive, retry succeeds'

def archives(p,c):
 ready(p)
 result=ev(p,"""async()=>{
 const old={days:{},ideaTree:{roots:[node('old')]},ideaMeta:{old:{tags:['Legacy'],subtasks:[{text:'Same',done:true,extra:'keep'},{text:'Same',done:false}]}}};
 await safeImportJournal(structuredClone(old));await safeImportJournal(structuredClone(old));
 const steps=getIdeaMeta('old').subtasks,ids=steps.map(s=>s.id);
 if(new Set(ids).size!==2||steps[0].extra!=='keep'||!steps[0].done)throw Error('legacy');
 let failed=false;try{await safeImportJournal({days:{},ideaTree:{roots:[node('invalid')]},ideaMeta:{invalid:{tags:[],subtasks:[{id:'same',text:'a'},{id:'same',text:'b'}]}}})}catch{failed=true}
 if(!failed||findIdeaNode('invalid'))throw Error('duplicate IDs accepted');
 const full=await buildFullExportObj(),period=await buildPeriodExportObj(TODAY,TODAY);
 if(period.ideaMeta.old.subtasks[0].id!==ids[0])throw Error('period IDs');
 const out=await buildCombinedZip(full,'journal.json');return {ids,zip:Array.from(new Uint8Array(await out.zipBlob.arrayBuffer()))};
 }""")
 target=browser.new_context();other=target.new_page();other.goto(URL);other.wait_for_function('_writeReady')
 try:
  other.locator('#import-file').set_input_files({'name':'archive.zip','mimeType':'application/zip','buffer':bytes(result['zip'])})
  other.wait_for_function("!document.querySelector('#import-file').disabled&&!!S.ideaMeta?.old")
  other.reload();other.wait_for_function('_writeReady')
  check(ev(other,"ids=>JSON.stringify(getIdeaMeta('old').subtasks.map(x=>x.id))===JSON.stringify(ids)&&getIdeaMeta('old').subtasks[0].extra==='keep'",result['ids']))
 finally:target.close()
 return 'Old no-ID archives normalize deterministically, repeated import keeps duplicates separate, malformed IDs rejected, full/period ZIP and clean-profile reload preserve IDs and extra fields'

def layout(p,c):
 setup(p)
 ev(p,"()=>changeIdeaMeta('b',m=>{m.tags=Array.from({length:100},(_,i)=>'мітка '+i)})")
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [True,False]:
   for lang in ['uk','en']:
    ev(p,"v=>{S.settings.lang=v.lang;applyI18n();applyTheme(v.dark);renderIdeaDetail()}",{'dark':dark,'lang':lang})
    p.locator('[data-tag-edit=Work]').click()
    field=p.locator('[data-detail-field=tagRename]');field.fill('Нова назва')
    check(ev(p,"()=>{const sheet=q('#idea-detail-sheet');return sheet.scrollWidth<=sheet.clientWidth+1&&q('.idea-tag-choices').clientHeight<=96&&[...sheet.querySelectorAll('.idea-detail-tool')].every(el=>{const r=el.getBoundingClientRect();return Math.abs(r.width-r.height)<1})}"),[width,dark,lang])
    check(p.locator('#idea-new-tag-input').get_attribute('placeholder')==('Знайди або додай мітку…' if lang=='uk' else 'Find or add a tag…'))
    p.locator('[data-detail-cancel=tagRename]').click()
 return 'Picker scrolls within 96px, compact round controls and no horizontal overflow in four widths, two themes, UA/EN'

def unchanged(p,c):
 setup(p)
 ev(p,"()=>{changeIdeaMeta('a',m=>{m.tags=['Line\\nBreak','Other'];m.subtasks=[{text:'  Legacy\\ntext  ',done:true,extra:'keep'}]});renderIdeaDetail();window.before=JSON.stringify(S)}")
 step=ev(p,"getIdeaMeta('a').subtasks[0].id")
 p.locator('[data-step-edit="'+step+'"]').click()
 p.locator('[data-detail-save="step-edit:'+step+'"]').click()
 check(ev(p,"JSON.stringify(S)===before"))
 p.locator('.idea-tag-edit').first.click();p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"JSON.stringify(S)===before"))
 return 'Saving untouched imported multiline/whitespace values does not normalize or overwrite them'


with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 original_context=browser.new_context
 def touch_context(**kwargs):return original_context(**kwargs,has_touch=True)
 browser.new_context=touch_context
 for fn in [picker,rename,steps,drafts,failures,archives,layout,unchanged]:run('ideas786_'+fn.__name__,['78.6'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
