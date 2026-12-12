from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(
    ("127.0.0.1", 0),
    partial(Quiet, directory=str(ROOT)),
)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"


def textarea_state(locator):
    return locator.evaluate(
        """el => ({
          height: el.getBoundingClientRect().height,
          scrollHeight: el.scrollHeight,
          clientHeight: el.clientHeight,
          overflowY: getComputedStyle(el).overflowY
        })"""
    )


def check_stage_a(page):
    seed = page.evaluate("""() => {
        const allowed = addSummaryEntry('ALLOWED_POST '.repeat(12));
        const hidden = addSummaryEntry('HIDDEN_POST\\n'.repeat(12));
        const emotion = allEmotions()[0].id;
        addEntryEmotion(allowed.id, emotion, 'ALLOWED_COMMENT');
        addEntryEmotion(hidden.id, emotion, 'HIDDEN_COMMENT');
        addManualEmotionComment(emotion, 'MANUAL_COMMENT');
        toggleSummaryEntryDigest(hidden.id);
        renderSummary();
        return {allowed: allowed.id, hidden: hidden.id};
    }""")
    page.locator('#summary-entries [data-se-text-shell]').last.wait_for()
    page.locator('[data-se-edit]').first.evaluate('el => el.click()')
    editor = page.locator('.summary-entry-edit')
    editor.fill('Edited text waiting to be saved')
    editor.evaluate('el => el.setSelectionRange(3, 8)')
    neighbour = page.locator('#summary-entries .is-overflowing')
    for expanded in ('true', 'false'):
        neighbour.click()
        assert neighbour.get_attribute('aria-expanded') == expanded
        assert editor.input_value() == 'Edited text waiting to be saved'
    page.locator('[data-se-digest]').first.evaluate('el => el.click()')
    assert editor.input_value() == 'Edited text waiting to be saved'
    assert editor.evaluate('el => [el.selectionStart, el.selectionEnd]') == [3, 8]
    page.locator('[data-se-cancel]').click()
    assert 'ALLOWED_POST' in page.locator('[data-se-text]').first.inner_text()
    page.locator('[data-se-edit]').first.evaluate('el => el.click()')
    editor.fill('ALLOWED_POST ' + 'saved text ' * 12)
    page.locator('[data-se-save]').click()
    page.reload()
    assert 'saved text' in page.locator('[data-se-text]').first.inner_text()

    page.evaluate("""allowedId => {
        toggleSummaryEntryDigest(allowedId);
        window.capturedPrompts = [];
        callGemini = async prompt => {
            capturedPrompts.push(prompt);
            return 'Synthetic result';
        };
    }""", seed['allowed'])
    for hidden in (True, False):
        page.evaluate('capturedPrompts.length = 0')
        for button in ('#digest-btn', '#ai-day-btn'):
            page.locator(button).evaluate('el => el.click()')
            page.wait_for_function('(id) => !document.querySelector(id).disabled', arg=button)
        prompts = page.evaluate('capturedPrompts')
        assert len(prompts) == 2, prompts
        for prompt in prompts:
            for marker in ('ALLOWED_POST', 'ALLOWED_COMMENT', 'MANUAL_COMMENT'):
                assert marker in prompt, marker
            for marker in ('HIDDEN_POST', 'HIDDEN_COMMENT'):
                assert (marker in prompt) == (not hidden), marker
        if hidden:
            assert page.evaluate("day().emotions.some(e => e.comments.some(c => c.text === 'HIDDEN_COMMENT'))")
            page.evaluate('id => toggleSummaryEntryDigest(id)', seed['hidden'])


try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/usr/bin/chromium",
            headless=True,
            args=["--no-sandbox"],
        )

        for width, height in [(320, 700), (390, 844), (428, 926)]:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)

            composer = page.locator("#day-summary")
            composer.fill("Один рядок")
            one_line = textarea_state(composer)
            composer.fill("\n".join(f"Рядок {i}" for i in range(1, 9)))
            eight_lines = textarea_state(composer)
            composer.fill("\n".join(f"Рядок {i}" for i in range(1, 15)))
            fourteen_lines = textarea_state(composer)

            assert eight_lines["height"] > one_line["height"] + 20
            assert fourteen_lines["height"] <= eight_lines["height"] + 2
            assert fourteen_lines["overflowY"] == "auto"
            assert fourteen_lines["scrollHeight"] > fourteen_lines["clientHeight"]

            long_one = "\n".join(f"Перше повідомлення — рядок {i}" for i in range(1, 13))
            long_two = "\n".join(f"Друге повідомлення — рядок {i}" for i in range(1, 13))
            page.evaluate(
                "([a,b]) => { addSummaryEntry(a); addSummaryEntry(b); renderSummaryEntries(); }",
                [long_one, long_two],
            )
            page.wait_for_timeout(80)

            shells = page.locator("[data-se-text-shell]")
            assert shells.count() == 2
            assert page.locator(".summary-entry-text-shell.is-overflowing").count() == 2
            assert page.locator(".summary-entry-text.is-collapsed").count() == 2
            assert page.locator(".summary-entry-expand").count() == 0
            assert shells.first.get_attribute("aria-label") == "Розгорнути повідомлення"

            page.locator("[data-se-text]").first.click()
            page.wait_for_timeout(40)
            assert shells.first.get_attribute("class").find("is-expanded") >= 0
            assert page.locator(".summary-entry-text.is-collapsed").count() == 1

            page.locator("[data-se-text]").nth(1).click()
            page.wait_for_timeout(40)
            assert "is-expanded" not in (shells.first.get_attribute("class") or "")
            assert "is-expanded" in (shells.nth(1).get_attribute("class") or "")

            page.locator("[data-se-edit]").first.evaluate("button => button.click()")
            editor = page.locator(".summary-entry-edit")
            editor.fill("\n".join(f"Редагування {i}" for i in range(1, 15)))
            edit_long = textarea_state(editor)
            editor.fill("Коротко")
            edit_short = textarea_state(editor)
            assert edit_long["overflowY"] == "auto"
            assert edit_long["height"] > edit_short["height"] + 20

            page.evaluate("S.settings.lang='en'; summaryEditingId=null; expandedSummaryEntryId=null; renderSummaryEntries()")
            page.wait_for_timeout(80)
            assert shells.first.get_attribute("aria-label") == "Expand message"
            assert "Show full text" not in page.locator("#summary-entries").inner_text()
            shells.first.focus()
            shells.first.press("Enter")
            page.wait_for_timeout(40)
            assert "is-expanded" in (shells.first.get_attribute("class") or "")
            assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert not errors, errors
            context.close()

        context = browser.new_context(viewport={"width": 390, "height": 844})
        page = context.new_page()
        page.goto(url)
        check_stage_a(page)
        context.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()

print("PASS: adaptive summary editing, preserved drafts and AI comment privacy")
