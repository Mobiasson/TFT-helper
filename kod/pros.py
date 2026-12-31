"""What the pros really play: learned from the ranked games of the Pro Circuit
players (32 each from EMEA, AMER and APAC) that metatft.com lists publicly.

From every final board (champions, stars, items, place) this learns
  lift     which champions pros play together more often than chance
  results  the place pros get with each comp, how often they win and make the top 4
  builds   which items they put on each champion
Only these totals are kept, no names. Refreshed once a day, slowly; without
internet the totals read on December 25, 2026 are used.

Checked on players it had not learned from (260 boards, five extra champions
mixed in): it finds 93% of the pro's champions and 58% of whole boards. The
old formula found 76% and 18%. See test/pros_t.py.
"""
import gzip
import json
import math
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

API = "https://api.metatft.com/public/"
LOOKUP = "https://data.metatft.com/lookups/TFTSet{}_latest_en_us.json"
HOURS = 24
PAUSE = 1.0            # seconds between two requests
OLD = .4               # what a game from an earlier patch counts
A = 8                  # pairs seen less often than this say little
ENOUGH = 50            # games a comp needs before a win rate means something
BLANK = -.6            # a pair the built-in table does not list

NAMES = "Ahri|Akali (K/DA)|Akali (True Damage)|Alistar|Alune|Amumu|Annie|Aphelios|Ashe|Aurora|Bard|MEEP|Baron Nashor|Braum|Briar|Camille|Draven|Dr. Mundo|Ekko|Elise|Evelynn|Ezreal|Galio|Garen|Gnar|Gragas|Graves|Gwen|Illaoi|Janna|Jax|Jhin|Jinx|Kai'Sa|Karthus|Katarina|Kayle|Kayn|Kennen|Kobuko|K'Sante|Lee Sin|Leona|Lillia|Locke|Lucian|Lulu|Lux|Malzahar|Mel|Miss Fortune|Mordekaiser|Nasus|Neeko|Nidalee|Nunu & Willump|Olaf|Pyke|Qiyana|Rakan|Rell|Renata Glasc|Renekton|Samira|Senna|Seraphine|Sett|Shyvana|Smeech|Sona|Swain|Syndra|Taliyah|Taric|Teemo|Thresh|Tibbers|Tristana|Twisted Fate|Varus|Vayne|Vi|Viego|Vladimir|Wukong|Xayah|Yasuo|Yone|Yorick|Yunara|Yuumi|Zac|Zeri|Ziggs|Zoe".split("|")
# champion: its closest partners and ten times the lift. 12,004 games, 78 pros.
LIFT = "0:48=16,23=15,54=13,4=11,42=10,82=10,17=9,28=8;1:53=20,43=19,20=18,25=18,65=18,18=15,42=8,0=7;2:64=20,86=20,18=17,5=16,58=15,38=13,50=11,20=9;3:9=19,44=18,10=15,57=15,70=13,49=12,22=8;4:48=18,7=17,37=15,66=15,87=14,12=13,21=13,17=12;5:86=20,64=18,14=17,2=16,15=12,33=12,12=11,18=11;6:32=19,67=18,27=17,19=16,8=15,46=15,76=15,71=13;7:21=20,37=20,66=20,4=17,87=17,17=10,40=9,42=9;8:46=20,71=20,93=20,73=17,62=16,6=15,91=15,72=13;9:3=19,58=14,20=13,27=12,44=12,19=11,57=11,10=9;10:3=15,44=15,36=12,70=11,92=11,9=9,22=9,49=8;12:48=15,4=13,5=11,47=10,18=9,53=8,17=6,42=4;13:16=17,33=16,90=11,6=10,28=10,32=10,80=10,24=9;14:86=19,5=17,37=17,15=16,82=15,87=13,19=9,27=8;15:14=16,86=15,37=14,5=12,82=11,63=8,79=8,87=8;16:33=20,13=17,80=16,24=15,78=15,28=13,5=10,56=10;17:4=12,7=10,42=10,48=10,0=9,69=9,55=8,92=8;18:20=18,58=18,2=17,25=16,53=16,64=16,1=15,38=14;19:27=20,76=20,32=19,67=19,6=16,50=13,9=11,47=11;20:25=20,58=20,1=18,18=18,53=16,38=15,9=13,43=12;21:7=20,37=20,66=20,4=13,87=13,40=6,42=6,77=6;22:10=9,45=9,68=9,3=8,31=8,44=8,49=8,75=8;23:0=15,48=14,54=13,82=13,39=11,51=11,74=11,77=10;24:80=17,16=15,78=15,91=15,56=14,73=14,88=14,26=12;25:20=20,1=18,58=18,18=16,53=16,33=12,38=12,43=11;26:73=16,91=15,72=14,57=13,58=13,24=12,62=12,20=11;27:19=20,32=20,67=20,76=20,50=18,6=17,9=12,47=10;28:90=15,33=14,16=13,62=12,13=10,45=9,72=9,0=8;29:41=20,84=20,85=20,50=16,4=11,17=7,45=6,32=5;30:81=17,43=15,65=15,52=14,92=13,38=12,76=9,89=7;31:75=20,83=19,52=18,45=15,61=12,49=11,35=10,68=9;32:27=20,67=20,6=19,19=19,76=17,50=13,90=13,45=11;33:16=20,13=16,80=15,28=14,78=13,5=12,25=12,24=9;34:51=20,36=17,82=17,56=13,88=13,23=9,54=9,44=6;35:75=11,31=10,86=9,37=8,52=8,83=8,14=7,82=5;36:51=19,34=17,44=17,56=15,88=15,10=12,70=11,82=9;37:7=20,21=20,66=20,87=18,14=17,4=15,86=15,15=14;38:58=17,20=15,18=14,43=14,64=14,2=13,65=13,25=12;39:46=20,74=20,77=20,93=20,65=17,23=11,70=11,54=8;40:7=9,0=8,4=8,52=8,31=7,37=7,48=7,66=7;41:29=20,84=20,85=20,50=16,4=8,17=7,32=7,45=7;42:0=10,4=10,17=10,7=9,48=9,1=8,43=8,23=7;43:65=20,1=19,53=17,30=15,38=14,52=14,20=12,25=11;44:3=18,36=17,10=15,70=14,9=12,49=10,56=9,57=9;45:31=15,75=14,90=14,32=11,67=10,22=9,28=9,68=9;46:8=20,39=20,71=20,74=20,77=20,93=20,6=15,73=13;47:48=14,18=13,5=11,19=11,4=10,12=10,27=10,6=9;48:4=18,0=16,12=15,23=14,47=14,54=12,82=12,87=12;49:3=12,31=11,44=10,75=10,10=8,22=8,70=8,36=7;50:27=18,29=16,41=16,84=16,85=15,64=14,76=14,19=13;51:34=20,36=19,82=19,56=14,88=14,54=12,23=11,24=7;52:31=18,75=17,83=16,30=14,43=14,65=14,38=11,61=11;53:1=20,43=17,18=16,20=16,25=16,65=16,47=9,12=8;54:0=13,23=13,48=12,51=12,82=12,34=9,59=9,4=8;55:27=10,50=9,92=9,7=8,17=8,66=8,69=8,37=7;56:36=15,24=14,51=14,88=14,34=13,80=13,78=11,91=11;57:3=15,26=13,73=12,80=12,91=12,9=11,24=11,63=11;58:20=20,18=18,25=18,38=17,2=15,9=14,26=13,64=9;59:54=9,69=9,55=6,68=6,17=5,82=5,0=4,23=4;60:50=7,55=7,69=7,92=7,17=6,29=5,41=5,54=5;61:75=16,31=12,52=11,83=11,62=7,54=6,71=5,28=4;62:72=20,71=17,94=17,8=16,73=15,91=15,26=12,28=12;63:80=13,57=11,78=10,16=9,83=9,15=8,58=8,24=7;64:2=20,86=20,5=18,18=16,38=14,50=14,85=12,58=9;65:43=20,1=18,39=17,74=17,53=16,77=16,30=15,52=14;66:7=20,21=20,37=20,4=15,87=14,55=8,17=7,40=7;67:27=20,32=20,19=19,6=18,76=17,50=12,90=12,45=10;68:69=10,22=9,31=9,45=9,75=9,83=9,92=8,90=7;69:68=10,17=9,59=9,55=8,60=7,54=5,22=4,42=4;70:44=14,3=13,74=12,77=12,10=11,36=11,39=11,49=8;71:8=20,46=20,72=19,93=18,62=17,73=17,91=14,6=13;72:62=20,71=19,73=17,91=17,94=17,26=14,8=13,90=13;73:91=18,8=17,71=17,72=17,26=16,62=15,24=14,46=13;74:39=20,46=20,77=20,93=20,65=17,70=12,23=11,54=8;75:31=20,83=20,52=17,61=16,45=14,35=11,49=10,68=9;76:19=20,27=20,32=17,67=17,6=15,50=14,9=9,30=9;77:39=20,46=20,74=20,93=20,65=16,70=12,23=10,54=7;78:80=16,16=15,24=15,33=13,56=11,91=11,57=10,63=10;79:15=8,70=6,44=5,56=5,21=4,57=4,80=4,90=4;80:24=17,16=16,78=16,33=15,91=14,56=13,63=13,73=13;81:30=17,43=11,65=11,92=11,52=9,38=8,76=7,55=6;82:51=19,34=17,14=15,23=13,48=12,54=12,15=11,86=11;83:75=20,31=19,52=16,61=11,45=9,63=9,68=9,35=8;84:29=20,41=20,85=20,50=16,32=9,45=9,4=8,19=7;85:29=20,41=20,84=20,50=15,64=12,32=11,19=10,2=8;86:2=20,5=20,64=20,14=19,15=15,37=15,18=14,87=14;87:37=18,7=17,4=14,66=14,86=14,14=13,21=13,48=12;88:36=15,24=14,51=14,56=14,34=13,91=12,73=11,80=11;89:27=10,67=10,6=9,19=9,32=9,76=9,30=7,47=6;90:28=15,45=14,32=13,72=13,67=12,6=11,13=11,62=10;91:73=18,72=17,8=15,24=15,26=15,62=15,71=14,80=14;92:30=13,10=11,81=11,55=9,17=8,36=8,68=8,52=7;93:8=20,39=20,46=20,74=20,77=20,71=18,6=11,65=11;94:62=17,72=17,73=13,91=13,71=11,26=10,90=7,83=6"
# comp: how often pros finished 1st, 2nd ... 8th with it in ranked games on patch
# 19.2, read on December 26, 2026 from 95 public accounts (3,881 games)
PLACES = {
    "Jazz Ahri": [67, 41, 37, 52, 36, 47, 31, 24],
    "Swiftstriker Kayle": [36, 47, 46, 43, 37, 31, 28, 16],
    "Qiyana Reroll": [73, 48, 43, 30, 30, 25, 16, 13],
    "Jax Reroll": [91, 34, 27, 25, 24, 31, 16, 25],
    "Rock Aurora": [43, 45, 34, 33, 33, 18, 19, 23],
    "Juggernaut Vayne": [41, 48, 27, 37, 24, 21, 20, 10],
    "Draven Reroll": [73, 32, 26, 30, 18, 16, 20, 9],
    "Jazz Jinx": [21, 20, 21, 23, 25, 22, 15, 14],
    "Heartsteel Aphelios": [31, 21, 21, 12, 13, 23, 16, 16],
    "Heartsteel Yone": [15, 11, 16, 19, 27, 22, 16, 16],
    "Ionic Spark Jinx": [28, 16, 20, 21, 23, 11, 13, 7],
    "Classical Jhin": [28, 13, 12, 15, 14, 15, 21, 13],
    "Senna Reroll": [28, 21, 7, 8, 8, 8, 7, 18],
    "Ashe Reroll": [10, 13, 16, 8, 18, 7, 10, 6],
    "Gu Feng Xayah": [22, 11, 13, 5, 14, 6, 10, 7],
    "Zeri Mundo": [26, 11, 7, 8, 2, 11, 8, 5],
    "Renegade Graves": [6, 8, 14, 7, 5, 8, 1, 8],
    "Vladimir Zeri": [12, 12, 3, 1, 6, 4, 5, 9],
    "Malzahar Reroll": [6, 8, 3, 5, 6, 3, 4, 3],
    "Bard Reroll": [9, 5, 5, 4, 3, 2, 4, 4],
    "Viego Slayer Reroll": [8, 3, 4, 6, 5, 4, 0, 2],
    "Hyperpop Reroll": [2, 3, 4, 1, 2, 0, 1, 4],
    "Encore Ezreal Reroll": [2, 0, 2, 1, 2, 0, 0, 1],
    "K/DA Reroll": [1, 1, 1, 1, 0, 0, 2, 2],
    "Juggernaut Gnar Reroll": [0, 0, 0, 1, 1, 0, 0, 1],
    "Draven Viego Reroll": [0, 0, 0, 0, 0, 0, 1, 0],
}
# The items pros put on a champion most often, best first
BUILDS = """
Leona=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Yorick=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Aurora=Jeweled Gauntlet+Nashor's Tooth+Spear of Shojin
Garen=Sterak's Gage+Gargoyle Stoneplate+Crownguard
Yuumi=Void Staff+Jeweled Gauntlet+Spear of Shojin
Smeech=Sterak's Gage+Bloodthirster+Edge of Night
Ahri=Jeweled Gauntlet+Spear of Shojin+Nashor's Tooth
Vayne=Guinsoo's Rageblade+Kraken's Fury+Infinity Edge
Zac=Gargoyle Stoneplate+Spirit Visage+Protector's Vow
Graves=Sterak's Gage+Hand of Justice+Deathblade
Kayle=Jeweled Gauntlet+Guinsoo's Rageblade+Striker's Flail
Shyvana=Gargoyle Stoneplate+Spirit Visage+Crownguard
Jinx=Guinsoo's Rageblade+Infinity Edge+Last Whisper
Pyke=Edge of Night+Hand of Justice+Sterak's Gage
Seraphine=Morellonomicon+Void Staff+Jeweled Gauntlet
Alistar=Protector's Vow+Gargoyle Stoneplate+Warmog's Armor
Yone=Infinity Edge+Sterak's Gage+Edge of Night
Bard=Void Staff+Morellonomicon+Spear of Shojin
Qiyana=Hand of Justice+Edge of Night+Deathblade
Jax=Titan's Resolve+Spear of Shojin+Bloodthirster
Aphelios=Guinsoo's Rageblade+Infinity Edge+Kraken's Fury
Evelynn=Nashor's Tooth+Jeweled Gauntlet+Hand of Justice
K'Sante=Spirit Visage+Protector's Vow+Gargoyle Stoneplate
Braum=Gargoyle Stoneplate+Spirit Visage+Protector's Vow
Draven=Infinity Edge+Spear of Shojin+Last Whisper
Rell=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Xayah=Infinity Edge+Spear of Shojin+Last Whisper
Mel=Void Staff+Morellonomicon+Spear of Shojin
Nasus=Spirit Visage+Crownguard+Warmog's Armor
Vladimir=Spear of Shojin+Blue Buff+Morellonomicon
Gragas=Gargoyle Stoneplate+Evenshroud+Crownguard
Amumu=Gargoyle Stoneplate+Spirit Visage+Crownguard
Wukong=Gargoyle Stoneplate+Protector's Vow+Spirit Visage
Kai'Sa=Guinsoo's Rageblade+Kraken's Fury+Last Whisper
Dr. Mundo=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Galio=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Mordekaiser=Edge of Night+Guinsoo's Rageblade+Quicksilver
Nidalee=Jeweled Gauntlet+Spear of Shojin+Rabadon's Deathcap
Miss Fortune=Last Whisper+Infinity Edge+Spear of Shojin
Thresh=Gargoyle Stoneplate+Spirit Visage+Crownguard
Alune=Jeweled Gauntlet+Morellonomicon+Spear of Shojin
Zeri=Infinity Edge+Spear of Shojin+Last Whisper
Twisted Fate=Guinsoo's Rageblade+Void Staff+Jeweled Gauntlet
Ekko=Gargoyle Stoneplate+Evenshroud+Crownguard
Jhin=Infinity Edge+Last Whisper+Deathblade
Swain=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Yasuo=Infinity Edge+Edge of Night+Sterak's Gage
Senna=Spear of Shojin+Infinity Edge+Deathblade
Annie=Gargoyle Stoneplate+Crownguard+Spirit Visage
Ashe=Infinity Edge+Last Whisper+Deathblade
Illaoi=Protector's Vow+Gargoyle Stoneplate+Spirit Visage
Lulu=Spear of Shojin+Archangel's Staff+Blue Buff
Viego=Infinity Edge+Hand of Justice+Deathblade
Malzahar=Jeweled Gauntlet+Rabadon's Deathcap+Striker's Flail
"""

