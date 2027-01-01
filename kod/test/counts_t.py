"""Copies behind a tooltip stay counted, a fresh 3-star is never counted as fewer copies, an augment's creature is no 3-star of mine,
and a tooltip over my trait list doesn't change my team."""
import os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"hidden_t.py")).read()
exec(src[:src.index("covered=[")])
new=lambda n:{"count":n,"items":[],"carry":None,"role":None,"manual":False}
on=lambda **s:[bar(k,s=s.get(k,3 if k in("Jax","Seraphine") else 1)) for k in team]
# 7 copies of Nasus, a tooltip covers one 2-star (28 December 20:29, picture 158)
def nasus():
    g=start();g.units["Nasus"]=new(7);look(g,on(Nasus=2)+[bar("Nasus",0,2),bar("Nasus",1)],4);assert g.units["Nasus"]["count"]==7;return g
g=nasus();look(g,on(Nasus=2)+[bar("Nasus",1)],6);assert g.units["Nasus"]["count"]==7,g.units["Nasus"]
look(g,on(Nasus=2)+[bar("Nasus",1)],12);assert g.units["Nasus"]["count"]==4,g.units["Nasus"]       # not for ever
g=nasus();gold(g,45);look(g,on(Nasus=2)+[bar("Nasus",1)],4);assert g.units["Nasus"]["count"]==4      # sold: the gold went up
# Then he becomes a 3-star: 7 until it is believed, never 3
g=nasus();low=[]
for _ in range(10):look(g,on(Nasus=3)+[bar("K'Sante",0)],1);low.append(g.units["Nasus"]["count"])
assert min(low)>=7 and low[-1]==9,low
# A 3-star nobody can name while his spare copy sits on the bench is himself, not my only 2-star out of sight (27 December 08:12)
g=start();g.units["Jax"]=new(10);g.units["Zoe"]=new(3)
look(g,[bar(None,s=3,isnt=()) if k=="Jax" else b for k,b in zip(team,on())]+[bar("Jax",0)],12);assert g.units.get("Zoe",new(3))["count"]==3,g.units["Zoe"]
# One bar too many on the board, with 3 stars: an augment's creature (31 December 19:53)
g=start();g.units["Nasus"]=new(3);look(g,on(Nasus=2)+[bar(None,s=3,isnt=set(ch)),bar("K'Sante",0)],14)
assert g.units["Nasus"]["count"]==3,g.units["Nasus"]
# A tooltip over the trait list
g=start();few=dict(list(g.my_traits.items())[:2]);old=dict(g.my_traits);g._store(few,clk[0]);assert g.my_traits==old and g.team==set(team)
look(g,on()+[bar("K'Sante",0)],25);g._store(few,clk[0]);assert g.my_traits==few                       # not for ever
print("COUNTS OK")
