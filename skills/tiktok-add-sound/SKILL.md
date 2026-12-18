---
name: tiktok-add-sound
description: Upload a finished voiceover video to TikTok Studio in Chrome, add background music from the account's TikTok Favourites (or the royalty-free Unlimited library) in the Sounds editor, set the music volume so it's heard but the voice stays clear, check it stuck, save, then caption and schedule (stopping for the user's go-ahead before Schedule or Post). Use when the user says "add music in TikTok Studio", "upload these with music", "put a sound under it", "/tiktok-add-sound", or wants voiceover videos posted with music turned down underneath.
---

# TikTok Studio music addition

The music step added to the `tiktok-post-scheduler` flow. Read that skill too: its hard rules and account check all apply.

## Before the first video: the music settings
Read the account's row in the "TikTok accounts" section of `~/.claude/video-kit/brand.md`. This skill needs:
- **Music volume** in Studio's dB (see below). If not set, ask: "Shall I start at 0 dB and you tell me after the first
  one whether the music is too loud or too quiet?" Save the answer once they've heard it.
- **Which sound**: a favourite they name, or "pick an instrumental that fits". Same sound across a batch unless they
  say otherwise.
- **Disclosure**: whether posts that name their own business need "Your brand" switched on.
If brand.md or the row is missing, ask these short questions and save the answers there.

## How Studio's volume works
- Studio's dB is relative to the sound's own level: **0 dB is the track as it is**. A positive value turns it up, not
  down. Don't reason from ffmpeg mixing levels.
- What works depends on the track and the voice. In testing, +1 dB sat well under one loud, close-miked voiceover,
  yet the same setting drowned a softer AI voiceover on other posts; -18 dB made the music inaudible. So: set the
  saved value, preview the first video of every batch, and let the user's ear decide.
- Leave the video track (the voice) at 0 dB. Fade in 0.5 s, fade out 1.5 s.
- Pick an **instrumental**, so no vocals clash with the voice. For anything promoting a product or business, use the
  **Unlimited** tab (TikTok's royalty-free library): Favourites and For You can hold pop songs that aren't cleared for
  commercial posts.

## Hard rules
- **Check the account** in the phone preview after upload (display name above the caption, from brand.md). Wrong
  account → Discard and tell the user. Never sign in, out or switch accounts.
- **Never press Schedule or Post without the user's go-ahead** for that batch in chat this session.
- Caption = the `.txt` beside the video, word for word.
- Files over 10 MB: re-encode first:
  `ffmpeg -i in.mp4 -c:v libx264 -crf 27 -preset slow -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart out.mp4`
  (copy the `.txt` next to it).

## Steps (Claude in Chrome)
Studio's window width changes between sessions and the editor's positions shift with it. Take a screenshot when the
Sounds editor opens and click from that; use `find` refs where you can.

1. Load the Chrome tools in one ToolSearch: tabs_context_mcp, navigate, computer, find, file_upload, browser_batch,
   get_page_text, read_page.
2. `navigate` to https://www.tiktok.com/tiktokstudio/upload, wait 3 s. `find` "video file input (input type=file)" →
   `file_upload` the mp4 by absolute path (never click the input).
3. Wait about 6 s. If "Turn on automatic content checks?" appears, press **Cancel**. Zoom the phone preview to check
   the account name.
4. **Open Sounds:** `find` "Sounds button near the phone preview" → scroll_to → click the ref. Wait 4 s.
5. Pick the tab (**Favorites** for the user's saved sounds, **Unlimited** for royalty-free), then click the pink **+**
   next to the chosen sound. It lands on a second timeline track, trimmed to the video's length and already selected;
   the Audio panel opens on the right.
6. **Volume:** triple-click the Volume box, type the saved value, Return. Fade-in box: `0.5`, Return. Fade-out box:
   `1.5`, Return. Zoom on the panel to confirm all three. If the panel isn't showing, click the music track on the
   timeline first.
7. **Save** (top right). Back on the form the preview still says "Original sound"; that's normal.
8. **Check it stuck** (first video of a batch at least): reopen Sounds, click the music track → Volume shows the saved
   value; click the video track → 0 dB. If the video row looks empty, wait 3 s (thumbnails load late). Close with
   **Cancel** so nothing changes.
9. **Caption:** `find` "Description text box (contenteditable caption editor)" → scroll_to → click the ref → `cmd+a`
   → type the caption.
10. **Schedule:** `find` "Schedule radio option under When to post" → scroll_to → click the ref. First time on an
    account: "Allow your video to be saved for scheduled posting?" → Allow (only when scheduling was asked for).
    Date and time boxes can come in either order: zoom before clicking. Pick the day in the calendar. For the time,
    open the time box, `find` 'time picker hour option "HH" and minute option "MM"', click the minute ref then the
    hour ref, click empty space, Escape. Zoom on the "When to post" row to confirm.
11. **Disclosure** (if brand.md says the account needs it for this post): `find` "Show more button under Settings" →
    click; switch **Disclose post content** on, then tick **Your brand** (not Branded content, which is for paid
    partnerships). Zoom to confirm the tick; it stays on when you then pick Schedule.
12. **Content check lite:** if it says "Checking in progress", Schedule pops up "Continue to post? … Post now". Don't
    press Post now (it may publish immediately): Cancel, switch the check off (the default) and press Schedule. If it
    already says "No issues found", leave it.
13. Stop and show the user the first video of a batch unless they've already said go for the batch.
14. On go-ahead: `find` "Schedule submit button at bottom of form (replaces Post)" (or "Post button") → scroll_to →
    click the **ref**, never coordinates.
15. Confirm in Posts (tiktokstudio/content): wait 4 s, `get_page_text`, check caption and time before the next upload.
    After Schedule, the post shows "Processing" for a few seconds while Studio mixes the sound in. Then back to step 2.
16. When done, report the schedule as a table, update the user's tracker, and save the volume they approved in brand.md.

## Notes
- **Posts with "Your brand" (or any commercial-content label) can't be deleted or edited in Studio on the web**
  ("Videos with commercial content can only be edited on the TikTok app"). To replace one, the user deletes it in the
  TikTok app first; plain posts can be deleted from the Posts list (… → Delete → Delete).
- Studio holds one upload at a time: finish (schedule) each before uploading the next.
- Only one Favourites / For You sound per video (more only from the Unlimited tab).
- `find` refs go stale after dialogs; fetch fresh ones.
- "Music copyright check" in Checks stays off (the default) unless the user asks.
