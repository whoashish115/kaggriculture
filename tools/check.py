import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kaggle_environments import make as kaggle_make
from kaggle_environments.envs.kaggriculture import kaggriculture as K

import main as M
from tools.sim import Env, play

UNIT_OPS = {"NORTH", "SOUTH", "EAST", "WEST", "PASS", "PICKUP", "PLANT", "WATER",
            "HARVEST", "FERTILIZE", "BUILD_COOP", "BUILD_PASTURE", "DIG", "PLACE",
            "FEED", "COLLECT_FERTILIZER", "CARE", "DROP"}
MARKET_OPS = {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL", "HIRE", "BUY_LAND"}


def same_as_real_env():
    # if sim.py drifts from the real game, training on it is worthless
    for seed in (1, 7, 42):
        env = kaggle_make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed})
        env.run(["starter", "starter"])
        want = [float(s.reward) for s in env.steps[-1]]
        got = play(K.agents["starter"], K.agents["starter"], seed=seed)
        assert want == got["money"], (seed, want, got["money"])
        real = env.steps[-1][0].observation
        ours = got["env"].state[0].observation
        assert json.dumps(real["farms"], sort_keys=True) == json.dumps(ours["farms"], sort_keys=True)
        assert json.dumps(real["market"], sort_keys=True) == json.dumps(ours["market"], sort_keys=True)
        assert real["town"]["unlocked_shops"] == ours["town"]["unlocked_shops"]
    print("ok  sim matches the real env")


def rules_match():
    # main.py keeps its own copy of the tables, this catches kaggle changing the economy
    for name, crop in K.CROPS.items():
        ours = M.CROPS[name]
        assert (ours["seed"], ours["first"], ours["peak"], ours["every"], ours["max"],
                ours["ongoing"]) == \
               (crop["seed"], crop["first_yield_day"], crop["max_yield_day"], crop["interval"],
                crop["max_yield"], crop["ongoing"]), name
    for name, animal in K.ANIMALS.items():
        ours = M.ANIMALS[name]
        assert (ours["cost"], ours["home"], ours["first"], ours["every"], ours["held"],
                ours["product"]) == \
               (animal["cost"], animal["structure"], animal["first_yield_day"], animal["interval"],
                animal["max_held"], animal["product"]), name
    assert M.PRODUCTS == K.PRODUCTS
    assert M.LAND_PRICES == K.LAND_PRICES
    assert M.MARKET_START == K.MARKET_I0
    for item in K.PRODUCTS:
        mp = K.MARKET_PARAMS[item]
        assert M.MARKET[item] == (mp["base"], mp["T"], mp["below_func"], mp["below_target"],
                                  mp["above_func"], mp["above_target"]), item
        for stock in range(K.MARKET_I0 - 2000, K.MARKET_I0 + 2001, 3):
            assert M.price(item, stock) == K.market_price(item, stock), (item, stock)
    for n in range(20):
        assert M.hire_cost(n) == K._hire_cost(n)
    for size in (8, 10, 12):
        assert M.shed_tiles(size) == K._shed_access_tiles(size)
    for name, (harvest_at, days_used, amount) in M.GROW.items():
        assert harvest_at >= K.CROPS[name]["first_yield_day"] and days_used == harvest_at + 1
        assert amount <= K.CROPS[name]["max_yield"]
    print("ok  rules match the simulator")


def legal_and_fast():
    env = Env(seed=99)
    bots = [M.Bot(), M.Bot()]
    worst = 0.0
    for step in range(719):
        for i, s in enumerate(env.state):
            s.observation.step = step
            t0 = time.perf_counter()
            action = bots[i].act(s.observation, env.configuration)
            worst = max(worst, time.perf_counter() - t0)
            assert set(action) == {"farmer", "hands", "market"}
            assert action["farmer"][0] in UNIT_OPS
            assert len(action["hands"]) == len(s.observation.farms[i]["hands"])
            for move in action["hands"]:
                assert move[0] in UNIT_OPS, move
            assert len(action["market"]) <= 10
            for order in action["market"]:
                assert order[0] in MARKET_OPS, order
                if order[0] != "HIRE" and order[0] != "BUY_LAND":
                    assert len(order) == 3 and int(order[2]) > 0, order
            s.action = action
        K.interpreter(env.state, env)
        env.state[0].observation.step = step + 1
    assert worst < 0.25, worst
    print(f"ok  legal actions, worst turn {worst*1000:.1f}ms (limit 1000ms)")


def beats_starter():
    for seed in (1, 2, 3, 4, 5):
        r = play(M.make(), K.agents["starter"], seed=seed)
        assert r["errors"] == [0, 0], r["first_error"]
        assert r["money"][0] > r["money"][1], (seed, r["money"])
    print("ok  beats starter 5/5")


def weird_configs():
    # smaller board, no cash, tiny shed etc. must not throw
    for conf in ({"boardSize": 8, "episodeSteps": 240},
                 {"turnsPerDay": 12, "episodeSteps": 240},
                 {"startingMoney": 0, "episodeSteps": 240},
                 {"shedCapacity": 10, "episodeSteps": 240},
                 {"farmHandCostMult": 5, "episodeSteps": 240},
                 {"maxMarketOrdersPerTurn": 1, "episodeSteps": 240}):
        r = play(M.make(), M.make(), config=conf, raise_errors=True)
        assert r["errors"] == [0, 0], conf
    print("ok  odd configs")


def submits_clean():
    # same game kaggle runs when you upload, you vs a copy of you
    env = kaggle_make("kaggriculture", configuration={"episodeSteps": 720}, debug=True)
    env.run(["main.py", "main.py"])
    last = env.steps[-1]
    assert all(s.status == "DONE" for s in last), [s.status for s in last]
    noise = [log for turn in env.logs for log in turn if log.get("stderr") or log.get("stdout")]
    assert not noise, noise[:2]
    slowest = max(log["duration"] for turn in env.logs for log in turn if "duration" in log)
    assert slowest < 1.0, slowest
    # kaggle runs the last function in the file. if that stops being agent() the bot
    # passes all game and still shows DONE, so check it made money
    assert min(s.reward for s in last) > 20000, ("agent did nothing", [s.reward for s in last])
    print(f"ok  validation episode {[s.reward for s in last]}, slowest turn {slowest:.3f}s")


if __name__ == "__main__":
    rules_match()
    same_as_real_env()
    legal_and_fast()
    beats_starter()
    weird_configs()
    submits_clean()
    print("all good")
