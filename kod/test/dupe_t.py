"""A duplicator is saved for the last copy of an upgrade that matters."""
import sys; sys.path.insert(0, "/home/claude")
import tft_helper as T
T.CACHE = "/tmp/none_dupe.json"; T.fetch_riot = lambda: {"img": {}, "augments": {}}
st = T.load_static()
def tip(count, unit="Ziggs", carry=True, tank=False, goal=None, tool="xLesser Champion Duplicator"):
    b = [{"id": unit, "count": count, "carry": carry, "tank": tank, "items": []}]
    return [do for do, _ in T.tool_tips(st, [tool], b, goal, {}, False)]
assert tip(8) and not tip(2) and not tip(1), "only a 3-star for a cheap carry"
assert not tip(8, carry=False), "not for a bystander"
four = next(u for u, c in st["champions"].items() if c["cost"] == 4)
assert tip(2, four, tool="xChampion Duplicator") and not tip(2, four, goal={"units": [{"id": four}], "carry": four, "roll": 6}, tool="xChampion Duplicator")
print("DUPE OK")
