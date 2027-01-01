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

import mtft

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
# 19.2, read on December 31, 2026 from 70 players (6177 games)
PLACES = {
    "Jazz Ahri": [122, 84, 73, 82, 71, 73, 75, 59],
    "Qiyana Reroll": [115, 95, 62, 55, 40, 45, 35, 31],
    "Jax Reroll": [142, 68, 40, 46, 44, 44, 32, 46],
    "Heartsteel Aphelios Yone": [69, 46, 49, 48, 72, 64, 44, 49],
    "Swiftstriker Kayle": [49, 63, 68, 64, 65, 43, 38, 25],
    "Juggernaut Vayne": [70, 72, 59, 63, 41, 48, 36, 20],
    "Rock Aurora": [78, 71, 47, 47, 49, 27, 45, 38],
    "Draven Reroll": [111, 53, 48, 36, 27, 24, 35, 24],
    "Jazz Jinx": [34, 40, 34, 35, 44, 39, 28, 32],
    "Ionic Spark Jinx": [54, 34, 35, 42, 31, 29, 26, 18],
    "Gu Feng Xayah": [70, 31, 34, 18, 22, 18, 25, 18],
    "Classical Jhin": [44, 22, 15, 27, 26, 28, 29, 26],
    "Pentakill Mordekaiser": [37, 34, 29, 24, 24, 24, 27, 17],
    "Senna Reroll": [45, 30, 14, 15, 12, 14, 12, 24],
    "Vladimir Fast 9": [38, 19, 11, 18, 15, 11, 20, 24],
    "Ashe Reroll": [14, 17, 22, 10, 22, 12, 11, 8],
    "Zeri Mundo": [34, 15, 9, 9, 4, 14, 12, 7],
    "Viego Slayer Reroll": [16, 8, 12, 14, 17, 17, 8, 5],
    "Beach Pop Taliyah": [8, 11, 19, 11, 7, 9, 6, 8],
    "Bard Reroll": [13, 10, 11, 9, 8, 6, 8, 9],
    "Malzahar Reroll": [11, 13, 4, 7, 9, 4, 5, 5],
    "Hyperpop Reroll": [11, 4, 7, 2, 5, 3, 2, 4],
    "Illaoi Reroll": [5, 6, 1, 1, 4, 4, 5, 7],
}
# The items pros put on a champion most often, best first
BUILDS = """
Ahri=Spear of Shojin+Striker's Flail+Jeweled Gauntlet
Akali (True Damage)=Jeweled Gauntlet+Edge of Night+Hand of Justice
Alune=Jeweled Gauntlet+Morellonomicon+Spear of Shojin
Amumu=Crownguard+Spirit Visage+Gargoyle Stoneplate
Aphelios=Infinity Edge+Kraken's Fury+Guinsoo's Rageblade
Ashe=Deathblade+Infinity Edge+Last Whisper
Aurora=Striker's Flail+Jeweled Gauntlet+Nashor's Tooth
Bard=Spear of Shojin+Morellonomicon+Void Staff
Braum=Crownguard+Spirit Visage+Gargoyle Stoneplate
Briar=Sterak's Gage+Bloodthirster+Hand of Justice
Dr. Mundo=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Draven=Infinity Edge+Spear of Shojin+Last Whisper
Ekko=Gargoyle Stoneplate+Evenshroud+Crownguard
Evelynn=Nashor's Tooth+Jeweled Gauntlet+Rabadon's Deathcap
Galio=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Gragas=Gargoyle Stoneplate+Evenshroud+Crownguard
Graves=Sterak's Gage+Hand of Justice+Deathblade
Gwen=Jeweled Gauntlet+Void Staff+Morellonomicon
Illaoi=Protector's Vow+Gargoyle Stoneplate+Spirit Visage
Janna=Morellonomicon+Blue Buff+Spear of Shojin
Jax=Bloodthirster+Spear of Shojin+Titan's Resolve
Jhin=Deathblade+Infinity Edge+Last Whisper
Jinx=Infinity Edge+Last Whisper+Guinsoo's Rageblade
K'Sante=Spirit Visage+Gargoyle Stoneplate+Protector's Vow
Kai'Sa=Giant Slayer+Kraken's Fury+Guinsoo's Rageblade
Kayle=Striker's Flail+Jeweled Gauntlet+Guinsoo's Rageblade
Kennen=Spirit Visage+Steadfast Heart+Jeweled Gauntlet
Kobuko=Gargoyle Stoneplate+Spirit Visage+Crownguard
Lee Sin=Sterak's Gage+Bloodthirster+Edge of Night
Leona=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Lillia=Ionic Spark+Titan's Resolve+Gargoyle Stoneplate
Locke=Jeweled Gauntlet+Bloodthirster+Hand of Justice
Lucian=Infinity Edge+Spear of Shojin+Deathblade
Lulu=Spear of Shojin+Archangel's Staff+Blue Buff
Malzahar=Jeweled Gauntlet+Rabadon's Deathcap+Striker's Flail
Mel=Spear of Shojin+Morellonomicon+Void Staff
Miss Fortune=Last Whisper+Infinity Edge+Spear of Shojin
Mordekaiser=Bloodthirster+Edge of Night+Guinsoo's Rageblade
Nasus=Spirit Visage+Crownguard+Warmog's Armor
Nidalee=Jeweled Gauntlet+Spear of Shojin+Rabadon's Deathcap
Nunu & Willump=Morellonomicon+Adaptive Helm+Bloodthirster
Pyke=Edge of Night+Hand of Justice+Sterak's Gage
Qiyana=Deathblade+Edge of Night+Hand of Justice
Rakan=Morellonomicon+Void Staff+Red Buff
Rell=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Renekton=Hand of Justice+Adaptive Helm+Infinity Edge
Seraphine=Spear of Shojin+Morellonomicon+Void Staff
Shyvana=Crownguard+Spirit Visage+Gargoyle Stoneplate
Smeech=Sterak's Gage+Edge of Night+Bloodthirster
Sona=Adaptive Helm+Blue Buff+Jeweled Gauntlet
Swain=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Taliyah=Spear of Shojin+Jeweled Gauntlet+Void Staff
Taric=Spirit Visage+Evenshroud+Sunfire Cape
Thresh=Crownguard+Spirit Visage+Gargoyle Stoneplate
Tibbers=Ionic Spark+Sunfire Cape+Adaptive Helm
Twisted Fate=Guinsoo's Rageblade+Void Staff+Jeweled Gauntlet
Vayne=Infinity Edge+Kraken's Fury+Guinsoo's Rageblade
Vi=Sterak's Gage+Bloodthirster+Titan's Resolve
Viego=Infinity Edge+Hand of Justice+Deathblade
Vladimir=Spear of Shojin+Jeweled Gauntlet+Blue Buff
Wukong=Gargoyle Stoneplate+Spirit Visage+Protector's Vow
Xayah=Infinity Edge+Spear of Shojin+Last Whisper
Yasuo=Infinity Edge+Sterak's Gage+Hand of Justice
Yone=Infinity Edge+Sterak's Gage+Last Whisper
Yorick=Warmog's Armor+Spirit Visage+Gargoyle Stoneplate
Yuumi=Spear of Shojin+Morellonomicon+Void Staff
Zac=Warmog's Armor+Spirit Visage+Gargoyle Stoneplate
Zeri=Infinity Edge+Spear of Shojin+Last Whisper
"""

