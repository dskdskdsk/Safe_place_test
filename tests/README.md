# Browser checks

Requires Python, Node, Playwright Python (`pip install playwright`) and Chromium at `/usr/bin/chromium` (adjust executable_path for your environment).

From the repository root:

```sh
python tests/test_fixes.py
python tests/summary_recovery761231.py
TEST_OPTIONAL_FEATURES=1 python tests/regression.py
python tests/mobile.py
```

Each suite serves this repository on a temporary loopback port and uses clean browser contexts with synthetic data. No live Gemini calls or user diary data. Fault injection is limited to the test context. These checks do not replace native iPhone keyboard, microphone, long-press and Files testing.

Results/screenshots go to `tests/artifacts/`. `regression.py` accepts case names to rerun individual cases. The old two-tab overwrite test is replaced by single-writer and legacy-conflict tests in `test_fixes.py`.

71.0 design checks: `python tests/design71.py` — both themes, eight viewport sizes, long synthetic content, root font reflow, overflow and touch action geometry. Screenshots and results: `tests/artifacts/design71/`. This is Chromium emulation, not physical iPhone testing.

71.1 theme checks: `python tests/clay711.py` — compares dark computed styles against git tag `v71.0`, checks final light entry/delete/voice states and text contrast. Requires repository history and the tag. Results: `tests/artifacts/clay711/`.

71.2: `python tests/type712.py` compares typography to `v70.5` and verifies status selection and press feedback in both themes. Requires the v70.5 git tag.

71.3: `python tests/controls713.py` supersedes the 71.2 outline expectation with opacity feedback and verifies calendar navigation/chrome while comparing typography to `v70.5`.

71.4: `python tests/rating714.py` checks responsive rating layout, persistent explanations, edit/delete/reload/limit and generates narrow-screen screenshots.

72.1 Stage A: `python tests/insight_a.py` — frozen deterministic readers, calendar profiles, metadata, midnight/timezones, JSON/ZIP and UI regression. Exits nonzero on failure. Results: `tests/artifacts/insight-a/`.

72.2 Stage B: `python tests/insight_b.py` — descriptive facts, calendar comparisons, baseline thresholds, 170 independent Python calendar/mean scenarios, timezones, UI/reload, responsive details and large history. Results/screenshots: `tests/artifacts/insight-b/`; exits nonzero on FAIL/pageErrors.
# Stage C

Run `python tests/insight_c.py` for deterministic evidence, threshold and context checks,
an independent seeded Python oracle, and three time zones. Results: artifacts/insight-c/results.json.

73.0 memories: `python tests/memories73.py` — frozen detached readers, exact calendar dates,
read-only storage invariants, actual IndexedDB audio/photos, draft/save/recording guards,
late/corrupt media, focus/Escape, UK/EN, themes and mobile layout. Synthetic touch events
check gesture filtering; physical Safari/PWA gestures still require the iPhone checklist
in QA-73.0.md. Results/screenshots: `tests/artifacts/memories73/`.

73.1 editing: `python tests/edit731.py` — inline edit/save/cancel for ideas, events, media
and recommendations; custom-emotion double tap and global reference rename; injected
storage failure rollback, reload persistence, matching one-row editors, voice composer
alignment, delete confirmation and calendar sticker sizing; UK/EN, both themes and 320–1024 px layouts.
The visual-polish scenario also checks the grouped message-emotion picker, explicit close,
horizontal centering, page-scroll dismissal, internal scrolling, compact calendar geometry
and delayed display of the current day's status sticker.
Results/screenshots: `tests/artifacts/edit731/`.

37.2 collapse persistence: `python tests/collapse731.py` — fixed Today cards remain open
without collapse controls; only pre-existing collapsible Today, Dashboard and Settings
modules start closed and persist independent state, language and theme across two reloads.
Results/screenshots: `tests/artifacts/collapse372/`.


76.12.2.2 introduces off defaults for AI and voice. Run clean-profile preference checks with
`python tests/feature_defaults761222.py`. Legacy functional suites that exercise enabled AI
or voice can use `TEST_OPTIONAL_FEATURES=1 python tests/regression.py` (or another suite
using the shared regression fixture). This opt-in fixture sets missing optional preferences
in isolated test contexts and preserves existing values and malformed journals.

