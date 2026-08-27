import inspect
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kaggle_environments.utils import structify
from kaggle_environments.envs.kaggriculture import kaggriculture as K

# calls the real interpreter directly and skips the deepcopy/schema stuff env.run does.
# about 65x faster, check.py makes sure the numbers come out the same

DEFAULTS = {
    "episodeSteps": 720, "actTimeout": 1, "runTimeout": 9600, "boardSize": 10,
    "startingMoney": 3000, "maxMarketOrdersPerTurn": 10, "turnsPerDay": 24,
    "shedCapacity": 100, "weedSpawnChance": 0.005, "townShopUnlockInterval": 3,
    "townShopSellInterval": 4, "townCenterSellInterval": 24, "seed": None,
    "farmHandCostMult": 1, "marketParams": {},
}


def fresh_state(n):
    state = []
    for i in range(n):
        state.append(structify({
            "action": {"farmer": ["PASS"], "hands": [], "market": []},
            "reward": 0, "info": {}, "status": "ACTIVE",
            "observation": {"player": i, "step": 0, "remainingOverageTime": 60,
                            "farms": [], "private": {}, "market": {}, "town": {},
                            "day": 0, "hour": 0},
        }))
    return state


class Env:
    def __init__(self, config=None, seed=None):
        conf = dict(DEFAULTS)
        if config:
            conf.update(config)
        if seed is not None:
            conf["seed"] = seed
        self.configuration = structify(conf)
        self.info = {}
        self.done = False
        self.steps = []
        self.state = fresh_state(2)
        K.interpreter(self.state, self)
        self.state[0].observation.step = 0


def wrap(agent):
    try:
        n = len(inspect.signature(agent).parameters)
    except (TypeError, ValueError):
        n = 1
    return (lambda obs, conf: agent(obs, conf)) if n >= 2 else (lambda obs, conf: agent(obs))


def play(first, second, seed=None, config=None, hook=None, raise_errors=False):
    env = Env(config, seed)
    conf = env.configuration
    agents = [wrap(first), wrap(second)]
    errors = [0, 0]
    first_error = [None, None]

    for step in range(int(conf.episodeSteps) - 1):
        for i, s in enumerate(env.state):
            s.observation.step = step
            try:
                action = agents[i](s.observation, conf)
            except Exception:
                if raise_errors:
                    raise
                errors[i] += 1
                if first_error[i] is None:
                    first_error[i] = traceback.format_exc()
                action = {"farmer": ["PASS"], "hands": [], "market": []}
            s.action = action
        K.interpreter(env.state, env)
        env.state[0].observation.step = step + 1
        if hook:
            hook(env, step)

    money = [float(f["money"]) for f in env.state[0].observation.farms]
    return {"money": money, "errors": errors, "first_error": first_error,
            "seed": env.info.get("seed"), "env": env,
            "shops": list(env.state[0].observation.town["unlocked_shops"])}