# champion=boards on which pros gave him two or more items, then how often each item was one of
# them (the two components as in tft_helper.ITEMS). 6177 ranked games on patch 19.2, December 31, 2026
WORN = """
Leona=805 VN271 GG185 TG184 TV162 RV162 VL132 VG118 NG115 TN105 RN105 VV84 WV79 NN63 BG49 BN19 WN17 RG15 TT12 BR12 RT12 GL10 WG9 RR9 TL7 BW7 BV7 RL5 WR5 WT5 BL5 WW4 NL3 WL2 BB2
Yorick=720 VN392 TG267 GG230 TV183 RV136 VL106 VG72 VV72 NN71 RN70 NG67 TN67 WV53 BG33 WG9 BN9 RG5 GL5 BV4 NL3 TT3 WW3 BB2 WT2 RT2 TL2 WN2 BL2 RR1 WL1 BW1 RL1 BT1 BR1
Garen=667 BG405 VN354 RV162 TV154 TG118 GG118 WV69 VV54 VL48 RN39 VG34 TN32 NN30 NG28 BN27 RG6 WN4 GL4 WG4 BL3 RR2 RL2 TT2 BV2 BB2 BR1 WR1 NL1 WT1
Yuumi=664 WT297 RL238 RG218 BT217 TT150 WW124 RR98 BW76 RT75 WG62 TN61 BR57 GL53 WL7 TL7 NL5 BL4 WR3 BV3 WN2 GG1 BB1 BN1 RV1 BG1 NG1 WV1
Aurora=646 RL265 WG234 BT223 RR183 GL182 WT119 RG103 TT97 RT89 WW73 TN48 BW33 WL18 BR18 TL9 WR6 BV5 NL5 WV2 VL2 BL1 TG1 BG1 GG1 RV1 BN1 TV1 BB1 NN1
Smeech=641 BG231 BN148 BV142 WV130 BL112 BW101 TL91 WL77 BB71 BR43 WN42 WR41 NL38 GL33 WW29 NG16 RG16 RN15 WG15 TN13 VL13 TT13 RT11 GG10 WT10 VG10 RL10 TV8 NN7 TG7 RV6 BT5 RR5 VV3 VN3
Ahri=587 RL408 BT345 WG126 TT118 RR117 GL113 RT81 WT61 BR58 BW40 TN38 RG32 WW18 TL3 RN2 BL2 BG1 BN1 VV1 WL1 GG1 WR1 NL1
Bard=555 WT326 RG289 BT214 WW132 RL97 RR67 TN51 BW45 TT40 RT39 BR38 WR24 WG21 GL19 WL11 TL3 NL3 WN3 BN2 BV2 BG2 WV2 BL1 TV1 BB1 RV1
Shyvana=555 VN335 TG277 RV166 GG161 TV129 NG93 VL69 VV47 VG46 WV42 NN38 BG37 TN27 RN15 BN4 WL2 RG2 RL2 WN1 RR1
Graves=546 BG232 TL183 BB139 WL131 BW111 GL109 BV107 BL73 NL61 BN43 WW36 WN32 WV24 BR23 WR13 TT9 WT8 RG7 BT7 WG5 TN4 NG3 RR3 RN3 VL3 VG3 RV2 TV2 NN2 RL2 RT2 GG1 TG1 VV1
Vayne=546 WR425 WN242 BL210 WL183 BB124 BW86 WW63 GL35 BR28 RG10 NL7 BG6 WG6 BV4 RL3 TN3 BN3 BT2 TT2 TL2 WT2 RR1 VV1 TV1 RT1 NN1 WV1 TG1
Pyke=532 BV150 TL122 BG118 BN73 BB69 GL59 WL52 BL50 BW43 WV39 NL36 BR31 TT30 WN29 WG26 WW22 NG22 BT21 RG18 NN18 VL17 RN16 TG15 TN15 RL14 TV14 RV13 WR12 RR12 WT12 GG11 RT11 VV11 VG8 VN6
Jinx=530 WR455 BL359 WL171 WN157 BB124 BW69 GL56 WW40 BR16 BT4 NL3 WG3 RG3 TL3 BG3 RL3 BV2 GG1 WV1 WT1 RR1 TT1
Zac=525 VN280 TG212 TV178 RV166 GG158 NG99 VV49 VG49 TN49 NN40 VL36 WV27 RN19 BG9 BN6 NL3 WL3 RR3 RG2 BL2 WN2 BV2 WW2 WG2 GL2 BR2 WT1 BW1
Kayle=521 RL349 WR273 GL159 RR152 BW119 WT114 WW89 RT60 BR51 RG46 BV6 NL5 TL4 WV4 WG2 BG1 TN1 BN1 TT1 TV1 BT1
Seraphine=482 WT294 RG291 RL159 BT144 WW82 TT71 RR58 RT57 TN43 BR30 WG28 BW22 GL19 BV2 NL1 WV1 TV1 BL1 WR1
Jax=459 BT407 WV405 BN345 BR64 RL10 TL9 RR8 NL6 WW4 WT4 VL3 BW3 BV3 RV3 WR3 BL2 RN2 BG2 RG2 VG1 RT1 WN1 WG1 GL1 NN1 TN1 WL1
Evelynn=453 WG213 RL173 RR157 TL138 BT136 GL119 BW64 TT38 BR32 RT22 WT21 RN17 RG14 WW14 TN8 BV6 NL6 BN5 VL4 WR3 BL3 GG2 WV2 NN1 WL1 VV1 NG1
Qiyana=451 TL338 BV312 BB146 BL98 GL62 BG48 BW38 WL36 BN23 TT15 NL10 BR10 WV7 WW5 TN5 RG4 BT4 NG2 VL2 GG2 WG2 RN1 RL1 RR1 WN1 WR1
K'Sante=448 NG104 TG102 VN97 TV96 GG80 RV72 VG68 VL48 WV43 TN41 RN34 BG34 NN30 VV27 BN16 BR14 WN13 RT12 BV12 WT11 TT10 WG10 GL10 NL10 WR9 RR8 RG7 TL6 WL6 BB5 RL5 BW4 WW3 BT3 BL2
Yone=444 BL119 BG104 WL74 BN69 BV65 TL65 WV56 BW50 WW44 RL41 GL40 BB38 BR30 BT27 WR26 WN24 RG24 RR22 NL22 NG22 WG16 TT15 RN13 TG12 WT11 VG10 RT8 RV8 TN7 VN7 NN6 GG6 TV5 VV4 VL4
Aphelios=418 WR351 BL269 WN137 WL95 BB78 BW60 WW59 GL51 BR18 TL7 RG6 WV5 NL4 BG4 BV2 BT2 NG1 TG1 BN1 TN1
Braum=416 VN184 TG123 RV122 GG113 TV106 NG83 TN43 VG43 NN40 VV38 VL33 RN24 WV22 BG18 BN7 WG7 RG5 GL5 NL3 WN3 BV2 WR2 RL2 BB2 BL1 RR1 WW1 BT1 WT1 TL1 WL1
Rakan=416 RG113 WT80 WW77 TV72 BV70 TN62 RL62 BT62 RN60 TT43 RR39 BN37 BR23 BW21 TL20 WG18 RT17 VG15 GG14 RV14 GL13 BG12 NL11 VN10 WN9 VL9 NG7 TG7 BL6 WV5 WR4 NN3 WL3 VV3 BB2
Vladimir=413 BT179 RL148 TT106 RG97 TN90 WT74 RR64 WW56 RT49 WG48 BR21 GL16 BV15 BW14 TV11 RN9 WR6 WV6 BN5 TL4 BG3 WN3 NL3 TG3 RV3 WL2 BL2 VL2 NN1 GG1 NG1 VN1 VV1
Mel=391 WT168 RG131 BT104 RL80 WW69 TT60 TN60 RR50 RT40 WG40 BW37 BR28 WL18 GL14 WR12 WN9 BL8 BV6 WV5 BB4 TL3 BN3 VV2 RV2 BG2 VG2 NL2 GG1 VN1 VL1
Locke=385 RL65 BV56 BN55 RN54 TL50 GL38 WG36 WV35 RR34 BR34 BW28 RG25 RT23 TN23 BG21 WN19 TV18 WW18 NL18 NG18 RV17 VG16 BL15 VL15 TG14 GG12 WT12 TT11 WR11 BB10 NN8 VN7 WL7 BT6 VV5
Nasus=380 TG164 RV135 GG113 VL90 WV85 RN78 NN53 VN48 VG43 TV39 VV36 TN33 RT25 BG19 BN14 NG14 RR5 TL3 WW3 BB2 BR2 BV2 WT2 WR2 WG1 WN1 RL1 WL1 TT1 GL1 NL1 BT1
Draven=377 BL310 BT219 WL129 BB86 GL83 TT82 BW32 BR27 WW15 WG14 TL10 WR7 NL6 TN5 BG5 RG5 RL3 WN2 BV2 NG1 TV1 WT1
Rell=363 VN179 TG104 GG95 RV91 TV86 NG63 VV39 VL39 RN37 VG32 NN29 TN24 BG20 WV19 BN8 WW5 BV5 RL4 WT4 BW4 RR3 WN3 GL2 WR2 WG2 TL2 BL2 RT2 RG2 BR1
Gragas=359 VN183 NG156 RV99 RN90 TG87 VG83 GG60 TV43 VL39 NN28 VV23 WV20 TN16 BN10 BG10 WT6 NL2 WR2 RR2 WN2 RT2 TT2 RG2 WG2 BL1 BT1 WL1 GL1 TL1 WW1
Alistar=350 TV288 VN120 GG89 TG83 RV56 RN49 TN43 VL43 VV27 NN15 VG14 BG12 WV8 NG4 BN3 RG1 BW1 RR1 BV1
Vi=328 BG84 WV57 BN54 BL45 TL44 BB35 BV33 WL29 BW26 NL24 WN23 NG22 BR22 GL18 VG17 WG16 RL16 RG16 TN16 TG15 RR13 GG13 WW12 RN12 TT12 VL11 BT9 WR9 TV8 VV8 RT6 VN6 NN4 WT3 RV3
Galio=320 VN98 TG68 RN63 TV61 GG56 RV53 VG41 NG36 TN33 VL33 NN28 BG26 VV20 WV15 GL9 WT8 WG8 BN8 WW7 RG7 BV7 RR6 NL6 TT5 RT5 BR5 TL5 WN4 BL4 WR3 WL3 BB3 BT3 RL2 BW1
Amumu=318 VN213 TG129 RV120 GG70 TV60 TN55 WV45 NG39 VL23 VV22 NN20 VG16 BG7 RN6 BN5 RG2 RT2 WG2 WN1 BB1 WT1 BR1
Xayah=313 BL251 BT155 WL100 BB71 GL64 TT55 BW44 WR20 BR20 WW19 WG17 WN8 TN6 TL5 NL2 BG2 RL2 RG2 NN1 BV1 NG1 WV1
Nunu & Willump=298 RG68 TN56 RN37 RR37 BN35 WT32 TV29 RT27 BR26 WW24 RL23 WV21 VG21 TL21 BV19 TT18 NG18 GG15 BW14 GL13 VV12 TG11 VL11 RV11 WG10 VN8 BL7 BG7 NL7 NN7 WL7 WN4 WR4 BT3 BB2
Nidalee=289 RL118 BT70 RR61 WT54 RG39 GL36 TT35 BR34 WW29 TN27 RT27 BW24 TL21 WG21 WR13 BN13 BV12 BG9 RN9 NL8 WV7 BB5 VL4 NN4 TV4 WN4 WL3 VG3 BL3 RV3 GG2 VN1 NG1
Thresh=287 VN240 TG178 RV126 GG65 TV36 VL21 WV19 NN19 VV17 NG14 TN10 RN6 VG6 BG5 WW1 RT1 WN1 TT1
Twisted Fate=282 WR122 WT77 RL66 BW60 BR43 RT40 RR39 WL27 WG26 GL24 WW22 BT21 RG17 NL12 TT12 TN11 BV8 BG6 TL6 WV6 BN3 WN3 VV2 BL2 BB2 TG2 NG2 TV1 RV1 VN1 VL1 NN1 GG1
Wukong=274 VN150 TV91 TG90 RV90 GG78 NG54 VL24 TN24 WV23 VV22 VG14 NN14 RN5 BG5 BN3 BB2 BW1 BL1 WG1 RG1 WW1 BT1 WN1 RT1
Kai'Sa=268 WR217 WN147 BB45 WL44 BL38 BW38 WW30 BR30 GL9 BT9 WV7 NL5 RG4 WG2 BG2 TL2 RV1 RR1 WT1 RN1
Miss Fortune=265 WL118 BL95 BT82 WW74 WR41 BB38 TT33 BW27 RG27 GL25 WN15 BR14 TN11 TL9 WG7 NL6 WT5 RL5 BV4 BN4 WV2 RN2 VG2 TG1 GG1 RT1 NN1 RR1
Swain=262 VN75 GG61 TG52 NG50 RN41 RV38 TV36 VL34 VG32 TN29 VV26 WV23 NN19 BG18 BN11 RG9 RT7 WG6 TL6 WN5 RR5 BB5 BW4 BV3 NL3 WW3 GL3 BL2 WR2 WT2 BR2 WL2 BT1 TT1 RL1
Dr. Mundo=259 VN101 GG86 TG78 TV51 NG45 RV44 VG37 VL36 NN30 VV25 BG23 WV15 TN12 RN9 RL6 BV5 WN4 TT4 WG4 GL3 BL3 WT3 BN3 RR2 TL2 NL2 RG2 BR1 RT1 BW1 WL1
Alune=256 RG98 RL83 BT63 WW50 TT48 WT44 RT43 RR40 BW36 BR32 TN30 WG24 GL17 WL12 NL5 TL5 WR4 WV3 BL3 RV2 NG2 WN2 BN1 TG1
Ekko=254 VN94 NG86 RV74 RN48 TG47 VG45 GG37 TV33 WV27 VL26 TN22 VV19 NN16 BG12 WN6 BN6 RL5 RT5 WW5 WR4 WT3 WG3 BV2 NL2 BL2 RG2 BW1 TL1 BB1 BR1 BT1 TT1 RR1
Yasuo=238 BL78 BG67 TL56 BN48 BV45 WL36 BB35 BW33 WV32 GL22 NL20 WW19 BT19 TT18 BR16 WN10 WR8 NG6 VG5 TN5 RL5 TV4 NN4 TG3 WG3 RN3 RV2 RG2 RT1 GG1 VN1 VL1 VV1 RR1
Sona=224 TN119 TT94 RL59 WR50 WT41 RG29 RR27 WW24 RT22 BL20 BR18 BW16 BB14 BT13 GL7 TV6 TL4 WL3 RV2 WG1 NL1 RN1 BN1 VL1 BV1 WV1 VN1
Jhin=219 BL176 WL129 BB94 WR39 GL34 BW29 BR21 WW13 WN7 TL5 BG3 BV3 BN2 WV2 NL1 WG1 RG1 VG1 VN1 BT1 WT1
Mordekaiser=215 BV162 WR159 NL69 BN49 RL28 WV25 BW13 BR12 TL9 RR9 WT5 WW5 GL4 TN3 RG3 RN2 VV1 VG1 VN1 BG1 VL1 RT1
Zeri=207 BL139 BT136 WL65 BB33 GL32 TT28 BW21 WW16 WN16 RG12 WG11 TN10 TL6 WR6 BR6 RL4 BG3 BV2 RR2 WV1 BN1 WT1 NL1 NG1 VL1
Gwen=176 RL55 WT39 RG37 RR34 BT32 TN22 RT21 BR19 WW18 TT18 BW17 BN15 TL13 GL12 WG11 BV9 RN7 WV7 NL6 RV5 NG5 WN4 NN4 VG4 TV3 BG3 BL3 VN3 TG3 BB2 WL2 VL2 WR2 GG1
Senna=162 BT135 BL124 BB39 TT33 WL16 GL12 BW11 BR7 WR4 RG2 TN2 WG2 WV1 BV1 BG1 TL1
Annie=158 VN117 RV72 TG50 WV32 GG25 VV14 TV12 NG10 RL8 VL7 BG6 NN5 RN4 BW3 VG3 TT3 BT2 WR2 WN2 RR2 TN2 GL2 WG2 BN1 TL1 RG1 BL1 BR1 RT1
Illaoi=150 TV55 VN54 TG48 GG29 RV26 NG25 WV20 TN19 VG15 NN12 VL11 BG10 RN9 VV7 WN5 WR4 BN3 BW2 TT2 WT2 TL2 WG2 NL1 GL1 WW1 RR1 BR1 WL1
Lee Sin=146 BG45 BV36 BN34 WV26 BW25 BL24 TL21 WL18 NL15 BB14 BR9 BT6 WR6 TT6 RT5 WW4 RL4 VG4 TN4 WG3 WT3 WN3 RG3 GG2 GL2 VN2 NG2 VL1 RR1 RN1 RV1 NN1
Janna=134 RG50 TT34 RR29 WW29 RL28 TN28 BT28 WT28 RT16 WG13 BR11 WR10 BW10 GL4 BL2 BB1 NN1 BG1 WL1 VL1 WV1 BV1 TG1 NG1 TL1 VG1 NL1 RN1
Ashe=123 BL98 WL69 BB55 GL30 WN26 BW18 BR13 WR8 WW6 WV3 BV2 TL1 RR1 BG1
Akali (True Damage)=109 RL29 BV24 TL23 RG17 RR17 WW14 BR14 GL11 BW10 WG10 TT9 WT8 TN8 RT8 RN7 BN7 BT7 WV4 TV3 VL3 WR3 NL3 WL3 WN3 NG2 BG2 NN2 RV2 GG1 BB1 VN1 TG1 BL1
Lulu=108 BT64 RT48 TT43 RR31 TN24 WR9 WT7 WL7 RG7 WW6 RL4 NL3 BR2 BV2 BW2 TL1 NN1 GG1 NG1 RN1 WN1 BG1
Viego=102 BL47 TL26 BB23 BV18 GL16 WL13 BR9 BW8 NL7 BG7 RG6 WW6 BN6 WV5 WG5 TN4 NN4 VG4 RN4 WN3 TT3 NG3 RT3 VL3 TG3 BT2 TV2 WT1 GG1 VN1 RL1 WR1 RV1
Lillia=94 RN23 WV13 VN13 VG13 TN12 RV12 TG10 VL10 BG9 RR9 TV8 RT7 GG7 RG6 VV6 WN6 NG6 NN5 WG4 WR4 RL4 NL4 BN4 WT3 BV3 BR3 BL2 WW1 TT1 GL1 BB1 BW1 BT1
Taliyah=88 BT33 WT31 RL29 RG23 RR19 WW14 TT12 RT12 TN12 WG11 BW10 BR8 GL3 VG2 VL2 TL2 BL1 NL1
Malzahar=77 RL53 RR28 GL26 RT19 BW18 BR15 RG10 TT10 TN7 BT5 WW4 BV2 WG2 WT2 TL1 WV1 BG1 NL1 TV1
Lucian=76 BT24 BL24 BB19 WL17 WN17 TT12 WW7 RG7 GL6 BW5 BR4 TL3 WT3 BV3 NL3 WG3 VG3 BN2 TN2 RR2 VN2 RN1 TG1 BG1 NN1 RL1 NG1 WR1 VL1
Kennen=70 TG17 VL15 RN12 RL12 RV9 TL7 WG7 GG6 VV6 VG5 WV5 NG5 BN5 RR5 BG5 NN4 RG4 WT4 BV3 NL3 BR3 RT3 VN3 WN3 BW2 GL2 TV2 BL2 TT1 WL1 TN1 WW1 BB1
Tibbers=59 RN14 NG13 VG11 VN9 TG8 BG8 TN8 VL7 GG7 TV7 RV6 BN5 TT4 VV4 WV4 RR3 WN2 WW2 BR2 NN2 RG2 BV2 BL1 BT1 GL1 BB1 NL1 WR1
Taric=52 TG15 NG12 GG11 VG10 VN9 TN9 NN7 WV6 VL6 TV5 RV5 VV5 BG5 RN4 WW2 BN2 WN2 RL2 RT1 BV1 BB1 BT1 WR1 NL1
Briar=49 BG14 BN14 TL14 WV13 BL9 WL7 BV6 WN6 WR5 NL5 GL5 WW5 BW4 BB4 BR3 WG2 TV2 VG1 TT1 RT1 VL1 RV1 NG1 BT1
Kobuko=46 VN40 TG27 RV13 GG13 VL9 VV5 WV3 BG2 TV2 NN1
Renekton=44 TL23 TN20 WV7 BL7 VN6 BG6 VV4 TG4 RV4 GG4 NG3 TV2 WT2 VL2 BB2 RR1 WL1 WN1 RT1 BN1 RG1 NN1 RN1 GL1 NL1
Teemo=38 RL27 BT16 GL13 WG10 BR6 RR5 WT4 WR4 BW4 TN3 RT2 WW2 BL1 RG1 TT1 NL1 VL1
Lux=37 RL15 RR11 BT10 BW10 RT7 WT7 WW6 GL6 RG6 TT5 WG4 TN2 BR2 WV1 TG1 VG1 WN1
Ezreal=31 BL20 BT11 TT9 GL5 WL5 RG4 BR4 BB4 WR3 WW2 NL2 BG1 NN1 WT1 WN1 TL1
Ziggs=30 WR14 BW11 WT8 RL8 WW4 RG4 BR3 GL3 TL2 RT2 RR2 WG1 NG1 WL1 TN1 RN1 BT1 WN1 TT1 NL1 BL1
Baron Nashor=30 BL10 BT6 RL6 BG5 BR5 BW5 TL5 TN5 GL4 WV4 WW4 RG3 BN3 WT2 TT2 WL2 WG1 VG1 WN1 RR1 VL1 BB1 TV1
Karthus=28 RL17 RR12 BT9 TT6 WG5 WT4 BW4 RT3 RG2 TN2 GL2 BR2 NL1 WR1 BN1 NN1 TV1 TG1
Syndra=27 RL12 RR6 RG6 WT6 GL5 BT5 BW4 TT3 RT3 TN3 WG2 WW2 TL1 BV1 WN1 WL1 BR1 WR1 BG1 VL1
Sett=26 VN9 GG6 BL6 BG5 TL5 VG4 VL3 WV3 VV3 NG3 RV2 TN2 BB2 TG2 BR1 TT1 RT1 BW1 WN1 BN1 TV1 WG1 WT1 RN1
Renata Glasc=23 RG10 WT8 RT8 TT7 BT7 BR7 RL4 WW3 TN3 WG2 WL1 GL1 RR1
Olaf=20 BL8 WR6 GG5 TG4 BB3 NG3 RV2 VN2 WN2 BG2 VL2 RN1 VG1 GL1 WL1 RR1 BR1 WV1 RG1 NN1 BN1
Tristana=15 BL9 WL5 BR3 BB3 GL3 BW2 BT2 WR2 RR1 RV1 WW1 RL1 VL1
Kayn=15 BV3 GL3 BL3 WV2 WR2 TL2 RL2 VL2 VV1 BN1 RV1 WG1 TT1 WT1 WL1 WN1 TN1 BR1 NL1 BG1 RR1 BB1 RT1
Akali (K/DA)=14 BV5 BB4 RG3 BG3 BT2 BR2 TL2 BN2 TG2 WW1 WR1 WL1 NL1 WT1 TV1 TT1 WV1 BL1 BW1
Yunara=11 WR8 WN6 BB4 WL3 BL2 GL2 BW1 RL1
Elise=11 RL5 BN3 VN2 GG2 NG2 GL2 WG2 BG1 BV1 TV1 RV1 RG1 RT1 RR1 TL1
Gnar=10 WR7 BB3 WL2 WN2 TT1 BW1 BR1 WT1 WG1 NL1 BL1 GL1 WW1
Neeko=10 RL7 BT4 WT3 BW3 GL3 WG3 WR1 TT1 RT1 TN1
Varus=9 BL7 BT4 WL3 WG2 BW2 WR1 WW1 TT1 GL1 BB1
Samira=9 GL3 BT3 BW2 BL2 BB2 WN1 BG1 RR1 RV1 NG1 NN1 WL1 BV1 TT1
Camille=7 BL5 BW4 BG3 WR1 TL1 NL1 WN1 WV1 BB1 GL1
Katarina=4 RL2 BR2 BV1 TL1 RG1 BN1 RR1 BT1
Zoe=2 RR1 BT1 RL1 WT1 WG1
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
            if n > most and max(team.get(u, (0, 0, 0))[2] for u in (c["carry"], c.get("carry2"))) >= 2:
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
                mtft.apply(static)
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
        mtft.apply(self.static)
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