76.12.3: `python tests/summary_ui76123.py` runs ten focused scenarios for anchored
comment placement/scrolling, natural emotion-card height, Digest controls and storage
rollback, accessible sibling buttons, drafts/help, canonical tag filters and viewport offsets.
It explicitly enables optional features in its synthetic profile; no live Gemini calls.
Use `SUMMARY_UI_WEBKIT=1` for persistent isolated WebKit profiles. Linux WPE builds
without animation frames should be checked with `SUMMARY_UI_HEADED=1` on a private
Xvfb display, which uses WebKitGTK and keeps native frames/CSS transitions enabled.
Do not replace requestAnimationFrame or disable transitions to make these checks pass.

`python tests/offline76123.py` checks a full ZIP restored twice into a clean profile,
media bytes/keys and linked comments/flags, then stops the HTTP server and checks
cached reload, offline edits, a new tab and real WAV playback. The same WebKit flags
are supported. WebKit uses real server shutdown rather than Playwright's offline override.

`python tests/pwa_upgrade.py` verifies 76.2 → the exact current APP_VERSION on one
origin. Set `PWA_UPGRADE_BASE=c712e621302e467c0ae56c7457784168455a5e26` to repeat
from 76.11.1. Requires the source commit in local Git history.


77.0 day events stage A uses `python tests/events770.py`. It checks old strings
and objects, missing event arrays, deterministic day-scoped IDs, malformed
imports, quota failure and retry through the UI, editing after index shifts,
import write blocking, repeated full/period ZIP restoration, search, content
presence, streak and memories. No optional features need to be enabled.


77.1 event drafts use `python tests/event_drafts771.py`. Eight synthetic
scenarios cover date/tab navigation, text/selection/focus restoration, adding
another event mid-edit, save/cancel/quota failure, exclusion from exports,
search and AI, import warnings/cancellation/failure, voice-only import,
replacement scoping, concurrent typing during import, deletion and wiping.
These drafts intentionally live only in the open app session.


77.2 event editor uses `python tests/event_editor772.py`. Six scenarios cover
long/multiline text, Enter and Shift+Enter, midnight/end-of-day/removed time,
time-only drafts and import races, text/time rollback on quota errors, two-tap
delete and timeout, UK/EN with both themes at 320/375/390/430 px, four-line
growth, long URLs and 44px touch targets. Synthetic screenshots are saved to
`tests/artifacts/event-editor-*.png`. Native iPhone time picker behaviour
still needs on-device verification.


77.3 event pagination uses `python tests/event_pagination773.py`. Seven
scenarios cover 0/1/5/6/10/11/20 events, five-item boundaries, default latest
page, stable full IDs on later pages, remembered page by date, hidden editor
drafts, composer text, add/delete/quota retry, full consumers and archives,
voice/full imports, wiping, reload, keyboard focus, UK/EN and four widths.
Paging must leave journal memory and localStorage unchanged. Native iPhone
scroll/keyboard behaviour still needs on-device verification.


77.4 event links use `python tests/event_links774.py`. Eight synthetic
scenarios cover canonical tag search/filters, one tag use per day across event
and summary sources, rated-day tag averages, in-range ZIP definitions,
consistent time/multiline display, safe HTML rendering, source immutability,
event-only derivative preservation, new source-day coverage, summary privacy
purges, quota rollback and stale AI responses. Gemini is replaced locally,
so no actual requests or private data are sent.


77.5 restores a compact text-only event editor and three events per page.
`tests/event_editor772.py` now tests the current compact UI, with the old
time-editor cases replaced by preservation of stored time/IDs/metadata.
`tests/event_pagination773.py` now checks three-item boundaries. The event
editor uses the same compact button sizes as the other inline editors.
Time remains in stored entries and read-only views. The existing session
draft, import, search and AI privacy tests remain applicable.


77.6 long event text uses `python tests/event_text776.py`. Six scenarios
check the three-line threshold, fade, full-width third-line geometry under
floated controls at four widths, pointer/keyboard actions, selected text,
data immutability, paging/import state, resize and localized labels.
Synthetic collapsed and expanded images are saved as event-fade/event-wrap.
Set EVENT_WEBKIT=1 and optionally SUMMARY_UI_HEADED=1 to use persistent
WebKit profiles. The host needs installed Playwright WebKit dependencies
and a display for headed execution. Do not disable animation frames.