# champion=boards on which pros gave him two or more items, then how often each item was one of
# them (the two components as in tft_helper.ITEMS). 5,252 ranked games on patch 19.2, December 27, 2026
WORN = """
Leona=573 VN222 GG169 TG156 RV134 TV133 VL96 VG88 NG86 TN84 RN79 VV63 WV55 NN49 BG33
Garen=569 BG351 VN321 RV139 TV132 TG104 GG101 WV66 VV45 VL40 NN34 RN29 TN27 BN27 VG24 NG19
Yorick=569 VN333 TG234 GG177 TV153 RV112 VL81 VG63 VV61 NN61 TN58 NG54 RN51 WV36 BG25
Yuumi=554 WT258 RG197 RL196 BT186 TT123 WW87 RR86 BW73 RT65 TN56 BR48 WG47 GL42
Aurora=541 RL243 BT205 WG198 RR162 GL159 WT93 TT90 RG85 RT71 WW55 TN36 BW28
Ahri=497 RL352 BT290 TT110 RR109 WG98 GL96 RT67 WT55 BR45 BW40 RG33 TN28
Kayle=444 RL301 WR218 GL139 RR120 WW102 WT92 BW92 BR47 RG46 RT42
Zac=435 VN238 TG182 GG148 TV147 RV144 NG72 TN44 VV43 VL39 NN34 VG33 WV23 RN18
Vayne=435 WR354 WN212 BL174 WL146 BB101 BW62 WW45 GL25 BR22
Graves=433 BG188 TL166 BB122 WL121 BW88 GL88 BV82 BL62 NL52 BN34 WW22 BR19 WN17 WV17
Shyvana=432 VN264 TG228 RV138 GG124 TV93 NG72 VL46 VV40 VG36 NN27 WV26 TN23 BG22 RN15
Bard=431 WT251 RG229 BT171 WW98 RL80 RR58 TN41 RT32 TT31 BW30 BR30 WG19 WR17 GL17
Jinx=421 WR367 BL295 WL140 WN120 BB102 BW59 GL39 WW28 BR14
Seraphine=404 WT246 RG245 RL136 BT121 WW67 TT57 RR46 TN45 RT45 BR25 WG20 BW16 GL13
Qiyana=396 TL306 BV291 BB128 BL83 GL52 BG47 BW34 WL31 BN22 TT13 BR12
Evelynn=389 WG169 RL163 TL145 RR135 BT109 GL96 BW58 BR29 TT28 WT18 RT17 RG17 RN16
Smeech=381 BG163 BN116 BV96 WV89 BL87 BW66 TL60 WL55 BB46 BR27 NL22 WR20 WW18 WN17 GL16 NG12
Jax=363 BT330 WV327 BN279 BR48 TL11
Aphelios=354 WR292 BL233 WN117 WL88 BB67 WW49 BW48 GL40 BR17
Draven=321 BL269 BT188 WL103 BB74 GL73 TT72 BW29 BR20 WW16 WG10
Alistar=321 TV253 VN125 GG93 TG82 RV54 TN45 RN37 VL34 VV20 NN17 VG12
Gragas=319 VN186 NG145 RV97 TG89 RN67 VG66 GG60 TV41 VL33 NN26 WV23 TN19 VV12
Rakan=313 RG89 WT70 WW64 BT55 BV54 TN54 TV54 RL53 RN47 RR36 TT29 BN25 TL24 BW20 BR16 RT14 GL11 WG11 VG10 RV10
Braum=311 VN168 TG113 RV99 GG87 TV82 NG58 VG33 TN31 VV31 NN26 VL20 WV15 BG15 RN13
Mel=297 WT139 RG109 BT100 WW66 RL65 TN51 TT49 RR37 BW32 RT28 WG21 BR19 WL13 GL11
Nasus=296 TG140 RV109 GG97 VL71 RN69 WV65 NN43 VN37 TV34 VG31 VV28 TN27 RT22 BG13 BN10
Pyke=278 BV127 TL95 BG90 BN53 BB48 GL45 BL37 WL31 BW24 NL19 BR18 TT18 WV16 BT16
Rell=277 VN154 TG88 GG77 RV74 TV69 NG52 VV30 VG30 VL30 RN28 NN25 TN19 BG17 WV16
Yone=277 BL94 BG72 BV58 TL52 BN52 WL52 BW45 WV34 RL32 BB31 WW27 GL26 BT25 RG20 BR19 NG16 NL13 WR12 TT9
Amumu=273 VN195 TG118 RV107 GG60 TV55 TN42 NG35 WV32 VV18 VL18 NN16 VG12
Xayah=267 BL215 BT141 WL84 BB64 GL52 TT49 BW38 WW19 WR17 BR16
K'Sante=265 TG82 NG78 VN75 TV72 GG63 RV52 VG48 RN33 TN31 VL28 WV25 BG22 NN17 VV14 BN10
Vladimir=254 BT103 RG86 RL78 TT75 TN63 WT49 WW42 RR34 RT31 WG30 BR14 BW10 BV9 GL8
Alune=239 RL90 RG87 BT71 WW55 TT51 WT44 BW41 RR40 RT31 BR30 TN29 GL21 WG17
Kai'Sa=236 WR192 WN129 WL50 BB41 BL33 BR29 BW25 WW24 BT9 GL8
Wukong=231 VN135 TV80 TG78 RV75 GG70 NG46 VL24 TN21 VV18 WV14 VG12 NN10
Nidalee=216 RL111 WT60 BT59 RR48 BW29 GL27 BR27 RG27 TT25 TN24 WW23 RT20 TL16 WG14 WR11 BN10 BV8
Thresh=208 VN178 TG133 RV103 GG49 TV28 WV13 NG13 NN12 VV12 VL9
Dr. Mundo=203 VN96 GG75 TG72 TV44 RV44 NG38 VL29 VV22 VG21 NN20 BG19 WV12 RN11 TN7
Mordekaiser=202 BV158 WR156 BN59 NL58 RL29 WV21 BW13 BR10 TL8 RR7
Zeri=197 BL144 BT140 WL64 BB33 TT27 GL27 BW17 WW15 WN12 RG9 TN9 WG9 WR6
Twisted Fate=190 WR88 RL51 WT51 BW46 BR31 RT28 RR28 WL19 GL17 WW17 BT16 WG14 RG11 NL8 TT7 TN7
Miss Fortune=190 WL92 BL73 BT65 WW53 BB32 WR31 TT26 GL21 BW21 RG21 BR13 TN10 WN8 TL7
Ekko=182 VN79 NG68 RV58 VG42 TG34 RN34 GG34 WV24 TV24 TN20 VL17 VV15 NN8 BG7
Jhin=181 BL156 WL113 BB83 GL33 BW26 WR22 BR13 WW7
Galio=177 VN85 TG48 RV45 RN41 TV37 GG37 VG25 TN24 NG23 VL20 NN16 VV13 BG8 WV7
Sona=168 TN92 TT74 RL51 WR30 WT28 RG27 WW25 RR19 BL18 RT17 BR16 BW12 BT8 BB8 GL6
Swain=167 VN56 TG45 GG42 NG40 RN32 TV30 RV28 VG26 TN24 NN17 VL17 WV14 VV14 BG12 BN6
Senna=149 BT125 BL115 BB36 TT30 WL16 GL10 BW9 BR8
Yasuo=144 BL51 BG42 BV40 TL32 BN31 WL24 WV21 BW20 BB19 WW13 BT12 NL10 BR10 TT10 WR8 GL8 VG5 NG5
Vi=143 BG59 BN33 WV33 TL32 BL27 BW17 WL17 BB15 BV15 NG14 BR10 TT9 NL9 GL7 BT6 WW6 RN5 VG5
Nunu & Willump=142 RG51 TN33 RN27 WT20 BN19 TV17 VG17 WW16 RR13 BR11 RL11 NG10 RT10 TT10 BW9 TL8 WV7 BV7 RV6 TG5
Locke=135 RL44 BV42 RN39 BN30 TL23 RR15 WV14 GL14 BR11 WG11 BW8 NL8 TN7 RG7 VG6 WR5
Annie=134 VN114 RV69 TG52 GG25 WV23 TV10 VV9 VL7 NG6 NN5 RL5
Ashe=129 BL103 WL70 BB61 GL32 WN29 BW20 BR15 WR10
Lulu=108 BT65 RT49 TT44 RR31 TN28 WR9 RG7 WL6 WW6 RL5 WT4
Lee Sin=106 BG40 BN32 BV27 BL21 WV20 TL17 NL16 WL15 BW14 BB12 BT8 BR5 WR4 WW4 TT4
Janna=103 RG35 TT32 WW30 RL25 TN25 BT24 RR23 WT20 RT11 WG10 BR8 BW7 WR7
Illaoi=100 VN47 TG39 TV38 RV21 GG20 NG19 TN15 VG13 WV10 VL9 NN7 VV5 BG5 RN4 BN3
Gwen=91 RL31 RG22 WT21 RR20 BT19 RT13 BR12 BW11 WW11 TN11 TT11 TL10 BN7 RN7 WG6 WV5 GL4 BV3
Taliyah=83 BT33 RL31 WT30 RG27 RR21 TT14 WW13 TN11 BW10 RT10 WG7 BR3 GL3
Akali (True Damage)=66 RL22 BV19 RG18 TL15 WW12 BR11 WT10 RR8 BN8 BT8 BW8 TT6 GL6 WG5 TN3 NL2 RN2 WV2 RT2
Malzahar=64 RL47 RR24 GL23 RT14 BR13 BW11 RG10 TT7 WG7 TN5 BT5 WW4 WT3
Viego=60 BL46 TL27 BV17 BB16 GL13 WL8 BG8 BR6 BW5 NL3 BN3 VG2 TT2
Lucian=50 BL22 BT19 WL15 BB15 WN12 RG7 WW7 TT6 GL4 BW3 WT2 RL2 NL2
Lillia=43 RN20 VN11 VG10 VL9 TN8 WV6 GG6 TV6 VV5 TG5 BG5 NN4 RV3 NG3 BN2
Kobuko=40 VN34 TG28 VL10 RV9 GG8 VV5 WV3 TV2
Briar=38 BN15 WV11 TL11 BG9 WN7 BL7 NL6 WL6 BB5 WW5 BW4 WR4 NG2 GL2
Taric=38 NG12 TG11 GG9 VG8 TN7 NN7 VN6 WV5 RV5 TV4 RN4 BG4 VL3 VV3
Renekton=35 TL22 TN20 WV6 BL5 BG5 VN4 VV4 RV3 NG3 TG3 GG3 TV2
Baron Nashor=32 BT10 RL9 TL8 BW7 BL7 BR6 RG5 GL5 BG5 WL4 TN4 WW4 WV3 BN2 BB2
Teemo=32 RL24 BT15 GL12 WG7 BW5 RR5 BR4 WR3 WT3 TN2 RT2 BL2
Kennen=29 RL9 TG8 RN7 RV6 GG5 VL5 BN4 TL4 BG4 VV3 VN3 GL3 WG3 NG2 VG2 BR2 RR2
Tibbers=27 VG10 RN10 NG7 VN7 RV6 TG5 TN4 TV3 WV3 BG3 VV3 VL2 GG2
Lux=25 RR9 RL9 BT8 WT6 BW6 GL5 WW5 RT5 RG4 TT4 WG3 TN2
Ezreal=24 BL14 BT9 TT7 WL4 BR3 RG3 WW3 GL3 WR3 BB2 NL2 WN2
Ziggs=24 WR12 BW11 RL7 WT6 RG5 WW3 GL3 BR3 BT3 RR2 RT2
Karthus=19 RL14 RR10 BT7 WG6 WT3 TT3 BW3 RT2
Syndra=18 RL7 RG6 WT5 BW4 RR4 TT3 RT3 WG2 BT2 TN2 GL2 WL2
Renata Glasc=17 RT7 BT7 RG7 BR6 WT6 TN3 TT3 RL2 WW2
Neeko=13 RL8 BT6 WT4 BW3 WG3 RR3 GL2
Sett=12 BL5 TL5 VN5 GG4 BG2 BB2 TG2 TV2
Akali (K/DA)=10 WW4 BB3 BN3 RG3 WL2 BT2 BW2 BV2
Elise=9 RL5 BN3 WG2 GL2 GG2
Tristana=7 BL6 GL3 BB2 BR2 WL2
Yunara=7 WR6 WN4 WL3 BW2
Gnar=7 WR4 BB3 WL2
Olaf=6 BL3 WR2 GG2 VN2
Samira=6 BT5 BL4 BW2 GL2 BB2
Camille=5 BL4 BG3 BW3
"""


