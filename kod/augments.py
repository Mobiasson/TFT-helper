"""Which augments I took, and what they change.

Seeing: the picture on each card is remembered while I choose. Afterwards the
game shows small pictures of my augments above the board, and the card that
looks the same is the one I took. Nothing has to be clicked or downloaded.
"""
import cv2
import numpy as np

CARD_X, CARD_Y, CARD = (-.4025, 0.0, .3975), .391, .15    # pictures on the cards: x from the middle, all in window heights
ROW_X, ROW_Y, CELL = -.4161, .2278, .0353                  # middle of the row above my board, and one picture in it
ALIKE, APART = .60, .10                                     # own numbers, checked on six recorded matches


def light(a):
    """How bright each pixel is over the dark ground. a: RGB."""
    return a.max(2).astype(np.float32)


def card_pictures(a):
    """The three pictures on the cards, left to right."""
    h, w = a.shape[:2]
    out = []
    for x in CARD_X:
        r, cx, cy = CARD * h / 2, w / 2 + x * h, CARD_Y * h
        part = a[int(cy - r):int(cy + r), max(0, int(cx - r)):int(cx + r)]
        out.append(cv2.resize(light(part), (96, 96), interpolation=cv2.INTER_AREA))
    return out


def trim(p):
    """Only the drawing itself: its place on the card moves with the mouse."""
    m = p > max(90, p.max() * .5)
    m[:, :8] = m[:, -8:] = False                 # the edge of the card
    n, label, box, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    big = [b for b in box[1:] if b[4] >= 12]
    if not big:
        return None
    x0, y0 = min(b[0] for b in big), min(b[1] for b in big)
    x1, y1 = max(b[0] + b[2] for b in big), max(b[1] + b[3] for b in big)
    return p[y0:y1, x0:x1] if min(x1 - x0, y1 - y0) > 20 else None


def row(a):
    """The small pictures above my board, as [96 x 96 picture]. None when they
    can't be seen: somebody else's board, a carousel or a window in front."""
    h, w = a.shape[:2]
    c, y0 = CELL * h, (ROW_Y - CELL / 2) * h
    for n in (3, 2, 1):
        x0 = w / 2 + ROW_X * h - n * c / 2
        part = a[int(round(y0)):int(round(y0 + c)), int(round(x0)):int(round(x0 + n * c))]
        if part.shape[0] < 12 or part.shape[1] < 12 * n:
            return None
        g = light(part)
        # the ground is flat and nearly black, and the board right beside it isn't
        rim = np.concatenate([g[1:3].ravel(), g[-3:-1].ravel()])
        side = light(a[int(y0 + c * .2):int(y0 + c * .8), int(x0 - c * .45):int(x0 - c * .15)])
        side2 = light(a[int(y0 + c * .2):int(y0 + c * .8), int(x0 + (n + .15) * c):int(x0 + (n + .45) * c)])
        if (rim < 60).mean() > .85 and side.mean() > rim.mean() + 12 and side2.mean() > rim.mean() + 12 and g.max() > 120:
            k = part.shape[1] / n
            return [cv2.resize(g[:, int(round(i * k)):int(round((i + 1) * k))], (96, 96), interpolation=cv2.INTER_AREA)
                    for i in range(n)]
    return None


def alike(card, small):
    """How much a picture in the row looks like the one on a card, -1 to 1."""
    t = trim(card)
    if t is None:
        return -1.0
    best, field = -1.0, cv2.copyMakeBorder(small, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=30.0)
    for size in (70, 76, 82, 88, 94):            # the drawing fills most of its place, never quite the same share
        k = size / max(t.shape)
        p = cv2.resize(t, (max(8, round(t.shape[1] * k)), max(8, round(t.shape[0] * k))), interpolation=cv2.INTER_AREA)
        p = cv2.GaussianBlur(p, (0, 0), 1.4)
        best = max(best, float(cv2.matchTemplate(field, p, cv2.TM_CCOEFF_NORMED).max()))
    return best


# ---------------------------------------------------------------- the Bias

def _orange(a):
    a = a.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return np.clip((r - b - 40) / 80, 0, 1) * np.clip((r - 150) / 70, 0, 1) * (r - g > 15)


# The orange heart on the floor under the champion with the Bias, 98 x 72 pixels in a
# window 900 high: averaged from five pictures, one digit for every second pixel
HEART = """
0000000000000000000000000000000000000000000000000
0000000000000000000000000000000000000000000000000
0000000000000000000000000000000000000000000000000
0000000000000000000000000000000000000001100000000
0000000000011100000000000000000001100012210000000
0000000001244310110000000000000014421113431100000
0000000125788521111000000000000038963113443100000
0000002479996310010000000000000038997422344420000
0000025899983100000000000000000025888521135641000
0001269999962000000000000000000001222210012442000
0002698778731000000000000000000000000000000133100
0014994223210000000000000000000000000000000022100
0016972000000000000000000000000000000000000011000
0027962110000000000000000000000000000000000000000
0149966741000000000000000000000000000000000110000
0159989983000000000000000000000000000001223431000
0149999994000000000000000000000000000002678852000
0038789995100000000000000000000000000004999841000
0026779996200000000000000000000000000004999730000
0026866797200000000000001100000000000001478520000
0013654443100000000000011100000000000000245310000
0001246741000000000000011000000000000001353100000
0000026863210000000000000000000100000012542000000
0000002456631000000000000000123321111123320000000
0000000126863100000110000000246765422332100000000
0000000002333310001320000011247998532110000000000
0000000000012320002541000122224665311000000000000
0000000000001111113642101233212221100000000000000
0000000000000024322442211233211100000000000000000
0000000000000027732234311232100000000000000000000
0000000000000026963456421111000000000000000000000
0000000000000014996565311000000000000000000000000
0000000000000002797432100000000000000000000000000
0000000000000001475211000000000000000000000000000
0000000000000000121000000000000000000000000000000
0000000000000000000000000000000000000000000000000
"""
_heart = np.array([[int(c) for c in l] for l in HEART.split()], np.float32) / 9
FOUND = .64                # of 1400 pictures without a Bias none came this high for longer than a moment