78.0 idea archives and conflict handling use `python tests/ideas780.py`.
The tests cover both ZIP orders, detached period roots, legacy arrays, version
ties, local and incoming deletions, invalid data, confirmation in both languages,
rollback and reload. For the offline upgrade with nested ideas run
`PWA_UPGRADE_BASE=3f6d327130a0bc552b20a50ef9d8ce330454bb90 python tests/pwa_upgrade.py`.
Run the older import suite with `TEST_OPTIONAL_FEATURES=1 python tests/import769.py`
to enable its voice and AI privacy cases.

78.1 idea writes and deletion use `python tests/ideas781.py`. The suite covers
quota failures and retries on both screens, writer locks, timed confirmation,
nested counts, cancellation, five-second undo, stale actions, ZIP round trips,
wipe, counters, streaks and calendar updates. Use the clean-profile defaults.
Run the offline upgrade from stage A with
`PWA_UPGRADE_BASE=4eb26b6890bb79f95df1d4dce9a49599df8fdc6b python tests/pwa_upgrade.py`.

78.1.1 idea editor conflicts use `python tests/ideas7811.py` with clean profiles.
The suite covers both screens, unchanged and conflicting texts, duplicate names,
metadata changes, stale confirmation, narrow dialogs and a failed write with retry.
For the offline upgrade use
`PWA_UPGRADE_BASE=61e67a1828c8d8be1b39867551aba287f3c32622 python tests/pwa_upgrade.py`.


78.2 Today idea entry uses `python tests/ideas782.py`. Nine scenarios cover
three-item pages, per-date drafts/selection, hidden editor drafts, multiline
600+ character input and editing, IME/Enter/Shift+Enter, identity conflicts,
actual-ID import impact, import cancellation/failure/races, voice-only restore,
wipe/undo, full saved-text consumers, and three-line fade/keyboard/selection
with four widths in both themes and UA/EN. Idea editor selectors in the older
78.0/78.1/78.1.1 and edit731 suites now target textarea. Saved text, archive
structure and AI scope remain unchanged. Session drafts end on reload.
For offline upgrade from stage B run
`PWA_UPGRADE_BASE=ee08af1274e86b87a22675bed926f9b3c95b8456 python tests/pwa_upgrade.py`.


78.3 bank limits, calendar periods and descendant filtering use
`python tests/ideas783.py`. Eight scenarios cover five-child/two-level input,
pre-limit archives, pure selection with AND/OR filters, parent context and
temporary expansion, stale tags, 11→10 and 6→5 pagination, bank field drafts,
import conflicts/cancellation/quota/races/voice-only restore, wipe/undo and
four widths in two themes/languages. Period cases include Monday afternoon,
Sunday morning, year/leap-month boundaries and Kyiv/New York DST. The
78.0/78.1 legacy depth/deletion fixtures intentionally bypass the new creation
limit to retain old-archive coverage. The storage validator still allows its
original 100-level safety bound.
For offline upgrade run
`PWA_UPGRADE_BASE=04279738644208a9b2ed07c3ece86078bab77cc1 python tests/pwa_upgrade.py`.


78.3.1 uses `python tests/ideas7831.py` for six focused scenarios only.
They cover atomic branch completion and quota retry, preservation on reopening,
month names and tag-only reset, arrow edge taps/keyboard at four widths and two
themes, archive revisions/reload, and the extra nesting level with a shared
five-descendant limit. Contexts enable touch. Earlier stage-D expectations for
the removed general reset button are updated without rerunning the full suite.


78.3.2 uses `python tests/ideas7832.py` for four focused scenarios.
They cover per-parent five-child limits with three total levels, independent
first-level postponement, 22px action buttons and the 28×26 arrow target at four
widths in both themes, and quota rollback/retry when adding inside a full main
idea. Older limit and geometry expectations are updated to the current rules.


78.3.4 uses `python tests/ideas7834.py` for two focused scenarios. The main
idea retains five direct sub-ideas, each sub-idea accepts eight second-level
records. Tests cover boundary rejection, localized 5/8 labels, delete/undo,
removal of only the second-level line, and limit-badge style matching the
header hint at four widths in both themes. Older capacity expectations are
updated to eight details and a maximum 46 records in a newly created branch.

## 78.4 · Ideas across the journal

