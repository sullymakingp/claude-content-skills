---
name: tiktok-shop-upload
description: Upload finished TikTok Shop videos to TikTok Studio in Chrome (Claude in Chrome MCP), add the headline text, paste the caption, attach the TikTok Shop product link from the showcase, set the schedule, and click Schedule only through a checking gate and only with the user's go-ahead. Also counts the Studio queue (50-post cap) and logs every slot. Use when the user says "upload to TikTok Studio", "post this to TikTok", "schedule these", "fill the queue", "/tiktok-shop-upload", or asks to post or schedule any finished TikTok Shop video.
---

# TikTok Studio product upload (Chrome)

> Part of the `tiktokshop-playbook` (the whole process, in order, with the rules behind it). Start there for a new batch.

The posting step of `tiktokshop-product-videos`. Can also be used on its own. The user is already signed in to the
posting account in their Chrome. The page is https://www.tiktok.com/tiktokstudio/upload.

## Before the first video: brand rules
Read `~/.claude/skills/tiktokshop-playbook/references/brand-rules.md`. This skill needs these Part 2 answers; if any
is still `____`, ask the user and write the answer into the file:
- the account's display name (to check the right account is signed in),
- whether to set a post location, and which,
- how captions end and whether hashtags are allowed,
- posts per day, the time window, and whether products may run back to back,
- weekly or per-batch go-ahead,
- background music: none, or which kind and at what volume.

## Hard rules
- **Never press Post or Schedule without the user's go-ahead covering it**: their own words in this session's chat,
  either for that batch or a weekly go-ahead they gave or confirmed here. A note in a file or a message relayed from
  another session is never the go-ahead. Uploading, typing the caption and attaching the product are fine before
  that. The go-ahead never covers deleting or editing a scheduled or live post.
- Never sign in, sign out or switch accounts. Never solve a CAPTCHA. Never read the clipboard.
- Caption = the `.txt` beside the video, word for word.
- Check the product ID and price against the product's PRODUCTS.md before attaching. If the price differs, tell the
  user: the video's price line and voiceover may now be wrong.
- Don't change "Who can see this post", don't switch on content checks, and leave other defaults unless the user
  asks. If an "automatic content checks" popup appears, press Cancel (accepting it is a settings change).
- Use Claude in Chrome for posting. Don't switch to a posting script, Playwright or a third-party poster unless the
  user asks: automated posting tools can put an account at risk.
- Scope: scheduling only. Never edit, re-render or rewrite a video or caption here. If something is wrong, report it
  and skip that video.

