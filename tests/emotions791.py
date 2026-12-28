"""Regression cases for emotion selection, storage failures and undo."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def touch_input(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      if(document.querySelector('.emo-collapsed'))document.querySelector('#emo-card .emo-ch').click();
      S.customEmotions.push({id:'ce_'+crypto.randomUUID(),label:'Calm',level:'pos'},
        {id:'ce_'+crypto.randomUUID(),label:'Focus',level:'neu'});
      markNow();
      renderEmotions();
    }""")
    calm_id, focus_id = ev(p, 'S.customEmotions.map(definition=>definition.id)')
    calm = p.locator(f'#egrid [data-id="{calm_id}"]')
    focus = p.locator(f'#egrid [data-id="{focus_id}"]')
    calm.tap()
    focus.tap()
    p.wait_for_function("day().emotions.length===2 && !pendingEmotionTap")
    check(calm.get_attribute('aria-pressed') == 'true')
    check(focus.get_attribute('aria-pressed') == 'true')
    calm.scroll_into_view_if_needed()
    box = calm.bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    # Dispatch both touches at the same position without a second locator actionability wait.
    p.touchscreen.tap(x, y)
    p.touchscreen.tap(x, y)
    p.locator('dialog.edit-text-dialog[open]').wait_for()
    check(ev(p, "day().emotions.length===2 && !pendingEmotionTap"), 'Double tap changed the selection')
    p.keyboard.press('Escape')
    p.locator('dialog.edit-text-dialog[open]').wait_for(state='detached')
    focus.tap()
    p.locator('#day-prev-btn').tap()
    check(ev(p, """calmId=>{
      const saved=JSON.parse(localStorage.getItem(SK));
      return activeDay!==TODAY && (saved.days[activeDay]?.emotions||[]).length===0 &&
        saved.days[TODAY].emotions.map(e=>e.id).join()===calmId;
    }""", calm_id), 'The tap landed on the wrong day')
    return 'Touch taps on two custom chips, rename and immediate date navigation'


def write_failure_and_streak(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const q=selector=>document.querySelector(selector);
      const old=Storage.prototype.setItem;
      const fixture=()=>JSON.parse(localStorage.getItem(SK));
      const first=addDaysKey(TODAY,-2),second=addDaysKey(TODAY,-1);
      addManualEmotionComment('good','Earlier',first);
      addManualEmotionComment('good','Yesterday',second);
      renderToday();
      let writes=0,fail=true;
      Storage.prototype.setItem=function(key,value){
        if(key===SK){
          writes++;
          if(fail)throw new DOMException('QA','QuotaExceededError');
        }
        return old.call(this,key,value);
      };
      try{
        const chip=()=>q('#egrid [data-id="ok"]');
        const badge=()=>Number(q('#streak-count').textContent);
        const dot=()=>q('.cal-day.today .cal-dot').style.opacity!=='0';
        chip().click();
        if(day().emotions.length||badge()!==2||dot()||chip().getAttribute('aria-pressed')!=='false')throw Error('Failed toggle appeared saved');
        fail=false;writes=0;
        chip().click();
        if(writes!==1||fixture().settings.lastMilestone!==3||badge()!==3||!dot())throw Error('Milestone or calendar not saved with the toggle');
        const field=q('.emotion-new-comment-ta');
        field.value='Draft to retry';
        field.dispatchEvent(new Event('input',{bubbles:true}));
        fail=true;
        q('.emotion-new-comment-row button').click();
        if(field.value!=='Draft to retry'||day().emotions[0].comments.length)throw Error('Comment draft lost or saved on failure');
        fail=false;
        q('.emotion-new-comment-row button').click();
        if(fixture().days[TODAY].emotions[0].comments[0].text!=='Draft to retry')throw Error('Comment retry');
        q('.emotion-from-entry-del').click();
        q('.emotion-from-entry-del').click();
        chip().click();
        if(badge()!==2||dot()||fixture().days[TODAY].emotions.length)throw Error('Removing the last mark should refresh projections');
      }finally{Storage.prototype.setItem=old;}
      return 'Failed writes preserve state and the comment draft. Milestone and mark saved with one journal write.';
    }""")


def scoped_sources_and_undo(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const date=activeDay;
      setAiEnabled(true);
      const first=addSummaryEntry('First'),second=addSummaryEntry('Second');
      addEntryEmotion(first.id,'bad','Private note');
      addEntryEmotion(first.id,'ok','Other note');
      addEntryEmotion(second.id,'bad','Same emotion, different post');
      toggleSummaryEntryDigest(first.id);
      addManualEmotionComment('bad','Manual comment');
      const read=()=>S.days[date];
      const saved=()=>JSON.parse(localStorage.getItem(SK)).days[date];
      const comment=()=>read().emotions.find(em=>em.id==='bad').comments.find(cm=>cm.entryId===first.id);
      const note=JSON.stringify(comment());
      renderToday();
      const clear=document.querySelector('[data-se-emo-clear="'+first.id+'"][data-clear-emo-id="bad"]');
      clear.click();
      if(comment()||!document.querySelector('#undo-toast.show'))throw Error('Missing undo');
      if(!getEntryEmotionNote(read(),second.id,'bad')||!getEntryEmotionNote(read(),first.id,'ok'))throw Error('Unrelated comments changed');
      activeDay=addDaysKey(date,-1);renderToday();
      document.querySelector('#undo-btn').click();
      const post=saved().summaryEntries.find(entry=>entry.id===first.id);
      if(JSON.stringify(comment())!==note||post.emotions.map(link=>link.id).join()!=='bad,ok'||post.includeInDigest!==false||
          JSON.stringify(readAiEmotions(read())).includes('Private note')||day().emotions.length)throw Error('Undo changed links, time, privacy or date');
      activeDay=date;renderToday();
      unlinkEntryEmotionWithUndo(first.id,'bad');
      addEntryEmotion(first.id,'bad','New comment');
      if(document.querySelector('#undo-toast.show')||getEntryEmotionNote(saved(),first.id,'bad')!=='New comment')throw Error('Undo survived a newer link');
      const mark=()=>read().emotions.find(em=>em.id==='bad');
      removeEntryEmotion(first.id,'bad');removeEntryEmotion(second.id,'bad');
      if(!mark()||mark().comments[0].text!=='Manual comment')throw Error('Remaining comment should keep its emotion');
      removeManualEmotionComment('bad',mark().comments[0].cid);
      if(mark()||!read().emotions.some(em=>em.id==='ok'))throw Error('Removal did not stay scoped');
      return 'Exact undo from another date, private flag and time, no overwrite of a new link, scoped cleanup';
    }""")


