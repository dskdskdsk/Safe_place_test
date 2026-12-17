"""Stage B. Browser-level checks using synthetic journals and isolated storage."""
from pathlib import Path

src = Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')], globals())


def ready(p):
    p.wait_for_function('_writeReady && !_storageBlocked')
    p.evaluate("""() => {
      // Synthetic pre-limit archives still need nested deletion/undo coverage.
      window.legacyChild=(id,text)=>{
        let child;
        if(!commitIdeaChange(({node})=>{child=createIdea(text,node.date);node.children.push(child);node.collapsed=false;},{id,addedChildTo:id}))throw Error('fixture write');
        return child;
      };
      window.q = selector => document.querySelector(selector);
      window.click = selector => q(selector).click();
      window.assertIdea = (condition, msg) => {if(!condition)throw Error(msg)};
      window.ideaState = data => JSON.stringify([data.ideaTree,data.ideaMeta,data.ideaStatus,data.ideaDeletions]);
      window.fault = (action, label) => {
        if(!flushAutosave())throw Error('preflight');
        const before=JSON.stringify(S), disk=localStorage.getItem(SK);
        const original=Storage.prototype.setItem;
        let writes=0;
        Storage.prototype.setItem=function(k,v){
          if(k===SK){writes++;throw new DOMException('full','QuotaExceededError')}
          return original.call(this,k,v);
        };
        try{action();}finally{Storage.prototype.setItem=original;}
        assertIdea(writes===1, label+' did not attempt one write');
        assertIdea(JSON.stringify(S)===before&&!dirty&&localStorage.getItem(SK)===disk,label+' rollback');
        q('#err-dlg .ob-next')?.click();
        const state=ideaState(S);
        assertIdea(markNow()&&state===ideaState(JSON.parse(localStorage.getItem(SK))),label+' deferred write');
      };
      window.buildBank=async()=>{
        S.dashCollapsed={...S.dashCollapsed,ibank:false};
        ibankPeriod='all';
        await renderDash();
      };
    }""")


def dashboard(p):
    p.locator('.ni[data-page=dash]').click()
    p.wait_for_selector('#ibank-dash-card')
    if p.locator('#ibank-dash-card.mood-collapsed').count():
        p.locator('.ibank-dash-head').click()
    p.locator('#ibank-filter-toggle').click()
    p.locator('#ibank-inner [data-ip=all]').click()
    p.locator('#ibank-filter-toggle').click()


def add_retry(p, ctx):
    ready(p)
    p.locator('#idea-in').fill('Перша')
    p.evaluate("fault(()=>click('#idea-add'),'add')")
    check(p.locator('#idea-in').input_value() == 'Перша' and not p.locator('#idea-list li').count())
    p.evaluate("""() => {
      const original=Storage.prototype.setItem;
      let writes=0;
      Storage.prototype.setItem=function(k,v){if(k===SK)writes++;return original.call(this,k,v)};
      try{click('#idea-add')}finally{Storage.prototype.setItem=original}
      assertIdea(writes===1&&!q('#idea-in').value&&rootIdeas().length===1,'retry add');
    }""")
    p.reload()
    ready(p)
    check(p.evaluate("rootIdeas().length===1&&rootIdeas()[0].text==='Перша'"))
    return 'Quota on Today add, field kept, unrelated write, retry once, reload'


def inline_retry(p, ctx):
    ready(p)
    p.evaluate("addRootIdea('Same');addRootIdea('Same')")
    p.locator('#idea-list [data-edit]').last.click()
    p.locator('#idea-list textarea').fill('Edited')
    p.evaluate("""() => {
      fault(()=>click('#idea-list .save'),'inline');
      assertIdea(q('#idea-list textarea').value==='Edited','lost inline');
      addRootIdea('Another');
      assertIdea(q('#idea-list textarea').value==='Edited','lost editor on refresh');
      click('#idea-list .save');
      assertIdea(dayIdeasForDisplay(activeDay).join()==='Same,Edited,Another','wrong duplicate edited');
    }""")
    return 'Failed inline save, same text, sibling change, retry by ID'


