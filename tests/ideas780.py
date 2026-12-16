"""78.0: archive ordering, per-idea revisions, legacy and rollback checks."""
from pathlib import Path

src = Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')], globals())


def ready(page):
    page.wait_for_function('_writeReady && !_storageBlocked')


def archives(page, ctx):
    ready(page)
    files = page.evaluate("""async () => {
      const first='2026-09-30',last='2026-10-01';
      day(first).summary='OUTSIDE_DAY';
      day(last).summary='Inside';
      S.ideaTree.roots=[{id:'P',date:first,text:'OUTSIDE_PARENT',collapsed:true,children:[
        {id:'B',date:first,text:'OUTSIDE_SIBLING',children:[]},
        {id:'C',date:last,text:'Child',children:[]}
      ]}];
      S.ideaMeta={P:{tags:['OUTSIDE_TAG'],subtasks:[{text:'OUTSIDE_STEP',done:false}]},
        C:{tags:['tag'],subtasks:[{text:'step',done:true}]}};
      S.ideaStatus={C:'pending'};
      markNow();
      const full=await buildFullExportObj(),part=await buildPeriodExportObj(last,last);
      if(JSON.stringify(part).includes('OUTSIDE_')||part.ideaTree.roots[0].id!=='C')
        throw Error('period leaked parent or omitted child');
      const result=[];
      for(const obj of [full,part]){
        const {zipBlob}=await buildCombinedZip(obj,'journal.json');
        result.push(Array.from(new Uint8Array(await zipBlob.arrayBuffer())));
      }
      return result;
    }""")
    for order in [(1, 0, 1, 0), (0, 1, 0, 1)]:
        target = browser.new_context()
        try:
            q = target.new_page()
            q.set_default_timeout(6000)
            q.goto(URL)
            ready(q)
            for i in order:
                q.locator('#import-file').set_input_files({
                    'name': 'journal.zip', 'mimeType': 'application/zip', 'buffer': bytes(files[i])
                })
                q.wait_for_function("""!document.querySelector('#import-file').disabled ||
                    !!document.querySelector('#err-dlg')""")
                if q.locator('#err-dlg').count():
                    check(q.locator('#err-dlg').get_attribute('data-kind') == 'warning')
                    q.locator('#err-dlg .ob-next').click()
                q.wait_for_function("!document.querySelector('#import-file').disabled")
                q.reload()
                ready(q)
                check(q.evaluate("!!findIdeaNode('C')"), 'child missing after reload')
            check(q.evaluate("""() => {
              const roots=rootIdeas(),parent=roots[0];
              return roots.length===1 && parent.id==='P' && parent.collapsed &&
                parent.children.map(n=>n.id).join()==='B,C' &&
                ideaStatus('C')==='pending' && getIdeaMeta('C').tags[0]==='tag' &&
                getIdeaMeta('C').subtasks[0].done && !!addRootIdea('Writable');
            }"""))
            q.reload()
            ready(q)
            check(q.evaluate("rootIdeas().length===2"))
        finally:
            target.close()
    return 'Real file input, repeated period/full ZIP in both orders, isolated profiles, reload and write'


def legacy(page, ctx):
    ready(page)
    result = page.evaluate("""async () => {
      const date='2026-01-02',key=date+'_0';
      const old={days:{[date]:{ideas:['same','same']}},ideaStatus:{[key]:'done'},
        ideaMeta:{[key]:{tags:['label'],other:'keep'}}};
      await safeImportJournal(old);
      if(dayIdeaNodes(date).length!==2||ideaStatus(key)!=='done')throw Error('missing legacy');
      activeDay=date;renderToday();
      document.querySelector('#idea-list [data-edit]').click();
      document.querySelector('#idea-list textarea').value='Edited';
      document.querySelector('#idea-list .save').click();
      await safeImportJournal(old);
      if(dayIdeasForDisplay(date).join()!=='Edited,same'||!findIdeaNode(key).node.updatedAt)
        throw Error('older legacy overwrote edit');
      const mixed={days:{[date]:{ideas:['same','same','third']}},
        ideaTree:{_migrated:true,roots:[{id:key,text:'same',date},{id:'undated',text:'undated'}]}};
      await safeImportJournal(mixed);
      await safeImportJournal(mixed);
      if(dayIdeasForDisplay(date).join()!=='Edited,same,third'||getIdeaMeta(key).other!=='keep')
        throw Error('mixed migration');
      const before=JSON.stringify(S);
      dayIdeaNodes(date);allIdeasFlat();renderIdeaBank(document.createElement('div'));
      openIdeaDetail('undated');closeIdeaDetail();
      return before===JSON.stringify(S)&&!S.days[date].ideas&&Object.keys(S.ideaMeta).length===1;
    }""")
    check(result)
    page.reload()
    ready(page)
    check(page.evaluate("rootIdeas().length===4&&dayIdeasForDisplay('2026-01-02')[0]==='Edited'"))
    return 'Legacy arrays, duplicate labels, undated and mixed records, edit then reimport, read-only rendering'


