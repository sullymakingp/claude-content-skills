# tiktok-shop-upload: TikTok Shop video upload

## The problem
Scheduling a TikTok Shop video takes a dozen fiddly steps in TikTok Studio: upload, headline, caption, the right
product link with a short name, date, time. Done 20 times a day by hand, mistakes creep in: the wrong account, the
wrong product, a doubled post, or a price that changed since the video was made. TikTok also caps the queue at 50
scheduled posts and fails silently past that.

## What it does
Claude works through TikTok Studio in the user's own Chrome, one video at a time. It checks the right account is
signed in, reads the live price on the product page, adds the headline, caption and product link, and sets the time.
A final check confirms every field (caption, date, time, link, account, file) before it clicks Schedule, and it only
does that once the user has said yes in the chat. Afterwards it counts the whole queue and logs every slot, so
nothing is posted twice.

## Claude features it uses
- A Claude Code skill
- Claude in Chrome (browser tools) to work in TikTok Studio, with a checking gate before any irreversible click
- Brand rules read from a file the user fills in on first use (account name, posting times, caption rules)
