# Dev Log — averywhitted.com (site + booking service)

## Resume here
_Updated 2026-12-17 20:20 EST · branch `master` @ `34a4374` (= origin/master; 404 fix is live) · working tree: clean; signup form fix pushed and live 2026-12-17_

**Project:** Avery's static site on GitHub Pages (master) plus the in-house booking service in `booking/` (Cloudflare Worker + D1, Stripe, Resend, iCloud CalDAV, Zoom), live at book.averywhitted.com since 2026-09-29.
**Current goal:** Release two finished changes: Stripe promo codes from the admin page (needs a Stripe key permission first) and the fix that drops cancel links from emails sent after a session is over.

**Where things stand:**
- Workshop signup form fix (2026-12-17), pushed and live (`e5080c0`): the "Stay in the loop" modal (`#email-modal`) posted to FormSubmit with the naked email, which was never activated, so signups were not delivered and each one triggered an activation email. Now uses the same FormSubmit alias as Reach Out. Test signup `website-test@example.com` sent from the live site; FormSubmit accepted it and redirected home. Avery to confirm it landed in his inbox.
- Search Console 404 fix (2026-12-14) is pushed and live (photo modal builds `<img>` with the DOM).
- Podcast YouTube embeds (2026-12-06), now on master and live: episode pages show a Watch panel (youtube-nocookie) when `youtube_id` is set; `scripts/sync-podcast.py` fills it from the channel feed (UC8XIy-wWaUVETdXTHpb7lwA) by title. Eps 11-12 matched; eps 5-9 match on their own once public on YouTube. Pushing = publishing (public site): Avery's call. Booking notes below are from 11/01 and may be stale.
- `booking/src/promos.ts` (validation, plain-English errors) + `booking/src/stripe.ts` (`listPromotionCodes`, `createPromotionCode`, `setPromotionCodeActive`, pinned `Stripe-Version: 2024-06-20`). Endpoints `GET/POST /api/admin/promo-codes`, `POST /api/admin/promo-codes/:id/active`. Nothing stored in D1; no migration.
- Admin (`booking/admin/app.js.txt`, `promoPanel`, `openNewPromo`, `setPromoActive`): list (working codes, "Show old codes" for off / used up / ended), New promo code dialog (code or "Make one up", % or $ off, optional last day, total uses, private note), Copy link (booking link with ?promo=), Turn off with Undo, Turn on. Booking link dialog suggests working codes.
- Off-Stripe payments and 15-minute lengths: live since 2026-10-25 (`booking/src/offline.ts`, migration 0020).
- Email change links (`booking/src/templates.ts`): `canChangeOnline(b)` (24h cutoff, `CHANGE_CUTOFF_HOURS` now in `settings.ts`) shows the reschedule/cancel link; inside the cutoff the email says to reply instead; once `isOver(b)` it says nothing. Late payment receipts are plain (no Zoom, no .ics, "Thanks,").
- 159 tests pass. Promo UI checked in a mock admin (desktop, 375px dark): create, duplicate refusal, off + Undo, copy link; no console errors. Not tried against real Stripe.

**Next steps:**
1. Avery: confirm the test signup email arrived. Search Console > Pages > Not found (404): Validate fix, if not done.
2. Avery: Stripe dashboard > Developers > API keys > the booking site's restricted live key > Edit: Coupons = Write, Promotion codes = Write. Without it the panel shows a message saying exactly that.
3. Commit the cutoff/late-receipt email change if Avery hasn't, then release: `cd "/Users/averywhitted/Documents/GitHub/Landing Page/booking" && npm run release` (no migration).
4. Make a throwaway code on the live admin, open its Copy link, check Stripe Checkout shows the discount, then turn it off.
5. Still open: Leslie Davis's $100 cash (profile > $130 session > Record payment); admin phone test from 2026-10-18.

**Waiting on the user / open questions:**
- The Stripe key permission (step 1).

