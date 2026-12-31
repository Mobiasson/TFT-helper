import sys;sys.path.insert(0,"/home/claude")
import tft_helper as T,set19
T.fetch_riot=lambda:{"img":{"Ahri":"a"},"augments":{"K/DA Prismatic Tour":"Gain 3 K/DA champions","Rock Crest":"Gain a Rock Emblem","Stone":"a rock falls"}}
T.CACHE="/tmp/none.json"
import os;os.path.exists(T.CACHE) and os.remove(T.CACHE)
s=T.load_static();c=s["champions"];assert len(c)==94
# second, independent source for who has which trait
ref="""Beach Pop|Taric, Zoe, Ashe, Renekton, Syndra, Graves, Zac, Taliyah
Classical|Katarina, Nasus, Renata Glasc, Samira, Jhin, Thresh, Vladimir
EDM|Jax, Vi
Gu Feng|Wukong, Xayah, Janna, Lee Sin
Heartsteel|Kayn, Sett, Ezreal, K'Sante, Alune, Yone, Aphelios
Hyperpop|Kobuko, Ziggs, Lulu, Tristana, Teemo
Illbeats|Illaoi, Braum, Draven, Yuumi
Ionic Spark|Elise, Yunara, Annie, Lux, Briar, Tibbers, Aurora, Jinx, Shyvana, Gwen
Jazz|Lucian, Bard, Galio, Smeech
K/DA|Lillia, Neeko, Gragas, Evelynn, Kai'Sa, Ahri, Leona, Akali (K/DA)
Pentakill|Gnar, Olaf, Karthus, Viego, Kayle, Yorick, Mordekaiser
R&B|Mel, Rell
Rock|Olaf, Varus, Camille, Swain, Locke, Vayne, Pyke
True Damage|Kennen, Qiyana, Ekko, Senna, Yasuo, Akali (True Damage)
Arcanist|Ziggs, Zoe, Annie, Karthus, Swain, Mel, Vladimir
Bodyguard|Kennen, Lillia, Jax, Nasus, K'Sante, Tibbers, Leona
Choreographer|Lulu, Renata Glasc, Syndra, Viego, Ahri, Garen, Nidalee, Rakan
Encore|Neeko, Varus, Ezreal, Lucian, Jhin, Yuumi, Taliyah
Frontman|Elise, Kobuko, Sett, Illaoi, Renekton, Galio, Swain, Shyvana, Thresh, Nunu & Willump
Hitmaker|Lucian, Tristana, Senna, Jinx, Xayah, Miss Fortune
Juggernaut|Olaf, Taric, Annie, Gragas, Braum, Ekko, Yorick, Zac, Vi
Manager|Alune, Leona, Dr. Mundo
Prodigy|Neeko, Lux, Ekko, Malzahar, Alune, Janna
Renegade|Qiyana, Samira, Evelynn, Aurora, Graves, Pyke
Slayer|Katarina, Kayn, Camille, Briar, Viego, Yasuo, Yone, Smeech
Swiftstriker|Yunara, Ziggs, Ashe, Jax, Bard, Kayle, Locke, Zeri
Trickshot|Gnar, Samira, Draven, Kai'Sa, Vayne, Twisted Fate"""
for l in ref.splitlines():
    t,n=l.split("|");assert set(n.split(", "))=={k for k in c if t in c[k]["traits"]},t
assert s["augments"]["Stone"]["traits"]==[] and s["augments"]["K/DA Prismatic Tour"]["traits"]==["K/DA"]
print("94 champions, traits agree across both sources")