def revisions(page, ctx):
    ready(page)
    return page.evaluate("""async () => {
      const root=addRootIdea('First'),id=root.id;
      if(!root.createdAt||root.createdAt!==root.updatedAt)throw Error('creation time');
      const old=structuredClone(await buildFullExportObj());
      const child=addChildIdea(id,'Child');
      const initial=root.updatedAt;
      toggleIdeaCollapsed(id);
      if(root.updatedAt!==initial)throw Error('collapse revised contents');
      const q=selector=>document.querySelector(selector);
      const tick=action=>{
        const before=findIdeaNode(id).node.updatedAt;
        action();
        if(findIdeaNode(id).node.updatedAt<=before)throw Error('missing revision: '+action);
      };
      tick(()=>setIdeaStatus(id,'done'));
      openIdeaDetail(id);
      q('#idea-new-tag-input').value='work';
      tick(()=>q('#idea-add-tag-btn').click());
      q('#idea-new-subtask-input').value='Print';
      tick(()=>q('#idea-add-subtask-btn').click());
      tick(()=>q('[data-sti]').click());
      q('#idea-detail-text-view').click();
      q('#idea-edit-textarea').value='Latest';
      tick(()=>q('#idea-edit-save-btn').click());
      closeIdeaDetail();
      const newer=structuredClone(await buildFullExportObj());
      await safeImportJournal(old);
      if(ideaStatus(id)!=='done'||!getIdeaMeta(id).subtasks[0].done||
        !findIdeaNode(child.id)||findIdeaNode(id).node.text!=='Latest')throw Error('lost local changes');
      const incoming=newer.ideaTree.roots[0];
      incoming.text='Archive version';
      incoming.updatedAt+=1000;
      delete newer.ideaStatus[id];delete newer.ideaMeta[id];
      setIdeaStatus(child.id,'pending');
      addChildIdea(id,'Local only');
      await safeImportJournal(newer);
      const merged=findIdeaNode(id).node;
      if(merged.text!==incoming.text||ideaStatus(id)!=='active'||getIdeaMeta(id).tags.length||
        merged.children.length!==2||ideaStatus(child.id)!=='pending')throw Error('node versions mixed');
      incoming.text='Tie';
      await safeImportJournal(newer);
      if(findIdeaNode(id).node.text!=='Archive version')throw Error('tie overwrote local');
      return 'UI and metadata edits, newer local and archive, equal times, independent child versions';
    }""")


def deletion(page, ctx):
    ready(page)
    return page.evaluate("""async () => {
      const root=addRootIdea('Parent'),child=addChildIdea(root.id,'Child');
      changeIdeaMeta(child.id,m=>m.tags.push('deleted-tag'));
      const before=structuredClone(await buildFullExportObj());
      deleteIdeaById(root.id);
      const removed=structuredClone(await buildFullExportObj());
      const other=addDaysKey(TODAY,-1);
      const period=await buildPeriodExportObj(other,other);
      if(JSON.stringify(removed).includes('deleted-tag')||Object.keys(period.ideaDeletions).length||
        Object.keys(removed.ideaDeletions).length!==2)throw Error('unbounded deletion data');
      await safeImportJournal(before);
      if(rootIdeas().length)throw Error('old backup resurrected deleted branch');
      S.ideaDeletions={};markNow();
      await safeImportJournal(before);
      const extra=addChildIdea(root.id,'New local child');
      await safeImportJournal(removed);
      if(rootIdeas().length!==1||rootIdeas()[0].id!==extra.id||findIdeaNode(child.id))
        throw Error('deletion affected unrelated child');
      const revived=before.ideaTree.roots[0];
      revived.updatedAt=removed.ideaDeletions[root.id].deletedAt+100;
      await safeImportJournal(before);
      if(!findIdeaNode(root.id)||findIdeaNode(child.id))throw Error('newer edit not restored independently');
      return 'Both deletion directions, period boundaries, metadata cleanup and surviving children';
    }""")