**Watch out for:**
- Releases: Avery runs them unless they explicitly ask me to in the chat (memory: booking-wip-no-public). From this app, `git push` hangs on the macOS Keychain helper; push with the GitHub CLI's login instead (memory has the command).
- Promo calls pin API version 2024-06-20 on purpose: newer versions moved `coupon` into a `promotion` field. Don't drop the pin without changing request/response shapes.
- Stripe can't limit a code to once per student (no Stripe customers here) or to certain services (line items are ad-hoc products). "Total uses" counts everyone.
- A promo call refused for missing permission logs a Stripe error, so the Stripe light can go amber until the next success.
- `amount_cents` (bookings, packages) and `paid_cents` (requests) are card-only: what Stripe can refund. Never fold off-Stripe money into them. "Owed" must use `dueCents()` / `DUE_SQL()` and `requestDue()`.
- Test "refund safety: a cancellation racing a reschedule…" is flaky; unrelated. Repeat tests compare times with `weeksLater()`, never `+ 7 * DAY`.
- Mock admin for UI checks: `booking/.test-build/mock/admin.html` (gitignored; data from `.test-build/dump-mock.mjs`, fake promo API inline), served by the `static-site` preview.

**Key files:** `booking/src/promos.ts`, `booking/src/stripe.ts` (promo section), `booking/admin/app.js.txt` (promo section above Connections), `booking/test/harness.ts` (fake coupons/promotion codes)
**Run / test:** `cd booking && npm test` · `npm run preview-emails` · `npm run release -- --check`

## History
<!-- newest first -->

### 2026-12-17 20:20 — Workshop signup form: use the FormSubmit alias
**Asked:** Why two FormSubmit "Activate form" emails arrived minutes apart.
**Done:** `index.html` email-signup modal `action` changed from `formsubmit.co/<naked email>` to `formsubmit.co/2771fbc4857b8d9da1dda5bc579fa85a` (the alias the Reach Out form already uses). The naked-email form dated from `53a3f97` (2026-04-20) and was never activated, so its signups were likely held/dropped; two submissions = two activation emails.
**Decisions:** Alias over clicking "Activate" for the naked address: keeps the email out of public HTML (repo and site are public) and reuses an already-working endpoint.
**State:** pushed (`e5080c0`), live; test submission accepted by FormSubmit. Signups sent while unactivated (Apr–Dec) are not recoverable from FormSubmit.
**Next:** Avery confirms the test email arrived.

### 2026-12-14 14:35 — Search Console: "Not found (404)" and "Alternate page with proper canonical tag"
**Asked:** Look at a Search Console email listing those two new not-indexed reasons.
**Done:**
- Crawled the live site (51 URLs). Two 404s: `/${src}` from the home page and `/cdn-cgi/l/email-protection` from `/book/`.
- `index.html` credit modal: photos built with `createElement` instead of a template string with a literal `src`, so crawlers no longer see a fake link.
**Decisions:** `/cdn-cgi/l/email-protection` is Cloudflare's email obfuscation rewriting the mailto links; harmless, left alone (turning off Scrape Shield > Email Address Obfuscation in Cloudflare would remove it; Avery's dashboard). "Alternate page with proper canonical tag" is intended: the old-URL stubs (`about/`, `contact/`, `reels/`, `headshots-1/`, `productions-1/`, `upcoming*/`, `search/`, `averywhitted/`) redirect and canonical to `/`; `resume/` canonicals to the PDF.
**State:** committed on master, not pushed. Not browser-tested (small DOM change; modal behaviour unchanged by design).
**Next:** push on Avery's OK, then Validate fix in Search Console.

### 2026-12-09 — Podcast: Devon Meddock's video set by hand; Eli Pauley's embedded
- Ep 2 (Devon) was uploaded long before the others, so it isn't in the channel feed's newest 15 and the title match can't find it. Set `youtube_id` IKgfdt0au8U by hand in `podcast/episodes.json` (the sync never overwrites it). The local sync run also picked up Eli Pauley's (rYL2WegwNfk), live at 2 PM today.
- Backlog eps 4-10 go live one a day at 2 PM through 12/16; the 6-hourly sync should embed each by title. Ep 1 (Erik Gratton) has no video yet.
- Lesson: an old video can't be matched by renaming it; set its id by hand.

