"""Champions known from their 3D model only: named when I own them, never otherwise, and the real look is learned."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from faces import Faces, HEIGHT, TOP, WIDE, WEIGHT
import cv2
F = Faces()
assert len(F.drafts) == 22 and F.drafted({"Pyke", "Zeri", "Jax"}) == {"Pyke"} and not F.knows("Pyke")
d = next(f for f in F.drafts if f.name == "Taliyah")
lab = np.zeros((HEIGHT, 711, 3), np.float32) + np.float32([105, 120, 118])      # bare stone with Taliyah on the bench
x, y, (h, w) = 0.0, .655, d.mask.shape
y0, x0 = int(round((y + TOP) * HEIGHT)), int(round(711 / 2 + (x - WIDE) * HEIGHT))
spot = lab[y0:y0 + h, x0:x0 + w]
spot[d.mask > 0] = (d.part / WEIGHT)[d.mask > 0]
a = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
for mine, want in (((), None), ({"Jax"}, None), ({"Taliyah", "Jax"}, "Taliyah")):
    F.new_game()
    for now in (0, 3, 6):
        t = F.look(a, [(x, y, 1, 4)], mine, now)[0]
    assert t["name"] == want and bool(t["draft"]) == bool(want) and "Taliyah" not in t["isnt"], (mine, t)
F.taught.add("Taliyah"); F.own["Taliyah"] = [d, 1]
assert F.knows("Taliyah") and F.drafted({"Taliyah"}) == set()
print("DRAFTS OK")