def child_retry(p, ctx):
    ready(p)
    p.evaluate("addRootIdea('Parent')")
    dashboard(p)
    p.locator('#ibank-inner [data-addchild]').click()
    p.locator('.idea-addchild-input').fill('New child')
    p.evaluate("""() => {
      fault(()=>click('.idea-addchild-save'),'child');
      assertIdea(q('.idea-addchild-input').value==='New child','child input');
    }""")
    p.locator('.idea-addchild-input').press('Enter')
    check(p.evaluate("""() => {
      const parent=rootIdeas()[0];
      fault(()=>click('[data-toggle-collapse]'),'collapse');
      assertIdea(q('.idea-children')&&!rootIdeas()[0].collapsed,'collapsed on failure');
      click('[data-toggle-collapse]');
      return rootIdeas()[0].children.length===1&&rootIdeas()[0].collapsed&&
        parent.updatedAt===rootIdeas()[0].updatedAt&&!q('.idea-children');
    }"""))
    return 'Child quota, Enter retry, collapse rollback, unchanged parent revision'


def status_retry(p, ctx):
    ready(p)
    p.evaluate("addRootIdea('Work')")
    dashboard(p)
    p.evaluate("""() => {
      const id=rootIdeas()[0].id;
      for(const [sel,status,tab] of [
        ['[data-action=pending]','pending','active'],['[data-action=done]','done','pending'],
        ['[data-action=active]','active','done'],['[data-action=toggle]','done','active']
      ]){
        click('#ibank-inner [data-tab='+tab+']');
        fault(()=>click(sel),sel);
        assertIdea(ideaStatus(id)===tab&&q(sel),'UI changed before commit');
        click(sel);
        assertIdea(ideaStatus(id)===status&&!q(sel),'bad status retry');
      }
    }""")
    p.reload()
    ready(p)
    check(p.evaluate("ideaStatus(rootIdeas()[0].id)==='done'"))
    return 'Postpone, finish, return and checkbox after failed writes'


def details_retry(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      const id=addRootIdea('Work').id;
      await buildBank();
      changeIdeaMeta(id,m=>m.tags.push('existing'));
      openIdeaDetail(id);
      click('#idea-detail-text-view');
      q('#idea-edit-textarea').value='Edited';
      q('#idea-new-tag-input').value='New tag';
      q('#idea-new-subtask-input').value='Step';
      for(const sel of ['#idea-add-tag-btn','#idea-add-subtask-btn','[data-sti]','#idea-edit-save-btn']){
        fault(()=>click(sel),sel);
        assertIdea(q('#idea-edit-textarea').value==='Edited','detail lost');
        click(sel);
      }
      const m=getIdeaMeta(id);
      assertIdea(m.tags.join()==='existing,New tag'&&m.subtasks.length===1&&m.subtasks[0].done,'metadata retry');
      assertIdea(q('#idea-list .etxt').textContent==='Edited'&&q('.ibank-meta').textContent.includes('1/1'),'views');
      for(const sel of ['.idea-tag-del','[data-stdel]']){
        if(sel==='.idea-tag-del')click(sel);
        fault(()=>click(sel),sel);
        if(sel==='.idea-tag-del')click(sel);
        click(sel);
      }
      assertIdea(getIdeaMeta(id).tags.join()==='New tag'&&!getIdeaMeta(id).subtasks.length,'delete retry');
    }""")
    return 'Existing tag array, step, completion, detail text, independent inputs and removal retries'


def locks(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const id=addRootIdea('original').id;
      const before=JSON.stringify(S),disk=localStorage.getItem(SK);
      q('#idea-in').value='try later';
      for(const lock of ['busy','blocked','initializing','storage']){
        _importBusy=lock==='busy';_writeBlocked=lock==='blocked';
        _writeReady=lock!=='initializing';_storageBlocked=lock==='storage';
        click('#idea-add');
        assertIdea(!editIdeaText(id,'bad')&&!setIdeaStatus(id,'done')&&!toggleIdeaCollapsed(id)
          &&!addChildIdea(id,'bad')&&!changeIdeaMeta(id,m=>m.tags.push('bad'))&&!deleteIdeaById(id),'write '+lock);
        assertIdea(JSON.stringify(S)===before&&localStorage.getItem(SK)===disk&&q('#idea-in').value==='try later',lock);
      }
      _importBusy=_storageBlocked=_writeBlocked=false;_writeReady=true;
      click('#idea-add');
      assertIdea(rootIdeas().length===2,'retry locked');
    }""")
    return 'Import busy, blocked writer, initialization, unavailable storage and unlock'


