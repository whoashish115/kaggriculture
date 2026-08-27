import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import PARAMS, make
from tools.sim import play

# CEM over the bot params, searched directly, no neural net

RANGES = {
    "max_hands": (4, 18), "travel_mult": (1.0, 3.0), "hire_budget_frac": (0.02, 0.35),
    "hire_min_day0": (0, 10), "hire_min_budget": (0, 900),
    "land_reserve_1": (0, 2500), "land_reserve_2": (0, 3000), "land_reserve_3": (0, 4000),
    "land_last_day": (10, 28),
    "animal_reserve": (0, 1500), "animal_margin": (-200, 2000), "animal_last_day": (10, 28),
    "max_animals": (4, 60), "animal_buy_per_turn": (1, 4),
    "goose_w": (0.3, 2.0), "cow_w": (0.2, 2.0), "sheep_w": (0.2, 2.0),
    "wheat_w": (0.3, 2.0), "carrot_w": (0.2, 2.0), "tomato_w": (0.1, 2.0),
    "melon_w": (0.3, 2.5), "straw_w": (0.0, 1.5),
    "seed_reserve": (0, 800), "plant_margin": (-5, 30), "plant_slots_max": (1, 25),
    "wheat_buffer_days": (0.5, 5.0), "wheat_buy_price_max": (20, 90),
    "feed_pickup_batch": (3, 24),
    "sell_floor_wheat": (0.2, 1.0), "sell_floor_carrot": (0.2, 1.0),
    "sell_floor_tomato": (0.2, 1.0), "sell_floor_straw": (0.1, 1.0),
    "sell_floor_melon": (0.15, 1.0), "sell_floor_egg": (0.3, 1.0),
    "sell_floor_milk": (0.1, 1.0), "sell_floor_wool": (0.1, 1.0),
    "sell_floor_fert": (0.05, 0.9),
    "sell_daily_frac": (0.15, 1.0), "endgame_day": (24, 29), "shed_pressure": (0.4, 0.95),
    "w_water_survive": (0.3, 3.0), "w_water_bonus": (0.3, 3.0), "w_harvest": (0.3, 3.0),
    "w_feed": (0.3, 4.0), "w_care": (0.1, 3.0), "w_fert_collect": (0.2, 3.0),
    "w_plant": (0.2, 4.0), "w_dig": (0.1, 3.0), "w_build": (0.3, 4.0), "w_place": (0.3, 5.0),
    "w_fertilize": (0.0, 3.0), "w_drop": (0.0, 3.0),
    "dist_decay": (0.35, 0.95), "urgency_gain": (0.5, 4.0), "drop_min_items": (3, 40),
}

KEYS = sorted(RANGES)
NOTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "notes")


def save(name, data, indent=None):
    with open(os.path.join(NOTES, name), "w") as f:
        json.dump(data, f, indent=indent)


def to_unit(params):
    out = []
    for k in KEYS:
        lo, hi = RANGES[k]
        x = float(params.get(k, PARAMS[k]))
        out.append(min(1.0, max(0.0, (x - lo) / (hi - lo))))
    return out


def from_unit(v):
    params = dict(PARAMS)
    for k, u in zip(KEYS, v):
        lo, hi = RANGES[k]
        params[k] = lo + min(1.0, max(0.0, u)) * (hi - lo)
    return params


def duel(job):
    a, b, seed = job
    wins = money = 0.0
    errors = 0
    for swap in (0, 1):
        r = play(make(b if swap else a), make(a if swap else b), seed=seed)
        mine, theirs = (r["money"][1], r["money"][0]) if swap else (r["money"][0], r["money"][1])
        errors += r["errors"][swap]
        wins += 1.0 if mine > theirs else (0.5 if mine == theirs else 0.0)
        money += mine
    return wins / 2.0, money / 2.0, errors


def score_all(pool, candidates, league, seeds):
    jobs, owner = [], []
    for i, cand in enumerate(candidates):
        for opp in league:
            for seed in seeds:
                jobs.append((cand, opp, seed))
                owner.append(i)
    results = pool.map(duel, jobs, chunksize=1) if pool else [duel(job) for job in jobs]
    n = len(candidates)
    wins = [0.0] * n
    money = [0.0] * n
    errors = [0] * n
    games = [0] * n
    for i, (w, m, e) in zip(owner, results):
        wins[i] += w
        money[i] += m
        errors[i] += e
        games[i] += 1
    return [wins[i] / games[i] for i in range(n)], [money[i] / games[i] for i in range(n)], errors