def plain(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def builtin(champions, items):
    key = {plain(n): k for k, n in items.items()}
    lift = {}
    for row in LIFT.split(";"):
        u, rest = row.split(":")
        for part in rest.split(","):
            v, x = part.split("=")
            pair = "|".join(sorted((NAMES[int(u)], NAMES[int(v)])))
            lift[pair] = max(lift.get(pair, -9), int(x) / 10)
    builds = {}
    for line in BUILDS.strip().splitlines():
        u, picks = line.split("=")
        builds[u] = [key[plain(i)] for i in picks.split("+")]
        assert u in champions, u
    worn = {}
    for line in WORN.strip().splitlines():
        u, rest = line.rsplit("=", 1)
        n, *picks = rest.split()
        worn[u] = {"": int(n), **{x[:2]: int(x[2:]) for x in picks}}
    return {"lift": lift, "blank": BLANK, "worn": worn, "results": {k: tally([i + 1 for i, n in enumerate(v) for _ in range(n)]) for k, v in PLACES.items()}, "builds": builds,
            "average": 3.85, "games": 12004, "players": 78, "date": "2026-12-25", "live": False}


def compact(profile):
    """The part of a player's matches this needs: [place, patch, [[champion id, stars, [items]]]]"""
    out = []
    for m in (profile or {}).get("matches") or []:
        s = m.get("summary") or {}
        if m.get("queue_id") == 1100 and s.get("units") and m.get("placement"):
            out.append([m.get("riot_match_id"), m["placement"], str(m.get("patch")),
                        [[u.get("character_id"), u.get("tier") or 1, u.get("itemNames") or []] for u in s["units"]]])
    return out


def learn(games, lookup, champions, items, comps):
    """games: [player number, *compact row]. Returns what builtin() returns, or
    None when there is too little to learn from."""
    names, item_of, key = {}, {}, {plain(n): k for k, n in items.items()}
    for u in lookup.get("units") or []:
        n, api = u.get("name") or "", u.get("apiName") or ""
        names[api] = ("Akali (K/DA)" if "KDA" in api else "Akali (True Damage)") if n == "Akali" else n
    for i in lookup.get("items") or []:
        item_of[i.get("apiName")] = key.get(plain(i.get("name") or ""))

    def champion(api):
        n = names.get(api) or names.get(re.sub(r"(19)_.*$", r"\1", str(api)))
        return n if n in champions else None
    boards, seen = [], set()
    for who, match, place, patch, units in games:
        if (who, match) in seen:
            continue
        seen.add((who, match))
        team = {}
        for api, stars, held in units:
            n = champion(api)
            if n and (n not in team or stars > team[n][0]):
                team[n] = (stars, {item_of.get(i) for i in held} - {None}, len(held))
        if len(team) >= 4:
            boards.append((who, place, patch, team))
    if len(boards) < 1500:
        return None

    def number(p):
        return tuple(int(x) for x in re.findall(r"\d+", p)[:2])
    now = max((number(p) for _, _, p, _ in boards), default=())
    recent = [b for b in boards if number(b[2]) == now]
    one, two, total = Counter(), Counter(), 0.0
    for _, place, patch, team in boards:
        w = (1 if number(patch) == now else OLD) * (1.45 - .1 * place)
        total += w
        us = sorted(team)
        for i, a in enumerate(us):
            one[a] += w
            for b in us[i + 1:]:
                two[a + "|" + b] += w
    lift, us = {}, sorted(champions)
    for i, a in enumerate(us):
        for b in us[i + 1:]:
            e = one[a] * one[b] / total
            lift[a + "|" + b] = round(max(-2, min(2, math.log((two[a + "|" + b] + A) / (e + A)))), 2)
    places = defaultdict(list)
    for _, place, _, team in recent if len(recent) >= 300 else boards:
        best, most = None, 3
        for c in comps:
            n = sum(u in team for u in c["units"])
            if n > most and team.get(c["carry"], (0, 0, 0))[2] >= 2:
                best, most = c["name"], n
        if best:
            places[best].append(place)
    worn, builds, pairs = defaultdict(Counter), {}, defaultdict(Counter)
    for _, _, patch, team in boards:
        for u, (_, held, n) in team.items():
            if len(held - {"LL"}) >= 2 and number(patch) == now:
                pairs[u].update({"": 1, **{k: 1 for k in held - {"LL"}}})
            if n >= 3:
                worn[u].update({k: 1 if number(patch) == now else OLD for k in held})
                worn[u][""] += 1 if number(patch) == now else OLD
    for u, c in worn.items():
        if c[""] >= 25:
            top = [k for k, _ in c.most_common(9) if k and k != "LL"][:3]
            if len(top) == 3:
                builds[u] = top
    builds = as_tanks(builds, champions)
    return {"lift": lift, "blank": 0.0, "results": {k: tally(v) for k, v in places.items()},
            "builds": builds, "worn": pairs if len(recent) >= 1500 else builtin(champions, items)["worn"], "average": round(sum(b[1] for b in recent or boards) / len(recent or boards), 2),
            "games": len(boards), "players": len({b[0] for b in boards}), "date": time.strftime("%Y-%m-%d"), "live": True}


TANK = {"VN", "TG", "GG", "RV", "TV", "VG", "VV", "NN", "NG", "VL", "RN", "TN"}


def as_tanks(builds, champions):
    """Without the tanks that pros play as a carry in some comp, like Sett with Infinity Edge:
    a comp that wants that says so itself, and everywhere else they stand in front."""
    return {u: ks for u, ks in builds.items() if champions[u]["role"] != "tank" or len(ks) < 2 or 2 * len(TANK & set(ks)) > len(ks)}


def tally(places):
    """[games, average place, times first, times in the top 4]"""
    return [len(places), round(sum(places) / len(places), 2), places.count(1), sum(p <= 4 for p in places)]


def rates(model, name):
    """How often pros win with a comp, counted and not estimated. Below ENOUGH
    games only the number of games is given."""
    n, _, first, top4 = model["results"].get(name, (0, 0, 0, 0))
    return {"games": n, "win": round(100 * first / n) if n >= ENOUGH else None,
            "top4": round(100 * top4 / n) if n >= ENOUGH else None}


def value(model, name, listed):
    """(0 for poor to 4 for the best, average place) of a comp. What pros
    really get counts most. Few games say little about the place, but a comp
    that pros hardly touch is rarely good, so it starts from further back."""
    n, place = model["results"].get(name, (0, 0))[:2]
    average = model["average"]
    guess = (n * place + 30 * (average + (.25 if n >= 25 else .6))) / (n + 30)
    return max(0.0, min(4.0, .7 * (2.2 + 3.5 * (average - guess)) + .3 * listed)), place if n >= 25 else None


def usable(model):
    return (isinstance(model, dict) and {"lift", "blank", "results", "builds", "average", "games", "players", "date"} <= set(model)
            and all(len(v) == 4 for v in model["results"].values()) and len(model["lift"]) > 300 and model["games"] >= 1500)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "TFT-Item-Helper/19 (personal use)", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=40) as r:
        body = r.read(20_000_000)
    return json.loads(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)


