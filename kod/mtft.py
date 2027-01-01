"""Item builds from MetaTFT's statistics: every ranked game from Platinum up on the current patch.
A build counts by how it placed AND how often it is played. A built-in copy covers a missing
internet; the newest numbers are read once a day, one champion a second."""
import gzip
import json
import os
import threading
import time
import urllib.request

import meta
import set19

API = "https://api-hc.metatft.com/"
QUERY = "queue=1100&patch=current&days=3&rank=CHALLENGER,DIAMOND,EMERALD,GRANDMASTER,MASTER,PLATINUM&permit_filter_adjustment=true"
HOURS = 24
PAUSE = 1.0           # seconds between two requests
ENOUGH = .008         # a build played in fewer of the champion's games says too little. Our own numbers, as are the next three
SEEN = 100            # ... or in fewer games than this
SOME = .03            # the same for a single item
GOOD = .15            # as tft_helper.OFTEN: from here an item may go on him
DATE = "2026-12-31"
TABLE = """Ahri|BT,RL,RT|BT:631:10,RL:787:2,RT:81:9,RR:239:3,GL:224:0,WG:140:0,BR:46:-2,TT:149:-12,BW:63:-11,WW:33:-14
Akali (K/DA)|WW,BV,TL|BB:74:36,BG:132:28,NL:51:25,WW:142:15,BR:57:13,GL:92:12,BW:130:8,BV:366:0,WL:87:5,TL:366:-3
Akali (True Damage)|RR,TL,RL|BW:82:19,BR:76:17,GL:70:17,WT:61:17,RG:129:14,RN:67:12,NL:44:13,TN:34:12,WG:69:8,RT:47:7
Alistar|TV,RV,VN|TV:842:3,TN:64:9,TG:210:2,VL:37:4,RN:41:1,GG:183:-4,RV:72:-1,NN:55:-12,VG:42:-12,VN:307:-22
Alune|RG,WT,TT|RG:393:21,WW:164:22,WT:322:12,BR:107:17,RT:126:11,BW:114:10,TN:120:8,WG:99:5,RR:162:3,TT:210:0
Amumu|TG,VN,VV|TV:98:17,TG:480:7,VN:789:-1,VV:44:12,TN:58:10,RV:359:1,GG:294:-3,NG:93:1,VL:48:1,NN:64:-1
Annie|RV,VN,TG|RV:469:25,VN:752:9,TG:315:-8,VV:33:-2,VL:41:-8,NN:51:-9,GG:241:-16,TV:63:-13,NG:45:-21,VG:53:-34
Aphelios|WR,BL,GL|WR:923:-1,BL:747:1,GL:152:9,BW:103:6,BB:164:4,WN:246:0,WW:57:3,WL:277:-6
Ashe|BB,BL,WL|BB:509:14,BL:703:6,WL:638:8,WN:166:-1,GL:82:-3,BW:139:-6,BR:39:-8,WW:54:-24,WR:262:-43
Aurora|RG,WT,BT|WW:100:35,RG:204:26,WT:194:22,RT:84:20,TN:66:19,TT:133:17,BR:47:18,WG:206:6,BW:65:5,RR:231:-1
Bard|WT,WW,BT|WT:589:30,RG:479:21,WW:219:28,TN:69:17,TT:78:13,BT:369:4,RT:63:4,WG:100:1,BR:51:-5,RR:91:-9
Baron Nashor|BG,BN,WV|BL:244:18,BB:88:17,TL:198:14,BR:83:15,WW:105:13,BG:169:5,WL:64:8,BV:96:5,BW:203:0,BN:225:-1
Braum|VN,RV,TV|VV:65:17,NN:74:17,VN:740:-1,RV:371:8,TV:207:11,VL:70:13,GG:353:5,TG:431:2,TN:46:1,NG:104:-6
Briar|BB,BG,WV|BB:164:33,BG:437:12,WV:561:8,BW:73:18,WN:36:16,GL:40:16,BL:164:10,WW:43:12,WL:70:11,NL:44:7
Camille|BL,WV,TL|BW:68:34,BL:251:28,BB:72:23,GL:49:22,WV:324:7,TL:360:2,WL:65:9,BG:267:1,NL:63:0,BV:257:-7
Dr. Mundo|VL,GG,VN|VL:98:26,RN:40:22,GG:458:9,VV:84:17,NG:101:15,TV:119:9,NN:114:6,VG:138:3,TG:421:-4,VN:597:-13
Draven|BT,BB,WL|BL:809:3,BT:732:2,BB:256:11,GL:305:8,WL:228:10,BW:82:13,TT:149:10,WW:40:1,WR:50:-63
Ekko|NG,RN,VG|NG:346:39,RN:134:40,VG:298:31,VV:63:25,VL:73:18,TV:114:16,TN:70:13,RV:279:4,NN:96:5,TG:281:-19
Elise|RV,TG,VN|RN:47:24,NG:67:7,VV:40:-5,VL:40:-7,VG:97:-11,TN:31:-15,TV:63:-17,NN:53:-20,RV:79:-44,GG:159:-57
Evelynn|GL,WG,TL|GL:269:30,WG:524:22,RR:523:7,BT:82:15,BW:123:4,RL:391:-7,TL:295:-5,TT:30:1,BR:57:-2,RT:40:-6
Ezreal|TT,BB,BL|TT:228:89,BT:221:56,WW:80:37,BB:176:33,GL:189:28,BW:102:21,BL:671:-4,WL:248:-21,WN:114:-80,WR:452:-93
Galio|NN,GG,VN|RN:91:53,NG:115:42,VV:81:34,VL:91:31,VG:170:24,TN:63:22,TV:141:20,NN:114:20,GG:312:-9,RV:217:-13
Garen|BG,VN,GG|VV:44:24,BG:591:9,RN:38:16,VL:61:13,TV:112:12,VG:67:8,NG:34:9,NN:66:7,VN:677:-10,RV:219:0
Gnar|WW,BW,WR|WW:126:55,BW:145:48,BB:145:42,BR:66:28,BL:317:21,WL:206:14,WN:193:14,GL:70:16,WR:723:-11,TL:39:-15
Gragas|NG,RN,VG|NG:376:43,RN:182:46,VG:272:35,VV:56:19,VL:63:12,TV:98:5,TN:48:0,RV:256:-6,NN:88:-5,VN:583:-18
Graves|BW,BG,TL|BW:123:25,BB:168:14,GL:208:13,WW:43:14,WL:133:10,NL:84:11,BG:446:-1,WV:121:4,TL:469:-6,BL:166:1
Gwen|GL,RL,TL|GL:71:16,WT:184:11,RN:68:14,WG:92:14,BW:86:13,BR:82:13,RG:256:7,RR:198:8,RL:472:0,RT:65:8
Illaoi|TV,TG,VN|NG:92:47,VV:54:40,VG:119:33,VL:75:29,NN:73:26,RN:30:23,TV:413:0,TG:343:1,TN:130:4,RV:184:-1
Janna|TT,RG,WT|TN:158:19,TT:221:14,RG:448:7,WW:143:11,BR:76:8,WT:245:2,RT:130:5,BT:349:-2,WG:96:2,BW:39:-3
Jax|BT,WV,BN|BT:844:7,WV:861:6,BN:822:6,TL:39:-36
Jhin|BL,WL,BB|BL:817:4,WL:661:3,BB:445:-2,GL:106:-4,WR:234:-13,WN:33:-16,BW:155:-20,WW:52:-23
Jinx|WR,BW,BB|WR:901:1,BL:757:0,WL:421:3,WN:162:5,BW:103:4,GL:89:3,BB:180:0,WW:51:-5
K'Sante|NG,TV,VG|RN:62:42,NG:241:25,VL:93:26,VV:71:26,TV:226:21,VG:223:19,TN:64:16,NN:92:14,GG:274:-4,RV:201:-3
Kai'Sa|WR,WL,WW|WR:878:0,WN:483:8,WL:392:9,WW:103:11,BW:93:3,BB:95:-3,BR:40:-8,BL:143:-36
Karthus|BW,RL,BT|TT:260:14,BW:95:18,RL:611:3,BR:60:15,GL:121:13,RT:217:8,RR:312:3,WG:99:8,BT:349:-1,TN:80:-6
Katarina|BV,RL,RR|RN:56:48,BV:292:36,BR:49:28,WV:95:22,TL:533:11,RL:629:7,WG:58:20,RR:136:17,BW:53:13,RT:41:13
Kayle|WR,WW,WT|RL:714:2,GL:347:8,RR:150:11,WR:704:-3,WW:205:5,RT:53:7,BW:117:4,WT:164:3,BR:71:-2,RG:35:-5
Kayn|TL,BG,BL|TL:351:33,BG:315:25,WV:236:13,WW:31:18,BW:67:13,BB:80:12,BV:159:9,NL:59:7,BL:405:-3,BN:314:-3
Kennen|RV,GG,VN|VV:58:38,RN:129:29,VL:94:25,TN:42:24,NG:71:18,NN:83:18,VG:108:13,TV:57:13,RV:126:-9,GG:206:-19
Kobuko|VN,RV,TG|VN:902:6,RV:168:13,TG:513:3,VV:57:5,GG:369:-4,NN:91:-6,TV:55:-11,VL:67:-17,VG:70:-28
Lee Sin|BV,BG,BN|BV:273:14,BG:319:12,BN:381:8,BL:55:8,BB:36:7,WV:276:0,TL:231:1,BW:59:5,NL:82:4,WL:42:-8
Leona|RV,GG,TG|RN:76:50,VL:106:34,VV:85:34,TN:72:27,TV:167:19,NN:112:19,NG:109:18,VG:151:16,RV:266:6,GG:312:-3
Lillia|RV,GG,TG|TN:71:43,RN:131:36,VV:68:31,TV:99:26,VL:103:26,NG:52:26,NN:99:11,VG:118:3,RV:169:-6,GG:248:-17
Locke|RR,RL,BV|RR:135:25,RN:107:22,BR:71:13,RL:386:5,WG:57:12,GL:78:8,BV:372:0,NL:57:6,TN:35:6,TL:356:-2
Lucian|BT,WL,BL|BT:488:22,WL:400:11,BL:513:4,GL:94:11,BW:130:8,WN:74:8,BR:37:5,BB:167:1,WW:149:-3,TL:33:-3
Lulu|BT,RR,TT|BT:628:6,RR:187:16,TT:403:8,RT:474:5,TN:202:5,WG:90:0,WT:73:-2,BR:46:-5,WR:83:-11,WW:42:-11
Lux|RR,GL,RL|BW:171:29,BR:119:23,RR:248:16,GL:123:16,RT:181:10,RL:538:-1,WG:126:3,WW:79:-1,RG:149:-3,WT:209:-4
Malzahar|GL,RL,RT|GL:398:20,RL:783:7,RR:394:15,BR:248:13,BW:194:8,RT:200:2,WG:59:-15,RG:64:-28,TN:44:-30,TT:80:-34
Mel|WT,WW,BT|WT:491:22,RG:427:14,WW:146:16,RT:90:8,BR:92:5,BT:374:-2,TN:108:-2,TT:177:-5,RR:123:-8,WG:83:-7
Miss Fortune|WW,WL,BT|WW:242:34,WL:355:16,BW:153:19,BR:41:18,BB:186:14,GL:109:14,WN:53:7,TN:32:7,BT:449:-7,TT:132:-3
Mordekaiser|BV,WR,WV|BV:713:4,WR:882:0,BN:534:0,NL:97:5,WV:109:4,RL:69:-6,TL:111:-18
Nasus|RV,VL,GG|VV:66:33,TV:94:23,RV:429:13,RN:105:20,TG:478:7,NN:103:15,VL:135:11,TN:49:12,GG:440:2,VN:443:-14
Neeko|GL,RL,BT|GL:341:23,RL:758:4,BT:552:5,BW:89:17,RT:106:8,RR:180:5,TT:135:0,BR:70:1,TN:53:0,WG:168:-9
Nidalee|GL,TL,RL|BR:80:23,RR:174:18,BW:131:10,RT:98:10,GL:126:6,WG:88:7,WT:177:5,TL:246:2,RL:486:-4,RG:102:1
Nunu & Willump|TN,WT,RG|TN:229:6,TT:52:7,BR:58:6,RT:87:4,RV:77:4,WT:123:-1,RG:288:-7,RR:86:-4,TL:83:-15,BW:31:-18
Olaf|VG,GG,VN|RN:37:37,NG:61:30,VG:117:18,VV:47:15,VL:50:11,NN:64:-6,GG:206:-32,TV:56:-31,RV:58:-41,TG:215:-55
Pyke|GL,BV,TL|GL:117:24,BB:129:18,BW:116:17,BG:275:9,NL:85:13,BV:446:1,BR:38:10,TL:383:0,BN:337:-1,WL:90:4
Qiyana|BV,TL,GL|BV:878:5,TL:899:2,GL:41:3,BL:73:-3,BB:200:-10,BW:31:-17,BN:47:-41
Rakan|WT,RG,TN|RN:101:16,BV:124:5,WT:197:0,RG:216:-1,TN:168:-1,WW:102:1,RV:67:0,RR:103:-2,TL:128:-2,RL:185:-4
Rell|TV,RV,VN|RN:71:37,VL:99:30,NG:100:29,VV:90:27,TN:71:21,TV:164:16,VG:145:14,NN:117:9,RV:236:-1,GG:332:-9
Renata Glasc|RT,BR,TT|RT:440:29,BR:522:22,TT:222:22,WT:193:10,RG:298:-5,WW:89:-2,BT:228:-6,RR:93:-13,WG:68:-14,TN:68:-16
Renekton|TG,GG,VN|VG:41:13,TV:42:12,TL:609:-4,TG:76:-1,GG:74:-1,TN:474:-17,VN:121:-15
Samira|BT,GL,WL|WW:135:66,BT:255:57,GL:120:43,BR:41:42,BW:157:30,TT:79:29,WN:64:27,TL:40:26,WL:398:-14,WR:272:-23
Senna|BT,BL,TT|BT:819:1,BL:709:-8,BB:114:4,TT:112:-5,BW:58:-11,GL:58:-23,WL:124:-39,WW:42:-39,WR:73:-48
Seraphine|WT,RG,TT|WT:637:20,RG:666:13,TT:134:13,RT:75:14,BT:423:3,TN:59:2,WW:84:1,RR:92:0,BR:72:-6,RL:262:-15
Sett|NG,VG,VN|NG:107:-8,VG:123:-10,VL:51:-12,VV:39:-14,NN:55:-16,GG:190:-39,TV:69:-45,VN:327:-58,TG:211:-61,RV:87:-64
Shyvana|VN,TG,GG|VN:784:1,TG:597:3,GG:329:1,RV:258:2,VV:56:6,VL:59:4,NN:72:2,TV:141:-1,NG:95:-2,VG:95:-9
Smeech|BG,BV,BN|BB:96:17,BW:125:9,BG:313:3,BV:244:5,BR:40:9,TL:231:0,GL:66:4,BN:372:-5,WN:33:2,NL:97:-1
Sona|TT,RG,WT|RT:136:24,TT:438:12,RG:129:16,WT:171:14,BR:50:17,RR:144:9,TN:492:-2,WW:59:1,BT:193:-12,RL:376:-22
Swain|RV,GG,TG|NG:136:42,VV:97:41,TN:86:40,VL:105:37,NN:125:29,VG:206:24,TV:169:23,RN:85:21,RV:231:0,GG:308:-13
Syndra|RR,RL,TT|BR:102:32,BW:96:24,WW:63:20,RG:126:18,RR:239:10,RT:190:10,WT:163:9,TN:80:1,RL:585:-13,WR:39:-1
Taliyah|RG,TT,WT|RT:123:19,BR:75:18,RR:267:6,RG:201:8,TN:80:10,BT:485:0,TT:156:6,RL:588:-7,WT:250:1,BW:82:1
Taric|NG,GG,VN|RN:64:43,TN:67:39,VL:113:36,NG:219:30,VV:88:33,VG:217:28,NN:116:27,GG:376:3,TV:171:7,TG:341:-8
Teemo|RR,TT,RL|RR:216:29,TT:172:21,WG:156:16,RL:650:2,GL:225:11,BT:536:0,RT:85:10,TN:84:3,BR:74:-3,BW:92:-10
Thresh|VN,TG,GG|VN:849:2,TG:607:6,RV:454:2,TV:82:7,GG:279:0,VV:42:5,VL:57:1,NN:67:-2,NG:32:-5,VG:60:-14
Tibbers|RN,GG,VN|NG:111:49,RN:110:43,VV:83:36,VG:177:29,VL:86:26,TN:55:22,TV:124:18,NN:118:16,RV:194:5,GG:350:-6
Tristana|BB,BW,WR|BB:305:29,WW:135:22,BW:234:13,WN:113:15,BR:53:8,TL:34:5,GL:111:3,WL:208:-1,BL:524:-14,WR:352:-16
Twisted Fate|RR,WT,WR|RT:107:28,RR:147:25,WT:205:19,BR:162:20,BW:168:14,WW:122:10,TN:32:7,WR:633:-11,WG:90:2,RG:68:0
Varus|BT,BL,BW|BT:509:18,BL:528:16,BB:178:23,BW:132:21,WW:154:17,WL:206:12,TT:167:12,GL:101:11,WN:51:4,BR:37:-2
Vayne|BW,WR,BB|WW:64:27,BW:127:22,GL:37:20,WR:876:-7,WL:411:0,WN:490:-2,BB:172:1,BL:337:-6
Vi|BG,BV,BN|BR:36:21,BB:59:19,BW:91:17,NL:88:11,GL:56:12,BG:316:3,BV:168:4,TL:220:2,WV:285:-8,WL:65:-4
Viego|GL,BL,BB|GL:127:36,BL:663:21,BB:140:31,TL:595:8,BW:70:17,BV:446:-5,WL:55:3,NL:39:-5,BG:95:-12,WV:117:-20
Vladimir|RG,TT,TN|RG:223:30,TT:309:20,TN:193:19,RT:83:19,RR:140:10,BR:38:12,WT:116:9,WW:42:9,BT:555:-12,TL:31:0
Wukong|TG,GG,RV|TV:140:15,TG:443:6,VN:749:-5,VL:68:11,GG:390:2,RV:262:4,NG:109:7,VV:71:4,NN:100:-1,VG:110:-3
Xayah|BL,GL,BT|BL:716:1,GL:125:15,BW:120:12,BT:666:-2,TT:108:8,WL:421:-1,BB:158:4,WW:68:3,WN:33:-3,WR:175:-21
Yasuo|BG,BL,TL|NL:77:33,BB:74:32,BW:80:26,GL:55:21,BG:275:12,WL:107:8,BT:35:5,BL:355:-5,WW:48:0,BN:325:-7
Yone|BG,WL,BN|BW:97:26,NL:77:24,BG:254:12,BB:80:16,BR:40:15,BV:256:9,GL:54:12,WL:174:9,WW:66:11,TL:289:5
Yorick|VL,VN,GG|VV:71:22,RN:46:21,VL:80:17,NG:67:15,VG:129:9,VN:718:-5,GG:388:3,TV:207:7,NN:96:9,TG:493:-4
Yunara|WN,WR,BW|WN:303:27,WR:835:7,BW:149:20,BR:42:20,BB:180:17,WL:248:0,WW:70:3,GL:55:2,BL:499:-13,BT:85:-34
Yuumi|WT,WW,BT|WT:497:16,RG:406:17,WW:144:9,BT:356:2,RT:100:4,RR:141:1,BR:97:0,TT:182:-5,RL:360:-15,BW:71:-9
Zac|NG,GG,VN|VV:61:24,NG:103:19,NN:76:16,VL:67:16,GG:364:6,RN:31:11,VN:707:-6,TV:247:5,VG:133:6,TG:480:-2
Zeri|GL,BT,BL|BW:130:29,WW:92:29,TL:31:30,WN:51:27,GL:122:18,BB:161:14,TT:102:15,BT:656:-5,BL:633:-17,WL:357:-22
Ziggs|WR,RR,BW|WR:866:3,RR:138:19,BW:157:17,WW:68:19,BR:130:12,GL:275:8,RT:80:9,RL:612:-6,WG:45:1,WT:102:-15
Zoe|RT,TT,RL|RT:165:24,WG:219:20,TT:217:16,RL:661:2,BR:68:10,BW:70:9,TN:83:8,RR:226:4,BT:439:-6,WR:55:-1"""


