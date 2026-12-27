"""Local emotion search, matching frequencies and AI source dependencies."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def local_search(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      addManualEmotionComment('good','First unrelated comment');
      addManualEmotionComment('bad','x '.repeat(120)+'<b>Прогулянка</b> #прогулянка '+ 'z '.repeat(120));
      addManualEmotionComment('ok','Another unrelated comment');
      addDayEvent('Existing #робота');
    }""")
    p.locator('[data-page="notes"]').click()
    p.locator('#notes-search-btn').click()
    field = p.locator('#notes-search-input')
    field.fill('ПРОГУЛЯНКА')
    excerpt = p.locator('.notes-emotion-match')
    check(excerpt.count() == 1)
    text = excerpt.inner_text()
    check('<b>Прогулянка</b>' in text and len(text) <= 147 and excerpt.locator('b').count() == 0, text)
    check(ev(p, """()=>{
      const item=document.querySelector('.notes-emotion-chip-match');
      return item.querySelector('.nebadge').textContent===emotionLabel('bad') &&
        !document.querySelector('.nday-compact-body').textContent.includes('First unrelated comment');
    }"""), 'Result linked to the wrong emotion')
    field.fill('#прогулянка')
    check(p.locator('.nday-compact').count() == 0, 'Emotion comment entered the tag index')
    field.fill('#робота')
    check(p.locator('.nday-compact').count() == 1 and excerpt.count() == 0)
    field.fill('')
    check(excerpt.count() == 0)
    return 'Search result shows one escaped excerpt under its emotion; tag search and ordinary list retain their layout'


def mood_and_ties(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """()=>{
      const date=TODAY,prior=addDaysKey(date,-1),future=addDaysKey(date,1);
      for(const key of [date,prior]){
        const d=day(key);
        d.status='home';
        d.emotions=[{id:'bad',isManual:true},{id:'good',isManual:true}];
      }
      addEntryEmotion(addSummaryEntry('A',date).id,'good','Comment',date);
      addEntryEmotion(addSummaryEntry('B',date).id,'good','Comment',date);
      day(date).dayRatings=[10];
      day(future).emotions=[{id:'great',isManual:true}];
      day(future).dayRatings=[1];
      markNow();
      for(const lang of ['uk','en']){
        S.settings.lang=lang;applyI18n();
        moodPeriod='week';
        const week=document.createElement('div');buildMoodChart(week);
        const distribution=week.querySelector('.mood-summary-grid')?.textContent;
        if(!distribution.includes(lang==='en'?'9–10 points · 1 day':'9–10 балів · 1 день')||
          distribution.includes(emotionLabel('great'))||distribution.includes('1–2'))throw Error('Mislabelled distribution');
        moodPeriod='all';
        const all=document.createElement('div');buildMoodChart(all);
        const head=all.querySelector('[data-mood-leaders]').textContent;
        const cards=all.querySelector('.mood-story').textContent;
        const timeline=buildTimeline(null);
        for(const id of ['bad','good'])if(![head,cards,timeline].every(str=>str.includes(emotionLabel(id))))throw Error('Tie disagreement '+lang);
        const stats=buildPeriodStats(prior,date,'short').topEmotions;
        if(!stats.includes(emotionLabel('bad')+'(2)')||!stats.includes(emotionLabel('good')+'(2)'))throw Error('Posts inflated frequency');
      }
      const profile=readInsightPeriod(S,prior,future,date);
      if(profile.emotions.dayCount!==2||profile.emotions.frequencies.some(e=>e.count!==2))throw Error('Future or duplicate day counted');
      return 'UA and EN share numeric rating bands and tied leaders between cards, all-time view, timeline and AI statistics';
    }""")


def read_only_memory(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """()=>{
      const anchor='2025-08-14';
      const pasts=['month','year'].map(kind=>getExactMemoryDate(anchor,kind));
      for(const date of pasts){
        addManualEmotionComment('good','<b>Calm 🌿</b>',date);
        const entry=addSummaryEntry('Early entry',date);
        addEntryEmotion(entry.id,'bad','Frustrated',date);
      }
      const before=JSON.stringify(S);
      const views=getMemoryTargets(S,anchor);
      if(views.length!==2)throw Error('Lost memory dates');
      for(const {dateKey} of views){
        const wrap=document.createElement('div');wrap.innerHTML=renderMemoryDay(readMemoryDay(S,dateKey));
        const groups=Array.from(wrap.querySelectorAll('.memory-emotion-group'));
        for(const [id,text] of [['good','<b>Calm 🌿</b>'],['bad','Frustrated']]){
          const group=groups.find(g=>g.querySelector('.echip').textContent===emotionLabel(id));
          if(!group||group.querySelector('.emotion-from-entry-text').textContent!==text||group.querySelector('b'))throw Error('Comment not grouped or escaped');
        }
        if(wrap.querySelector('textarea,.emotion-from-entry-edit,.emotion-from-entry-del')||
          !wrap.querySelector('.memory-emotion-tag')?.textContent.includes(emotionLabel('bad')))throw Error('Read only or linked badge regression');
      }
      if(JSON.stringify(S)!==before)throw Error('Memory mutated journal');
      return 'Month and year memories group escaped comments by emotion, preserve post badges and do not write';
    }""")


