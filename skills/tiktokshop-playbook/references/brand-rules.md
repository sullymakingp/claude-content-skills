# TikTok Shop rules: general lessons + your brand's rules

Every TikTok Shop skill in this set reads this file before it writes a script, builds a video or schedules a post.

**How Claude uses it:** at the start of a job, read the whole file. If any answer in "Your brand's rules" is still
`____`, ask the user those questions (two or three at a time, in plain words, with an example answer), then write the
answers into this file in place of the blanks. Anything about the brand as a whole (voice, words never to use, look)
also belongs in `~/.claude/video-kit/brand.md`; if brand.md is missing, run the `brand-template` skill first. The
user's latest message always beats this file.

---

## Part 1: General rules (apply to any TikTok Shop account)

These come from real batches of affiliate videos and from real TikTok Shop violation notices. Keep them unless the
user has a reason to change one.

### Truth
- Claims come only from the brand's own product description and the TikTok listing on the day. Save the brand's
  wording as `official_description.txt` in the product folder and treat it as the only source of claims.
- No invented testimonials. The voice never says it has used the product for weeks or that it "changed my skin".
  Describing what is in the box and what it is like (smell, texture, look) is fine.
- No medical, body or skin-result claims. Supplements never promise skin, hair or nail results.
- Urgency ("ends tonight"), "was" prices, % off and low-stock talk only while the listing shows them that day.
  Sold counts only as shown on the listing. If the price changes, re-voice.
- Read the price on the public product page the same day. The list view in Studio's product picker can show a
  different (wrong) price: a whole batch once had to be held because it was scripted from the picker list.
- *Why:* a false claim can get a post's product links pulled or the account restricted.

### Still-frame content (TikTok Shop policy)
- At least 80% of every video is real moving footage: a hand lifting or turning the product, a filmed camera move,
  a pour, a swipe.
- The first shot (the hook) is real footage, never a photo or a text card.
- No brand photos with pans or push-ins, no photo slideshows, no screenshots, no scrolling listing images. A brand
  photo rendered out to an mp4 with a slow drift is still a photo.
- At most one animated text or graphic insert per video, 2.5 s or shorter, never first. Better: put the price as a
  caption over real footage.
- No footage, no video: ask the user to film rather than padding with photos.
- *Why:* TikTok Shop removes the product links from videos it reads as "still-frame content", and repeat
  violations put the account's shop access at risk. See the `tiktokshop-policy-check` skill.

### Footage and sound
- Never re-cut a clip pool that has already been posted: each batch needs fresh shots or new inserts. Reposted
  footage has been taken down before.
- Never use another creator's footage. The brand's own images are fine for reference, not as video content.
- Every video carries a voiceover, and the raw clips' own sound is muted. Muffled room sound under a voiceover makes
  the whole video sound cheap.
- Picture: 1080x1920, sharp frames only, no zoom past the source's detail, 3+ real moving shots, a background with
  depth (never a plain wall).

### Posting
- Never press Post or Schedule without the user's go-ahead, given in this chat.
- Never sign in or out, switch accounts, solve CAPTCHAs, or change Studio's default settings.
- TikTok Studio holds at most 50 scheduled posts per account. With 50 queued, Schedule silently does nothing.
- Link names (the product chip on the video) are at most 30 characters. TikTok rejects "+".

### Lessons from your own notices
Add a line here each time the account gets a violation notice (see `tiktokshop-policy-check`):
- (none yet)

---

## Part 2: Your brand's rules (fill in on first use)

Replace each `____` with the user's answer. Write "none" rather than leaving a blank.

### The account
- Display name shown in Studio's phone preview (used to check the right account is signed in): ____
- Country the shop sells in, currency, and whether to set a post location: ____
- Products or categories this account promotes: ____

### Voice and words
- Voiceover voice (ElevenLabs voice ID, or "my own voice"): ____
- Who the account speaks as (e.g. "a friend recommending things", "the brand itself"): ____
- Audio tags that suit the voice, and any that are banned (e.g. banned: [whispers], [sighs]): ____
- Words or phrases never to use: ____
- Words or phrases the brand likes to use: ____

### What may and may not be shown
- Faces: may anyone's face appear? ____
- Hands: whose hands appear, and anything to avoid (e.g. close-ups of nails, jewellery, tattoos): ____
- Anything else never to show (other brands' logos, the home, children, pets): ____

### Claims
- Claims the brand allows beyond the product description (e.g. "UK made", "vegan"): ____
- Claims that are never allowed, even if a competitor makes them: ____
- Is a sale, discount or free gift ever mentioned? If so, who confirms it is live? ____

### Captions and posts
- How every post caption ends (e.g. "Prices may change at any time"): ____
- Hashtags: none, or which ones: ____
- Paid-partnership or "Your brand" disclosure needed? ____

### Schedule
- Posts per day and the time window (e.g. "up to 25 a day, 07:00 to 23:00"): ____
- Same product back to back allowed? ____
- Weekly or per-batch go-ahead? ____

### Sound
- Background music in Studio: none, or which kind and at what volume? ____
