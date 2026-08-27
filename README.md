# Kaggriculture Bot

A farming bot for the [Kaggle Kaggriculture](https://www.kaggle.com/competitions/kaggriculture) competition, tuned by self play.

Two farms share one market for a 30 day season (720 turns). Most money wins.

## Results

| | |
|---|---|
| Kaggle final rank | 6,406 of 10,148 teams, one submission |
| vs built in starter | 100% wins, about 116k to 3.5k (12 seeds, both seats) |
| Speed | a few ms a turn, limit is 1 s |
| Training | 96 generations of CEM self play, 70 minutes on 12 cores |

## How it plays

The market decides everything, so the bot prices every job on the farm in dollars off the live market
and sends its hands at whatever pays most.

- Egg and wheat take unlimited volume.
- Fertilizer is a 25k market the town never eats, so sell it early.
- Melon is worthless after about 158 units.
- Every animal gives a free fertilizer a day.

There is no neural net and no dataset. The trained model is the 55 numbers in `PARAMS` at the top of
`main.py`, and the training games come from the simulator inside `kaggle-environments`.
Charts and working notes are in [notes/notes.ipynb](notes/notes.ipynb).

## Files

| File | What it is |
|---|---|
| `main.py` | the bot, this is the file to submit |
| `tools/check.py` | checks rules, speed and legal moves |
| `tools/eval.py` | bots against each other, or one game day by day |
| `tools/train.py` | the trainer |
| `tools/sim.py` | fast runner on top of the real game |
| `notes/market.py` | what each product can earn before its price collapses |
| `notes/cem.json` | training state, load it to keep training |

## Setup

```bash
pip install --no-deps "kaggle-environments>=1.32.7"
pip install -r requirements.txt
```

Keep the `--no-deps`. The package pulls in jax, pygame and more for its other games, and this one
doesn't need them. pip will warn about what it skipped, that's fine.

## Run

```bash
python tools/check.py                           # run the checks
python tools/eval.py                            # bot vs starter
python tools/eval.py --trace 1                  # watch one game day by day
python tools/train.py --resume notes/cem.json   # keep training
python tools/eval.py bot notes/cem_mean.json    # new numbers vs this bot
```

Training without `--resume` starts over and overwrites `notes/cem.json`, use `--tag name` to keep both.
To use new numbers, copy them from `notes/cem_mean.json` into `PARAMS`.

## License

[MIT](LICENSE)
