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


def period_bars(p):
    js(p, """
    const longName='ДужеДовгаНазваЩоМаєПереноситися'.repeat(3);
    await safeImportJournal({days:{},habits:[
      {id:'a',name:longName,freq:7},
      {id:'b',name:'Хобі без цілі',freq:3,hasGoal:false},
      {id:'z',name:'Без відміток',freq:1},
      {id:'old',name:'Архів',freq:3,archived:true},
      {id:'empty_archive',name:'Порожній архів',freq:3,archived:true}
    ],habitLog:{
      'a_2023-12-30':1,'a_2024-02-29':1,'a_2024-03-01':1,
      'a_2024-03-31':1,'a_2024-04-01':1,'a_2024-04-02':1,'b_2024-03-31':1,'old_2024-04-01':1
    }});
    """)
    p.locator('[data-page=dash]').press('Enter')
    card=p.locator('#habit-dash-card')
    card.locator('.mood-ch').press('Enter')
    expect(card.locator('.habit-week-row').first.locator('.hwdot')).to_have_count(7)
    expect(card.locator('.habit-bar-track')).to_have_count(0)
    card.locator('[data-hp=month]').press('Enter')
    expect(card.locator('.month-picker-label')).to_contain_text('Квітень 2024')
    expect(card).not_to_contain_text('Дні з відмітками')
    expect(card.locator('.habit-bar-fill')).to_have_count(4)

    def widths(expected):
        actual=card.locator('.habit-bar-fill').evaluate_all('(nodes)=>nodes.map(x=>parseFloat(x.style.width))')
        check(len(actual)==len(expected) and all(abs(x-y)<0.001 for x,y in zip(actual,expected)), (actual,expected))

    widths([100/30, 0, 0, 100/30])
    card.locator('[data-habit-nav=prev]').press('Enter')
    expect(card.locator('.month-picker-label')).to_contain_text('Березень 2024')
    widths([200/31, 100/31, 0])
    check(p.evaluate("setHabitDone('a','2024-03-30',true)"))
    widths([300/31, 100/31, 0])
    check(p.evaluate("setHabitDone('a','2024-03-30',false)"))
    widths([200/31, 100/31, 0])
    card.locator('[data-habit-nav=prev]').press('Enter')
    expect(card.locator('.month-picker-label')).to_contain_text('Лютий 2024')
    widths([100/29, 0, 0])
    card.locator('[data-hp=year]').press('Enter')
    expect(card.locator('.month-picker-label')).to_have_text('2024')
    expect(card).not_to_contain_text('Дні з відмітками')
    widths([400/366, 100/366, 0, 100/366])
    check(p.evaluate("setHabitDone('a','2024-01-01',true)"))
    widths([500/366, 100/366, 0, 100/366])
    card.locator('[data-hp=all]').press('Enter')
    expect(card).not_to_contain_text('Усього днів із відмітками')
    expect(card.locator('.habit-history-scale li')).to_have_text(['0','30','90','270','→'])
    expect(card.locator('.habit-week-count').first).to_have_text('6 днів')
    widths([600/96, 100/91, 0, 100/91])
    js(p, """
    S.habitLog={};
    for(let i=1;i<=29;i++)S.habitLog[key('a',-i)]=1;
    markNow();refreshHabitDashboard();
    """)
    widths([2900/119, 0, 0])
    check(p.evaluate("setHabitDone('a',TODAY,true)"))
    widths([25, 0, 0])
    check(p.evaluate("setHabitDone('a',addDaysKey(TODAY,-30),true)"))
    widths([3100/121, 0, 0])
    p.set_viewport_size({'width':320,'height':750})
    js(p, """
    const bars=q('.habit-period-bars');
    assert(bars.scrollWidth<=bars.clientWidth+1,'long name wraps on narrow screen');
    applyTheme(false);
    const track=q('.habit-bar-track'),count=q('.habit-period-bar .habit-week-count');
    const light=getComputedStyle(track).backgroundColor,lightCount=getComputedStyle(count).color;
    applyTheme(true);
    assert(light!==getComputedStyle(track).backgroundColor&&lightCount!==getComputedStyle(count).color,'theme-aware track and accent');
    S.settings.lang='en';S.habitLog={};renderHabitDash(q('#habit-dash-inner'));
    assert(q('.habit-history-scale').getAttribute('aria-label').startsWith('Scale labels are'),'English accessible scale');
    assert([...document.querySelectorAll('.habit-bar-fill')].every(x=>x.style.width==='0%'),'empty periods');
    """)
    expect(card.locator('.habit-week-count').first).to_have_text('0 days')
    expect(card).not_to_contain_text('Total days with marks')
    card.locator('[data-hp=month]').press('Enter')
    expect(card.locator('.month-picker-label')).to_have_text('February 2024')
    expect(card).not_to_contain_text('Days with marks')


cases=[settings,restore_and_wipe,keyboard_and_widths,period_bars]
runner=Path(__file__).with_name('habits802.py').read_text()
runner=runner[runner.index('with sync_playwright() as pw:'):]
exec(runner.replace('p.clock.install(time=', 'p.clock.set_fixed_time('),globals())