### 2026-12-06 23:05 — Podcast: embed each episode's YouTube video
**Asked:** "update website's podcast section to include embedded youtube video for that episode" (part of the 90 POTJ YouTube backlog).
**Done:**
- `scripts/sync-podcast.py`: new `youtube_id` field (in FIELD_ORDER; never overwritten); `youtube_videos()` reads the channel's public Atom feed (newest 15, Shorts skipped, fails soft); `match_youtube()` matches the episode title, or title + " | ..." (YouTube titles are "<Guest>: <Headline> | 90% of the Job EP N").
- `scripts/build-podcast.py`: `video_panel()` Watch section above the Apple player; JSON-LD `sameAs` becomes [Apple, YouTube] when there's a video; podcast.css link fingerprinted (`?v=`), like the booking assets.
- `podcast/podcast.css`: `.video-slot` 16:9. Pages rebuilt; `episodes.json` now has ids for Maya Jackson (aUHjYbyYQSw) and Josh Marx (ThhcMxesBdo).
**Decisions:** auto-match rather than hand-entering ids, so new uploads appear within one 6-hourly sync; youtube-nocookie for privacy.
**State:** committed on branch `podcast-youtube-embeds` (fast-forwarded master to origin first). Checked in a local server: Josh Marx page shows the video above the audio player. Not pushed.
**Next:** on Avery's OK, merge to master and push (push via the GitHub CLI login; Keychain helper hangs).

### 2026-11-01 12:38 — Email change links follow the 24-hour cutoff; plain late receipts
**Asked:** Follow-up to 2f9d0e8: also drop the cancel link inside the last 24 hours, and stop late payment receipts saying "See you soon" with a Zoom link.
**Done:**
- `CHANGE_CUTOFF_HOURS` moved from `booking/src/bookings.ts` to `booking/src/settings.ts` so templates can use it (templates is imported by bookings; avoided a cycle).
- `booking/src/templates.ts`: `canChangeOnline(b)` gates `manageLine`, new `manageText` (plain-text lines) and the payment reminder's cancel link. Inside the cutoff: "Can't make it? It's now less than 24 hours before your session, so please reply to this email and I'll help." (text: "Can't make it? Please reply to this email."). Over: nothing.
- `paymentReceived` when the session is over: names the session, "You're all paid up.", no Where/Zoom row, no Zoom button, no .ics attachment, signs off "Thanks,".
- Test renamed to "emails sent inside the 24-hour cutoff or after a session have no reschedule or cancel link; late receipts are plain" and extended.
**Decisions:** Cutoff check mirrors `canChange` in bookings.ts (start - now >= 24h). Admin invites for past sessions still say "See you soon" and attach an invite; not asked, left alone.
**State:** Uncommitted. 159/159 tests pass, `tsc --noEmit` clean. Not released.
**Next:** Commit, then release with the promo codes work.

### 2026-11-01 12:32 — No cancel links in emails sent after a session is over
**Asked:** A payment reminder went out with a cancel link for a session that had already happened. Go through every email and drop cancel links from any that can arrive after the session.
**Done:**
- `booking/src/templates.ts`: new `isOver(b)` (end <= now, same test `dueLine` already used). `manageLine` now takes the booking and returns nothing once it's over; plain-text versions skip their reschedule/cancel/manage lines too. `paymentReminder` drops "Can't make it anymore? cancel the session" and says "If you have any questions, please reply" instead.
- Emails that can go out after a session: manual payment reminder (Avery can send it any time; the reported case), payment received (late Stripe payment), confirmation/invite (resent, or a session logged after the fact), rescheduled. `offlinePaymentReceived` was already gated by `upcoming`; session reminder, request emails, bundle and series emails have no session cancel link.
- `booking/test/booking.test.ts`: "emails sent after a session is over have no reschedule or cancel link" (fails without the fix).
**Decisions:** Cut-off is "session ended", as asked. Inside the last 24 hours the link still shows; the manage page then says it can't be changed online. Late receipts still say "See you soon" and carry the Zoom link; left alone.
**State:** Uncommitted. 159/159 tests pass, `tsc --noEmit` clean. Not released.
**Next:** Commit + release with the promo codes work.