def average(places):
    return sum((i + 1) * n for i, n in enumerate(places)) / sum(places)


def fits(values, rate):
    """Tanks wear tank items, and others only when most put them on, like Sterak's Gage on Garen.
    Others wear what suits them, or what very many put on them."""
    return lambda role, k: values[k][role] >= 5 or rate.get(k, 0) >= .5 if role == "tank" else values[k][role] >= 3 or rate.get(k, 0) >= .25


def digest(detail, role, values, names):
    """One champion's answer as {"build": [3 items], "items": [[item, play rate, places gained]]}, best first."""
    item = lambda api: names.get(meta.plain(api[3:]))
    games = detail["item_games"][0]["count"]
    rows = [(sum(x["places"]), average(x["places"]), item(x["itemName"][:-2])) for x in detail["items"]
            if x["itemName"].endswith("-1") and sum(x["places"])]
    total = sum(sum(x["places"]) for x in detail["items"])
    base = sum(average(x["places"]) * sum(x["places"]) for x in detail["items"] if sum(x["places"])) / total
    rate = {k: n / games for n, _, k in rows if k}
    ok = fits(values, rate)
    items = [(k, n / games, (base - a) * n / (n + .02 * games)) for n, a, k in rows
             if k and k != "LL" and ok(role, k) and n >= SOME * games]
    items.sort(key=lambda x: (-(x[2] + .25 * x[1]), x[0]))
    score = {k: g + .25 * r for k, r, g in items}

    builds = []
    for b in detail["builds"]:
        ks = [item(i) for i in b["buildNames"].split("|")]
        if (len(ks) == 3 and all(ks) and "LL" not in ks and len(set(ks)) == 3 and sum(b["places"]) and all(ok(role, k) for k in ks)
                and (role != "tank" or sum(values[k]["tank"] >= 5 for k in ks) >= 2)):
            builds.append((sum(b["places"]), average(b["places"]), ks))
    best = []
    if builds:
        all_ = sum(n for n, _, _ in builds)
        mean = sum(n * a for n, a, _ in builds) / all_
        often = [b for b in builds if b[0] >= max(SEEN, ENOUGH * games)] or [b for b in builds if b[0] >= SEEN]
        if often:
            best = max(often, key=lambda b: ((mean - b[1]) * b[0] / (b[0] + .01 * all_), b[0]))[2]
    best = sorted(best, key=lambda k: -score.get(k, 0)) or [k for k, _, _ in items[:3]]
    return {"build": best, "items": [[k, round(r, 3), round(g, 2)] for k, r, g in items[:10]]}