def simple_today(p, ctx):
    ready(p)
    p.evaluate("changeIdeaMeta(addRootIdea('Short').id,m=>m.tags.push('only-tag'))")
    button = p.locator('#idea-list .edel')
    button.click()
    check(p.evaluate("!!q('.idea-delete-armed')&&!q('#err-dlg')&&rootIdeas().length===1"))
    p.wait_for_selector('.idea-delete-armed', state='detached', timeout=3500)
    button.click()
    check(p.evaluate("rootIdeas().length===1"))
    button.click()
    check(p.locator('#undo-msg').inner_text() == 'Ідею видалено')
    p.locator('#undo-btn').click()
    check(p.evaluate("getIdeaMeta(rootIdeas()[0].id).tags[0]==='only-tag'&&!q('#undo-btn').onclick"))
    return 'Tag only, first tap, timeout, second tap, UA undo and cleanup'


def simple_bank(p, ctx):
    ready(p)
    p.evaluate("S.settings.lang='en';addRootIdea('Simple')")
    dashboard(p)
    button = p.locator('#ibank-inner [data-action=delete]')
    button.click()
    check(p.evaluate("!!q('.idea-delete-armed')&&!q('#err-dlg')&&!ideaDetailId"))
    button.click()
    check(p.locator('#undo-msg').inner_text() == 'Idea deleted' and p.locator('#undo-btn').inner_text() == 'Undo')
    p.locator('#undo-btn').click()
    check(p.evaluate("rootIdeas().length===1&&!!q('.ibank-item')&&!!q('#idea-list .etxt')"))
    return 'Dashboard two taps and English undo, detail sheet stays closed'


def confirmation(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const root=addRootIdea('Plan <b>safe</b>'), child=addChildIdea(root.id,'child');
      const nested=legacyChild(child.id,'deeper');
      for(const id of [root.id,child.id,nested.id])changeIdeaMeta(id,m=>m.subtasks.push({text:'check',done:true}));
      toggleIdeaCollapsed(root.id);
    }""")
    before = p.evaluate('localStorage.getItem(SK)')
    p.locator('#idea-list .edel').click()
    text = p.locator('#err-dlg-text').inner_text()
    check('<b>safe</b>' in text and '2 вкладені ідеї' in text and '3 кроки' in text, text)
    p.locator('#err-dlg').get_by_role('button', name='Скасувати', exact=True).click()
    check(p.evaluate('localStorage.getItem(SK)') == before)
    p.evaluate("S.settings.lang='en'")
    dashboard(p)
    p.locator('#ibank-inner [data-action=delete]').click()
    text = p.locator('#err-dlg-text').inner_text()
    check('2 nested ideas' in text and '3 checklist items' in text, text)
    p.locator('#err-dlg .ob-next').click()
    check(p.evaluate("!rootIdeas().length&&Object.keys(S.ideaDeletions).length===3"))
    p.locator('#undo-btn').click()
    check(p.evaluate("rootIdeas()[0].collapsed&&indexIdeas(rootIdeas()).size===3"))
    return 'Hidden grandchild, completed steps on all levels, escaped title, UA cancellation and EN confirmation'


def stale_confirm(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      const id=addRootIdea('Plan').id;
      changeIdeaMeta(id,m=>m.subtasks.push({text:'Only',done:false}));
      const wait=window.__ibankDeleteIdea(id);
      assertIdea(q('#err-dlg-text').textContent.includes('1 крок'),'checklist only');
      addChildIdea(id,'New child');
      click('#err-dlg .ob-next');
      assertIdea(!await wait&&rootIdeas()[0].children.length===1,'stale delete');
      const wait2=window.__ibankDeleteIdea(id);
      click('#err-dlg .ob-x');
      assertIdea(!await wait2&&rootIdeas().length===1,'dismissed');
    }""")
    return 'Checklist only, changed branch during confirmation, legacy helper and dismiss'


