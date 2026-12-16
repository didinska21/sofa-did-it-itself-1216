# The Sofa Did It to Itself — 1 Golden, 1 Torn Sofa, 0 Witnesses

[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/didinska21/sofa-did-it-itself-1216/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/didinska21/sofa-did-it-itself-1216/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Court is in session. The defendant — a golden retriever, fluff on its head,
paw raised — sits proudly in the remains of the sofa and delivers its entire
defence: the sofa did it to itself. Case No. 1: 0 witnesses.

## How it works

`main.py` renders the picture with the Python standard library only — no
Pillow, no network. A scanline rasterizer (ovals, polygons, capsule strokes,
a hand-drawn stroke font) draws the courtroom at 2x supersampling,
box-downsamples to 1024x1024, and encodes the PNG by hand (`zlib` + CRC
chunks). A seeded LCG scatters the fluff, so output is byte-identical on
every run.

## Scene anatomy

- The defendant: big golden retriever, chest out, half-lidded side-eye,
  one brow cocked, smug grin, paw raised, fluff on head, nose and paw.
- The exhibit: magenta sofa with two jagged cushion tears, coil springs,
  torn flaps, stuffing bursting and scattered with fabric scraps.
- The court: navy panelled wall, brass scales seal, law books, gavel on
  its sound block, and the case plaque — "CASE NO 1: 0 WITNESSES".

## Run

```sh
python3 -P -s main.py   # writes /output/entry.png (1024x1024)
```
