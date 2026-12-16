[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/InfoScout-X/sofa-fluff-denial/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/InfoScout-X/sofa-fluff-denial/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

# Sofa Fluff Denial: Pairwise Image Judge

- Competition: Sofa Fluff Denial: Pairwise Image Judge
- Slug: `u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1`
- Prize: $2
- Deadline: 2026-12-19 08:01 (Beijing time, UTC+8)
- Entry: `main.py` (Python 3, standard library only) writes one
  1024x1024 PNG to `/output/entry.png`.

## The image

A golden retriever sits bolt upright and proud in the crater of a teal
sofa cushion that has plainly exploded: jagged torn hole, a sprung
spring, fabric scraps mid-air, stuffing mounded on the rug and drifting
through the whole room, pictures knocked crooked and one fallen. The
dog wears a tilted halo and a hat of fluff, one puff stuck to its nose,
eyes sliding hard sideways over a flat, unbothered mouth: nothing
happened, and it certainly was not him.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

No dependencies, no network, no input files: a supersampled scanline
rasteriser and a hand-rolled PNG encoder, all in `main.py`. Two runs
write byte-identical output.
