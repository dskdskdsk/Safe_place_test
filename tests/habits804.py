"""Habit settings with an empty list and keyboard controls. Run with optional --webkit."""
from pathlib import Path
from playwright.sync_api import expect

source=Path(__file__).with_name('habits800.py').read_text()
exec(source[:source.index('def create(p):')],globals())


def settings(p):
    p.locator('[data-page=settings]').press('Enter')
    header=p.locator('#habit-settings-grp .sh-ch')
    toggle=header.locator('.sh-coll-btn')
    body=p.locator('#habit-settings-body')
    add=header.locator('#habit-add-btn')
    expect(toggle).to_be_hidden()
    expect(body).to_be_hidden()
    prior=p.evaluate('S.shCollapsed')
    header.locator('.clabel').tap()
    check(p.evaluate('S.shCollapsed')==prior,'empty header should not toggle or save')
    add.press('Enter')
    expect(p.get_by_role('textbox',name='Назва звички')).to_be_focused()
    p.get_by_role('switch',name='З ціллю на тиждень').press('Space')
    expect(p.locator('#habit-freq-wrap')).to_be_hidden()
    p.fill('#habit-name-input','ДовгаНазваДляМаленькогоЕкрана'*3)
    p.click('#habit-save-btn')
    expect(toggle).to_be_visible()
    expect(toggle).to_have_attribute('aria-expanded','false')
    expect(add).to_be_focused()
    toggle.press('Enter')
    expect(toggle).to_have_attribute('aria-expanded','true')
    expect(body).not_to_have_attribute('inert','')
    p.reload()
    ready(p)
    p.locator('[data-page=settings]').press('Enter')
    expect(toggle).to_have_attribute('aria-expanded','true')
    edit=body.locator('[data-edit]')
    edit.press('Enter')
    p.fill('#habit-name-input','Тестове хобі')
    p.click('#habit-save-btn')
    expect(edit).to_be_focused()
    body.locator('[data-archive]').tap()
    expect(toggle).to_be_visible()
    body.locator('summary').tap()
    body.locator('[data-del]').tap()
    p.locator('#err-dlg .ob-next').click()
    expect(toggle).to_be_hidden()
    expect(body).to_be_hidden()
    expect(add).to_be_visible()
    check(p.evaluate('S.shCollapsed===false'),'preserve saved expanded preference')
    p.reload()
    ready(p)
    p.locator('[data-page=settings]').press('Enter')
    expect(toggle).to_be_hidden()
    expect(add).to_be_visible()


def restore_and_wipe(p):
    p.locator('[data-page=settings]').press('Enter')
    toggle=p.locator('#habit-settings-grp .sh-coll-btn')
    js(p, """
    await safeImportJournal({days:{},habitLog:{[key('orphan')]:1}});
    refreshHabitViews({reset:true});
    assert(q('#habit-settings-body').hidden&&!q('#habit-settings-notice').hidden,'visible warning without empty toggle');
    await safeImportJournal({days:{},habits:[{id:'a',name:'Archived',freq:7,archived:true}]});
    refreshHabitViews({reset:true});
    assert(!q('#habit-settings-body').hidden&&q('#habit-settings-list details'),'archive accessible');
    """)
    expect(toggle).to_have_attribute('aria-expanded','false')
    toggle.press('Space')
    expect(toggle).to_have_attribute('aria-expanded','true')
    js(p, """
    const backup=await wipeAllData({undoable:true});
    renderAfterWipe();
    assert(q('.sh-coll-btn').hidden&&q('#habit-settings-notice').hidden,'wipe');
    await undoWipe(backup);renderAfterWipe();
    assert(!q('.sh-coll-btn').hidden&&q('.sh-coll-btn').getAttribute('aria-expanded')==='true','undo');
    """)


def keyboard_and_widths(p):
    js(p, """
    S.settings.lang='en';
    await safeImportJournal({days:{},habits:[{
      id:'a',name:'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.repeat(3),freq:7
    }]});
    renderHabitsToday();
    """)
    heading=p.locator('#habits-card .habits-ch')
    heading.press('Enter')
    row=p.locator('#habit-list-today').get_by_role('checkbox')
    row.press('Space')
    expect(row).to_have_attribute('aria-checked','true')
    expect(row).to_be_focused()
    row.press('Enter')
    expect(row).to_have_attribute('aria-checked','false')
    expect(row).to_be_focused()
    p.locator('[data-page=dash]').press('Enter')
    heading=p.locator('#habit-dash-card .mood-ch')
    heading.press('Enter')
    expect(heading).to_have_attribute('aria-expanded','true')
    card=p.locator('#habit-dash-card')
    for lang in ['uk','en']:
        p.evaluate("""lang=>{S.settings.lang=lang;applyTheme(lang==='en');renderHabitDash(document.querySelector('#habit-dash-inner'))}""",lang)
        for width in [320,375,390,430]:
            p.set_viewport_size({'width':width,'height':844})
            js(p, """
            for(const selector of ['#habit-dash-card','.habit-dash-tabs','.habit-week-row']){
              const element=q(selector);assert(element.scrollWidth<=element.clientWidth+1,selector+' overflow');
            }
            assert(q('.habit-week-row').querySelectorAll('.hwdot').length===7,'seven aligned dots');
            """)
    month=card.get_by_role('button',name='Month',exact=True)
    month.press('Space')
    expect(month).to_have_attribute('aria-pressed','true')
    expect(month).to_be_focused()
    previous=card.get_by_role('button',name='Previous month')
    previous.press('Enter')
    expect(previous).to_be_focused()
    card.get_by_role('button',name='Next month').press('Enter')
    expect(previous).to_be_focused()


cases=[settings,restore_and_wipe,keyboard_and_widths]
runner=Path(__file__).with_name('habits802.py').read_text()
runner=runner[runner.index('with sync_playwright() as pw:'):]
exec(runner.replace('p.clock.install(time=', 'p.clock.set_fixed_time('),globals())
