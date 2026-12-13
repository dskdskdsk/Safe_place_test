"""Comments, growing emotion panels, Digest controls, accessible chips and stale tag filters."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def seed(p):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{setAiEnabled(true);setVoiceEnabled(true);window.post=addSummaryEntry('PUBLIC #робота');addEntryEmotion(post.id,'good','Коментар '+('довгий текст '.repeat(24)));renderToday()}")

def popover(p,c):
 seed(p)
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':750})
  for lang in ['uk','en']:
   for dark in [False,True]:
    ev(p,"([lang,dark])=>{S.settings.lang=lang;applyTheme(dark);renderSummaryEntries()}",[lang,dark])
    for side in ['top-left','top-right','bottom-left','bottom-right']:
     for note in ['Short comment','word '*59,'x'*300]:
      ev(p,"note=>{updateEntryEmotionComment(post.id,'good',note);renderSummaryEntries()}",note)
      chip=p.locator('[data-se-emo-tag]').first
      # Move the anchor to a visible corner. The real popover and its text/layout stay unchanged.
      ev(p,"side=>{let st=document.getElementById('qa-anchor');if(!st){st=document.createElement('style');st.id='qa-anchor';document.head.append(st)}st.textContent='.se-emo-tag-wrap{position:fixed;z-index:120;top:'+(side.startsWith('top')?'85':'650')+'px;left:'+(side.endsWith('left')?'16px':'auto')+';right:'+(side.endsWith('right')?'16px':'auto')+'}'}",side)
      chip.evaluate('e=>e.click()');p.wait_for_timeout(40)
      box=p.locator('.se-emo-tag-note-popover')
      check(box.evaluate("""e=>{const r=e.getBoundingClientRect(),nav=document.querySelector('.bnav').getBoundingClientRect(),bar=document.querySelector('.topbar').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1&&r.top>=bar.bottom&&r.bottom<=nav.top+1}"""),f'Comment clipped at {width}/{lang}/{dark}/{side}')
      box.evaluate('e=>{e.scrollTop=e.scrollHeight}')
      check(box.evaluate('e=>e.scrollHeight-e.scrollTop-e.clientHeight<=1'),'Last comment line inaccessible')
      box.evaluate("e=>e.dispatchEvent(new Event('scroll'))")
      check(box.count()==1,'Internal scroll closed popover')
      ev(p,"document.querySelector('#page-today').dispatchEvent(new Event('scroll'))")
      check(box.count()==0,'Page scroll kept popover open')
 return 'Comments fully reachable at four edges, 4 widths, UK/EN and both themes; inner/page scroll'

def growth(p,c):
 seed(p)
 p.locator('#emo-card .emo-ch').click();p.wait_for_timeout(400)
 ev(p,"()=>{for(let i=0;i<8;i++){const e=addSummaryEntry('Post '+i);addEntryEmotion(e.id,'good','Long note '.repeat(30));}renderEmotions()}")
 body=p.locator('#emo-card .emo-body')
 check(body.evaluate('e=>e.scrollHeight<=e.clientHeight+1'),'Open emotion block clips new content')
 for width in [320,430,375]:
  p.set_viewport_size({'width':width,'height':750})
  check(body.evaluate('e=>e.scrollHeight<=e.clientHeight+1'),'Resize clips open body')
 for _ in range(5):p.locator('#emo-card .emo-ch').evaluate('e=>e.click()')
 p.wait_for_timeout(450)
 check(ev(p,'S.emoCollapsed===true') and body.evaluate('e=>e.clientHeight==0'))
 p.locator('#emo-card .emo-ch').click();p.wait_for_timeout(450)
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,'S.emoCollapsed===false') and body.evaluate('e=>e.scrollHeight<=e.clientHeight+1'))
 return 'Growing content and resize never clip; rapid collapse and reload state preserved'

def digest(p,c):
 seed(p)
 ev(p,"()=>{callGemini=async()=>'[1] SHORT';localStorage.setItem(GEMINI_KEY_SK,'SYNTHETIC');updateEntryEmotionComment(post.id,'good','SHORT');renderSummary();document.querySelector('#digest-btn').click()}")
 p.wait_for_function('!!day().digest')
 check(p.locator('#digest-badge').is_visible())
 ev(p,'toggleSummaryEntryDigest(post.id)')
 check(p.locator('#digest-badge').is_hidden(),'Stale Digest checkmark after exclusion')
 check(p.locator('#digest-btn').is_hidden(),'No sources should hide generate button')
 ev(p,'toggleSummaryEntryDigest(post.id)')
 check(p.locator('#digest-btn').is_visible())
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;document.querySelector('#digest-btn').click();renderDigestBadge()}",lang)
  p.wait_for_function('!!day().digest')
  check(p.locator('#digest-btn').inner_text()==('✨ Refresh' if lang=='en' else '✨ Оновити'))
  ev(p,"updateEntryEmotionComment(post.id,'good','CHANGED '+getLang())")
  check(p.locator('#digest-badge').is_hidden())
 ev(p,"()=>{localStorage.removeItem(GEMINI_KEY_SK);paintDigestControls()}")
 check(p.locator('#digest-btn').is_hidden())
 ev(p,"()=>{localStorage.setItem(GEMINI_KEY_SK,'SYNTHETIC');paintDigestControls()}")
 check(p.locator('#digest-btn').is_visible())
 ev(p,"()=>{document.querySelector('#digest-btn').click()}")
 p.wait_for_function('!!day().digest')
 ev(p,"addSummaryEntry('OTHER DAY',addDaysKey(TODAY,-1))")
 check(p.locator('#digest-badge').is_visible(),'Other date hid active Digest')
 return 'Successful source changes update controls immediately; localized Refresh, missing key and other date checked'

def access(p,c):
 seed(p)
 chip=p.locator('[data-se-emo-tag]').first
 check(chip.evaluate("e=>e.tagName==='BUTTON'"),'Comment chip is not a native button')
 check(chip.locator('[data-se-emo-clear]').count()==0,'Delete nested in viewing control')
 check(p.locator('[data-se-emo-clear]').first.evaluate("e=>e.tagName==='BUTTON'"))
 chip.focus();p.keyboard.press('Enter')
 p.wait_for_timeout(50)
 chip=p.locator('[data-se-emo-tag]').first
 check(chip.get_attribute('aria-expanded')=='true')
 pop=p.locator('.se-emo-tag-note-popover')
 check(chip.get_attribute('aria-controls')==pop.get_attribute('id'))
 p.keyboard.press('Escape')
 check(pop.count()==0 and chip.get_attribute('aria-expanded')=='false')
 check(chip.evaluate('e=>e===document.activeElement'))
 p.keyboard.press('Space');check(pop.count()==1)
 ev(p,"document.querySelector('#page-today').dispatchEvent(new Event('scroll'))")
 check(chip.get_attribute('aria-expanded')=='false')
 p.locator('[data-se-emo-clear]').first.evaluate('e=>e.click()')
 check(p.locator('.se-emo-tag-note-popover').count()==0)
 check(ev(p,"getEntryEmotions(post.id).length===0"))
 return 'Native sibling buttons, Enter/Space/Escape, ARIA and focus; remove never opens preview'

def tags(p,c):
 seed(p)
 ev(p,"()=>{activeTag=toCanonicalTag('#робота');searchQuery='public';updateSummaryEntry(post.id,'PUBLIC #сімʼя');renderNotesList()}")
 check(ev(p,"activeTag===null&&searchQuery==='public'"),'Stale filter retained or search lost')
 check(ev(p,"document.querySelector('#notes-content').innerText.includes('PUBLIC')"))
 ev(p,"()=>{updateSummaryEntry(post.id,'PUBLIC #work');window.second=addSummaryEntry('PUBLIC #робота',addDaysKey(TODAY,-1));activeTag=toCanonicalTag('#work');updateSummaryEntry(post.id,'PUBLIC #family');renderNotesList()}")
 check(ev(p,"activeTag===toCanonicalTag('#work')"),'Valid translated tag removed')
 ev(p,"()=>{deleteSummaryEntry(second.id,addDaysKey(TODAY,-1));renderNotesList()}")
 check(ev(p,"activeTag===null&&searchQuery==='public'"))
 return 'Last tag edit/delete clears only missing canonical filter; translated matches and search retained'

def picker(p,c):
 seed(p)
 ev(p,"()=>{setSummaryActions(document.querySelector('.summary-entry'),true)}")
 button=p.locator('[data-se-emo-trigger]').first
 button.scroll_into_view_if_needed();p.mouse.move(0,0);button.evaluate('e=>e.click()');p.wait_for_timeout(80)
 box=p.locator('.se-emo-dropdown.open')
 check(box.is_visible())
 check(box.evaluate("""e=>{const r=e.getBoundingClientRect(),nav=document.querySelector('.bnav').getBoundingClientRect(),bar=document.querySelector('.topbar').getBoundingClientRect();return r.top>=bar.bottom&&r.bottom<=nav.top&&Math.abs((r.left+r.right)/2-innerWidth/2)<1}"""),'Picker uses hidden trigger or leaves viewport')
 check(p.locator('[data-se-emo-trigger]').first.bounding_box() is None,'Hidden trigger scenario not exercised')
 p.set_viewport_size({'width':320,'height':650});p.wait_for_timeout(80)
 check(box.evaluate('e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth}'))
 return 'Picker retains visible anchor across render and stays centered after resize'

def digest_failure(p,c):
 seed(p)
 ev(p,"""()=>{localStorage.setItem(GEMINI_KEY_SK,'SYNTHETIC');callGemini=async()=>'[1] SAFE';renderSummary();document.querySelector('#digest-btn').click()}""")
 p.wait_for_function('!!day().digest')
 ev(p,"""()=>{
 const before=JSON.stringify(S),disk=localStorage.getItem(SK),purge=aiPrivacyPurge;
 const orig=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return orig.call(this,k,v)};
 if(toggleSummaryEntryDigest(post.id))throw Error('False toggle success');
 if(JSON.stringify(S)!==before||localStorage.getItem(SK)!==disk||aiPrivacyPurge!==purge)throw Error('Failed toggle changed data');
 for(const action of [()=>updateEntryEmotionComment(post.id,'good','FAIL'),()=>removeEntryEmotionComment(post.id,'good'),()=>removeEntryEmotion(post.id,'good')]){
  if(action()||JSON.stringify(S)!==before)throw Error('Failed comment mutation changed data');
 }
 Storage.prototype.setItem=orig;
 }""")
 check(p.locator('#digest-badge').is_visible(),'Failed save changed Digest controls')
 p.locator('#err-dlg .ob-next').click()
 ev(p,"""()=>{window.other=addSummaryEntry('OTHER');toggleSummaryEntryDigest(post.id);renderSummary();document.querySelector('#digest-btn').click()}""")
 p.wait_for_function('!!day().digest')
 check('PUBLIC' not in ev(p,'day().digest'))
 ev(p,'toggleSummaryEntryDigest(other.id)')
 check(p.locator('#digest-btn').is_hidden() and p.locator('#digest-badge').is_hidden())
 ev(p,"()=>{toggleSummaryEntryDigest(post.id);renderSummary();window.release=null;callGemini=()=>new Promise(r=>release=r);document.querySelector('#digest-btn').click()}")
 check(p.locator('#digest-btn').is_disabled())
 ev(p,"updateEntryEmotionComment(post.id,'good','NEXT')")
 check(p.locator('#digest-btn').is_disabled() and p.locator('#digest-btn').inner_text()=='⏳...')
 ev(p,"release('[1] LATE')")
 p.wait_for_function("!document.querySelector('#digest-btn').disabled")
 check(ev(p,'!day().digest'),'Late result restored stale Digest')
 return 'Quota failures roll back flags/comments and controls; excluded sources absent; pending generation stays disabled and stale result rejected'

def drafts_and_help(p,c):
 seed(p)
 ev(p,"()=>{window.second=addSummaryEntry('SECOND');renderSummary()}")
 p.locator('[data-se-edit]').last.evaluate('e=>e.click()')
 field=p.locator('[data-se-ta]');field.fill('Unfinished editor')
 p.locator('[data-se-emo-tag]').first.evaluate('e=>e.click()')
 field=p.locator('[data-se-ta]');field.focus();field.evaluate('e=>e.setSelectionRange(2,6)')
 ev(p,"document.querySelector('#page-today').dispatchEvent(new Event('scroll'))")
 check(field.input_value()=='Unfinished editor' and field.evaluate('e=>document.activeElement===e&&e.selectionStart===2&&e.selectionEnd===6'))
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;obOpenPage('summary');_obIdx=2;_obRender()}",lang)
  text=p.locator('#ob-text').inner_text()
  check('double-tap' not in text and 'двічі' not in text)
  check('single tap' in p.locator('#ob-ph').inner_text() if lang=='en' else 'один тап' in p.locator('#ob-ph').inner_text())
  ev(p,'()=>{_obIdx=3;_obRender()}')
  check('not transcribed' in p.locator('#ob-text').inner_text() if lang=='en' else 'не розшифровуються' in p.locator('#ob-text').inner_text())
  ev(p,"()=>{obClose();setVoiceEnabled(false);obOpenPage(\'summary\');_obIdx=3;_obRender()}")
  check('Voice' not in p.locator('#ob-text').inner_text() and 'Аудіозаписи' not in p.locator('#ob-text').inner_text())
  ev(p,'obClose();setVoiceEnabled(true)')
 return 'Scroll closes only overlay, keeps editor and selection; UK/EN help matches tap semantics and optional features'

def tags_import(p,c):
 seed(p)
 ev(p,"()=>{activeTag=toCanonicalTag('#work');searchQuery='public';renderNotesList()}")
 ev(p,"async()=>{await safeImportJournal({days:{[activeDay]:{summary:'PUBLIC #family'}}});renderNotesList()}")
 check(ev(p,"activeTag===null&&searchQuery==='public'"))
 return 'Replacement import clears obsolete canonical filter while preserving search'

def viewport(p,c):
 c.add_init_script('''(()=>{const v=new EventTarget();Object.assign(v,{width:390,height:844,offsetTop:0,offsetLeft:0,scale:1});Object.defineProperty(window,'visualViewport',{value:v,configurable:true});window.resizeTestViewport=()=>{Object.assign(v,{width:280,height:300,offsetTop:100,offsetLeft:40,scale:1.2});v.dispatchEvent(new Event('resize'))}})()''')
 p.reload();seed(p)
 ev(p,"()=>{const st=document.createElement('style');st.textContent='.se-emo-tag-wrap{position:fixed;top:230px;left:200px}';document.head.append(st)}")
 p.locator('[data-se-emo-tag]').first.evaluate('e=>e.click()');p.wait_for_timeout(70)
 ev(p,'resizeTestViewport()');p.wait_for_timeout(100)
 box=p.locator('.se-emo-tag-note-popover')
 check(box.count()==1,'Viewport resize closed comment')
 check(box.evaluate('e=>{const r=e.getBoundingClientRect();return r.left>=40&&r.right<=320&&r.top>=100&&r.bottom<=400}'),'Visual viewport offsets not respected')
 box.evaluate('e=>{e.scrollTop=e.scrollHeight}')
 check(box.evaluate('e=>e.scrollHeight-e.clientHeight-e.scrollTop<=1'))
 ev(p,"()=>{Object.defineProperty(window,'visualViewport',{value:undefined});window.dispatchEvent(new Event('resize'))}")
 p.wait_for_timeout(80)
 check(box.evaluate('e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=52&&r.bottom<=document.querySelector(\'.bnav\').getBoundingClientRect().top}'))
 return 'Visual viewport zoom/offset/resize and missing-API fallback preserve readable anchored comment'

class WebKitProfiles:
 def __init__(self,pw):self.pw=pw;self.contexts=[]
 def new_context(self,**kwargs):
  c=self.pw.webkit.launch_persistent_context('',executable_path=self.pw.webkit.executable_path,headless=not bool(os.environ.get('SUMMARY_UI_HEADED')),**kwargs);self.contexts.append(c);return c
 def close(self):
  for c in self.contexts:c.close()

with sync_playwright() as pw:
 import os,sys
 browser=WebKitProfiles(pw) if os.environ.get('SUMMARY_UI_WEBKIT') else pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('popover',popover),('growth',growth),('digest',digest),('access',access),('tags',tags),('picker',picker),('digest_failure',digest_failure),('drafts_and_help',drafts_and_help),('tags_import',tags_import),('viewport',viewport)]:
  if len(sys.argv)==1 or name in sys.argv[1:]:run(name,['76.12.3'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