def run(gens=165, pop=32, elite_frac=0.30, n_seeds=3, n_league=2, sigma0=0.22, sigma_min=0.03,
        workers=None, resume=None, tag="cem"):
    rng = random.Random(12345)
    mean = to_unit(PARAMS)
    sigma = [sigma0] * len(KEYS)
    league = [dict(PARAMS)]
    best = {"fit": -9e9, "win": -1.0, "money": 0.0, "params": dict(PARAMS), "gen": -1}
    history = []
    start = 0

    if resume:
        try:
            with open(resume) as f:
                saved = json.load(f)
            mean, sigma, league = saved["mean"], saved["sig"], saved["league"]
            best, history = saved["best"], saved["hist"]
            start = saved["gen"] + 1
            print("resumed at gen", start)
        except FileNotFoundError:
            pass

    workers = workers or min(mp.cpu_count(), 12)
    pool = mp.Pool(workers) if workers > 1 else None
    n_elite = max(2, int(pop * elite_frac))
    print(f"pop={pop} elite={n_elite} gens={gens} league={n_league} seeds={n_seeds} "
          f"workers={workers} dims={len(KEYS)}")

    try:
        for gen in range(start, gens):
            t0 = time.time()
            seeds = [rng.randrange(1, 10 ** 6) for _ in range(n_seeds)]   # same weather for all
            opponents = league[-n_league:]

            cands = [[min(1.0, max(0.0, rng.gauss(mean[i], sigma[i]))) for i in range(len(KEYS))]
                     for _ in range(pop - 1)]
            cands.append(list(mean))
            params = [from_unit(c) for c in cands]

            wins, money, errors = score_all(pool, params, opponents, seeds)
            top_money = max(money) or 1.0
            # money is a lot less noisy than win/loss over a dozen games, so it does a
            # lot of the ranking even though the ladder only counts wins
            fit = [w + 0.30 * (m / top_money) - 0.5 * (e > 0)
                   for w, m, e in zip(wins, money, errors)]

            order = sorted(range(pop), key=lambda i: -fit[i])
            elite = [cands[i] for i in order[:n_elite]]
            mean = [sum(e[i] for e in elite) / n_elite for i in range(len(KEYS))]
            # a floor, not added on. adding it kept sigma from ever shrinking
            floor = max(sigma_min, 0.10 * max(0.0, 1.0 - gen / max(1, gens * 0.7)))
            sigma = [max(floor, (sum((e[i] - mean[i]) ** 2 for e in elite) / n_elite) ** 0.5)
                     for i in range(len(KEYS))]

            top = order[0]
            if fit[top] >= best["fit"]:
                best = {"fit": fit[top], "win": wins[top], "money": money[top],
                        "params": params[top], "gen": gen}
            league.append(from_unit(mean))
            if len(league) > 6:
                league = league[:1] + league[-5:]

            rec = {"gen": gen, "best_win": wins[top], "best_money": money[top],
                   "mean_win": sum(wins) / pop, "mean_money": sum(money) / pop,
                   "sig": sum(sigma) / len(sigma), "secs": time.time() - t0,
                   "errors": sum(errors)}
            history.append(rec)
            print(f"gen {gen:>3}  win {wins[top]:.3f}  $ {money[top]:>8.0f}  "
                  f"popwin {rec['mean_win']:.3f}  pop$ {rec['mean_money']:>8.0f}  "
                  f"sig {rec['sig']:.3f}  err {rec['errors']}  {rec['secs']:.0f}s", flush=True)

            save(tag + ".json", {"gen": gen, "mean": mean, "sig": sigma, "league": league,
                                 "best": best, "hist": history, "keys": KEYS})
            save(tag + "_mean.json", {"params": from_unit(mean)}, indent=1)
            save(tag + "_best.json", {"params": best["params"], "win": best["win"],
                                      "money": best["money"]}, indent=1)
    except KeyboardInterrupt:
        print("stopped, checkpoint is saved")
    finally:
        if pool:
            pool.close()
            pool.join()
    return best, history


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gens", type=int, default=165)
    parser.add_argument("--pop", type=int, default=32)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--league", type=int, default=2)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--tag", default="cem")
    parser.add_argument("--resume", default=None)
    args = parser.parse_args()
    run(gens=args.gens, pop=args.pop, n_seeds=args.seeds, n_league=args.league,
        workers=args.workers or None, tag=args.tag, resume=args.resume)
