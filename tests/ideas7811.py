"""78.1.1 — two editors for the same idea. Synthetic journals only."""
from pathlib import Path

src = Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')], globals())


def ready(p):
    p.wait_for_function('_writeReady')
    p.evaluate("""() => {
      window.q=s=>document.querySelector(s);
      window.tap=s=>q(s).click();
      window.stored=()=>JSON.parse(localStorage.getItem(SK)).ideaTree.roots.map(n=>n.text);
    }""")


def via_bank(p, draft=None):
    ready(p)
    p.locator('#idea-in').fill('Стара назва')
    p.locator('#idea-add').click()
    p.locator('#idea-list [data-edit]').click()
    if draft:
        p.locator('#idea-list textarea').fill(draft)
    p.locator('.ni[data-page=dash]').click()
    p.wait_for_selector('#ibank-dash-card')
    if p.locator('#ibank-dash-card.mood-collapsed').count():
        p.locator('.ibank-dash-head').click()
    p.locator('#ibank-filter-toggle').click()
    p.locator('#ibank-inner [data-ip=all]').click()
    p.locator('#ibank-filter-toggle').click()
    p.locator('.ibank-body[data-open]').click()
    p.locator('#idea-detail-text-view').click()
    p.locator('#idea-edit-textarea').fill('Нова назва')
    p.locator('#idea-edit-save-btn').click()
    p.locator('#idea-detail-close').click()
    p.locator('.ni[data-page=today]').click()
    check(p.evaluate("stored()[0]==='Нова назва'"))


def untouched(p, ctx):
    via_bank(p)
    check(not p.locator('#idea-list textarea').count())
    check(p.locator('#idea-list .etxt').inner_text() == 'Нова назва')
    p.reload()
    ready(p)
    check(p.evaluate("stored()[0]==='Нова назва'"))
    return 'Untouched Today editor closes, bank edit survives reload'


def choose_draft(p, ctx):
    via_bank(p, 'Своя <b>чернетка</b>')
    editor = p.locator('#idea-list textarea')
    editor.press('Enter')
    dialog = p.locator('#err-dlg')
    check('Який текст залишити?' in dialog.inner_text())
    check('Нова назва' in dialog.inner_text() and '<b>чернетка</b>' in dialog.inner_text())
    check(not dialog.locator('b').count())
    dialog.locator('.ob-x').click()
    check(editor.input_value() == 'Своя <b>чернетка</b>' and p.evaluate("stored()[0]==='Нова назва'"))
    p.locator('#idea-list .save').click()
    dialog.get_by_role('button', name='Зберегти чернетку', exact=True).click()
    p.wait_for_function("!q('#idea-list textarea')")
    p.reload()
    ready(p)
    check(p.evaluate("stored()[0]==='Своя <b>чернетка</b>'"))
    return 'Enter and check mark, escaped text, dismiss, choose draft, reload'


def seed(p):
    ready(p)
    p.evaluate("""() => {
      window.id=addRootIdea('base').id;
      tap('#idea-list [data-edit]');
      q('#idea-list textarea').value='draft';
      editIdeaText(id,'saved');
      tap('#idea-list .save');
    }""")
    p.wait_for_selector('#err-dlg[data-kind=idea-conflict]')


def choose_saved(p, ctx):
    p.set_viewport_size({'width': 320, 'height': 568})
    ready(p)
    p.evaluate("""() => {
      S.settings.lang='en';
      const first=addRootIdea('same'),second=addRootIdea('same');
      for(const row of document.querySelectorAll('#idea-list li')){
        row.querySelector('[data-edit]').click();
        row.querySelector('textarea').value='draft '+row.dataset.ideaId;
      }
      window.otherDraft=q('#idea-list textarea').value;
      editIdeaText(second.id,'x'.repeat(650));
      q('#idea-list li:last-child .save').click();
    }""")
    dialog = p.locator('#err-dlg')
    check('Which text do you want to keep?' in dialog.inner_text())
    check(dialog.evaluate("""el=>Array.from(el.querySelectorAll('.ob-foot button')).every(b=>{
      const r=b.getBoundingClientRect();
      return r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight;
    })"""))
    dialog.get_by_role('button', name='Keep saved text').click()
    check(p.evaluate("""stored()[0]==='same'&&stored()[1]==='x'.repeat(650)&&
        q('#idea-list textarea').value===otherDraft&&!q('#idea-list li:last-child textarea')"""))
    return 'EN dialog at 320px, duplicate names, long saved title, unrelated draft preserved'