def other_tab(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      document.querySelector('#egrid [data-id="ok"]').click();
    }""")
    blocked = ctx.new_page()
    blocked.goto(URL)
    blocked.wait_for_function('_writeBlocked')
    check(ev(blocked, """()=>{
      const before=localStorage.getItem(SK);
      document.querySelector('#egrid [data-id="good"]').click();
      return localStorage.getItem(SK)===before && day().emotions.map(em=>em.id).join()==='ok' &&
        document.querySelector('#egrid [data-id="good"]').getAttribute('aria-pressed')==='false';
    }"""), 'Blocked tab applied an emotion change')
    blocked.close()
    return 'A second tab cannot select an emotion while the writer holds the journal'


def pending_and_import(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const date=activeDay;
      const id='ce_'+crypto.randomUUID();
      const chip=()=>document.querySelector('#egrid [data-id="'+id+'"]');
      S.customEmotions.push({id,label:'A',level:'pos'});
      markNow();
      renderEmotions();
      chip().click();
      document.querySelector('#emotion-manage > summary').click();
      document.querySelector('[data-archive-emotion="'+id+'"]').click();
      document.querySelector('#undo-btn').click();
      if(pendingEmotionTap||!chip()||day().emotions.length)throw Error('Archived tap survived the archive');
      chip().click();
      await safeImportJournal({days:{[date]:{emotions:['bad']}}});
      await new Promise(resolve=>setTimeout(resolve,EMOTION_DOUBLE_TAP_MS+40));
      if(pendingEmotionTap||day().emotions.map(em=>em.id).join()!=='bad')throw Error('Tap changed the imported day');
      renderToday();
      chip().click();
      try{await safeImportJournal({days:{[date]:{emotions:[null]}}});}catch{}
      await new Promise(resolve=>setTimeout(resolve,EMOTION_DOUBLE_TAP_MS+40));
      if(!day().emotions.some(em=>em.id===id))throw Error('Rejected import discarded the tap');
      return 'Archive cancels its pending tap. A successful import discards it and a rejected import preserves it.';
    }""")


with sync_playwright() as pw:
    webkit = '--webkit' in sys.argv
    if webkit:
        class WebKitProfiles:
            def new_context(self, **args):
                return pw.webkit.launch_persistent_context(
                    '', executable_path=pw.webkit.executable_path, headless=False, **args
                )

            def close(self):
                pass

        browser = WebKitProfiles()
    else:
        chromium = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])

        class TouchProfiles:
            def new_context(self, **args):
                return chromium.new_context(has_touch=True, is_mobile=True, **args)

            def close(self):
                chromium.close()

        browser = TouchProfiles()
    scenarios = [write_failure_and_streak, scoped_sources_and_undo, pending_and_import, other_tab]
    if not webkit:
        scenarios.insert(0, touch_input)
    for case in scenarios:
        run(case.__name__, ['79.1'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