### 2026-11-01 11:50 — Make Stripe promo codes from the admin page
**Asked:** Feature request: create Stripe discount codes from the admin page.
**Done:**
- `booking/src/stripe.ts`: each code is a coupon (`duration: once`, named after the code) plus one promotion code (limits on the promotion code: `max_redemptions`, `expires_at`; `metadata.created_by=admin`, optional `note`). If the promotion code is refused, the coupon is deleted. `stripe()` gained DELETE, an optional `Stripe-Version`, and `status` on errors.
- `booking/src/promos.ts`: checks code (same rule as ?promo= links), 1-100% or $1-$1,000 off, uses 1-10,000, last day = end of that day Eastern (up to 5 years). 401/403 -> how to fix the key; duplicate active code -> 409.
- `booking/src/index.ts`: three admin endpoints. `booking/admin/app.js.txt`: Promo codes panel at the top of Settings (redraws alone so unsaved settings edits survive), dialog, Turn off with Undo (reversible, so no confirm), Copy link, suggestions in the Booking link dialog.
- Tests: fake coupons/promotion codes in `test/harness.ts`; 2 new tests (create/validate/duplicate/list/promo link/off/on; missing permission). 158/158 pass.
**Decisions:** Codes live only in Stripe (no D1 table) so dashboard-made codes show too and nothing can drift. Left out per-student limits and per-service codes (Stripe can't enforce either with this checkout setup) and "first-time customers only" (unreliable without Stripe customers).
**State:** committed with this entry; not released; mock-admin checked, not run against real Stripe.
**Next:** Avery adds Coupons + Promotion codes Write to the live restricted key, then `npm run release`.

### 2026-11-01 — Repeat tests broke on the clock change; release
**Asked:** Release the Stripe expire fix (`071a64a`).
**Done:** The release dry run stopped: 5 "repeating:" tests failed today (Nov 1, clocks went back). Same failures on the pre-October code (`005f340`), so not caused by recent work. Live code is right: `sameTimeWeeksLater` in `booking/src/series.ts` keeps the Eastern clock time, so a week later is 7 days + 1 hour across the change; the tests assumed exactly 7 x 24 hours. `test/booking.test.ts` now uses a `weeksLater()` helper, plus a new fixed-date test pinning the behaviour for both clock changes in 2026.
**State:** 156/156 tests pass; test-only change, committed; release run right after.

### 2026-10-25 21:00 — Closing an already-expired Stripe page showed as a Stripe error
**Asked:** Avery saw "Stripe refused POST checkout/sessions/expire (400): ... has a status of `expired`".
**Done:** `expireCheckoutSession` (`booking/src/stripe.ts`) now looks the page up first and only asks Stripe to expire it if it's still open. Before, Stripe's refusal was logged as an error (Connections > Stripe turned amber) even though the code then carried on correctly; recording payments and cancelling were never actually affected. New test "closing a payment page that already timed out isn't logged as a Stripe error".
**State:** committed, not released; 155/155 tests pass. The amber light clears on the next successful Stripe action (a checkout page or refund) after release.

### 2026-10-25 20:10 — Cash for payment requests and bundles; then release
**Asked:** Build the two follow-ups (recording a cash bundle purchase, applying cash to a payment request), then release.
**Done:**
- Migration 0020 extended before it was ever applied: `offline_payments` gains `request_id`/`package_id` (exactly one of booking or package; waived not allowed for bundles); `payment_requests.offline_cents/waived_cents` + trigger; `packages.offline_cents`.
- `offline.ts`: `adminRecordRequestPayment` (part or all, closes an open checkout; all marks the request paid), `adminSellBundle` (active bundle, 90-day use-by, ledger entry, confirmation email unless unticked, no admin email), Remove handles all three kinds.
- `requests.ts`: `requestDue`; checkout, reminder emails and the student page use what's left. `packages.ts`: cash bundles show the total paid, `cancelQuote` counts cash for the policy amount, online cancel refused. Bundle cancelled email says any refund comes from Avery directly. CSV: bundle and request rows; card request rows only when card money exists.
- Endpoints: `POST /api/admin/payment-requests/:id/offline-payment`, `POST /api/admin/packages/sell`.
- 3 new tests (154 total, all pass).
**Decisions:** Cash bundles are full-price sales (no partial); students can't cancel them online because there's no card payment to refund. Avery asked me to release this time, overriding the usual "Avery runs releases" rule for this request.
**State:** RELEASED 2026-10-25 ~20:15-20:30 EDT. Migration 0020 applied to live D1 (`migrations list` shows none pending), worker deployed (version dac3227a), master pushed to `37feffc`, Pages build succeeded; live `booking.js?v=b6bda54e`, manage and bundle pages checked. First release run stopped safely on a pulled podcast page with an old `?v=` tag (stamped and committed as `37feffc`); the push step hung on the Keychain helper and was redone with the GitHub CLI's login.
**Next:** Record Leslie's $100.

### 2026-10-25 19:25 — Payments outside Stripe; 15-minute session lengths
**Asked:** Leslie Davis paid $100 cash on a $130 session but her profile showed $130 owed; Avery wanted a clean way to handle off-Stripe payments. Also: Avery gave Leslie 1 hr 15 min for $130, so booking needs 15-minute length steps (was 15/30/60/90 only).
**Done:**
- `booking/src/offline.ts` + migration 0020: record cash/Venmo/Zelle/check/other or "waive" against a session; partial leaves the rest payable by link; full marks it paid like a card payment (Zoom link, calendar, series). Remove/Undo reverses it. Endpoints `POST /api/admin/bookings/:id/offline-payment`, `POST /api/admin/offline-payments/:id/remove`.
- Owed totals (Students list, delete check, reminders) subtract offline + waived via `dueCents`/`DUE_SQL`. Calendar event shows e.g. "30.00 USD due (100.00 USD paid outside Stripe)". CSV export gets "Payment outside Stripe"/"Waived" rows. Backup, clear-test-data, delete and merge include the new table.
- Cancelling a cash-paid session never refunds through Stripe; admin cancel dialog and Avery's cancellation email say to return it by hand.
- Receipt email `offlinePaymentReceived` (optional checkbox, on by default).
- Custom lengths: `findService` generates `coaching-45/75/105/...180`; `findPublicService` for public booking and availability; availability allows the custom length only with a valid manage link for that booking; `book/booking.js` + `book/manage/index.html` pass the service to the reschedule picker. Assets restamped.
- Fixed test "repeating: a set number of sessions ends by itself" (assumed exactly 14×24h; fails near a clock change since sessions keep Eastern clock time; failed on untouched HEAD too).
**Decisions:** Separate table + running totals instead of reusing `amount_cents`, so cash can never reach Stripe refund code. Custom lengths admin-only and pro rata by default; standard public prices unchanged.
**State:** committed with this entry, not deployed; 151/151 tests pass; admin dialog verified in mock preview only (not on the live admin).
**Next:** Avery runs `npm run release`, then records Leslie's $100.

### 2026-10-18 12:17 — One-command release script
**Asked:** After a push was refused (GitHub had two "Sync podcast episodes" commits from the 6-hourly Action), make sure future releases pull first and run in the right order.
**Done:** `booking/scripts/release.sh` (`npm run release`): stops unless on a clean master; `git pull --rebase`; runs `stamp-assets.py` and stops if booking.js/css tags were stale; `npm test`; `d1 migrations apply --remote`; `npm run deploy`; `git push` (pulls and retries once if the podcast bot pushed meanwhile). `--check` runs the safe steps and lists pending migrations (read only).
**Decisions:** The podcast Action only touches `podcast/` and `sitemap.xml`, so it can't conflict with booking work and needs no change; the only effect was the refused push. Migrations come before the deploy so new code never meets an old database.
**State:** Committed with this entry. Checked locally: refuses a dirty tree; `--check` passes steps 1-4 (the live migration list was blocked in my test on purpose). Not run for real.
**Next:** Avery uses it for the next release.

### 2026-10-18 12:05 — Admin: phone header, one-line students, week view, Undo, dark mode
**Asked:** For phones: smaller header, one-line student rows, week view by default (day and month still available), Undo for quick actions while keeping confirmation for risky ones, dark mode; then the command to push and migrate.
**Done:**
- `booking/admin/index.html`: phone header in one row (Test mode badge moved under the name at all widths, link icon, "+ Book"); one-line student rows (name, then owes / next / last; Edit only in the profile on phones); week grid fits 7 columns; all colours turned into theme tokens with a dark set; Undo button in toasts.
- `booking/admin/app.js.txt`: `toast(text, isErr, undo, ms)`, `undoable()` (act now, Undo reverses) and `delayed()` (5 s wait, flushed with keepalive on pagehide); week is the default scale everywhere; Appearance select in Settings (`admin-theme` in localStorage).
- Worker: `POST /api/admin/students/:id/follow-up/restore`, `POST /api/admin/nudges/:id/restore` (only admin-cancelled, still in the future). 1 new test.
**Decisions:** Things that send an email can't be unsent, so they wait 5 s instead of offering a reverse action. Refunds, withdrawals, merges, resubscribes and resets keep confirm(). The header fix also fixed a bug where the too-wide header pushed the bottom tabs off screen.
**State:** Committed with this entry. `npm test` 145/145. Checked in the mock admin at 375px, light and dark (Undo flows and theme switch exercised). Not deployed. Go-live: `cd "/Users/averywhitted/Documents/GitHub/Landing Page/booking" && npm run cf -- d1 migrations apply averywhitted-booking --remote && npm run deploy && cd .. && git push origin master`.
**Next:** Avery deploys and checks on a real phone.

### 2026-10-18 11:24 — Follow-up prompts; admin phone layout
**Asked:** Be prompted to re-engage a student one week after their latest session if nothing is booked; asked whether a "seen recently" email existed (it didn't: all four templates assumed 60+ days and warned under 60). Phone fixes: Connections as one expandable chip, tabs and sort filters overflowing, cluttered card buttons, move "Live" to Settings, plus suggestions.
**Done:**
- `booking/src/followups.ts`: `followUpsDue` (last confirmed session ended N+ days and under 60 days ago, nothing upcoming, not dismissed for that session, no check-in sent/scheduled since, not unsubscribed/don't-email), `dismissFollowUp`, `sendFollowUpDigest` (cron, once a day from 9 AM ET, each student once per session; tracked in `alerts_sent` kind 'followups').
- Migration 0019: `customers.followup_done_for`, `followup_emailed_for` (both hold the session start the prompt was about); `nudge_emails` rebuilt to allow template 'followup'.
- Template "After a recent session" (subject "Following up", heading reuses "Checking in"); the "only N days ago" warning is skipped for it (`recentWarning` returned separately to the dialog). Avery's email `adminFollowUps` with new heading PNG `time-to-follow-up.png`.
- Settings: `followUpDays` (default 7), `followUpEmail` (default on); saving settings now keeps fields left out of the request. Overview returns `problems.followUps` and `followUpDays`; route `POST /api/admin/students/:id/follow-up/dismiss`.
- Admin UI: follow-up panel in Needs attention (counts toward the tab, red only for real problems), "Ready to follow up" filter, Follow-up settings, Payments mode line in Settings; `act()`/`actionsHtml()`/`menuHtml()` helpers put secondary card/row actions in a "⋯" menu (opens upward near the bottom); phone CSS ≤700px: bottom tab bar with icons ("To do" for Needs attention), Connections chip, full-width toolbars with Show/Sort selects, 16px inputs so iPhones don't zoom; tab switches scroll to top. Card button "Send payment reminder" renamed "Remind to pay".
- 2 new tests; 2 existing check-in tests updated for the new template and `recentWarning`. `_config.yml` now excludes DEVLOG.md from the site.
**Decisions:** In-admin list plus optional daily email (not one email per student) so Avery isn't spammed; 60 days hands off to the existing check-in flow; "⋯" menu used at every width for consistency.
**State:** Uncommitted. `npm test` 144/144 (one known flaky test). Verified in a mock admin at 375px and 1200px; no console errors. Not deployed. To ship: `cd "/Users/averywhitted/Documents/GitHub/Landing Page/booking" && npm run cf -- d1 migrations apply averywhitted-booking --remote && npm run deploy`.
**Next:** Suggestions offered to Avery (none built): smaller phone header (brand + Booking link take ~1/4 of the screen), compact one-line student rows on phones, a "Today" strip with the next session's Join Zoom, an agenda view instead of the cramped month calendar on phones, Undo toasts instead of confirm() for quick actions, admin dark mode.