def pack(table):
    return "\n".join(f"{u}|{','.join(t['build'])}|{','.join(f'{k}:{round(r * 1000)}:{round(g * 100)}' for k, r, g in t['items'])}"
                     for u, t in sorted(table.items()))


def builtin():
    out = {}
    for line in TABLE.strip().splitlines():
        u, build, items = line.split("|")
        out[u] = {"build": [k for k in build.split(",") if k], "items": [
            [k, int(r) / 1000, int(g) / 100] for k, r, g in (i.split(":") for i in items.split(",") if i)]}
    return out


def likes(table):
    """{item: how strongly it belongs on him}, the build first."""
    out = {}
    for k, rate, gain in table["items"]:
        x = min(rate, .8)
        if gain >= .05:
            x = max(x, min(GOOD + gain / 2, .8))
        elif gain < -.05:              # places worse than the rest: not on him, unless it is in the build
            x = min(x, GOOD - .01)
        out[k] = x
    out.update({k: .9 - n / 100 for n, k in enumerate(table["build"])})
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def apply(static):
    """These builds take the place of the pros' most worn items. Safe to call again."""
    table = static.get("mtft") or {}
    table = {u: t for u, t in table.items() if u in static["champions"] and u not in meta.PRO and t["build"]}
    static["pros"] = {**{k: v for k, v in static["pros"].items() if k not in ("likes", "proven")},
                      "builds": {**static["pros"]["builds"], **{u: list(t["build"]) for u, t in table.items()}}}
    static["best"] = {**static["best"], **{u: list(t["build"]) for u, t in table.items()}}
    static.pop("without", None)


