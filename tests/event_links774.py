"""Day events in records, tags, memories and distinct AI dependencies."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{setAiEnabled(true);addSummaryEntry('PUBLIC #робота');addDayEvent('Event #work #сім’я');renderToday();window.eventId=day().events[0].id}")

def tags(p,c):
 setup(p)
 r=ev(p,"""()=>{
 const before=JSON.stringify(S),freq=getTagFrequency();
 searchQuery='#work';renderNotesList();const work=document.querySelectorAll('#notes-content .nday-compact').length;
 searchQuery='#сімʼя';renderNotesList();const family=document.querySelectorAll('#notes-content .nday-compact').length;
 activeTag=toCanonicalTag('#family');searchQuery='';renderNotesList();
 return [freq['#work'],freq['#family'],work,family,document.querySelectorAll('#notes-content .nday-compact').length,
 extractTags(readSummaryTagText(day())).includes('#family'),JSON.stringify(S)===before,
 document.querySelectorAll('#event-list .entry-tag-inline').length];
 }""")
 check(r==[1,1,1,1,1,False,True,2],r)
 ev(p,"()=>{updateDayEvent(eventId,'Event #newtopic');renderToday();activeTag=toCanonicalTag('#family');searchQuery='';renderNotesList()}")
 check(ev(p,"activeTag===null&&getTagFrequency()['#family']===undefined&&getTagFrequency()['#newtopic']===1"))
 return 'Canonical UK/EN/apostrophe tags search and filter correctly, one use per day across sources, badges remain scoped to summary'

def statistics(p,c):
 setup(p)
 return ev(p,"""()=>{
 const yesterday=addDaysKey(TODAY,-1),unrated=addDaysKey(TODAY,-2);
 day().dayRatings=[8];day().dayRating=8;
 addSummaryEntry('#work',yesterday);addDayEvent('#робота #work',yesterday);
 day(yesterday).dayRatings=[4];day(yesterday).dayRating=4;
 addDayEvent('#work',unrated);markNow();
 insPeriod='custom';insCustomFrom=unrated;insCustomTo=TODAY;insCustomAll=false;
 const node=document.createElement('div');renderInsTags(node);
 const row=[...node.querySelectorAll('.ins-row')].find(row=>row.querySelector('.ins-label').textContent===toDisplayTag('#work'));
 if(!row||row.querySelector('.ins-bar-val').textContent!=='6.0'||!row.textContent.includes('2 д'))throw Error('wrong rated-day tag aggregation');
 if(getTagFrequency()['#work']!==3)throw Error('unrated day lost in search frequency');
 return 'Tag statistics use two rated days once each with average 6.0, search frequency also includes third unrated day';
 }""")

def records(p,c):
 setup(p)
 r=ev(p,"""()=>{
 updateDayEvent(eventId,'Line one #work\\nLine two '+('x'.repeat(120)),activeDay,'00:00');
 const before=JSON.stringify(S);
 renderNotesList();const notes=document.querySelector('#notes-content').innerHTML;
 openDrawer(TODAY);const drawer=document.querySelector('#day-drawer').innerHTML;
 const memory=renderMemoryDay(readMemoryDay(S,TODAY));
 return [notes.includes('datetime="00:00"'),drawer.includes('datetime="00:00"'),memory.includes('datetime="00:00"'),
 notes.includes('Line two'),drawer.includes('Line two'),memory.includes('Line two'),JSON.stringify(S)===before];
 }""")
 check(all(r),r)
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  check(ev(p,"document.body.scrollWidth<=innerWidth+1"))
 ev(p,"()=>{updateDayEvent(eventId,'<img src=x onerror=alert(1)>',activeDay,'');renderNotesList();openDrawer(TODAY)}")
 check(ev(p,"!document.querySelector('#day-drawer .event-view-text img')&&!document.querySelector('#day-drawer .event-view-time')"))
 return 'List/calendar/memories share midnight and multiline text, no mutation or HTML execution, empty time omitted and long text wraps'

def frequency_export(p,c):
 setup(p)
 return ev(p,"""async()=>{
 const yesterday=addDaysKey(TODAY,-1);
 addSummaryEntry('SECOND #work',yesterday);addDayEvent('REPEAT #робота',yesterday);
 S.customTags=mergeCustomTags(S.customTags,['#eventonly','#outside']);
 updateDayEvent(eventId,'#eventonly #work');addDayEvent('#outside','2025-01-01');
 const frequency=getTagFrequency(),out=await buildPeriodExportObj(TODAY,TODAY);
 if(frequency['#work']!==2||frequency['#eventonly']!==1)throw Error('wrong day frequency');
 if(!out.customTags.some(t=>toCanonicalTag(t)==='#eventonly')||out.customTags.some(t=>toCanonicalTag(t)==='#outside'))throw Error('period tag definitions not scoped');
 const zip=await buildCombinedZip(out,'journal.json'),z=await JSZip.loadAsync(zip.zipBlob);
 await safeImportJournal(JSON.parse(await z.file('journal.json').async('string')),z);
 if(getTagFrequency()['#eventonly']!==1)throw Error('event tag lost on ZIP import');
 return 'Repeats count once per day, second day adds one, period ZIP includes only in-range custom tag definitions';
 }""")

def seed_derived(p):
 setup(p)
 ev(p,"""()=>{
 window.month=TODAY.slice(0,7);window.nextMonth=String(+TODAY.slice(0,4)+1)+'-01';
 day().digest='SAVED_DIGEST';S.rollups={[month]:'SAVED_PANO',[nextMonth]:'INHERITED','2024-01':'UNRELATED'};
 S.aiRollupDependencies={[month]:[month],[nextMonth]:[month,nextMonth],'2024-01':['2024-01']};markNow();
 }""")

def ai_dependencies(p,c):
 seed_derived(p)
 return ev(p,"""()=>{
 const revision=S.aiSourceRevision;
 document.querySelector('#ai-day-result').style.display='block';
 updateDayEvent(eventId,'Updated event #tag',activeDay,'12:34');
 if(day().digest!=='SAVED_DIGEST'||S.rollups[month]!=='SAVED_PANO'||S.rollups[nextMonth]!=='INHERITED')throw Error('event edit removed unrelated derivatives');
 if(S.aiSourceRevision===revision||document.querySelector('#ai-day-result').style.display!=='none')throw Error('day summary stayed current');
 addDayEvent('Another event');deleteDayEvent(eventId);
 if(day().digest!=='SAVED_DIGEST'||S.rollups[month]!=='SAVED_PANO')throw Error('event add/delete removed digest');
 updateSummaryEntry(day().summaryEntries[0].id,'CHANGED SUMMARY');
 if(day().digest||S.rollups[month]||S.rollups[nextMonth]||S.rollups['2024-01']!=='UNRELATED')throw Error('summary invalidation or inheritance broken');
 return 'Event changes preserve active Digest and known panoramas, invalidate day summary, summary changes invalidate digests and inherited panoramas';
 }""")

def ai_new_day(p,c):
 seed_derived(p)
 return ev(p,"""()=>{
 const newDay=month+(TODAY.endsWith('-01')?'-02':'-01');
 addDayEvent('New day only',newDay);
 if(S.rollups[month]||S.rollups[nextMonth]||S.rollups['2024-01']!=='UNRELATED')throw Error('new source-day coverage not invalidated');
 if(day().digest!=='SAVED_DIGEST')throw Error('unrelated digest removed');
 return 'New source day invalidates affected panorama coverage conservatively, other digests and unrelated month survive';
 }""")

def ai_failure_privacy(p,c):
 seed_derived(p)
 return ev(p,"""()=>{
 const disk=localStorage.getItem(SK),old=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 let saved;try{saved=updateDayEvent(eventId,'FAILED')}finally{Storage.prototype.setItem=old}
 if(saved||day().digest!=='SAVED_DIGEST'||S.rollups[month]!=='SAVED_PANO'||localStorage.getItem(SK)!==disk)throw Error('event rollback changed derived data');
 toggleSummaryEntryDigest(day().summaryEntries[0].id);
 if(day().digest||S.rollups[month]||S.rollups[nextMonth]||S.aiLegacyHistory)throw Error('privacy purge failed');
 return 'Failed event save leaves journal and derivatives unchanged, excluding summary still purges dependent content and history';
 }""")

def ai_requests(p,c):
 setup(p)
 ev(p,"""()=>{
 toggleSummaryEntryDigest(day().summaryEntries[0].id);
 for(let i=0;i<6;i++)addDayEvent('EVENT_TOKEN_'+i);
 updateDayEvent(eventId,'EVENT_FIRST',activeDay,'21:47');renderToday();
 localStorage.setItem(GEMINI_KEY_SK,'mock');window.captured=[];
 callGemini=async prompt=>{captured.push(prompt);return 'MOCK_RESULT'};
 document.querySelector('#ai-day-btn').click();
 }""")
 p.wait_for_function("captured.length===1&&!document.querySelector('#ai-day-btn').disabled")
 r=ev(p,"""()=>{
 const prompt=captured[0],digest=JSON.stringify(buildDigestPrompt(day(),TODAY));
 return [prompt.includes('EVENT_FIRST'),prompt.includes('EVENT_TOKEN_0'),prompt.includes('EVENT_TOKEN_5'),
 !prompt.includes('PUBLIC'),!prompt.includes('21:47'),!digest.includes('EVENT_')];
 }""")
 check(all(r),r)
 ev(p,"()=>{window.releaseAI=null;callGemini=()=>new Promise(r=>releaseAI=r);document.querySelector('#ai-day-btn').click()}")
 p.wait_for_function("typeof releaseAI==='function'")
 ev(p,"()=>{updateDayEvent(eventId,'CHANGED DURING REQUEST');releaseAI('STALE_AI_RESULT')}")
 p.wait_for_function("!document.querySelector('#ai-day-btn').disabled")
 check(ev(p,"document.querySelector('#ai-day-result').style.display==='none'&&!document.querySelector('#ai-result-body').textContent.includes('STALE_AI_RESULT')"))
 return 'Day AI receives all saved event texts including hidden page, no excluded summary or added time, Digest excludes events, late response discarded'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('event_tags',tags),('event_tag_statistics',statistics),('event_record_views',records),('event_tag_export',frequency_export),('event_ai_dependencies',ai_dependencies),('event_ai_new_day',ai_new_day),('event_ai_privacy',ai_failure_privacy),('event_ai_requests',ai_requests)]:
  run(name,['77.4'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
