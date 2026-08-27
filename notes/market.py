from collections import Counter

from kaggle_environments.envs.kaggriculture import kaggriculture as K

# first thing i did. how much money each product can make before its price falls
# apart, which turned out to decide the whole strategy. run: python notes/market.py

START = K.MARKET_I0
MARKET = K.MARKET_PARAMS


def best_dump(item):
    best = best_n = total = 0
    for n in range(6000):
        p = K.market_price(item, START + n)
        if p <= 1:
            break
        total += p
        if total > best:
            best, best_n = total, n + 1
    return best_n, best


print("how much a product can earn if you just dump it in")
print(f"{'item':11s} {'base':>5s} {'curve':>7s} {'units':>7s} {'total $':>10s}   price after 50/200/800")
rows = []
for item in K.PRODUCTS:
    n, total = best_dump(item)
    rows.append((total, item, n))
    after = [K.market_price(item, START + k) for k in (50, 200, 800)]
    print(f"{item:11s} {MARKET[item]['base']:>5d} {MARKET[item]['above_func']:>7s} {n:>7d} "
          f"{total:>10,d}   {after}")

print()
print("ranked:", ", ".join(f"{item}({total//1000}k)" for total, item, n in sorted(rows, reverse=True)))
print()

# the town keeps eating stock which pushes the price back up, so the above is
# pessimistic for anything the shops want. fertilizer and melon get nothing.
demand = Counter()
for shop, items in K.SHOPS.items():
    for item in items:
        demand[item] += 2 if len(items) == 1 else 1

days = sum(30 - d for d in range(3, 25, 3))     # shops unlock day 3,6,...,24
print("town demand over a season")
print(f"{'item':11s} {'shops':>6s} {'eaten':>7s} {'price then':>11s}")
for item in K.PRODUCTS:
    eaten = 6 * (demand[item] / 8) * days + (30 if item != "FERTILIZER" else 0)
    print(f"{item:11s} {demand[item]:>4d}/8 {eaten:>7.0f} {K.market_price(item, START - eaten):>11d}")

print()
print("value per tile per day at base price")
out = []
for name, crop in K.CROPS.items():
    if not crop["ongoing"]:
        start = (crop["max_yield_day"] + 1) // 2
        units = min(crop["max_yield"], 1 + crop["max_yield_day"] - start + 1)
        days_used = crop["max_yield_day"] + 1
    else:
        units = crop["max_yield"]
        days_used = crop["first_yield_day"] + crop["interval"] * (crop["max_yield"] - 1) + 1
    out.append(((units * MARKET[name]["base"] - crop["seed"]) / days_used, name, units, days_used))
for name, animal in K.ANIMALS.items():
    rate = (1 + animal["interval"]) / animal["interval"]        # base 1 plus the CARE bonus
    v = rate * MARKET[animal["product"]]["base"] + MARKET["FERTILIZER"]["base"] \
        - MARKET["WHEAT"]["base"]
    out.append((v, name + " fed+cared", round(rate, 2), "-"))
for v, name, units, days_used in sorted(out, reverse=True):
    print(f"{name:18s} {v:>7.0f}   yield {units}  days {days_used}")