def stale_choice(p, ctx):
    seed(p)
    p.evaluate("editIdeaText(id,'third');tap('#err-dlg .ob-next')")
    check(p.evaluate("stored()[0]==='third'&&q('#idea-list textarea').value==='draft'"))
    p.evaluate("tap('#idea-list .save')")
    check('third' in p.locator('#err-dlg').inner_text())
    p.evaluate("deleteIdeaById(id);tap('#err-dlg .ob-next')")
    check(p.evaluate("!stored().length&&!q('#idea-list textarea')"))
    return 'Another change or deletion during confirmation invalidates the choice'


def retry(p, ctx):
    seed(p)
    p.evaluate("""async () => {
      const original=Storage.prototype.setItem;
      Storage.prototype.setItem=function(k,v){
        if(k===SK)throw new DOMException('full','QuotaExceededError');
        return original.call(this,k,v);
      };
      try{tap('#err-dlg .ob-next');await Promise.resolve()}finally{Storage.prototype.setItem=original}
    }""")
    p.locator('#err-dlg .ob-next').click()
    check(p.evaluate("""stored()[0]==='saved'&&findIdeaNode(id).node.text==='saved'&&
        q('#idea-list textarea').value==='draft'"""))
    p.locator('#idea-list .save').click()
    p.locator('#err-dlg .ob-next').click()
    check(p.evaluate("stored().join()==='draft'&&!q('#idea-list textarea')"))
    return 'Quota failure rolls back only the attempted overwrite, retry succeeds'


def no_conflict(p, ctx):
    ready(p)
    check(p.evaluate("""() => {
      const id=addRootIdea('base').id;
      tap('#idea-list [data-edit]');q('#idea-list textarea').value='mine';
      setIdeaStatus(id,'pending');
      changeIdeaMeta(id,m=>m.tags.push('keep'));
      tap('#idea-list .save');
      if(q('#err-dlg')||stored()[0]!=='mine'||ideaStatus(id)!=='pending'||getIdeaMeta(id).tags[0]!=='keep')return false;
      tap('#idea-list [data-edit]');q('#idea-list textarea').value='equal';
      editIdeaText(id,'equal');
      if(q('#idea-list textarea')||q('#err-dlg')||stored()[0]!=='equal')return false;
      editIdeaText(id,'a\\nb');
      tap('#idea-list [data-edit]');tap('#idea-list .save');
      return stored()[0]==='a\\nb';
    }"""))
    return 'Metadata-only changes, identical edits and no-op on a multiline title'


def bank_conflict(p, ctx):
    ready(p)
    p.evaluate("""() => {
      window.id=addRootIdea('initial').id;
      openIdeaDetail(id);tap('#idea-detail-text-view');
      q('#idea-edit-textarea').value='bank draft';
      editIdeaText(id,'newer');
      q('#idea-new-tag-input').value='tag';
      tap('#idea-add-tag-btn');tap('#idea-edit-save-btn');
    }""")
    check('newer' in p.locator('#err-dlg').inner_text())
    p.locator('#err-dlg .ob-x').click()
    check(p.evaluate("ideaDetailId===id&&q('#idea-edit-textarea').value==='bank draft'"))
    p.locator('#idea-edit-save-btn').click()
    p.locator('#err-dlg .ob-skip').click()
    check(p.evaluate("ideaDetailId===id&&q('#idea-detail-text-view').textContent.includes('newer')"))
    check(p.evaluate("stored()[0]==='newer'&&getIdeaMeta(id).tags[0]==='tag'&&!q('#idea-edit-textarea')"))
    return 'Detail editor retains its original baseline across metadata refreshes'


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in (untouched, choose_draft, choose_saved, stale_choice, retry, no_conflict, bank_conflict):
        run('ideas_' + case.__name__, ['78.1.1'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status'] != 'PASS' or r['pageErrors'] for r in results))