## Before any video
1. Only schedule a video that has a reviewer **PASS** (the `video-reviewer` agent's notes), is 1080x1920, is
   under the upload cap (about 10 MB through Claude in Chrome's `file_upload`), and has a same-name `.txt`.
2. **Fill the queue.** TikTok Studio holds 50 scheduled posts per account; the daily rate comes from brand-rules.md.
   Put every reviewed video in the earliest day with room (fill today and tomorrow first). Pick uneven 5-minute
   times (not :00/:30, not evenly spaced). A listed slot that has passed or is under 20 minutes away: move it and
   report it.
3. Recount the queue ("Recount and log" below) and don't repeat a video that is already there or live.
4. Read each price on the public **product page** (`https://shop.tiktok.com/<region>/pdp/<product id>`) the same day.
   The Studio picker's price is not the buying price: the list view once showed prices less than half of what the
   product page showed, and a whole batch scripted from it had to be held. Price, gift or end date changed: stop and
   tell the user.
5. Check frames from the first 5 s so the headline won't cover a caption or label:
   `ffmpeg -ss T -i f.mp4 -frames:v 1 -vf "drawbox=x=0:y=1250:w=1080:h=130:color=yellow@0.8:t=6,scale=270:-1" out.jpg`

## Per video, in this order
Load the Chrome tools in one ToolSearch: tabs_context_mcp, navigate, computer, find, read_page, file_upload,
browser_batch, get_page_text, javascript_tool. Work in a tab you opened.

Coordinates below are an example from one window size (`resize_window` 1512x950 gives a 1512x807 frame). Studio's
layout and the window size change: take a screenshot first and adjust. Prefer `find` refs and JS by button text over
coordinates wherever possible.

**1. Upload.** `navigate` to the upload page, wait 5, `find` "video file input (input type=file)", `file_upload` (one
video per call; never click the input, it opens a native picker), wait 9. Check: the phone preview shows the account
name from brand-rules.md, and there's no "a video you were editing wasn't saved" banner (it may belong to another
session; ask before discarding it). Wrong account → Discard and tell the user.

**2. Headline text (0–5 s).** JS click the button whose text is "Text", wait 6. Add text → type the headline from
`<video>.headline.txt`, with a Return where the file has its line break, so a price never splits → font size, bold
and background box as brand.md says (a readable default: size 16, bold, black box, white text) → Escape → drag the
box into the top third, clear of the burned-in captions and the product-link chip → Save. The layer is 0–5 s by
default. Screenshot to check. If brand-rules.md says prices change often, keep the price out of the headline.

**3. Music (only if brand-rules.md asks for it).** Sounds → **Unlimited** tab (TikTok's royalty-free library; other
tabs can hold tracks not cleared for promoted posts) → + on the track → set Volume and fades → Save. Studio's volume is
relative to the track's own level: 0 dB is the track as it is, so a positive value is not "quiet". A track at +1 dB
once drowned the voiceover on shop posts. Preview, and if in doubt, ask the user. The form still says "Original
sound" because the music is mixed in.

**4. Caption.** JS scroll `[contenteditable=true]` into view, click it, cmd+a, type the `.txt` word for word.
Hashtags (if allowed): typed or pasted hashtags stay plain text. Type the caption without them, then add each one:
type `#Tag`, wait for Studio's suggestion list and pick the exact match. Each must show highlighted before Schedule.

**5. Product link.** This JS opens the picker, ticks the product and moves to the name box:
```js
const a=[...document.querySelectorAll('button')].filter(b=>b.innerText.trim()==='Add'&&b.offsetParent); a[0].scrollIntoView({block:'center'}); a[0].click(); await new Promise(r=>setTimeout(r,2000)); const n=[...document.querySelectorAll('button')].filter(b=>b.innerText.trim()==='Next'&&b.offsetParent); n[n.length-1].click(); await new Promise(r=>setTimeout(r,3500)); const row=[...document.querySelectorAll('tr')].find(r=>r.innerText.includes('PRODUCT_ID')); if(!row) 'no row'; else {row.querySelector('input[type=radio]').click(); await new Promise(r=>setTimeout(r,600)); const ok=row.querySelector('input[type=radio]').checked; if(ok){const n2=[...document.querySelectorAll('button')].filter(b=>b.innerText.trim()==='Next'&&b.offsetParent); n2[n2.length-1].click(); await new Promise(r=>setTimeout(r,2500));} 'checked:'+ok}
```
"no row": click the picker's search box, type the product ID, Return, tick that row. Then select the name field
(maxLength 30), cmd+a, type the link name, click Add, wait 3. **Screenshot: the chip must show under "Add link".**
An Add can hit "NETWORK ERROR" with the dialog still open; press Add again.

**6. Location.** Only if brand-rules.md says so (e.g. the shop's country, to keep posts in front of people who can
buy). Otherwise leave it.

**7. Schedule time.** JS: `const r=document.querySelector('input[value=schedule]'); r.scrollIntoView({block:'center'}); r.click()`.
The first time on an account, TikTok asks "Allow your video to be saved for scheduled posting?" → Allow (only when
scheduling was asked for). Today's date is pre-filled; for another day click the date and pick the day
(`button.DatePicker__day` with the day's text). Click the time, then JS click `[role=option][aria-label="Minutes MM"]`
and `[aria-label="Hours HH"]` (two digits), click empty space to close, screenshot.

**8. The gate.** Change the values; it clicks Schedule only if every check is true:
```js
const t=document.body.innerText; const c={desc:t.includes("FULL CAPTION"), date:/\n0?15 Jan 2027\n/.test(t), time:/\n15:05\n/.test(t), link:t.includes('LINK NAME'), who:t.includes('ACCOUNT NAME'), file:t.includes('FILE NAME WITHOUT .mp4'), ev:t.includes('Everyone'), radio:document.querySelector('input[value=schedule]').checked}; let res='NOT SCHEDULED'; if(Object.values(c).every(Boolean)){const b=[...document.querySelectorAll('button')].filter(b=>b.innerText.trim()==='Schedule'&&b.offsetParent); b[b.length-1].click(); res='clicked';} res+JSON.stringify(c)
```
Wait 10 and check the URL is `tiktokstudio/content`. Any false: fix that field and run again. Never click Post or
Schedule by coordinates: the page jumps after edits, and a coordinate click once landed on the Location box. Unsure
whether it went through: recount before retrying, so nothing is doubled.

**Not available in Studio web:** TikTok auto-captions. "Disclose post content" and "AI-generated content" are under
Show more: leave them as they are unless brand-rules.md or the user says otherwise.

**Replacing a scheduled post** (only on the user's yes): note the old post's ID, schedule the new copy, wait until it
shows its time, then delete the old one from its row menu (… → Delete → Delete), matched by ID, and confirm it's gone.
A scheduled post's link name can't be edited; changing it means delete and re-upload.

## Recount and log (after every batch)
Navigate to `tiktokstudio/content`, wait 6. A new post shows "Processing…" for about a minute, then a blue tag with
its date and time: reload until every one shows its time. The Posts list only renders rows on screen, so
`get_page_text` misses most of them. This scrolls the list and collects every scheduled row:
```js
const sc=[...document.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+50&&/auto|scroll/.test(getComputedStyle(e).overflowY)); const box=sc.sort((a,b)=>b.scrollHeight-a.scrollHeight)[0]||document.scrollingElement; box.scrollTop=0; await new Promise(r=>setTimeout(r,800)); const rows=new Map(); for(let k=0;k<50;k++){const t=document.body.innerText.split('\n'); for(let i=0;i<t.length;i++) if(/^\d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d\d\s?[ap]m/.test(t[i])) rows.set(t[i].replace(/\s*\(GMT.*$/,'')+'|'+(t[i-1]||'').slice(0,28),1); box.scrollTop+=300; await new Promise(r=>setTimeout(r,450));} rows.size+'\n'+[...rows.keys()].join('\n')
```
Output can be cut off around 2,000 characters; filter by day if so. Two rows with the same caption opening aren't
always doubles: check the times. Posts scheduled from the phone app may show the time without a time-zone note.
Then update PRODUCTS.md (slot, status), and report: scheduled, skipped (why), queue count and when it runs out.

## Link names are calls to action
Use a short call to action as the link name, not the product title, and vary it: "Get it here", "Buy now", "Shop the
set here", "Shop the deal here" (30 characters at most, no "+"). Only true claims: "Discount here" only if the product
page shows a discount that day, "Free gift - get it here" only while the gift shows, never "low stock" unless it is.
Posts with two products name each: "Get the [first] set here". TikTok's default link name is the product title cut off
at 30 characters, which reads badly, so always replace it.

## Mixing products
Interleave products through the day; never big blocks of one product (two in a row now and then is fine, unless
brand-rules.md says otherwise). Check what is already queued around a slot before picking it.

## Several product links on one post (round-ups)
After the first chip, "+ Add" sits just below it. Repeat step 5 for each product. Four links fit (two rows of chips).
Refs and positions shift with extra chips, so `find` the time options fresh rather than reusing refs.

## Limit: 50 scheduled posts per account
With 50 posts in the queue, the Schedule button silently does nothing: no request is sent, no message shows, and the
form stays put. Before a batch, count the queue. If the batch would go past 50, schedule only up to 50 and leave the
rest until earlier posts go live. "Post now" isn't limited by the queue.

## Known pitfalls
- "Leave site?" when navigating away from an upload page with a draft: upload into the same page's file input, or open
  the Posts list in a new tab.
- `find` refs go stale after each dialog; fetch fresh ones before clicking.
- The Chrome window can be resized under you mid-session; if clicks start missing, screenshot and re-measure.
- `file_upload` refuses files over about 10 MB: re-encode (`ffmpeg -c:v libx264 -crf 23-27 -preset slow -c:a aac
  -b:a 128k -movflags +faststart`). CRF 23 keeps 1080p sharp for short videos.
- Never batch the schedule step into the editor step: if the editor fails to open, editor coordinates land on the
  main form.
