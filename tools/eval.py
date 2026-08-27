import argparse
import itertools
import json
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.sim import play


def load_agent(spec):
    if spec in ("starter", "random", "pass"):
        from kaggle_environments.envs.kaggriculture import kaggriculture as K
        return K.agents[spec]
    from main import make
    if spec is None:
        return make()
    with open(spec) as f:
        saved = json.load(f)
    return make(saved.get("params", saved))


def play_one(job):
    a, b, seed = job
    r = play(load_agent(a), load_agent(b), seed=seed)
    return r["money"][0], r["money"][1], r["errors"]


def round_robin(specs, seeds, workers=None):
    # every pair plays both seats on the same seeds
    jobs, pairs = [], []
    for i, j in itertools.combinations(range(len(specs)), 2):
        for seed in seeds:
            jobs.append((specs[i], specs[j], seed))
            pairs.append((i, j))
            jobs.append((specs[j], specs[i], seed))
            pairs.append((j, i))
    workers = workers or min(mp.cpu_count(), 12)
    if workers > 1:
        with mp.Pool(workers) as pool:
            results = pool.map(play_one, jobs, chunksize=1)
    else:
        results = [play_one(job) for job in jobs]

    n = len(specs)
    points = [[0.0] * n for _ in range(n)]
    games = [[0] * n for _ in range(n)]
    money = [0.0] * n
    played = [0] * n
    errors = [0] * n
    for (i, j), (mine, theirs, err) in zip(pairs, results):
        points[i][j] += 1.0 if mine > theirs else (0.5 if mine == theirs else 0.0)
        points[j][i] += 1.0 if theirs > mine else (0.5 if mine == theirs else 0.0)
        games[i][j] += 1
        games[j][i] += 1
        money[i] += mine
        money[j] += theirs
        played[i] += 1
        played[j] += 1
        errors[i] += err[0]
        errors[j] += err[1]
    return {
        "win": [sum(points[i]) / max(1, sum(games[i])) for i in range(n)],
        "money": [money[i] / max(1, played[i]) for i in range(n)],
        "vs": [[points[i][j] / games[i][j] if games[i][j] else None for j in range(n)]
               for i in range(n)],
        "err": errors, "nseeds": len(seeds),
    }


def show(res, names):
    order = sorted(range(len(names)), key=lambda i: -res["win"][i])
    width = max(len(name) for name in names) + 1
    print(f"{'agent':<{width}} {'win%':>6} {'mean $':>10} {'err':>4}")
    for i in order:
        print(f"{names[i]:<{width}} {100*res['win'][i]:>6.1f} {res['money'][i]:>10,.0f} "
              f"{res['err'][i]:>4}")
    print(f"({res['nseeds']} seeds, both seats)")


def trace(first, second, seed=1, me=0, config=None):
    # one line per day so you can see what the bot is actually doing
    rows = []
    seen = {"day": -1}

    def hook(env, step):
        obs = env.state[0].observation
        if obs["hour"] != 3 or obs["day"] == seen["day"]:
            return
        seen["day"] = obs["day"]
        farm = obs["farms"][me]
        private = env.state[me].observation["private"]
        crops, animals = {}, {}
        empty = weeds = built = 0
        for row in farm["tiles"]:
            for t in row:
                if t is None:
                    empty += 1
                elif not isinstance(t, dict):
                    pass
                elif t.get("kind") == "WEED":
                    weeds += 1
                elif t.get("kind") == "PLANT":
                    crops[t["crop"]] = crops.get(t["crop"], 0) + 1
                elif "animal" in t:
                    animals[t["animal"]] = animals.get(t["animal"], 0) + 1
                else:
                    built += 1
        rows.append({"day": obs["day"], "money": round(farm["money"]),
                     "opp": round(obs["farms"][1 - me]["money"]),
                     "land": len(farm["unlocked_quadrants"]), "hands": farm["hires_today"],
                     "empty": empty, "weeds": weeds, "struct": built, "crops": crops,
                     "animals": animals,
                     "shed": {k: v for k, v in private["shed"].items() if v},
                     "prices": dict(obs["market"]["prices"])})

    r = play(first, second, seed=seed, config=config, hook=hook)
    return rows, r


def dump(rows, r):
    print(f"{'d':>2} {'money':>7} {'opp':>7} {'L':>1} {'hd':>2} {'mt':>3} {'wd':>2} "
          f"{'st':>2}  {'crops':<34} {'animals':<24} prices")
    for row in rows:
        prices = " ".join(f"{k[:2]}{v}" for k, v in row["prices"].items())
        print(f"{row['day']:>2} {row['money']:>7} {row['opp']:>7} {row['land']:>1} "
              f"{row['hands']:>2} {row['empty']:>3} {row['weeds']:>2} {row['struct']:>2}  "
              f"{str(row['crops']):<34} {str(row['animals']):<24} {prices}")
    print("FINAL", r["money"], "errors", r["errors"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("agents", nargs="*", default=["starter", "bot"])
    parser.add_argument("--seeds", type=int, default=12)
    parser.add_argument("--seed0", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--trace", type=int, default=0)
    args = parser.parse_args()

    if args.trace:
        from main import make
        from kaggle_environments.envs.kaggriculture import kaggriculture as K
        rows, r = trace(make(), K.agents["starter"], seed=args.trace)
        dump(rows, r)
        sys.exit()

    specs = [None if name == "bot" else name for name in args.agents]
    names = ["bot" if s is None else s.replace(".json", "") for s in specs]
    res = round_robin(specs, list(range(args.seed0, args.seed0 + args.seeds)), args.workers or None)
    show(res, names)