def invalid(page, ctx):
    ready(page)
    return page.evaluate("""async () => {
      const date='2026-01-01',base={id:'a',text:'A',date};
      const root=addRootIdea('Keep');
      const child=addChildIdea(root.id,'Keep child');
      const before=localStorage.getItem(SK),state=JSON.stringify(S);
      async function reject(update){
        let failed=false;
        try{await safeImportJournal({days:{[date]:{summary:'bad'}},ideaTree:{roots:[base]},...update});}
        catch{failed=true;}
        if(!failed||localStorage.getItem(SK)!==before||JSON.stringify(S)!==state)
          throw Error('invalid import changed state: '+JSON.stringify(update));
      }
      for(const change of [{date:'2026-02-30'},{id:''},{text:42},{children:{}},{collapsed:'false'},
        {createdAt:10,updatedAt:5},{children:[base]}])
        await reject({ideaTree:{roots:[{...base,...change}]}});
      await reject({ideaMeta:{a:{tags:'bad'}}});
      await reject({ideaMeta:{a:{subtasks:[{text:'bad',done:'yes'}]}}});
      await reject({ideaStatus:{a:'unknown'}});
      await reject({ideaDeletions:{a:{deletedAt:1}}});
      await reject({_periodExport:true,_periodFrom:'2026-03-01',_periodTo:'2026-03-31'});
      await reject({ideaTree:{roots:[{...base,children:[child]}]}});
      await reject({ideaTree:{roots:[{...child,children:[{...root,children:[]}]}]}});
      const valid=addRootIdea('Valid');
      const saved=localStorage.getItem(SK);
      const original=Storage.prototype.setItem;
      Storage.prototype.setItem=function(k,v){
        if(k===SK)throw new DOMException('full','QuotaExceededError');
        return original.call(this,k,v);
      };
      let rejected=false;
      try{await safeImportJournal({days:{[date]:{ideas:['fail']}}});}
      catch{rejected=true;}finally{Storage.prototype.setItem=original;}
      if(!rejected||localStorage.getItem(SK)!==saved||!findIdeaNode(valid.id)||dayIdeaNodes(date).length)
        throw Error('failed import persisted changes');
      return 'Malformed records, ambiguous parents, cycle, quota failure and rollback';
    }""")


def confirmation(page, ctx):
    ready(page)
    idea = page.evaluate("addRootIdea('Keep until confirmed')")
    archive = {'days': {}, 'ideaDeletions': {
        idea['id']: {'date': idea['date'], 'deletedAt': idea['updatedAt'] + 100}
    }}
    file = {'name': 'deletion.json', 'mimeType': 'application/json',
            'buffer': json.dumps(archive).encode()}
    upload = page.locator('#import-file')
    dialog = page.locator('#err-dlg')
    before = page.evaluate('localStorage.getItem(SK)')
    upload.set_input_files(file)
    dialog.wait_for()
    check('Видалити 1' in dialog.inner_text())
    dialog.get_by_role('button', name='Скасувати', exact=True).click()
    page.wait_for_function("!document.querySelector('#import-file').disabled")
    check(page.evaluate('localStorage.getItem(SK)') == before)
    page.evaluate("S.settings.lang='en'")
    upload.set_input_files(file)
    dialog.wait_for()
    check('Delete 1' in dialog.inner_text())
    dialog.locator('.ob-next').click()
    page.wait_for_function("!document.querySelector('#import-file').disabled")
    page.reload()
    ready(page)
    check(page.evaluate("!rootIdeas().length&&Object.keys(S.ideaDeletions).length===1"))
    return 'Idea-only import asks for confirmation in both languages, cancellation keeps local data'


def depth(page, ctx):
    ready(page)
    page.evaluate("""() => {
      // Existing archive fixture. UI creation now stops at one sub-idea level.
      let node=addRootIdea('Root');
      for(let i=1;i<=100;i++){const child=createIdea('Depth '+i,node.date);node.children.push(child);node=child;}
      if(!markNow()||addChildIdea(node.id,'Too deep'))throw Error('legacy compatibility mismatch');
      const invalid=structuredClone(S);let end=invalid.ideaTree.roots[0];
      while(end.children.length)end=end.children[0];end.children.push(createIdea('101',end.date));
      let rejected=false;try{validateJournal(invalid)}catch{rejected=true}
      if(!rejected)throw Error('archive safety depth removed');
    }""")
    page.reload()
    ready(page)
    check(page.evaluate('allIdeasFlat().length===101'))
    page.evaluate("""() => {
      const raw=JSON.parse(localStorage.getItem(SK));
      raw.ideaTree.roots.push(raw.ideaTree.roots[0].children[0]);
      localStorage.setItem(SK,JSON.stringify(raw));
    }""")
    page.reload()
    ready(page)
    check(page.evaluate("rootIdeas().length===1&&allIdeasFlat().length===101&&!!addRootIdea('Writable')"))
    return 'Depth limit survives reload, exact 77.6 lifted root duplicate recovers'


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in (archives, legacy, revisions, deletion, invalid, confirmation, depth):
        run('ideas_' + case.__name__, ['78.0 A'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status'] != 'PASS' or r['pageErrors'] for r in results))