def delete_retry(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const a=addRootIdea('parent'),b=addChildIdea(a.id,'child');
      changeIdeaMeta(b.id,m=>m.tags.push('saved'));
      setIdeaStatus(b.id,'pending');
      fault(()=>deleteIdeaById(a.id),'delete');
      assertIdea(!q('#undo-toast.show')&&findIdeaNode(b.id),'premature removal');
      assertIdea(deleteIdeaById(a.id)&&!findIdeaNode(b.id),'retry deletion');
      fault(()=>click('#undo-btn'),'undo');
      assertIdea(!findIdeaNode(b.id)&&q('#undo-toast.show'),'lost undo retry');
      click('#undo-btn');
      assertIdea(ideaStatus(b.id)==='pending'&&getIdeaMeta(b.id).tags[0]==='saved','retry subtree');
    }""")
    return 'Delete and restore rollback including child status, tag, markers and retry'


def undo_position(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const first=addRootIdea('same'), second=addRootIdea('same'), third=addRootIdea('same');
      const sub=addChildIdea(second.id,'sub'),leaf=legacyChild(sub.id,'leaf');
      setIdeaStatus(second.id,'done');setIdeaStatus(sub.id,'pending');
      changeIdeaMeta(leaf.id,m=>{m.tags.push('leaf');m.subtasks.push({text:'ok',done:true})});
      toggleIdeaCollapsed(sub.id);
      const old=structuredClone(second);
      deleteIdeaById(second.id);
      const marks=structuredClone(S.ideaDeletions);
      editIdeaText(first.id,'kept');
      const later=addRootIdea('later');
      click('#undo-btn');
      assertIdea(rootIdeas().map(n=>n.id).join()===[first.id,second.id,third.id,later.id].join(),'order');
      for(const [id,{node}] of indexIdeas([old])){
        const current=findIdeaNode(id).node;
        assertIdea(node.createdAt===current.createdAt&&node.date===current.date&&node.text===current.text&&
          current.updatedAt>marks[id].deletedAt&&current.collapsed===node.collapsed,'identity '+id);
      }
      assertIdea(ideaStatus(second.id)==='done'&&ideaStatus(sub.id)==='pending'&&
        getIdeaMeta(leaf.id).subtasks[0].done&&!Object.keys(S.ideaDeletions).length,'branch fields');
    }""")
    p.reload()
    ready(p)
    check(p.evaluate("rootIdeas().map(n=>n.text).join()==='kept,same,same,later'&&indexIdeas(rootIdeas()).size===6"))
    return 'Same names, independent changes, order, original timestamps, revisions, metadata, collapse and reload'


def rapid_undo(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const a=addRootIdea('P');
      const kids=['1','2','3'].map(text=>addChildIdea(a.id,text));
      deleteIdeaById(kids[1].id);
      const oldClick=q('#undo-btn').onclick;
      deleteIdeaById(a.id);
      oldClick();
      assertIdea(!rootIdeas().length,'out of order callback');
      click('#undo-btn');
      assertIdea(rootIdeas()[0].children.map(n=>n.text).join()==='1,3','parent not restored first');
      click('#undo-btn');
      assertIdea(rootIdeas()[0].children.map(n=>n.text).join()==='1,2,3','wrong sibling order');
      assertIdea(!q('#undo-toast.show')&&!q('#undo-btn').onclick,'unexpected extra undo');
    }""")
    return 'Child then parent, out-of-order callback ignored, two independent undos'


def expiry(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const a=addRootIdea('one'),b=addRootIdea('two');
      deleteIdeaById(a.id);
      window.undoOld=q('#undo-btn').onclick;
    }""")
    p.wait_for_function("!q('#undo-toast.show')", timeout=7000)
    check(p.evaluate("""() => {
      undoOld();click('#undo-btn');
      return rootIdeas().length===1&&!ideaUndos.length&&!q('#undo-btn').onclick;
    }"""))
    return 'Actual 5-second expiry, stale and hidden buttons cannot restore data'


