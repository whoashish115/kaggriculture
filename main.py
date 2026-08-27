import math

CROPS = {
    "WHEAT":      {"seed": 10, "first": 2, "peak": 4, "every": 0, "max": 6, "ongoing": False},
    "CARROT":     {"seed": 20, "first": 2, "peak": 3, "every": 0, "max": 4, "ongoing": False},
    "TOMATO":     {"seed": 50, "first": 8, "peak": 8, "every": 1, "max": 4, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first": 10, "peak": 10, "every": 2, "max": 4, "ongoing": True},
    "MELON":      {"seed": 80, "first": 10, "peak": 12, "every": 0, "max": 6, "ongoing": False},
}

ANIMALS = {
    "GOOSE": {"cost": 300, "home": "COOP",    "first": 4, "every": 1, "held": 4, "product": "EGG"},
    "COW":   {"cost": 400, "home": "PASTURE", "first": 8, "every": 2, "held": 6, "product": "MILK"},
    "SHEEP": {"cost": 500, "home": "PASTURE", "first": 6, "every": 3, "held": 6, "product": "WOOL"},
}

PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

MARKET_START = 10000

# base, T, curve under start, target under, curve over start, target over
MARKET = {
    "WHEAT":      (25, 400, "sqrt", 0.80, "log", 0.20),
    "CARROT":     (35, 450, "hinge", 1.00, "sqrt", 0.70),
    "TOMATO":     (60, 200, "hinge", 0.40, "sqrt", 0.60),
    "STRAWBERRY": (120, 100, "sqrt", 0.70, "linear", 1.60),
    "MELON":      (250, 300, "log", 0.20, "sq", 3.60),
    "EGG":        (50, 332, "hinge", 0.40, "log", 0.20),
    "MILK":       (160, 122, "sqrt", 0.60, "linear", 1.60),
    "WOOL":       (200, 105, "log", 0.20, "sq", 3.20),
    "FERTILIZER": (100, 200, "linear", 0.40, "linear", 0.40),
}

# harvest day, days on the tile, units if you water it right
GROW = {
    "WHEAT":      (4, 5, 4),
    "CARROT":     (3, 4, 3),
    "TOMATO":     (11, 12, 4),
    "STRAWBERRY": (16, 17, 4),
    "MELON":      (10, 11, 6),
}

LAND_PRICES = [1000, 2000, 4000]

SHORT = {"WHEAT": "wheat", "CARROT": "carrot", "TOMATO": "tomato", "STRAWBERRY": "straw",
         "MELON": "melon", "EGG": "egg", "MILK": "milk", "WOOL": "wool", "FERTILIZER": "fert"}
CROP_WEIGHT = {"WHEAT": "wheat_w", "CARROT": "carrot_w", "TOMATO": "tomato_w",
               "STRAWBERRY": "straw_w", "MELON": "melon_w"}
ANIMAL_WEIGHT = {"GOOSE": "goose_w", "COW": "cow_w", "SHEEP": "sheep_w"}
# fed and cared for every day
PER_DAY = {name: (1.0 + a["every"]) / a["every"] for name, a in ANIMALS.items()}

PARAMS = {"animal_buy_per_turn": 1.3352, "animal_last_day": 21.4387, "animal_margin": 643.7954,
          "animal_reserve": 1105.1625, "carrot_w": 0.7614, "cow_w": 1.2263,
          "dist_decay": 0.4406, "drop_min_items": 13.5548, "endgame_day": 26.8204,
          "feed_pickup_batch": 3.8186, "goose_w": 0.4979, "hire_budget_frac": 0.212,
          "hire_min_budget": 243.7976, "hire_min_day0": 6.5213, "land_last_day": 25.103,
          "land_reserve_1": 340.069, "land_reserve_2": 1360.7481, "land_reserve_3": 2986.7152,
          "max_animals": 32.8543, "max_hands": 11.4216, "melon_w": 0.4926,
          "plant_margin": -2.9423, "plant_slots_max": 1.408, "seed_reserve": 110.1074,
          "sell_daily_frac": 0.5849, "sell_floor_carrot": 0.55, "sell_floor_egg": 0.8587,
          "sell_floor_fert": 0.2756, "sell_floor_melon": 0.4105, "sell_floor_milk": 0.2373,
          "sell_floor_straw": 0.1423, "sell_floor_tomato": 0.5178, "sell_floor_wheat": 0.4157,
          "sell_floor_wool": 0.5618, "shed_pressure": 0.4399, "sheep_w": 1.0955,
          "straw_w": 1.3564, "tomato_w": 1.1424, "travel_mult": 2.9056, "urgency_gain": 1.1108,
          "w_build": 0.975, "w_care": 1.0082, "w_dig": 0.1973, "w_drop": 2.3792,
          "w_feed": 3.0428, "w_fert_collect": 1.7284, "w_fertilize": 0.4672,
          "w_harvest": 0.6947, "w_place": 1.23, "w_plant": 0.312, "w_water_bonus": 1.6847,
          "w_water_survive": 0.4063, "wheat_buffer_days": 1.4509,
          "wheat_buy_price_max": 60.3856, "wheat_w": 0.9114}


def curve(shape, x, T):
    if x < 0:
        x = 0.0
    if shape == "linear":
        return x
    if shape == "sq":
        return x * x
    if shape == "sqrt":
        return math.sqrt(x)
    if shape == "log":
        return math.log(1.0 + x)
    if shape == "hinge":
        if not T or T <= 0:
            return x
        u = x / T
        over = u - 1.0
        return u + 8.0 * (over * over if over > 0 else 0.0)
    return x


_scale = {}


def price(item, stock):
    base, T, under, under_target, over, over_target = MARKET[item]
    if stock < MARKET_START:
        key = (item, 0)
        if key not in _scale:
            _scale[key] = under_target * base / curve(under, T, T)
        v = base + _scale[key] * curve(under, MARKET_START - stock, T)
    else:
        key = (item, 1)
        if key not in _scale:
            _scale[key] = over_target * base / curve(over, T, T)
        v = base - _scale[key] * curve(over, stock - MARKET_START, T)
    v = int(round(v))
    return v if v > 1 else 1


def hire_cost(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def shed_tiles(size):
    mid = size // 2
    return [(mid - 1, mid - 1), (mid, mid - 1), (mid - 1, mid), (mid, mid)]


def setting(config, key, default):
    if config is None:
        return default
    try:
        v = config[key] if isinstance(config, dict) else getattr(config, key, default)
    except Exception:
        return default
    return default if v is None else v


def units_left(tile, day):
    crop = CROPS[tile["crop"]]
    age = day - tile["planted_day"]
    if not crop["ongoing"]:
        start = (crop["peak"] + 1) // 2
        n = crop["peak"] - (age if age > start - 1 else start - 1)
        if n < 0:
            n = 0
        return min(crop["max"], tile["yield_units"] + n)
    if age < crop["first"]:
        done = 0
    else:
        done = (age - crop["first"]) // crop["every"] + 1
    return tile["yield_units"] + max(0, crop["max"] - done)


def fertilize_gain(tile, day, crop):
    # fertilizer lasts 3 days
    age = day - tile["planted_day"]
    if not crop["ongoing"]:
        start = (crop["peak"] + 1) // 2
        lo = age if age > start else start
        hi = crop["peak"] if crop["peak"] < age + 2 else age + 2
        n = hi - lo + 1
        if n < 0:
            n = 0
        return min(n, crop["max"] - tile["yield_units"])
    if age + 2 < crop["first"]:
        return 0
    return min(3 // max(1, crop["every"]), crop["max"])


def animal_value(home, days_left, marginal, fert_price):
    best = 0.0
    for name, a in ANIMALS.items():
        if a["home"] != home:
            continue
        days = days_left - a["first"]
        if days < 0:
            days = 0
        total = PER_DAY[name] * days
        v = total * marginal(a["product"], total * 0.5) + days_left * fert_price
        if v > best:
            best = v
    return best


def can_do(job, bag):
    needs = job[4]
    if needs is None:
        return True
    if isinstance(needs, tuple):
        if needs[0] == "NOTHAVE":
            return bag.get(needs[1], 0) == 0
        for name, a in ANIMALS.items():
            if a["home"] == needs[1] and bag.get(name, 0) > 0:
                return True
        return False
    return bag.get(needs, 0) > 0


def walk(x, y, to_x, to_y):
    dx, dy = to_x - x, to_y - y
    if abs(dx) >= abs(dy):
        return ["EAST"] if dx > 0 else ["WEST"]
    return ["SOUTH"] if dy > 0 else ["NORTH"]


def sell_amount(item, stock, have, min_price):
    if have <= 0 or price(item, stock) < min_price:
        return 0
    lo, hi = 1, int(have)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if price(item, stock + mid - 1) >= min_price:
            lo = mid
        else:
            hi = mid - 1
    return lo


class Bot:
    def __init__(self, params=None):
        self.p = dict(PARAMS)
        if params:
            self.p.update(params)
        self.day = -1
        self.want_hands = 0
        self.claims = {}
        self.decay = [self.p["dist_decay"] ** i for i in range(41)]

    def act(self, obs, config=None):
        p = self.p
        turns = int(setting(config, "turnsPerDay", 24))
        size = int(setting(config, "boardSize", 10))
        shed_cap = int(setting(config, "shedCapacity", 100))
        max_orders = int(setting(config, "maxMarketOrdersPerTurn", 10))
        hand_mult = int(setting(config, "farmHandCostMult", 1))
        last_day = (int(setting(config, "episodeSteps", 720)) - 2) // turns

        me = obs["player"]
        farm = obs["farms"][me]
        private = obs["private"]
        shed, seeds, bags = private["shed"], private["seeds"], private["inventories"]
        stock = obs["market"]["inventory"]
        day, hour = obs["day"], obs["hour"]
        step = day * turns + hour
        money = farm["money"]

        days_left = last_day - day
        if days_left < 0:
            days_left = 0
        final = day >= last_day
        endgame = day >= p["endgame_day"]
        urgency = 1.0 + p["urgency_gain"] * (hour / max(1, turns - 1)) ** 2

        if day != self.day:
            self.day = day
            self.claims = {}
            self.want_hands = 0

        plants, animals, empty, weeds, buildings = [], [], [], [], []
        coming = dict.fromkeys(PRODUCTS, 0.0)
        for y, row in enumerate(farm["tiles"]):
            for x, t in enumerate(row):
                if t is None:
                    empty.append((x, y))
                    continue
                if not isinstance(t, dict):
                    continue
                kind = t.get("kind")
                if kind == "WEED":
                    weeds.append((x, y))
                elif kind == "PLANT":
                    plants.append((x, y, t))
                    coming[t["crop"]] += units_left(t, day)
                elif "animal" in t:
                    animals.append((x, y, t))
                    a = ANIMALS[t["animal"]]
                    coming[a["product"]] += t["yield_units"] + PER_DAY[t["animal"]] * days_left
                    coming["FERTILIZER"] += days_left
                else:
                    buildings.append((x, y, kind))

        # animals we bought but havent put down yet still count as supply
        for name, a in ANIMALS.items():
            n = shed.get(name, 0) + sum(b.get(name, 0) for b in bags)
            if n:
                days = days_left - a["first"]
                if days < 0:
                    days = 0
                coming[a["product"]] += n * PER_DAY[name] * days
                coming["FERTILIZER"] += n * days_left
        for k, v in shed.items():
            if k in coming:
                coming[k] += v
        for b in bags:
            for k, v in b.items():
                if k in coming:
                    coming[k] += v

        def marginal(item, extra=0.0):
            return price(item, stock[item] + coming[item] + extra)

        prices = {k: price(k, stock[k]) for k in PRODUCTS}
        fert_price = prices["FERTILIZER"]

        n_animals = len(animals)
        wheat_carried = sum(b.get("WHEAT", 0) for b in bags)
        wheat_shed = shed.get("WHEAT", 0)
        wheat_keep = int(n_animals * p["wheat_buffer_days"])
        hungry = [t for _, _, t in animals if not t["fed_today"]]

        crop, crop_score = None, 0.0
        if not endgame:
            for name, (harvest_at, days_used, amount) in GROW.items():
                if day + harvest_at > last_day:
                    continue
                profit = amount * marginal(name, amount * 0.5) - CROPS[name]["seed"]
                score = profit / days_used * p[CROP_WEIGHT[name]]
                if score > crop_score:
                    crop, crop_score = name, score
            if crop_score < p["plant_margin"]:
                crop = None
        plant_value = 0.0
        if crop:
            amount = GROW[crop][2]
            plant_value = amount * marginal(crop, amount * 0.5) - CROPS[crop]["seed"]

        # every job on the farm, priced in $
        jobs = {}

        def add(kind, x, y, value, arg=None, needs=None):
            if value <= 0:
                return
            key = (kind, x, y)
            old = jobs.get(key)
            if old is None or value > old[3]:
                jobs[key] = (kind, x, y, value, needs, arg)

        for x, y, t in plants:
            info = CROPS[t["crop"]]
            harvest_at = GROW[t["crop"]][0]
            age = day - t["planted_day"]
            each = marginal(t["crop"])
            ready = t["yield_units"]

            if not t["watered_today"]:
                v = 0.0
                if not info["ongoing"]:
                    start = (info["peak"] + 1) // 2
                    if start <= age <= info["peak"] and ready < info["max"]:
                        gain = 2 if t.get("fertilized_until_day", -1) >= day else 1
                        v = min(gain, info["max"] - ready) * each * p["w_water_bonus"]
                elif t.get("fertilized_until_day", -1) >= day and age >= info["first"]:
                    v = each * p["w_water_bonus"]
                if not final and t["consecutive_unwatered"] >= 1:
                    # it dies tonight if nobody waters it
                    save = units_left(t, day) * each * p["w_water_survive"] * urgency
                    if save > v:
                        v = save
                add("WATER", x, y, v)

            if ready > 0 and age >= info["first"]:
                dies = t.get("max_lifespan_step", -1)
                if (age >= harvest_at or ready >= info["max"] or (0 <= dies <= step)
                        or day + (harvest_at - age) > last_day or final):
                    add("HARVEST", x, y,
                        ready * each * p["w_harvest"] * (urgency if final else 1.0))

            if not final and p["w_fertilize"] > 0 and t.get("fertilized_until_day", -1) < day:
                gain = fertilize_gain(t, day, info)
                if gain > 0:
                    add("FERTILIZE", x, y, (gain * each - fert_price) * p["w_fertilize"],
                        needs="FERTILIZER")

        for x, y, t in animals:
            a = ANIMALS[t["animal"]]
            each = marginal(a["product"])
            if t["yield_units"] > 0:
                full = 1.6 if t["yield_units"] >= a["held"] else 1.0
                add("HARVEST", x, y,
                    t["yield_units"] * each * p["w_harvest"] * full * (urgency if final else 1.0))
            if t.get("fertilizer_available"):
                add("COLLECT_FERTILIZER", x, y,
                    fert_price * p["w_fert_collect"] * (urgency if final else 1.0))
            if final:
                continue
            if not t["fed_today"]:
                v = each * PER_DAY[t["animal"]] * 0.5
                if t["consecutive_unfed"] >= 1:
                    v = (v + (PER_DAY[t["animal"]] * each + fert_price) * days_left) * urgency
                add("FEED", x, y, v * p["w_feed"], needs="WHEAT")
            if not t["cared_today"] and (t["fed_today"] or wheat_shed + wheat_carried > 0):
                add("CARE", x, y, each * p["w_care"])

        # empty tiles: house any animal we own first, then plant
        built = {"COOP": 0, "PASTURE": 0}
        for _, _, kind in buildings:
            built[kind] += 1
        need = {"COOP": 0, "PASTURE": 0}
        for name, a in ANIMALS.items():
            need[a["home"]] += shed.get(name, 0) + sum(b.get(name, 0) for b in bags)
        need = {k: max(0, need[k] - built[k]) for k in need}

        slots = 0
        if crop and hour < turns - 2 and not final:
            afford = int(max(0.0, money - p["seed_reserve"]) // CROPS[crop]["seed"])
            slots = int(min(len(empty), seeds.get(crop, 0) + min(afford, p["plant_slots_max"])))
        mid = size // 2
        empty.sort(key=lambda e: abs(e[0] - mid + 0.5) + abs(e[1] - mid + 0.5))
        for (x, y) in empty:
            placed = False
            for home in ("COOP", "PASTURE"):
                if need[home] > 0:
                    value = animal_value(home, days_left, marginal, fert_price)
                    add("BUILD_" + home, x, y, value * p["w_build"], arg=home)
                    need[home] -= 1
                    placed = True
                    break
            if not placed and slots > 0:
                add("PLANT", x, y, plant_value * p["w_plant"], arg=crop)
                slots -= 1

        for (x, y, kind) in buildings:
            add("PLACE", x, y, animal_value(kind, days_left, marginal, fert_price) * p["w_place"],
                arg=[name for name, a in ANIMALS.items() if a["home"] == kind],
                needs=("ANIMAL", kind))

        if not final:
            dig = max(plant_value * 0.8, 5.0) * p["w_dig"]
            for (x, y) in weeds:
                add("DIG", x, y, dig)

        units = [(0, farm["farmer"][0], farm["farmer"][1])]
        for i, hand in enumerate(farm["hands"]):
            units.append((i + 1, hand[0], hand[1]))

        spots = shed_tiles(size)
        moves = {}
        taken = set()

        # shed pickups are jobs too, otherwise nobody walks back for feed
        wheat_needed = len(hungry) - wheat_carried
        want_fert = any(j[0] == "FERTILIZE" for j in jobs.values())
        pickups = []
        if not final and wheat_needed > 0 and wheat_shed > 0:
            top = max((j[3] for j in jobs.values() if j[0] == "FEED"), default=0.0)
            n = int(min(p["feed_pickup_batch"], wheat_shed, max(1, wheat_needed)))
            if top > 0 and n > 0:
                pickups.append(("WHEAT", n, top * 0.9, max(1, min(4, -(-wheat_needed // n)))))
        if not final:
            for name, a in ANIMALS.items():
                have = shed.get(name, 0)
                if have > 0 and (buildings or empty):
                    value = animal_value(a["home"], days_left, marginal, fert_price)
                    pickups.append((name, min(3, have), value * 0.9, max(1, min(3, have))))
            if want_fert and shed.get("FERTILIZER", 0) > 0:
                top = max((j[3] for j in jobs.values() if j[0] == "FERTILIZE"), default=0.0)
                pickups.append(("FERTILIZER", 3, top * 0.9, 1))
        for (item, n, value, n_spots) in pickups:
            for (sx, sy) in spots[:n_spots]:
                add("PICKUP:" + item, sx, sy, value, arg=(item, n), needs=("NOTHAVE", item))

        # bring stuff back to the shed so it can be sold during the day
        if p["w_drop"] > 0:
            for (i, ux, uy) in units:
                bag = bags[i] if i < len(bags) else {}
                carrying = sum(v for k, v in bag.items() if k in PRODUCTS)
                if carrying < p["drop_min_items"] and not (final and carrying > 0):
                    continue
                worth = sum(v * prices.get(k, 0) for k, v in bag.items() if k in PRODUCTS)
                sx, sy = min(spots, key=lambda s: abs(s[0] - ux) + abs(s[1] - uy))
                add("DROP", sx, sy, worth * (4.0 * urgency if final else 0.14) * p["w_drop"])

        seeds_left = dict(seeds)
        decay = self.decay
        job_list = list(jobs.values())

        for (i, ux, uy) in units:
            bag = bags[i] if i < len(bags) else {}
            claim = self.claims.get(i)
            pick = None
            if claim is not None and claim in jobs and claim not in taken:
                job = jobs[claim]
                if can_do(job, bag):
                    pick = job
            if pick is None:
                best = 0.0
                for job in job_list:
                    key = (job[0], job[1], job[2])
                    if key in taken or not can_do(job, bag):
                        continue
                    dist = abs(job[1] - ux) + abs(job[2] - uy)
                    score = job[3] * decay[dist] if dist < 41 else 0.0
                    if score > best:
                        pick, best = job, score
            if pick is None:
                self.claims.pop(i, None)
                moves[i] = ["PASS"]
                continue
            key = (pick[0], pick[1], pick[2])
            taken.add(key)
            self.claims[i] = key
            if ux != pick[1] or uy != pick[2]:
                moves[i] = walk(ux, uy, pick[1], pick[2])
                continue
            kind = pick[0]
            if kind == "PLANT":
                if seeds_left.get(pick[5], 0) > 0:
                    seeds_left[pick[5]] -= 1
                    moves[i] = ["PLANT", pick[5]]
                else:
                    moves[i] = ["PASS"]
            elif kind[:7] == "PICKUP:":
                moves[i] = ["PICKUP", pick[5][0], int(pick[5][1])]
            elif kind == "PLACE":
                animal = None
                for name in pick[5]:
                    if bag.get(name, 0) > 0:
                        animal = name
                        break
                moves[i] = ["PLACE", animal] if animal else ["PASS"]
            else:
                moves[i] = [kind]
            if kind in ("HARVEST", "COLLECT_FERTILIZER", "DIG", "PLACE", "FERTILIZE", "DROP") \
                    or kind[:6] == "BUILD_":
                self.claims.pop(i, None)

        # only buy seed for tiles somebody is actually going to
        seed_want = {}
        if crop:
            n = sum(1 for j in job_list if j[0] == "PLANT")
            if n:
                seed_want[crop] = n

        return {
            "farmer": moves.get(0, ["PASS"]),
            "hands": [moves.get(i + 1, ["PASS"]) for i in range(len(farm["hands"]))],
            "market": self.trade(farm, private, stock, prices, marginal, money, day, hour, turns,
                                 days_left, endgame, final, max_orders, shed_cap, shed, seeds,
                                 seed_want, n_animals, wheat_keep, empty, buildings, hand_mult,
                                 jobs),
        }

    def trade(self, farm, private, stock, prices, marginal, money, day, hour, turns, days_left,
              endgame, final, max_orders, shed_cap, shed, seeds, seed_want, n_animals,
              wheat_keep, empty, buildings, hand_mult, jobs):
        p = self.p
        orders = []
        cash = money

        # hire at hour 0 so the hands get a whole day
        if hour == 0:
            self.want_hands = self.hands_wanted(jobs, farm, money, turns, final, hand_mult)
        if hour <= 1 and self.want_hands > farm["hires_today"] and not final:
            budget = max(p["hire_min_budget"], money * p["hire_budget_frac"])
            spent = 0.0
            for i in range(self.want_hands - farm["hires_today"]):
                cost = hand_mult * hire_cost(farm["hires_today"] + i)
                if spent + cost > budget or cash - spent < cost or len(orders) >= max_orders - 1:
                    break
                spent += cost
                orders.append(["HIRE"])
            cash -= spent

        used = sum(shed.values())
        crowded = used >= shed_cap * p["shed_pressure"]
        to_sell = []
        for item in PRODUCTS:
            have = shed.get(item, 0)
            if item == "WHEAT" and not endgame:
                have -= wheat_keep
            if have > 0:
                to_sell.append((have * prices[item], item, have))
        to_sell.sort(reverse=True)
        for _, item, have in to_sell:
            if len(orders) >= max_orders:
                break
            if endgame or crowded or final:
                min_price, limit = 1, have
            else:
                min_price = max(1, int(p["sell_floor_" + SHORT[item]] * MARKET[item][0]))
                limit = max(1, int(have * p["sell_daily_frac"] + 0.999))
            n = sell_amount(item, stock[item], min(have, limit), min_price)
            if n > 0:
                orders.append(["SELL", item, n])
                cash += n * prices[item]

        if final:
            return orders[:max_orders]

        wheat_have = shed.get("WHEAT", 0) + sum(b.get("WHEAT", 0) for b in private["inventories"])

        # feed first, a starved animal is 300-500 down the drain
        if len(orders) < max_orders and n_animals > 0:
            short = int(n_animals * p["wheat_buffer_days"]) - wheat_have
            wheat_price = price("WHEAT", stock["WHEAT"] - 1)
            room = shed_cap - used
            if short > 0 and wheat_price <= p["wheat_buy_price_max"] and room > 0:
                n = int(min(short, room, max(0, cash // max(1, wheat_price))))
                if n > 0:
                    orders.append(["BUY_PRODUCT", "WHEAT", n])

        next_land = len(farm["unlocked_quadrants"]) - 1
        if next_land < 3 and day <= p["land_last_day"] and len(orders) < max_orders:
            cost = LAND_PRICES[next_land]
            if cash >= cost + p["land_reserve_%d" % (next_land + 1)]:
                orders.append(["BUY_LAND"])
                cash -= cost

        owned = n_animals + sum(shed.get(a, 0) for a in ANIMALS) + \
            sum(b.get(a, 0) for b in private["inventories"] for a in ANIMALS if a in b)
        free_tiles = len(empty) + len(buildings)
        wheat_ok = wheat_have >= n_animals \
            or price("WHEAT", stock["WHEAT"]) <= p["wheat_buy_price_max"]
        if day <= p["animal_last_day"] and owned < p["max_animals"] and free_tiles > 0 \
                and wheat_ok and len(orders) < max_orders:
            best, best_score = None, 0.0
            for name, a in ANIMALS.items():
                days = days_left - a["first"]
                if days <= 0:
                    continue
                total = PER_DAY[name] * days
                revenue = total * marginal(a["product"], total * 0.5) \
                    + days_left * marginal("FERTILIZER", days_left * 0.5)
                score = (revenue - days_left * prices["WHEAT"] - a["cost"]) * p[ANIMAL_WEIGHT[name]]
                if score > best_score:
                    best, best_score = name, score
            if best and best_score > p["animal_margin"]:
                cost = ANIMALS[best]["cost"]
                n = int(min(free_tiles, (cash - p["animal_reserve"]) // cost,
                            p["max_animals"] - owned, p["animal_buy_per_turn"]))
                if n > 0:
                    orders.append(["BUY_ANIMAL", best, n])
                    cash -= n * cost

        if len(orders) < max_orders and not endgame:
            for crop, count in sorted(seed_want.items(), key=lambda kv: -kv[1]):
                needed = count - seeds.get(crop, 0)
                if needed <= 0:
                    continue
                cost = CROPS[crop]["seed"]
                n = int(min(needed, max(0, (cash - p["seed_reserve"]) // cost)))
                if n > 0:
                    orders.append(["BUY_SEED", crop, n])
                    cash -= n * cost
                if len(orders) >= max_orders:
                    break

        return orders[:max_orders]

    def hands_wanted(self, jobs, farm, money, turns, final, hand_mult):
        p = self.p
        if final:
            return 0
        n = int(round(len(jobs) * p["travel_mult"] / max(1.0, turns - 1.0))) - 1
        if n < p["hire_min_day0"]:
            n = int(p["hire_min_day0"])
        n = int(min(p["max_hands"], max(0, n)))
        budget = max(p["hire_min_budget"], money * p["hire_budget_frac"])
        total = 0.0
        for i in range(n):
            total += hand_mult * hire_cost(farm["hires_today"] + i)
            if total > budget:
                return i
        return n


bot = None


def make(params=None):
    state = {"bot": Bot(params), "params": params}

    def go(obs, config=None):
        if obs.get("step", 1) == 0:
            state["bot"] = Bot(state["params"])
        return state["bot"].act(obs, config)

    return go


def agent(obs, config=None):
    # an exception here marks the whole game as an error, so never let one out
    global bot
    try:
        if bot is None or obs.get("step", 1) == 0:
            bot = Bot()
        return bot.act(obs, config)
    except Exception:
        try:
            n = len(obs["farms"][obs["player"]]["hands"])
        except Exception:
            n = 0
        return {"farmer": ["PASS"], "hands": [["PASS"]] * n, "market": []}