Run `python tests/ideas784.py` with a clean profile and the default feature
settings. Eight scenarios cover the dashboard, records and calendar,
selective AI dependencies, temporary search paths, filters, read-only
memories, consent and stale responses, and mobile layouts. All Gemini
responses are simulated and external requests are blocked.

For the related privacy checks run `TEST_OPTIONAL_FEATURES=1 python tests/privacy768.py`.
For an offline upgrade and ZIP restore from 78.3.4 run
`PWA_UPGRADE_BASE=66dd4ba python tests/pwa_upgrade.py`.

## 78.5 · Compact filters and deferred bank rendering

Run `python tests/ideas785.py` for six focused scenarios. They check new-profile
and saved preferences, deferred rendering with fresh data, combined filters,
keyboard access, drafts, completion scroll position, and tag focus/scroll.
Layouts include 20, 100 and 300 distinct tags, four phone widths, both themes
and UA/EN. No Gemini requests are made. Older stage-E selectors now account
for the collapsible filters and the separate search toolbar.

78.5.1 uses `python tests/ideas7851.py` for four focused scenarios, with
mouse and touch contexts. They cover backdrop dismissal without activating
underlying cards, root-owned tabs with local child completion, saved progress
through export/reload, and bounded tag areas at four widths in both themes.
Earlier capacity labels and the stage-E status fixture use the accepted
hyphenated Ukrainian spelling and root-owned tabs.

78.5.2 uses `python tests/ideas7852.py` for five focused scenarios. The bank
now shows up to four root branches, with fewer on a page when descendants
are visible. Tests cover a fully open 46-node branch, ordered page groups,
ID-based anchoring and scroll position, search, drafts, deletion/undo,
export/reload, four widths, two themes and UA/EN. The previous tag-area check
now expects no scroll hint. Older fixed five-root pagination expectations
must follow the accepted four-root and measured-height rules.

78.6 uses `python tests/ideas786.py` for eight focused detail-editor scenarios.
Contexts enable touch. Checks cover an explicit existing-tag picker, global
rename/merge, stable step IDs, duplicate text and neighbor deletion, drafts,
quota rollback/retry, old/full/period ZIP compatibility, mobile layouts and
untouched legacy text. For an offline upgrade run
`PWA_UPGRADE_BASE=b83792f python tests/pwa_upgrade.py`.

78.6.1 uses `python tests/ideas7861.py` for five focused gesture/removal checks
with touch enabled. They cover double-tap editing, two-press removal,
confirmation reset and expiry, inline five-second undo, independent tag
assignments, storage failure, global rename while undo is pending, branch
removal/restore and reload. Stage-78.6 selectors now use double-click and
expect the two redundant captions to be absent.

## 78.7.1 · Period ZIP and day-summary privacy

Use clean local profiles and synthetic data. Gemini is stubbed.

```sh
python tests/ideas7871.py
python tests/ideas780.py
python tests/ideas784.py
python tests/roundtrip.py
python tests/connections.py
TEST_OPTIONAL_FEATURES=1 python tests/import769.py
TEST_OPTIONAL_FEATURES=1 python tests/privacy768.py
PWA_UPGRADE_BASE=3f6d327130a0bc552b20a50ef9d8ce330454bb90 python tests/pwa_upgrade.py
PWA_UPGRADE_BASE=80a540e python tests/pwa_upgrade.py
python tests/ideas_final_gaps.py
```

The last script covers both 78.7 stages. On 78.7.1 expect PASS for
`gap_period_export` and `gap_recorded_as_child` and five outstanding
78.7.2 cases (exit 1). In `connections.py` inspect the observations for
an empty period error string and false childIncluded/metaIncluded values
before and after each restore. The 400-day streak is a separate observation.

## 78.7.2 · Ideas interaction and undo

Run `python tests/ideas7872.py` for independent step/tag undo, duplicate step
identity and metadata, quota retry, draft/timer, import/wipe invalidation,
capacity reservation/expiry, legacy oversized trees, canonical tag renames,
Enter/plus branch anchoring and paragraph/URL layout at four widths in both
languages and themes. All seven `ideas_final_gaps.py` checks should now pass.
The 78.3 and 78.3.4 checks expect a deleted child's place to stay reserved
while undo is offered. After five seconds the place becomes available.