def zip_roundtrip(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      const left=addRootIdea('duplicate'),root=addRootIdea('duplicate'),right=addRootIdea('other');
      const child=addChildIdea(root.id,'private-child');
      const leaf=legacyChild(child.id,'private-leaf');
      const ids=[root.id,child.id,leaf.id];
      setIdeaStatus(root.id,'pending');setIdeaStatus(child.id,'done');
      changeIdeaMeta(leaf.id,m=>{m.tags.push('private-tag');m.subtasks.push({text:'private-step',done:true})});
      const archives=async()=>{
        const result=[];
        for(const obj of [await buildFullExportObj(),await buildPeriodExportObj(activeDay,activeDay)]){
          const {zipBlob}=await buildCombinedZip(obj,'journal.json');
          const zip=await JSZip.loadAsync(zipBlob);
          const json=JSON.parse(await zip.file('journal.json').async('string'));
          result.push({zip,json});
        }
        return result;
      };
      deleteIdeaById(root.id);
      const deleted=await archives();
      for(const {json} of deleted){
        assertIdea(!JSON.stringify(json).includes('private-'),'deleted contents in ZIP');
        assertIdea(json.ideaTree.roots.map(n=>n.id).join()===[left.id,right.id].join(),'damaged neighbors');
        for(const id of ids)assertIdea(json.ideaDeletions[id]&&!json.ideaMeta[id]&&!json.ideaStatus[id],'cleanup');
      }
      click('#undo-btn');
      for(const {json} of await archives()){
        assertIdea(indexIdeas(json.ideaTree.roots).size===5&&json.ideaMeta[leaf.id].subtasks[0].done&&
          json.ideaStatus[root.id]==='pending'&&!Object.keys(json.ideaDeletions).length,'restored export');
      }
      for(const {json,zip} of deleted){
        await safeImportJournal(json,zip);
        assertIdea(findIdeaNode(child.id).parentId===root.id&&getIdeaMeta(leaf.id).tags[0]==='private-tag','deleted again');
      }
    }""")
    p.reload()
    ready(p)
    check(p.evaluate("rootIdeas().length===3&&indexIdeas(rootIdeas()).size===5"))
    return 'Full and period ZIP after deletion and undo, reimport both deletion archives, reload'


def import_reset(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      const id=addRootIdea('deleted').id;
      deleteIdeaById(id);
      const stale=q('#undo-btn').onclick;
      let failed=false;
      try{await safeImportJournal({days:{},ideaTree:{roots:[{id:'',text:'bad'}]}})}catch{failed=true}
      assertIdea(failed&&q('#undo-toast.show'),'failure lost undo');
      await safeImportJournal({days:{},ideaTree:{roots:[{id:'new',text:'from import'}]}});
      stale();
      assertIdea(!q('#undo-toast.show')&&!findIdeaNode(id)&&findIdeaNode('new'),'stale import undo');
    }""")
    return 'Rejected import retains undo, successful journal import invalidates it'


def wipe_reset(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      deleteIdeaById(addRootIdea('deleted').id);
      const undo=q('#undo-btn').onclick;
      const backup=await wipeAllData({undoable:true});
      undo();
      assertIdea(!rootIdeas().length&&!ideaUndos.length&&!q('#undo-toast.show'),'wipe');
      await undoWipe(backup);
      undo();
      assertIdea(!rootIdeas().length,'stale undo after wipe restore');
    }""")
    return 'Wipe and wipe restoration cannot revive a previous undo'


def views(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      await buildBank();
      function checkViews(count,text){
        for(const selector of ['#stat-ideas .statnum','#ibank-count','#stat-streak .statnum']){
          assertIdea(q(selector).textContent===String(count),selector);
        }
        const dot=q('#cal-grid [data-k="'+activeDay+'"] .cal-dot');
        assertIdea((dot.style.opacity!=='0')===!!count,'calendar');
        for(const selector of ['#idea-list','#ibank-inner','#notes-content']){
          assertIdea(q(selector).textContent.includes(text)===!!count,selector+' '+text);
        }
      }
      const root=addRootIdea('New title');
      const child=addChildIdea(root.id,'Child');
      checkViews(1,'New title');
      editIdeaText(root.id,'Updated title');
      checkViews(1,'Updated title');
      changeIdeaMeta(root.id,m=>m.tags.push('single-tag'));
      click('#ibank-filter-toggle');click('.idea-filter-chip');
      deleteIdeaById(child.id);
      assertIdea(!q('.idea-arrow')&&ideaTagFilter.length===1,'parent count');
      deleteIdeaById(root.id);
      assertIdea(!ideaTagFilter.length&&!q('.idea-filter-chip'),'orphan filter');
      checkViews(0,'Updated title');
      openDrawer(activeDay);
      click('#undo-btn');
      checkViews(1,'Updated title');
      assertIdea(q('#day-drawer').textContent.includes('Updated title'),'open drawer');
      click('#undo-btn');
      assertIdea(q('.idea-arrow')&&q('.idea-children'),'missing branch');
    }""")
    return 'Both totals, parent count, streak, tag filter, calendar, drawer, records list and Today'