BLUE = .58                 # the second one: of 1500 pictures without it two came this high, at most .59
GLOW = .2                  # as much blue at a champion's feet: a glowing hex, which may hide the heart
LIT, DARK = .04, .025      # orange at one champion's feet and at nobody else's: a heart he mostly covers


def _blue(a):
    """Where the outline of the second heart may be, in cyan."""
    b, g, r = [a[:, :, i].astype(np.int16) for i in (2, 1, 0)]
    return (b > 150) & (g > 120) & (b - r > 70) & (g - r > 40)


def _floor(a, second):
    """The window at half of 900 and how much of a heart's color is where. second: the blue one."""
    h, w = a.shape[:2]
    small = cv2.resize(a, (round(w * 450 / h), 450), interpolation=cv2.INTER_AREA)
    return np.clip(cv2.GaussianBlur((_blue if second else _orange)(small).astype(np.float32), (0, 0), .8) / .35, 0, 1)


def hearts(f, found=FOUND):
    """Where the heart is, from what _floor() gives: [(x from the middle, y)] in
    window heights, or []. None when something may be one, but not surely."""
    y0, x0, x1 = 75, max(0, f.shape[1] // 2 - 280), f.shape[1] // 2 + 280
    z, best = f[y0:345, x0:x1], (0, 0, 0)
    if z.sum() < 12:
        return []
    for s in (.92, 1, 1.1, 1.2):
        t = cv2.resize(_heart, None, fx=s, fy=s)
        t = t - t.mean()
        t /= np.linalg.norm(t)
        th, tw = t.shape
        one = np.ones((th, tw), np.float32)
        s1, s2 = cv2.matchTemplate(z, one, cv2.TM_CCORR), cv2.matchTemplate(z * z, one, cv2.TM_CCORR)
        v = cv2.matchTemplate(z, t, cv2.TM_CCORR) / np.sqrt(np.maximum(s2 - s1 * s1 / (th * tw), 0) + 8 * s * s)
        _, q, _, (x, y) = cv2.minMaxLoc(v)
        best = max(best, (q, x + x0 + tw / 2, y + y0 + th / 2))
    q, x, y = best
    return [((x - f.shape[1] / 2) / 450, y / 450)] if q >= found else None if q > found - .09 else []


def who_has(a, bars, second=False):
    """(the champions on a heart, is that sure). None instead of them when it can't
    be told, and None for one I can't name. a: the window, RGB. bars: my board's
    [(name, x, y)]. second: the blue heart, which comes at five Heartsteel."""
    if a.shape[0] < 500:
        return None, False
    f = _floor(a, second)
    at = hearts(f, BLUE if second else FOUND)
    if at:
        return [on_heart(at[0], bars)], True
    lit = []
    for name, x, y in bars:
        x, y = round((x + .017) * 450 + f.shape[1] / 2), round((y + .103) * 450)
        lit.append((float(f[max(0, y - 22):y + 22, max(0, x - 28):x + 28].mean()), name))
    lit.sort(key=lambda v: -v[0])
    if second:
        return (None if at is None or lit and lit[0][0] > GLOW else []), True
    if lit and lit[0][0] > LIT:                  # a big champion covers it, but its color shows
        return ([lit[0][1]] if len(lit) < 2 or lit[1][0] < DARK else None), False
    return at, True


def named(bars, isnt, team, emblem):
    """My board's [(name, x, y)] with names for those the looks don't settle, for
    who is on a heart. That can only be a Heartsteel champion, unless I have an
    emblem: so any other name is wrong there, and one that fits a single bar
    alone belongs to it. isnt: whom each bar surely isn't. team: who is on my board."""
    names = [b[0] if emblem or b[0] in BIAS else None for b in bars]
    if not emblem:
        while True:
            rest = [k for k in team if k in BIAS and k not in names]
            fits = [[k for k in rest if k not in no] if n is None else [] for n, no in zip(names, isnt)]
            sure = [(i, f[0]) for i, f in enumerate(fits) if len(f) == 1]
            sure = [(i, k) for i, k in sure if sum(k == other for _, other in sure) == 1]
            if not sure:
                break
            for i, k in sure:
                names[i] = k
    return [(n, *b[1:]) for n, b in zip(names, bars)]


def on_heart(heart, bars):
    """The champion whose bar hangs over this heart. bars: [(name, x, y)]."""
    def off(b):
        return abs(heart[0] - b[1] - .017) / .025 + abs(heart[1] - b[2] - .103) / .03
    near = sorted((off(b), b[0]) for b in bars)
    return near[0][1] if near and near[0][0] < 1.6 and (len(near) < 2 or near[1][0] > near[0][0] + .6) else None


class Taken:
    """The augments I took this match, by which choice they were, and who has the Bias."""

    def __init__(self):
        self.cards = [{}, {}, {}]                # what each choice offered: name -> its picture
        self.names = [None, None, None]
        self.votes = [(None, 0)] * 3
        self.since = [None, None, None]          # the round it was taken in
        self.calm = 0.0                          # when I last saw my board outside a fight
        self.move = None, 0.0, 0.0               # whom I'd give the Bias to instead, since when, last
        self.bias, self.bias_votes, self.bias_at = None, (None, 0, 0.0), 0.0     # None: not known
        self.blue, self.blue_votes, self.blue_at = None, (None, 0, 0.0), 0.0     # the second one
        self.pick_next = (), 0.0, 0.0
        self.hs_n, self.why = 0, ""
        self.pick, self.hs_at = (), -1e9        # who I say should have it, and when Heartsteel was last played

    @staticmethod
    def choice(rnd):
        return None if not rnd or rnd[0] < 2 else min(rnd[0] - 2, 2)

    def see_cards(self, cards, rnd):
        i = self.choice(rnd)
        if i is not None:
            for n, p in cards.items():           # a card can be half gone, so a few pictures of each
                self.cards[i][n] = [p, *self.cards[i].get(n, ())][:2] + self.cards[i].get(n, [])[-2:]

    def see_row(self, small, rnd):
        """small: what row() gives."""
        for i, s in enumerate(small or ()):
            if self.names[i] or not self.cards[i]:
                continue
            order = sorted(((max(alike(p, s) for p in ps), n) for n, ps in self.cards[i].items()), reverse=True)
            sure = order[0][0] > ALIKE and (len(order) < 2 or order[0][0] - order[1][0] > APART)
            name = order[0][1] if sure else None
            old, n = self.votes[i]
            self.votes[i] = name, n + 1 if name == old else 1
            if name and self.votes[i][1] >= 3:
                self.names[i], self.since[i] = name, rnd

    def see_bias(self, who, now, which="bias", sure=True):
        """who: the champion on a heart, None for one I can't name. which: "blue" for the second.
        sure: the heart itself was seen."""
        if None in who:                          # somebody has it, so it isn't free
            setattr(self, which + "_votes", (None, 0, now))
            if getattr(self, which) == ():
                setattr(self, which, None)
            return
        key, has = tuple(sorted(who)), getattr(self, which)
        old, n, since = getattr(self, which + "_votes")
        n, since = n + 1 if key == old else 1, since if key == old else now
        setattr(self, which + "_votes", (key, n, since))
        if key and has == ():                    # somebody has it after all
            setattr(self, which, None)
        # Nobody: only as long as I've never seen it on anyone. After that a heart I
        # don't see is mostly one behind a champion or washed out by the light
        if not key and has:
            return
        # And it has to stay so for a while, he may just be carrying it over
        if n >= 3 and now - since >= (1 if key and sure else 5):
            setattr(self, which, key)
            setattr(self, which + "_at", now)

    def list(self):
        return [n for n in self.names if n]

    def key(self, rnd=None):
        """What the advice depends on: the names, and for those that last only a
        few rounds whether they still do."""
        out = []
        for n, at in zip(self.names, self.since):
            if n:
                e = effect(n)
                out.append((n, not e.get("rounds") or not rnd or not at or _count(rnd) - _count(at) <= e["rounds"]))
        return tuple(out)


def _count(rnd):
    return rnd[0] * 7 + rnd[1]


# ---------------------------------------------------------------- what they change
#
# Only what makes one board, comp, item or use of gold better than another. An
# augment that helps every board the same changes no choice, so it isn't here.
# What an augment does comes from Riot's own text. How many points that is in
# lineup.strength is our own estimate, as nobody publishes it: a whole board is
# worth about 45 points, so 1 point is 2% of a board.
#
#   trait    how many times as much a trait step is worth, up to `most` champions
#   member   points for each champion of the trait, once a step is reached
#   unit     points for a champion, role: what he becomes, cost, roles: the same for groups
#   emblem   traits I get an emblem of. True: which one the screen has to show
#   room     champions more on the board. gap: one place may be taken by something else
#   top      gold up to which saving pays, 0 when there is no interest
#   goal     level worth going for. rounds: for how many rounds it lasts
#   item     (item, who it suits)
BANDS = ("Heartsteel", "Ionic Spark", "K/DA", "Pentakill", "True Damage")
EFFECTS = {
    "Small Squad": {"trait": {"Heartsteel": 2.4}, "most": {"Heartsteel": 3}, "gives": ("Sett", "Ezreal")},
    "Big Solo": {"trait": {"Heartsteel": 1.5}},
    "Heartsteel Prismatic Tour": {"member": {"Heartsteel": 1.0}},
    "Ionic Spark Prismatic Tour": {"member": {"Ionic Spark": 1.0}},
    "K/DA Prismatic Tour": {"member": {"K/DA": 1.0}},
    "Pentakill Prismatic Tour": {"member": {"Pentakill": 1.0}},
    "True Damage Prismatic Tour": {"member": {"True Damage": 1.0}},
    "Dig on This": {"trait": {"Jazz": 3.2}},
    "Stakeholder Management": {"trait": {"Manager": 1.5}},
    "Management Track": {"emblem": ["Manager"], "member": {"Manager": .4}},
    "Rock All Nite": {"member": {"Rock": .5}},
    "Deathbringer": {"member": {"Rock": .4}},
    "Forever Burning Brighter": {"member": {"Ionic Spark": .4}},
    "Light up the Sky": {"member": {"Ionic Spark": .3}},
    "Our Hearts Aligned": {"member": {"Ionic Spark": .4}},
    "Running Wild": {"member": {"K/DA": .5}},
    "Star Power": {"member": {"K/DA": .4}},
    "Gathering Storm": {"member": {"Pentakill": .4}},
    "Pain into Passion": {"member": {"True Damage": .4}},
    "Unearthed Treasure": {"member": {"Beach Pop": .4}},
    "Dance Party": {"member": {"Choreographer": .4}},
    "Death by a Thousand Cuts": {"member": {"Swiftstriker": .4}},
    "reroll.exe": {"member": {"Hyperpop": .4}},
    "High Rolling": {"member": {"Renegade": .4}},
    "Battle of the Bands": {"bands": 3.0},
    "Verticality": {"all": 1.15}, "Verticality II": {"all": 1.3}, "Verticality III": {"all": 1.5},
    "Rare Collection": {"unlock": .8},
    "Early Learnings": {"cost": {1: .4}},
    "Legion Of Threes": {"cost": {3: .8}, "emblem": True},
    "Late Game Scaling": {"cost": {5: .6, 7: .6}, "goal": 9},
    "Fighter Flight": {"roles": {"adfighter": .5, "apfighter": .5}},
    "Fighter Flight II": {"roles": {"adfighter": .8, "apfighter": .8}},
    "Hold the Line": {"roles": {"tank": .5}},
    "Boxing Lessons": {"roles": {"tank": .3}},
    # one champion becomes another kind of fighter
    "Axe Crescendo": {"unit": {"Olaf": 4}, "role": {"Olaf": "adc"}},
    "Punch Line": {"unit": {"Sett": 4}, "role": {"Sett": "adfighter"}},
    "He's Electric": {"unit": {"Kennen": 4}, "role": {"Kennen": "apfighter"}},
    "Lifeguard on Duty": {"unit": {"Renekton": 4}, "role": {"Renekton": "adfighter"}},
    "Bite Marks": {"unit": {"Elise": 4}, "role": {"Elise": "apfighter"}},
    "Dancin' n' Prancin'": {"unit": {"Lillia": 4}, "role": {"Lillia": "apfighter"}},
    "Tibbers! I Can't See the Stage": {"unit": {"Annie": 3, "Tibbers": 2}, "role": {"Annie": "apcaster"}},
    "100% Chance of Slay": {"unit": {"Kai'Sa": 1.5, "Evelynn": 1.5}},
    # emblems nobody can know before they are worn
    **{n: {"emblem": True} for n in ("Backline Blueprint", "Branching Out", "Flexible", "Frontline Foundation", "Spreading Roots",
                                     "Star of the Show", "Tactician's Kitchen", "The Trait Tree", "Trait Ladder", "We Stick Together")},
    # room on the board
    "Cursed Crown": {"room": 2},
    "Solo Leveling": {"solo": True, "rounds": 6},
    "The Golden Dragon": {"gap": True},
    # what may not be done any more
    "NO SCOUT NO PIVOT": {"stay": True},
    "Duplicator Deal": {"no3": True},
    # gold and levels
    "Hustler": {"top": 0},
    "Hedge Fund": {"top": 100},
    "Investment Strategy II": {"top": 70},
    "Invested": {"top": 80},
    "Late Game Specialist": {"goal": 9},
    "Birthday Reunion": {"goal": 9},
    "Max Build": {"goal": 9},
    "Time Skip": {"closed": True, "rounds": 3},
    # items that got better
    "Deadlier Blades": {"item": ("BB", "ad")},
    "Deadlier Caps": {"item": ("RR", "ap")},
    "Seraphim's Staff": {"item": ("RT", "ap")},
    "Armed and Generous": {"item": ("BR", "ap")},
    "Promised Protection": {"item": ("TV", "tank")},
    "Solo Plate": {"item": ("VN", "tank")},
    "Spirit Of Redemption": {"item": ("TG", "tank")},
    "Heart of Steel": {"item": ("VL", "tank")},
}
# Augments that make a cheap champion the carry have comps of their own, which come in
# once the augment is taken. augment: (name, level to reroll on, main tank, board, items).
# Boards and levels: tftmeta.app/augment-builds, read December 26, 2026; the champions players of
# each augment field agree. Items: the most built in MetaBot's recorded games (metabot.gg/en/TFT/
# hero-augments, 23 to 68 games each), read December 31; Bite Marks has too few, so it keeps
# mobalytics.gg's
HEROES = {
    "Punch Line": ("Punch Line Sett", 5, "Leona", "Sett,Kayn,Ezreal,K'Sante,Yone,Leona,Alune,Aphelios", "BL TL GL"),
    "Axe Crescendo": ("Axe Crescendo Olaf", 5, "Yorick", "Olaf,Taric,Annie,Karthus,Zac,Yorick,Graves,Vi", "WR WN BL"),
    "Bite Marks": ("Bite Marks Elise", 5, "Shyvana", "Elise,Annie,Tibbers,Swain,Shyvana,Aurora,Jinx,Gwen", "RL TL GL"),
    "Dancin' n' Prancin'": ("Dancin' n' Prancin' Lillia", 5, "Leona", "Lillia,Neeko,Gragas,Ekko,Evelynn,Leona,Ahri,Akali (K/DA)", "BN WV RT"),
    "He's Electric": ("He's Electric Kennen", 5, "Leona", "Kennen,Lillia,Nasus,Jax,K'Sante,Ekko,Senna,Leona", "RL TL BN"),
    "Lifeguard on Duty": ("Lifeguard Renekton", 6, "Taric", "Renekton,Taric,Zoe,Ashe,Swain,Zac,Graves,Taliyah", "BL TL BG"),
    "Tibbers! I Can't See the Stage": ("Tibbers Annie", 6, "Shyvana", "Annie,Elise,K'Sante,Tibbers,Shyvana,Aurora,Jinx,Gwen", "RL BT GL"),
}
# Boards for traits that no comp on the pro lists is built on, so their augments had nowhere to point.
# The most placed MetaTFT boards of ranked games from Platinum up, three days to December 31, 2026:
# Rock 7 in 59,000 games (average place 4.55), Pentakill 5 in 265,000 (4.18), Choreographer 4 in 152,000
# (4.49), Hitmaker 4 in 74,000 (4.66). None for Swiftstriker, Jazz or Arcanist has 4 of them.
# trait: (name, style, carry, his items, main tank, board)
TRAIT_COMPS = {
    "Rock": ("Rock 7", "fast9", "Vayne", "WR WL BW", "Yorick", "Vayne,Yorick,Pyke,Locke,Swain,Camille,Olaf,Varus,Twisted Fate"),
    "Pentakill": ("Pentakill Mordekaiser", "fast9", "Mordekaiser", "BV WR", "Yorick", "Mordekaiser,Yorick,Garen,Viego,Nidalee,Mel,Rell,Olaf,Karthus"),
    "Choreographer": ("Choreographer Ahri", "fast8", "Ahri", "RL BT GL", "Garen", "Ahri,Garen,Alune,Yone,K'Sante,Leona,Malzahar,Nidalee,Viego"),
    # For traits whose comp the pros' list of December 31 no longer has. The same MetaTFT data:
    # K/DA: Akali, Ekko, Evelynn, Gragas, Lillia, Neeko and Seraphine in 79,000 games (average place 4.98),
    # with Leona in 12,000 (4.68). Encore 4 in 28,000 (5.52, a weak board). Manager 3 only comes with Dr.
    # Mundo beside Alune and Leona: 543,000 games of Heartsteel Aphelios at level 9 (4.67)
    "K/DA": ("K/DA Neeko", "reroll1", "Neeko", "RL RR BT", "Gragas", "Neeko,Gragas,Lillia,Evelynn,Ekko,Leona,Seraphine,Akali (K/DA)"),
    "Encore": ("Encore Lucian", "reroll2", "Lucian", "BL WL BT", "K'Sante", "Lucian,K'Sante,Ezreal,Galio,Jhin,Nasus,Sett,Yuumi"),
    "Manager": ("Manager Aphelios", "fast9", "Aphelios", "WR BL GL", "K'Sante", "Aphelios,K'Sante,Dr. Mundo,Alune,Leona,Ezreal,Kayn,Sett,Yone"),
    "Hitmaker": ("Hitmaker Xayah", "fast9", "Xayah", "WR BL", "Wukong", "Xayah,Wukong,Lee Sin,Janna,Jinx,Lucian,Miss Fortune,Galio,Nunu & Willump"),
}


def traits_of(name):
    """The traits an augment helps, from what it changes."""
    e = effect(name)
    return {*e.get("trait", ()), *e.get("member", ()), *(e["emblem"] if isinstance(e.get("emblem"), list) else ())}


# In words, for the window
SAYS = {
    "Small Squad": "at most 3 Heartsteel, then their bonuses are 140% higher",
    "Hustler": "no interest any more, so gold isn't saved",
    "Hedge Fund": "interest up to 100 gold",
    "Investment Strategy II": "interest up to 70 gold",
    "Invested": "saving pays up to 80 gold",
    "NO SCOUT NO PIVOT": "whoever has fought can't be benched or sold",
    "Duplicator Deal": "no 3-stars any more, so no reroll comps",
    "Cursed Crown": "two more champions on the board",
    "Solo Leveling": "one champion for five fights",
    "Time Skip": "no shop for three rounds",
}


def base(name):
    """The game shows no difference between "Trade Sector" and "Trade Sector+"."""
    return name.rstrip("+")


def effect(name):
    n = base(name)
    if n in EFFECTS:
        return EFFECTS[n]
    for end in (" Circlet", " Crown"):
        if n.endswith(end) and n not in ("Cursed Crown",):
            return {"emblem": [n[:-len(end)]]}
    return {}


def total(key, emblems=()):
    """Everything I took, put together. key: Taken.key()."""
    out = {"trait": {}, "most": {}, "gives": (), "member": {}, "unit": {}, "role": {}, "cost": {}, "roles": {}, "item": [],
           "emblem": [], "room": 0, "all": 1.0, "bands": 0.0, "unlock": 0.0, "top": 50}
    for name, lasts in key:
        e = effect(name)
        if not lasts:
            continue
        for k in ("member", "unit", "cost", "roles"):
            for x, v in e.get(k, {}).items():
                out[k][x] = out[k].get(x, 0) + v
        for x, v in e.get("trait", {}).items():
            out["trait"][x] = out["trait"].get(x, 1) * v
        out["role"].update(e.get("role", {}))
        out["most"].update(e.get("most", {}))
        out["gives"] += e.get("gives", ())
        out["room"] += e.get("room", 0)
        out["all"] *= e.get("all", 1)
        out["bands"] += e.get("bands", 0)
        out["unlock"] += e.get("unlock", 0)
        if "item" in e:
            out["item"].append(e["item"])
        if "top" in e:
            out["top"] = 0 if e["top"] == 0 or out["top"] == 0 else max(out["top"], e["top"])
        for k in ("gap", "stay", "no3", "closed", "solo"):
            out[k] = out.get(k) or e.get(k, False)
        out["goal"] = max(out.get("goal", 0), e.get("goal", 0))
        if e.get("emblem") is True:
            out["emblem"] = sorted(set(out["emblem"]) | set(emblems))
        else:
            out["emblem"] = sorted(set(out["emblem"]) | set(e.get("emblem", ())))
    return out


def steps(static, trait, points):
    """points[n] for n = 0 to 15 champions of a trait, with what I took."""
    e = static.get("taken")
    if not e:
        return points
    extra = 1 if trait in e["emblem"] else 0     # the emblem's holder is one more
    out = []
    for n in range(16):
        m = min(15, n + extra) if n else 0
        p = points[m]
        if m <= e["most"].get(trait, 99):
            p *= e["trait"].get(trait, 1)
        elif out:                                # breaking the augment's limit never pays more than keeping to it
            p = min(p, .9 * max(out[:e["most"][trait] + 1]) / (e["all"] or 1))
        p = p * e["all"]
        if p > 0 and trait in e["member"] and any(x <= m for x in static["traits"].get(trait, ()) if x > 1):
            p += e["member"][trait] * n
        out.append(p)
    return out


CACHE = {}
HERO = 3.0                 # how good those comps are, from 0 to 4 like pros.value: A tier there, no pro results. Our own number


def apply(static, key, emblems=()):
    """The rules of this match: static with everything I took worked in. The same
    object for the same augments. Without any it is static itself."""
    if not key or not any(effect(n) for n, _ in key):
        return static
    k = id(static), key, tuple(sorted(emblems)) if any(effect(n).get("emblem") is True for n, _ in key) else ()
    got = CACHE.get(k)
    if got and got[0] is static and got[2] is static["pros"]:
        return got[1]
    e = total(key, emblems)
    champions = {}
    for u, c in static["champions"].items():
        plus = (e["unit"].get(u, 0) + e["cost"].get(c["cost"], 0) + e["roles"].get(c["role"], 0)
                + (e["unlock"] if c["unlock"] else 0))
        role = e["role"].get(u, c["role"])
        champions[u] = {**c, "plus": plus, "role": role} if plus or role != c["role"] else c
    out = {**static, "champions": champions, "taken": e, "best": dict(static["best"]), "without": {}}   # its own memory in tft_helper.without
    for u, role in e["role"].items():            # another kind of fighter wears other items
        out["best"][u] = sorted((k for k in static["itemValues"] if k != "LL"), key=lambda k: (-static["itemValues"][k][role], k))[:3]
    if e["role"]:                                # what pros put on him was for his old job
        out["pros"] = {**static["pros"], "builds": {u: b for u, b in static["pros"]["builds"].items() if u not in e["role"]}}
        out["plans"], new = dict(static["plans"]), []
        for name in (base(n) for n, _ in key if base(n) in HEROES):
            comp, at, tank, units, items = HEROES[name]
            units = units.split(",")
            out["best"][units[0]] = items.split()
            new.append({"name": comp, "tier": "A", "value": HERO, "units": units, "carry": units[0], "changed": True,
                        "builds": {units[0]: items.split(), tank: list(static["best"].get(tank) or static["pros"]["builds"][tank])}})
            out["plans"][comp] = {"style": f"reroll{at - 4}", "roll": units[:1], "stages": []}
        out["meta"] = new + static["meta"]
    have = {m["name"] for m in static["meta"]}
    wanted = [t for t in TRAIT_COMPS if TRAIT_COMPS[t][0] not in have and any(t in traits_of(n) for n, _ in key)]
    if wanted:
        out["plans"], new = dict(out["plans"]), []
        for name, style, carry, items, tank, units in (TRAIT_COMPS[t] for t in wanted):
            worn = list(static["best"].get(tank) or static["pros"]["builds"][tank])
            new.append({"name": name, "tier": "B", "value": 2.0, "units": units.split(","), "carry": carry, "changed": True,
                        "builds": {carry: items.split(), tank: worn}})
            out["plans"][name] = {"style": style, "roll": [carry], "stages": []}
        out["meta"] = out["meta"] + new
    if e["most"]:
        out["meta"], out["boards"] = _fewer(out, e["most"], e["gives"])
    if len(CACHE) > 12:
        CACHE.clear()
    CACHE[k] = static, out, static["pros"]
    return out


ROLE = ("adc", "adcaster", "apcaster", "adfighter", "apfighter", "tank")


def _fewer(static, most, gives=()):
    """Comps with more champions of a trait than now pays off, rebuilt with fewer:
    the carry stays, then whom the augment gave me, as I hold those already, then the
    other item holders. The places go to whoever makes the strongest board with them,
    by what pros play together."""
    import lineup
    ch, meta, boards = static["champions"], [], dict(static["boards"])
    for m in static["meta"]:
        over = [t for t, n in most.items() if sum(t in ch[u]["traits"] for u in m["units"]) > n]
        if not over:
            meta.append(m)
            continue
        keep, count = [], dict.fromkeys(over, 0)
        for u in dict.fromkeys([m["carry"], *(u for u in gives if u in m["units"]), *m["builds"], *m["units"]]):
            mine = [t for t in over if t in ch[u]["traits"]]
            if all(count[t] < most[t] for t in mine) and (u in m["builds"] or mine):
                keep.append(u)
                for t in mine:
                    count[t] += 1
        # The others are from the comp, or share a trait with those who stay and stand beside
        # the item holders in pros' boards more than others. Nobody has to be
        # unlocked for it who wasn't in the comp before
        near = {t for u in keep for t in ch[u]["traits"]} - set(over)
        pool = [u for u, c in ch.items() if u in keep or not any(t in c["traits"] for t in over)
                and (u in m["units"] or not c["unlock"] and near & set(c["traits"]))]
        beside = lambda u: sum(lineup.together(static, u, k) for k in keep if k in m["builds"] and k != u)
        new = sorted((u for u in pool if u not in m["units"]), key=lambda u: (-beside(u), u))
        pool = [u for u in pool if u in m["units"] or u in new[:len(m["units"])]]
        small = {**static, "champions": {u: ch[u] for u in pool}, "sharedTraits": static["sharedTraits"]}
        team = lineup.finish(small, dict.fromkeys(keep, 3), len(m["units"]), m["builds"], keep)
        team = sorted(team, key=lambda u: (u != m["carry"], u not in m["builds"], u not in m["units"], -ch[u]["cost"], u))
        meta.append({**m, "units": team, "builds": {u: b for u, b in m["builds"].items() if u in team}, "changed": True})
        boards.pop(m["name"], None)
    return meta, boards


def item_first(static, builds, board):
    """Items an augment made better go first, on one champion they suit."""
    for key, kind in (static.get("taken") or {}).get("item", ()):
        def suits(b):
            role = b["role"] or static["champions"][b["id"]]["role"]
            return role == "tank" if kind == "tank" else role != "tank" and role.startswith(kind) and static["itemValues"][key][role] >= 5
        rows = sorted((b for b in board if suits(b) and b["id"] in builds and len(builds[b["id"]]) > 1),
                      key=lambda b: (key not in b["items"], not (b["carry"] or b["tank"]), -len(b["items"])))
        if rows and key not in builds[rows[0]["id"]] and key not in rows[0]["items"] and len(rows[0]["items"]) < 3:
            u = rows[0]["id"]
            builds[u] = [key, *builds[u][:2]]
    return builds


# Whom the upgrade helps most when he has items: hexandroll.com's Heartsteel guide,
# December 2026, puts Aphelios first, then Yone and Alune as carries, and the tanks
# only until a carry is there. The points are our own.
BIAS = {"Aphelios": 3.0, "Yone": 2.5, "Alune": 2.0, "Ezreal": 1.2, "Kayn": 1.2, "K'Sante": .8, "Sett": .8}


HOLD = 12            # seconds another champion has to stay the better one before the name changes


def _bias_rows(static, board, on, main):
    """([champions who can use a Bias, best first], {name: worth}). on: who counts.
    main: the carry and tank I chose myself."""
    def wears(b):
        return any(static["items"].get(k, {}).get("name") == "Heartsteel Emblem" for k in b["items"])

    def worth(b):
        u = b["id"]
        return (BIAS.get(u, 1.0) + (1 if static["champions"][u]["role"] == "tank" else 2) * len(b["items"]) + (1.5 if b["carry"] else 0)
                + (1.5 if b["count"] >= 9 else .7 if b["count"] >= 3 else 0)
                + (3 if main.get("carry") == u else 1 if main.get("tank") == u else 0))
    rows = sorted((b for b in board if b["id"] in on and (b["id"] in BIAS or wears(b))), key=lambda b: (-worth(b), b["id"]))
    return rows, {b["id"]: worth(b) for b in rows}


def bias_pick(static, taken, board, on, traits, now, main=None, goal=None):
    """Who should have the Bias, whether or not the heart is seen: {"who": [names], "why": str},
    or None. goal: the comp I locked."""
    main, n = main or {}, traits.get("Heartsteel", 0)
    planned = {u["id"] for u in goal["units"]} & set(BIAS) if goal else set()
    if n >= 3 or len(planned) >= 3:
        taken.hs_at = now
        taken.hs_n = n if n >= 3 else taken.hs_n
    if now - taken.hs_at > 20:                   # one bad reading doesn't take the line away
        taken.pick = ()
        return None
    # Of all I own: who is on the board is often misread, and one with items is on it anyway
    rows, has = _bias_rows(static, board, {b["id"] for b in board}, main)
    if not rows:
        return None
    has = {u: v + (1.5 if u in on else 0) for u, v in has.items()}
    places = 2 if taken.hs_n >= 5 else 1
    # Where it is now, if that was seen lately: as long as it isn't clearly worse, it stays
    seen = [u for who, at in ((taken.bias, taken.bias_at), (taken.blue, taken.blue_at))[:places]
            if who and now - at <= 20 for u in who]
    bonus = {u: 2.0 for u in seen}
    bonus.update({u: max(1.0, bonus.get(u, 0)) for u in taken.pick})     # what I said before: no flipping
    pick = sorted(has, key=lambda u: (-(has[u] + bonus.get(u, 0)), u))[:places]
    pick = tuple(sorted(pick, key=lambda u: (-has[u], u)))
    # A new name has to hold for a while, unless the old one is gone or a second Bias came
    if len(taken.pick) == places and set(pick) != set(taken.pick):
        if set(taken.pick_next[0]) != set(pick) or now - taken.pick_next[2] > 30:
            taken.pick_next = pick, now, now
        taken.pick_next = pick, taken.pick_next[1], now
        if now - taken.pick_next[1] < HOLD:
            pick = taken.pick
    else:
        taken.pick_next = (), 0.0, 0.0
    if set(pick) == set(taken.pick):             # the same names stay in the same order
        pick = taken.pick
    taken.pick = tuple(pick)
    b = next((x for x in board if x["id"] == pick[0]), None)
    if b is None:                                # misread for a moment, or just sold: the line stays as it was
        return {"who": list(pick), "why": taken.why}
    stars = 3 if b["count"] >= 9 else 2 if b["count"] >= 3 else 1
    why = ["your main " + ("carry" if main.get("carry") == b["id"] else "tank")] if b["id"] in main.values() else []
    if b["items"]:
        why.append(f"{len(b['items'])} item" + "s" * (len(b["items"]) > 1))
    if stars > 1:
        why.append(f"{stars}-star")
    if not why:
        why.append("best use of it of your Heartsteel")
    later = main.get("carry") or goal and goal.get("carry")
    if later in BIAS and later not in has and BIAS[later] > BIAS.get(b["id"], 1.0):
        why.append(f"{later} later")
    taken.why = ", ".join(why)
    return {"who": list(pick), "why": taken.why}


def bias_tip(static, taken, board, on, traits, now, main=None):
    """(what to do, why), or None when the Bias is right, or not seen. on: my board."""
    n = traits.get("Heartsteel", 0)
    places = 2 if n >= 5 else 1                  # the second is the blue heart
    held = [(taken.bias, taken.bias_at, "")] + [(taken.blue, taken.blue_at, "second ")] * (places - 1)
    rows, has = _bias_rows(static, board, on, main or {})
    # On somebody with an emblem I don't know what it does, so nothing is said about that
    if n < 3 or any(who is None or now - at > 20 or set(who) - set(BIAS) - set(has) for who, at, _ in held):
        return None
    mine = {u for who, _, _ in held for u in who}
    # The same ones as the line in the window names, so the two never disagree
    aim = [u for u in taken.pick if u in has] if taken.pick else [b["id"] for b in rows]
    free = [b for u in aim[:places] for b in rows if b["id"] == u and u not in mine]
    if not free:
        return None
    b = free[0]
    worth = lambda x: has[x["id"]]
    why = "Has the most items of your Heartsteel, and the Bias makes the ability stronger" if b["items"] else "The Bias makes the ability stronger"
    if places == 2 and b["items"]:
        why = "Of your Heartsteel one of the two it helps most, by items and stars"
    # Not used yet. Both on the item bench: then the order doesn't matter
    which = next((w for who, _, w in held if not who), None)
    if which is not None:
        return f"Put the {which}Bias on {b['id']}", why + f". The {'blue ' if which else ''}Bias Selector is on your item bench"
    # On somebody else: only worth a click when it is clearly better
    old, which = min(((u, w) for who, _, w in held for u in who), key=lambda x: has.get(x[0], 0))
    # In a fight the items are read worst, and it can't be moved then anyway
    if worth(b) > has.get(old, 0) + 2 and now - taken.calm < 6:
        # Who wears what can be misread for a moment, right before a fight
        if taken.move[0] != b["id"] or now - taken.move[2] > 8:
            taken.move = b["id"], now, now
        taken.move = b["id"], taken.move[1], now
        if now - taken.move[1] < 4:
            return None
        return f"Move the {'blue ' if which else 'orange ' if places == 2 else ''}Bias to {b['id']}", f"Now on {old}. " + why
    return None