def ai_selective(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const dates=['2025-01-12','2025-10-12'];
      const [changed,independent]=dates;
      setAiEnabled(true);
      const used='ce_'+crypto.randomUUID(),unused='ce_'+crypto.randomUUID();
      S.customEmotions=[{id:used,label:'Excitement',level:'pos'},{id:unused,label:'Calm',level:'neu'}];markNow();
      const post=addSummaryEntry('Public text',changed);
      const secret=addSummaryEntry('Private text',changed);
      addEntryEmotion(post.id,used,'ORIGINAL_NOTE',changed);
      addEntryEmotion(secret.id,used,'PRIVATE_NOTE',changed);
      toggleSummaryEntryDigest(secret.id,changed);
      addSummaryEntry('Independent',independent);
      day(independent).digest='INDEPENDENT_DIGEST';
      day(changed).digest='ORIGINAL_NOTE';
      S.rollups={'2025-01':'JANUARY','2025-02':'FEBRUARY','2025-10':'OCTOBER'};
      S.aiRollupDependencies={'2025-01':['2025-01'],'2025-02':['2025-02','2025-01'],'2025-10':['2025-10']};
      markNow();
      const revision=S.aiSourceRevision;
      setCustomEmotionArchived(unused,true);renameCustomEmotion(unused,'New unused name');
      setCustomEmotionArchived(used,true);
      updateEntryEmotionComment(secret.id,used,'PRIVATE_EDIT',changed);
      if(S.aiSourceRevision!==revision||Object.keys(S.rollups).length!==3||day(changed).digest!=='ORIGINAL_NOTE')throw Error('Non-source edit invalidated AI data');
      activeDay=independent;renderToday();
      const guard=aiRequestGuard(independent);
      updateEntryEmotionComment(post.id,used,'PUBLIC_EDIT',changed);
      guard();
      if(day(changed).digest||day(independent).digest!=='INDEPENDENT_DIGEST'||S.rollups['2025-01']||
        S.rollups['2025-02']||S.rollups['2025-10']!=='OCTOBER'||S.aiLegacyHistory.days[changed]!=='ORIGINAL_NOTE')throw Error('Dependency or history lost');
      const prompt=buildDigestPrompt(day(changed),changed).prompt;
      if(!prompt.includes('PUBLIC_EDIT')||prompt.includes('PRIVATE_EDIT')||prompt.includes('ORIGINAL_NOTE'))throw Error('AI input privacy or stale history');
      day(changed).digest='PUBLIC_EDIT';markNow();
      removeEntryEmotionComment(post.id,used,changed);
      const exported=await buildFullExportObj();
      if(exported.days[changed].digest||exported.aiLegacyHistory.days[changed]!=='PUBLIC_EDIT'||
        JSON.stringify(readAiEmotions(day(changed))).includes('PUBLIC_EDIT'))throw Error('Deleted comment returned to active data');
      return 'Unused rename, archived names and private edits keep digests; eligible edits update known dependent periods; history stays local';
    }""")


def pending_digest(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      setAiEnabled(true);
      const date=TODAY,other=addDaysKey(date,-1);
      const post=addSummaryEntry('Allowed',date);
      addEntryEmotion(post.id,'good','ORIGINAL',date);
      const otherPost=addSummaryEntry('Other',other);
      addEntryEmotion(otherPost.id,'bad','OTHER',other);
      renderToday();
      let finish;
      callGemini=()=>new Promise(resolve=>{finish=resolve;});
      const digest=()=>document.querySelector('#digest-btn');
      digest().click();
      updateEntryEmotionComment(otherPost.id,'bad','UNRELATED_CHANGE',other);
      finish('[1] PROCESSED_VALID');
      await new Promise(resolve=>setTimeout(resolve,100));
      if(!day(date).digest?.includes('PROCESSED_VALID'))throw Error('Unrelated edit cancelled the digest');
      digest().click();
      updateEntryEmotionComment(post.id,'good','CHANGED',date);
      finish('[1] STALE_HEAD');
      await new Promise(resolve=>setTimeout(resolve,100));
      if(day(date).digest||JSON.stringify(readAiEmotions(day(date))).includes('STALE_HEAD'))throw Error('Pending digest saved obsolete text');
      return 'Only a source change for the requested date discards the response';
    }""")


with sync_playwright() as pw:
    if '--webkit' in sys.argv:
        class WebKitProfiles:
            def new_context(self, **args):
                return pw.webkit.launch_persistent_context(
                    '', executable_path=pw.webkit.executable_path, headless=False, **args
                )

            def close(self):
                pass

        browser = WebKitProfiles()
    else:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in [local_search, mood_and_ties, read_only_memory, ai_selective, pending_digest]:
        run(case.__name__, ['79.3'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