def scroll_and_inputs(p, ctx):
    ready(p)
    p.set_viewport_size({'width': 375, 'height': 667})
    p.evaluate("addRootIdea('First');addRootIdea('Second')")
    dashboard(p)
    p.locator('[data-addchild]').first.click()
    p.locator('.idea-addchild-input').first.fill('Unsaved child')
    p.evaluate("""() => {
      const page=q('#ibank-inner').closest('.page');
      const before=page.scrollTop;
      const id=rootIdeas()[0].id;
      openIdeaDetail(id);
      click('#idea-detail-text-view');
      q('#idea-edit-textarea').value='Edited';
      click('#idea-edit-save-btn');
      assertIdea(q('.idea-addchild-input').value==='Unsaved child','other input lost');
      assertIdea(Math.abs(page.scrollTop-before)<3,'scroll jumped');
      closeIdeaDetail();
      deleteIdeaById(id);
      const box=q('#undo-toast').getBoundingClientRect();
      assertIdea(box.left>=0&&box.right<=innerWidth,'narrow overflow');
    }""")
    return '375px bank edit preserves sibling input and dashboard scroll, toast fits'


def invalidation(p, ctx):
    ready(p)
    p.evaluate("""() => {
      const root=addRootIdea('original');
      deleteIdeaById(root.id);
      S.ideaDeletions[root.id].deletedAt++;
      markNow();
      click('#undo-btn');
      assertIdea(!rootIdeas().length&&!ideaUndos.length,'newer deletion overwritten');
      const next=addRootIdea('Later');
      deleteIdeaById(next.id);
      showUndoToast('Unrelated',()=>{window.otherUndone=true});
      click('#undo-btn');
      assertIdea(otherUndone&&!ideaUndos.length&&!rootIdeas().length,'other undo');
    }""")
    return 'Newer marker blocks stale restore, replacement toast releases old undo'


def milestone(p, ctx):
    ready(p)
    p.evaluate("""() => {
      for(const delta of [-2,-1])day(addDaysKey(activeDay,delta)).summary='past';
      markNow();
      const original=Storage.prototype.setItem;
      let writes=0;
      Storage.prototype.setItem=function(k,v){if(k===SK)writes++;return original.call(this,k,v)};
      try{
        const id=addRootIdea('third day').id;
        assertIdea(writes===1&&JSON.parse(localStorage.getItem(SK)).settings.lastMilestone===3,'milestone write');
        deleteIdeaById(id);
        assertIdea(writes===2&&JSON.parse(localStorage.getItem(SK)).settings.lastMilestone===0,'milestone reset');
        click('#undo-btn');
        assertIdea(writes===3&&S.settings.lastMilestone===3,'milestone undo');
      }finally{Storage.prototype.setItem=original}
    }""")
    return 'Streak milestone, reset and restoration each share a single journal write'


def bank_preferences(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      await buildBank();
      fault(()=>click('#ibank-inner [data-tab=done]'),'tab');
      click('#ibank-filter-toggle');
      fault(()=>click('#ibank-inner [data-ip=year]'),'period');
      fault(()=>click('.ibank-dash-head'),'collapse bank');
      assertIdea(ibankPeriod==='all'&&ibankTab==='active'&&!S.dashCollapsed.ibank,'preference rollback');
      click('#ibank-inner [data-ip=year]');
      click('#ibank-inner [data-tab=done]');
      click('.ibank-dash-head');
    }""")
    p.reload()
    ready(p)
    check(p.evaluate("ibankPeriod==='year'&&ibankTab==='done'&&S.dashCollapsed.ibank"))
    return 'Bank tab, date filter and card collapse after failed preference saves'


def dated_root(p, ctx):
    ready(p)
    p.evaluate("""async () => {
      const date=addDaysKey(activeDay,-1);
      delete S.days[date];
      await buildBank();
      const root=addRootIdea('Standalone',date);
      assertIdea(!S.days[date]&&hasRealContent(date)&&calcStreakStats().total===1,'day invented or ignored');
      assertIdea(q('#notes-content').textContent.includes('Standalone')&&q('#ibank-count').textContent==='1','standalone');
      deleteIdeaById(root.id);
      assertIdea(!hasRealContent(date)&&!q('#notes-content').textContent.includes('Standalone'),'stale day');
    }""")
    return 'An idea with a date but no separate day record counts and displays without creating a day'


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in (add_retry, inline_retry, child_retry, status_retry, details_retry, locks, simple_today,
                 simple_bank, confirmation, stale_confirm, delete_retry, undo_position, rapid_undo, expiry,
                 zip_roundtrip, import_reset, wipe_reset, views, scroll_and_inputs, invalidation,
                 milestone, bank_preferences, dated_root):
        run('ideas_' + case.__name__, ['78.1 B'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status'] != 'PASS' or r['pageErrors'] for r in results))
