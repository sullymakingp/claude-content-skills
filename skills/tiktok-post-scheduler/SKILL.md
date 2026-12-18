---
name: tiktok-post-scheduler
description: Post or schedule finished videos to any of the user's TikTok accounts through TikTok Studio in Chrome (Claude in Chrome MCP), with no TikTok Shop product link. Checks which account Chrome is signed in to before every upload, pastes the caption, sets Now or a scheduled date and time, and stops for the user's go-ahead before Post or Schedule. Use when the user says "post this to [account]", "upload to TikTok", "schedule a week of posts", "/tiktok-post-scheduler", or wants plain (non-shop) TikTok posts. For TikTok Shop videos that need a product link, use tiktok-shop-upload instead.
---

# TikTok Studio posting (any account, no product link)

The same Studio flow as `tiktok-shop-upload`, minus the product step, plus an account check. Upload page:
https://www.tiktok.com/tiktokstudio/upload

## Accounts and their rules (from brand.md)
Read the "TikTok accounts" section of `~/.claude/video-kit/brand.md` (if brand.md is missing, run `brand-template`).
Each account needs:

| Field | Why |
|---|---|
| Display name in Studio's phone preview | to check the right account is signed in |
| Caption rules (how captions end, hashtags, words to avoid) | captions differ between accounts |
| Default posting times and posts per day | so a batch can be spread without asking each time |
| Disclosure ("Your brand" / branded content) needed? | posts promoting the user's own business need it |

If the account the user names isn't there, or a field is missing, ask the user those short questions and add a row
to that section of brand.md. Never guess a display name.

## Hard rules
- **Check the account before every upload.** Studio posts to whichever TikTok account Chrome is signed in to. If it
  isn't the account the user named, stop and tell them. Never sign in, sign out or switch accounts yourself: the user
  does that (the passwords are theirs). Re-check after they say they've switched.
- **Never press Post or Schedule without the user's go-ahead for that batch**, in chat, this session. Uploading and
  filling the form is fine before that.
- Caption = the `.txt` beside the video (same name), word for word, following that account's caption rules.
- Leave defaults alone: no location, "Who can see this post" = Everyone, content checks off, no "Show more" changes,
  unless the user or brand.md asks. If an "automatic content checks" popup appears, press Cancel.
- Files over 10 MB: re-encode first (`ffmpeg -c:v libx264 -crf 27 -preset slow -c:a aac -b:a 128k -movflags +faststart`).
- Posting is irreversible and public. If anything on the form looks wrong (account, caption, time), stop and ask.

## Steps
1. Load the Chrome tools in one ToolSearch: tabs_context_mcp, navigate, computer, find, file_upload, browser_batch,
   get_page_text, read_page, javascript_tool.
2. `navigate` to the upload page, wait 3 s. `find` "video file input (input type=file)" → `file_upload` the mp4
   (absolute path). Don't click the input (it opens a native picker).
3. Wait 5 s. **Account check:** zoom on the phone preview; the display name sits above the caption. If unsure, click
   the avatar top right and read the account name, then Escape. Wrong account → stop, press Discard (find "Discard"
   → click → confirm), tell the user.
4. Caption: `find` "Description text box (contenteditable caption editor)" → scroll_to → click the ref, `cmd+a`,
   `type` the caption. Zoom to confirm it replaced the filename.
5. Disclosure, if brand.md says the account needs it: `find` "Show more button under Settings" → click; switch
   **Disclose post content** on, then tick the right label (e.g. **Your brand** for the user's own business). Zoom to
   confirm the tick before scheduling. Posts with a commercial-content label can't be edited or deleted in Studio on
   the web, only in the TikTok app.
6. Post now: skip to 8. Schedule: `find` "Schedule radio option under When to post" → scroll_to + click the ref.
   The first time on an account TikTok asks "Allow your video to be saved for scheduled posting?" → Allow (only if
   the user asked to schedule).
7. Date and time (leave the time zone as Studio shows it):
   - Studio's form puts the date and time boxes in a different order on different accounts: zoom before clicking.
   - Date: click the date box → calendar → zoom → click the day.
   - Time: open the time box, then `find` 'time picker hour option "HH" and minute option "MM"' and click the minute
     ref, then the hour ref. This beats scrolling the wheels, which open on the current time and move.
   - Click empty space to close; zoom on the "When to post" row to confirm the date and time.
   - For a big batch, see "Recount and log" in `tiktok-shop-upload`.
8. Stop and show the user (first video of a batch) unless they've already given the go-ahead for this batch.
9. On go-ahead: `find` "Post button" or "Schedule submit button at bottom of form (replaces Post)" → scroll_to →
   click the **ref**. Never click Post or Schedule by coordinates: the page jumps to the top after edits and a
   coordinate click once landed on the Location box.
10. Confirm: Studio jumps to Posts (tiktokstudio/content). Posted = "Content under review" and Private until review
    passes, then Public. Scheduled = a blue tag with the date and time. The list can lag: navigate to
    tiktokstudio/content, wait 4 s, `get_page_text`, and check the caption and time before the next upload (no doubles).
11. Next video: back to step 2. When done, report the schedule as a table and log it in the user's tracker.

## Batch scheduling defaults
Use the account's default times from brand.md; if there are none, ask the user the spread before starting (for
example 3 a day at 12:00, 17:00 and 20:00). Studio allows scheduling about 10 days ahead. One form at a time
(Studio holds one upload).

## Adding a TikTok sound
For music under a voiceover, use the `tiktok-add-sound` skill (Sounds editor, volume, fades, checks).
Only one Favourites / For You sound per video (more only from the Unlimited tab).

## Gotchas
- "Automatic content checks" popup appears only on the first upload of a session; "Allow scheduled posting" only once
  per account.
- If content checks say "Checking in progress", Schedule can pop up "Continue to post? … Post now". Don't press Post
  now (it may publish at once): Cancel, wait for the check or switch the check off (the default), then Schedule.
- `find` refs must be fetched fresh after each dialog opens (a stale "Next" ref failed once).
- zsh: quote URLs with `?` or `&`.
