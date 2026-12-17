from pathlib import Path
src=Path(__file__).with_name('roundtrip.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())
def dateonly(p,c):
 ready(p)
 key=ev(p,"addDaysKey(TODAY,-5)")
 file={'days':{},'ideaTree':{'roots':[{'date':key,'id':'TreeOnly','text':'Ціль для відпустки','children':[]}]},'ideaMeta':{'TreeOnly':{'tags':['Travel'], 'subtasks':[{'text':'Check','done':True}]}}}
 p.locator('#import-file').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(file).encode()})
 p.wait_for_function("!document.querySelector('#import-file').disabled && !!findIdeaNode('TreeOnly')")
 p.reload();ready(p)
 print('date only',key,ev(p,"""async k=>{
 const period=await buildPeriodExportObj(k,k);return {active:hasRealContent(k),dayData:!!S.days[k],dates:journalDates(S),periodRoots:period.ideaTree.roots.length,periodDays:Object.keys(period.days).length}
 }""",key))
 p.locator('[data-page=settings]').click();p.locator('#export-grp .exp-ch').click()
 p.locator('#export-period-from').fill(key);p.locator('#export-period-to').fill(key)
 p.locator('#export-period-btn').click();p.wait_for_function("!document.querySelector('#export-period-btn').disabled")
 print('period UI error',p.locator('#export-period-error').inner_text())
 p.locator('#export-period-btn').scroll_into_view_if_needed();p.wait_for_timeout(250)
 p.screenshot(path=str(OUT/'period-error.png'))
 with p.expect_download(timeout=9000) as d:p.locator('#export-btn').click()
 import zipfile
 with zipfile.ZipFile(d.value.path()) as z:
  obj=json.loads(z.read(next(n for n in z.namelist() if n.endswith('json'))))
  check(obj['ideaTree']['roots'][0]['id']=='TreeOnly' and obj['ideaMeta']['TreeOnly']['subtasks'][0]['done'])
 print('full UI export',d.value.suggested_filename,'tree present')
 return 'Recorded period error separately. Full download contains tree, metadata and step.'
def cross_date(p,c):
 ready(p)
 ev(p,"""async()=>{
 const outside=addDaysKey(TODAY,-3);
 day().summary='Some text';
 await seed([node('r',[node('UNIQUE_CHILD',[],TODAY)],outside)],{},{UNIQUE_CHILD:{tags:['HIDDEN_TAG'],subtasks:[{text:'PRIVATE_STEP',done:true}]}});renderToday();
 }""")
 def ai(q):
  out=ev(q,"""async()=>{
   setAiEnabled(true);window.sent=[];callGemini=async prompt=>{sent.push(prompt);return 'ACCEPTED'};
   renderToday();tap('#ai-day-btn');
   await new Promise(r=>setTimeout(r,200));
   return {calls:sent.length,parent:findIdeaNode('UNIQUE_CHILD').parentId,childIncluded:!!sent[0]?.includes('UNIQUE_CHILD'),metaIncluded:/HIDDEN_TAG|PRIVATE_STEP/.test(sent[0]),today:dayIdeasForDisplay(TODAY)};
  }""")
  return out
 print('before period export',ai(p))
 b=ev(p,"""async()=>{
 const obj=await buildPeriodExportObj(TODAY,TODAY);
 const {zipBlob}=await buildCombinedZip(obj,'journal.json');return Array.from(new Uint8Array(await zipBlob.arrayBuffer()));
 }""")
 t,q=clean()
 try:
  upload(q,b)
  print('after period restore',ai(q))
  upload(q,pack(p))
  print('after full restore',ai(q))
 finally:t.close()
 return 'Local stub only, before and after imported root promotion'
def series(p,c):
 ready(p)
 stats=ev(p,"""()=>{S.days={};S.ideaTree.roots=Array.from({length:400},(_,i)=>node('d'+i,[],addDaysKey(TODAY,-i)));return [calcStreakStats(),journalDayStats(S)]}""")
 print('400 daily ideas',stats)
 return 'Observed streak versus calendar activity'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 errors=[]
 for fn in [dateonly,cross_date,series]:run(fn.__name__,['Observations'],fn)
 print('extra errors',errors)
 browser.close()
server.shutdown()