def champion(api, champions):
    """DA_KSante19 is K'Sante."""
    s = meta.plain(api[3:].replace("19", "").replace("_Indie", ""))
    found = [n for n in champions if meta.plain(n) == s] or [
        n for n in champions if meta.plain(n).startswith(s) or s.startswith(meta.plain(n))]
    return found[0] if found else None


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"TFT-Item-Helper/{set19.NUMBER} (personal use)", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=40) as r:
        body = r.read(20_000_000)
    return json.loads(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)


def fetch(static, values, names):
    champions, out, failed = static["champions"], {}, 0
    for api in get(API + "tft-comps-api/unit_items_processed")["units"]:
        u = champion(api, champions)
        if not u:
            continue
        time.sleep(PAUSE)
        try:
            out[u] = digest(get(f"{API}tft-stat-api/unit_detail_items?{QUERY}&unit={api}&num_items=3"),
                            champions[u]["role"], values, names)
        except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError) as e:
            failed += 1
            if failed > 8:
                raise OSError(f"too many failed requests, the last one: {e}")
    if len(out) < .8 * len(champions):
        raise ValueError("too few champions")
    return out


def load(static):
    static["mtft"] = builtin()
    apply(static)


def start(static, folder, values, names):
    """Saved numbers first, then fresh ones in the background when they are a day old."""
    path = os.path.join(folder, "mtft.json")
    fresh = False
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        if saved["set"] == set19.NUMBER and len(saved["table"]) > 60:
            static["mtft"] = {**static["mtft"], **saved["table"]}
            apply(static)
            fresh = time.time() - os.path.getmtime(path) < HOURS * 3600
    except (OSError, ValueError, KeyError, TypeError):
        pass

    def run():
        try:
            table = fetch(static, values, names)
            with open(path + ".new", "w", encoding="utf-8") as f:
                json.dump({"set": set19.NUMBER, "table": table}, f)
            os.replace(path + ".new", path)
            static["mtft"] = {**static["mtft"], **table}
            apply(static)
            print(f"Item builds updated from MetaTFT for {len(table)} champions.")
        except Exception as e:
            print(f"Could not read MetaTFT's item statistics ({e}). Using the saved ones.")
    if not fresh:
        threading.Thread(target=run, daemon=True).start()