def accounts(players):
    """(player number, region, name, tag) of the real accounts, not the tournament ones."""
    out = []
    for i, p in enumerate(players):
        for a in p.get("aliases") or []:
            name, _, tag = (a.get("riot_id") or "").rpartition("#")
            if name and "TMNT" not in (a.get("region") or "TMNT"):
                out.append((i, a["region"].upper(), name, tag))
    return out


class Learner:
    """Keeps static["pros"] fresh in the background."""

    def __init__(self, static, folder, number):
        self.static, self.file, self.number = static, os.path.join(folder, "pros.json"), number
        self.items = {k: v["name"] for k, v in static["items"].items()}
        self.wants_window, self.games, self.lock = False, [], threading.Lock()
        try:
            with open(self.file, encoding="utf-8") as f:
                model = json.load(f)
            if usable(model) and model.get("set") == number:
                static["pros"] = {"worn": static["pros"]["worn"], **model, "builds": as_tanks(model["builds"], static["champions"])}
        except (OSError, ValueError):
            pass

    def fresh(self):
        try:
            return self.static["pros"]["live"] and time.time() - os.path.getmtime(self.file) < HOURS * 3600
        except OSError:
            return False

    def finish(self, games, lookup):
        model = learn(games, lookup, self.static["champions"], self.items, self.static["meta"])
        if not model:
            return False
        model["set"] = self.number
        tmp = self.file + ".new"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(model, f)
        os.replace(tmp, self.file)
        self.static["pros"] = model
        print(f"Learned from {model['games']} ranked games by {model['players']} pros.")
        return True

    def run(self):
        if self.fresh():
            return
        try:
            todo, games, failed = accounts(get(API + "pro_players")["data"]), [], 0
            for i, region, name, tag in todo:
                time.sleep(PAUSE)
                q = urllib.parse.quote
                try:
                    p = get(f"{API}profile/lookup_by_riotid/{region}/{q(name, safe='')}/{q(tag, safe='')}"
                            f"?source=full_profile&tft_set=TFTSet{self.number}")
                    games += [[i, *g] for g in compact(p)]
                except (OSError, ValueError, KeyError) as e:
                    failed += 1
                    if failed > 8:
                        raise OSError(f"too many failed requests, the last one: {e}")
            if self.finish(games, get(LOOKUP.format(self.number))):
                return
            raise ValueError("too few games")
        except Exception as e:
            print(f"Could not refresh the pro games ({e}). The window tries it next.")
            self.wants_window = True

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def receive(self, body):
        """The window fetched the same pages, because Python was turned away."""
        with self.lock:
            if not self.wants_window:
                return
            if "lookup" in body:
                self.wants_window = False
                games, self.games = self.games, []
                self.finish(games, body["lookup"])
            elif len(self.games) < 60000:
                self.games += [[int(body["player"]), *g] for g in body["games"]]
