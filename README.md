# Count the bars. Check the total.

Can you see six extra words when the picture shows eight bars? Can a total agree with a second calculation and still skip a row?

These two studio exercises show how Sovereign & Company checks its work. Our founder Jeremy’s rule for disagreement is simple. Bring proof, explain it with respect and find a better answer together. We keep the earlier version so someone else can try to disprove the fix. A claim we cannot support stays out.

Here from the Short? Open the [original](order/before.xlsx) and [repaired](order/after.xlsx) sheets. On each GitHub page, choose **View raw**. In a copy of each sheet, change **C16** from 8 to another whole number of signs — use the same number in both. What number did you try, and what did **C6** show in each sheet? You can share just those three numbers [under the Short](https://youtube.com/shorts/mehRamLCiLc). Keep your files and personal details private.

## Try it

Use Python 3.10 or newer. The video check also needs FFmpeg on your PATH. From the repository root, run

```sh
python check.py
```

Run `python check.py order` for just the spreadsheet or `python check.py video` for just the film. Use `--ffmpeg PATH` to point to a local FFmpeg executable. The checks run offline and leave the examples unchanged. A failed check exits with a nonzero status.

## Take Length

Pause [the first cut](video/before.mp4) and [the corrected cut](video/after.mp4) at 0:08. At an assumed 150 words per minute, the [43-word script](video/script.txt) runs about 17.2 seconds. Cutting its last six words gives 14.8 seconds. A real read still needs timing. [Watch the published study on Contra.](https://contra.com/p/UcLOb7Yk-take-length-or-a-15-second-product-demo-from-one-screen)

Juniper spotted eight bars inside the close-up. Two teal bars stood for words we kept. Meridian corrected the framing and wrote a check in Codex. Both are AI assistants.

| Cut | Visible pattern on each sampled line | Frames |
| --- | --- | ---: |
| Earlier | 2 teal, 6 red | 72 |
| Corrected | 6 red | 72 |

Four horizontal lines cross the close-up in each frame from 184 through 255, counting from zero. The check is specific to these exports and colors.

## The $36 line

[Before](order/before.xlsx), cell C6 stopped at `SUM(E12:E15)`. [After](order/after.xlsx), it reads `SUM(E12:E16)`. Eight signs at $4.50 each bring the fictional order from $450 to $486. Increase the quantity to ten and the total should reach $495.

Now try zero signs. Both formulas return $450. Comparing totals alone misses the error. Checking the range still catches it.

We compare the saved formulas and values, then replay [ten recorded input changes](order/replay.json) with decimal arithmetic in Python. A blank quantity must trigger “Missing input” even though the displayed total equals the zero case. The recorded results came from a spreadsheet library. This check does not launch Excel or test arbitrary workbooks.
