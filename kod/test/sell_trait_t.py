"""Nobody is on the sell list whom a taken trait augment is about, or a high trait step needs."""
import sys; sys.path.insert(0, "/home/claude")
import tft_helper as T, lineup, augments
T.CACHE = "/tmp/none_sell.json"; T.fetch_riot = lambda: {"img": {}, "augments": {}}
st = T.load_static()
rule = augments.apply(st, (("Deathbringer", 2),), [])
def sold(static, others):                 # Olaf waits on the bench with 1 gold missing for interest
    r = lineup.advise(static, {u: 3 for u in others}, {"Olaf": 1}, [], len(others), 9, {}, stage=3)
    return [s["id"] for s in r["sell"]]
two, four = ["Camille", "Swain"], ["Camille", "Swain", "Varus", "Vayne"]
assert "Olaf" in sold(st, two)
assert "Olaf" not in sold(rule, two), "augment"
assert "Olaf" not in sold(st, four), "5 Rock"
print("SELL TRAIT OK")
