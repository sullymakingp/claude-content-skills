# ffmpeg recipes and the reasoning behind them

The invocations this toolkit wraps, written out so the choices can be checked
or borrowed for cases the scripts do not cover.

## Trimming

```bash
ffmpeg -ss 12 -i in.mp4 -t 22 -c:v libx264 -crf 20 -c:a aac out.mp4
```

Putting `-ss` before `-i` seeks the input, which is fast. Putting it after
decodes everything up to that point and discards it, which is slow but
frame-exact on older builds. Modern ffmpeg is accurate either way when
re-encoding, so input seeking is the right default.

The tempting version is `-c copy`, which avoids re-encoding entirely. It also
snaps the cut to the nearest keyframe, which on a clip with a two second GOP
can be a second and a half from where you asked. That is why so many trimmed
social clips open on the wrong frame. Re-encoding costs time and buys an
accurate cut, which is the right trade for short clips.

## Joining

Two approaches, and which one applies depends on the inputs.

**Matching inputs**, via the concat demuxer, copying streams:

```bash
printf "file 'a.mp4'\nfile 'b.mp4'\n" > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4
```

Near instant, because nothing is decoded. It requires identical codecs,
resolution, frame rate and stream layout. Give it mismatched inputs and it
either refuses or produces a file that plays wrongly after the first join.

**Mismatched inputs**, via a filter graph that normalises first:

```bash
ffmpeg -i a.mp4 -i b.mp4 -filter_complex \
  "[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,\
pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[v0];\
   [1:v]scale=1920:1080:force_original_aspect_ratio=decrease,\
pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[v1];\
   [v0][v1]concat=n=2:v=1:a=0[outv]" -map "[outv]" out.mp4
```

`setsar=1` matters more than it looks. Without it, sources with a non-square
pixel aspect ratio concat without complaint and then play stretched.

If some inputs have audio and others do not, generate silence for the ones that
do not, otherwise the stream counts disagree and concat fails:

```
anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration=4[a1]
```

## Reframing for vertical

**Crop**, filling the frame by cutting the edges away:

```bash
ffmpeg -i in.mp4 -vf \
  "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1" \
  out.mp4
```

**Blurred pad**, keeping the whole frame and filling the gap with a blurred,
enlarged copy of itself:

```bash
ffmpeg -i in.mp4 -filter_complex \
  "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,\
crop=1080:1920,boxblur=20:3[bg];\
   [0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];\
   [bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1" out.mp4
```

`boxblur` is used rather than `gblur` because it is markedly cheaper and the
difference is invisible once the result is behind the foreground. The radius
pair is horizontal then vertical, and 20:3 keeps vertical smearing down.

## Burning in subtitles

```bash
ffmpeg -i in.mp4 -vf "subtitles='captions.srt':force_style=\
'FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,\
BorderStyle=1,Outline=2,Alignment=2,MarginV=60'" out.mp4
```

Burnt-in captions rather than a soft subtitle track, because social platforms
autoplay muted and will not render a soft track.

Colours are ASS format, which is `&HAABBGGRR`: alpha first, then **blue, green,
red**, the reverse of hex web colours. The outline is what keeps white text
readable over a white background, so it is not decoration.

The path is parsed by the filter rather than the shell, so colons and
backslashes inside it need escaping. On Windows paths this is the single most
common cause of the filter failing.

## Compressing to a size

Bitrate is a function of the target and the duration:

```
video_kbps = (target_MB * 1024 * 1024 * 8 * 0.97 / duration_s / 1000) - audio_kbps
```

Then two passes, because single-pass rate control has to guess at the content
it has not seen yet and routinely misses by 10% or more:

```bash
ffmpeg -y -i in.mp4 -c:v libx264 -b:v 1200k -pass 1 -an -f null /dev/null
ffmpeg -y -i in.mp4 -c:v libx264 -b:v 1200k -pass 2 -c:a aac -b:a 96k out.mp4
```

The 0.97 absorbs container overhead. It is not always enough on short clips,
because MP4 headers and per-frame overhead are close to fixed per file and so
weigh much more heavily on four seconds than on four minutes. Padding the
margin to cover the worst case would waste quality on every long clip, so
measuring the output and correcting by the ratio it was out by is better.

Delete the pass log afterwards. `ffmpeg2pass-0.log` left in a working directory
will be silently reused by the next encode and give a wrong result.

## Speed

```bash
ffmpeg -i in.mp4 -filter_complex "[0:v]setpts=0.5*PTS[v];[0:a]atempo=2.0[a]" \
  -map "[v]" -map "[a]" out.mp4
```

`setpts` takes the reciprocal of the speed factor, so double speed is `0.5*PTS`.
`atempo` accepts only 0.5 to 2.0 per instance, so anything beyond that chains:
four times speed is `atempo=2.0,atempo=2.0`. Chaining preserves pitch, whereas
resampling the audio would make it chipmunky.

## Poster frames

```bash
ffmpeg -ss 4 -i in.mp4 -frames:v 1 -q:v 2 thumb.jpg
```

Taking the frame a third of the way in rather than at zero, because opening
frames are very often a fade from black and a poster frame at zero is then a
black rectangle. `-q:v 2` is near the top of the JPEG quality scale, where
lower is better and 2 to 5 is the useful range.

## Always worth adding

`-movflags +faststart` relocates the MP4 index to the front of the file, so it
can start playing before it has fully downloaded. Costs one extra pass over the
output and makes web playback noticeably better.

`-hide_banner -loglevel error` keeps output to actual problems, which matters
when ffmpeg is being called from a script and the normal output is six lines of
build configuration nobody reads.
