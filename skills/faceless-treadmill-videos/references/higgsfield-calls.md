# Calling Higgsfield: connector or CLI

Use whichever one `~/.claude/video-kit/settings.md` says is connected (`Higgsfield: connected (CLI)` or `connected (MCP)`). Both reach the same account and the same credits.

Never run a generation before the user has said yes to the cost.

## Check the account

| Task | Connector (MCP) | CLI |
|---|---|---|
| Signed in? | the Higgsfield tools are listed (search ToolSearch for "higgsfield" if deferred) | `higgsfield account status` |
| Balance | `balance` tool | `higgsfield account status` |
| Sign in | reconnect the connector in Claude's connector settings | `higgsfield auth login` |
| List models | `models_explore` | `higgsfield model list --image` / `--video` |
| A model's options | `models_explore` (get) | `higgsfield model get <job_type>` |
| Price before spending | cost tool if shown, else the model page | `higgsfield generate cost <job_type> <same options>` (free, makes nothing) |

## Job types used in this kit (CLI names)

| Model | CLI job type | Notes |
|---|---|---|
| Nano Banana 2 | `nano_banana_flash` | Stills with up to several reference images. `--aspect_ratio 9:16`, `--resolution 1k/2k/4k`. |
| Marketing Studio Image | `marketing_studio_image` | Product-faithful ad stills, up to 14 references. |
| Kling 3.0 | `kling3_0` | Image-to-video. `--start-image`, `--duration 5`, `--aspect_ratio 9:16/1:1/16:9`, `--mode std/pro`, `--sound on/off` (default **on**). |
| Minimax Hailuo | `minimax_hailuo` | Image-to-video, 6 or 10s. Needs `--start-image`. |

Model names and prices change. If a job type is not found, run `higgsfield model list` and pick the current equivalent.

## Upload references

- CLI: pass local paths straight to `--image`, `--start-image` or `--end-image`; they upload automatically. Or upload once and reuse the ID: `higgsfield upload create ./ref.png` (prints an upload ID).
- Connector: `media_upload` the file and keep the returned media ID. Pass it in `medias` with `roles: ["image"]` (reference) or as the start image for video.

## Make an image

CLI:
```bash
higgsfield generate cost nano_banana_flash --prompt "$(cat prompt.txt)" --aspect_ratio 9:16
higgsfield generate create nano_banana_flash --prompt "$(cat prompt.txt)" \
  --image ./ref1.png --image ./ref2.png --aspect_ratio 9:16 --resolution 1k --wait
```

Connector: `generate_image` with the model, the prompt, the uploaded media IDs and `aspect_ratio`.

## Make a video from a still

CLI:
```bash
higgsfield generate cost kling3_0 --prompt "$(cat motion.txt)" --aspect_ratio 9:16 --duration 5 --sound off
higgsfield generate create kling3_0 --prompt "$(cat motion.txt)" --start-image ./still.png \
  --aspect_ratio 9:16 --duration 5 --sound off --mode std --wait --wait-timeout 20m --wait-interval 5s
```

Connector: `generate_video` with the model, the prompt, the still as start image, aspect ratio and duration.

## Get the file

- CLI: `--wait` prints the result URL. Without it, `higgsfield generate wait <job_id>` then `higgsfield generate get <job_id> --json`. Download: `curl -L -o out.mp4 "<url>"`.
- Connector: `job_display` (or the job status tool) shows the result URL; download it the same way.

Several jobs can run at once: start them all without `--wait`, then `higgsfield generate wait <id>` for each.

## Free route

If the user's plan gives unlimited generations for a model in the Higgsfield web app, they can paste the same prompt and references there by hand and save the results into the job folder. Nothing in the kit needs to change.
