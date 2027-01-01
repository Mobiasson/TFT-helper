"""Comp data for set 19, patch 19.2, read December 31, 2026. Nothing rests on one player.

COMPS, BIS, SPECIALS   most played by many pros: 6177 final boards of 70 Pro Circuit players
BOARDS                 levels 8-9 pros' final boards, levels 4-7 nine pros or all ranks
PLANS, TIMING          level and roll timing, all ranks and recorded games of strong players

name|tier|board|items per unit (the first unit is the carry)"""
UPDATED = "patch 19.2, December 31"
SHEET = "many pros"

COMPS = """
Jazz Ahri|B|Ahri,Leona,Garen,K'Sante,Galio,Yuumi,Lucian,Illaoi|Ahri=Spear of Shojin+Striker's Flail+Jeweled Gauntlet;Garen=Sterak's Gage+Gargoyle Stoneplate;Yuumi=Spear of Shojin+Morellonomicon+Void Staff;Leona=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Qiyana Reroll|S|Qiyana,Evelynn,Gragas,Ekko,Kennen,Graves,Aurora,K'Sante|Qiyana=Deathblade+Edge of Night+Hand of Justice;Gragas=Gargoyle Stoneplate+Evenshroud+Crownguard;Evelynn=Nashor's Tooth+Jeweled Gauntlet+Rabadon's Deathcap;Ekko=Gargoyle Stoneplate+Evenshroud+Crownguard;Graves=Last Whisper+Sterak's Gage+Hand of Justice
Jax Reroll|S|Jax,Seraphine,Nasus,K'Sante,Lillia,Kennen,Leona,Vi|Jax=Bloodthirster+Spear of Shojin+Titan's Resolve;Nasus=Spirit Visage+Crownguard+Warmog's Armor;Seraphine=Spear of Shojin+Morellonomicon+Void Staff;Leona=Steadfast Heart+Warmog's Armor+Titan's Resolve;Vi=Sterak's Gage+Bloodthirster+Titan's Resolve
Heartsteel Aphelios Yone|C|Aphelios,K'Sante,Yone,Leona,Alune,Sett,Kayn,Ezreal|Aphelios=Infinity Edge+Kraken's Fury+Guinsoo's Rageblade;Leona=Gargoyle Stoneplate+Spirit Visage+Evenshroud;Yone=Infinity Edge+Sterak's Gage+Edge of Night;K'Sante=Spirit Visage+Protector's Vow+Gargoyle Stoneplate
Swiftstriker Kayle|B|Kayle,Yorick,Olaf,Swain,Bard,Galio,Locke,Mel|Kayle=Striker's Flail+Jeweled Gauntlet+Guinsoo's Rageblade;Yorick=Warmog's Armor+Spirit Visage+Gargoyle Stoneplate;Bard=Spear of Shojin+Morellonomicon+Void Staff;Locke=Jeweled Gauntlet+Hand of Justice+Bloodthirster;Mel=Void Staff+Spear of Shojin+Morellonomicon
Juggernaut Vayne|A|Vayne,Yorick,Olaf,Zac,Pyke,Graves,Twisted Fate,Taric|Vayne=Infinity Edge+Kraken's Fury+Guinsoo's Rageblade;Zac=Gargoyle Stoneplate+Spirit Visage+Protector's Vow;Yorick=Warmog's Armor+Spirit Visage+Evenshroud;Pyke=Edge of Night+Hand of Justice+Sterak's Gage;Graves=Sterak's Gage+Hand of Justice+Deathblade
Rock Aurora|A|Aurora,Alistar,Pyke,Swain,Bard,Galio,Locke,Mel|Aurora=Striker's Flail+Jeweled Gauntlet+Nashor's Tooth;Pyke=Edge of Night+Hand of Justice+Sterak's Gage;Bard=Spear of Shojin+Morellonomicon+Void Staff;Locke=Ionic Spark+Jeweled Gauntlet+Bloodthirster
Draven Reroll|S|Draven,Braum,Kai'Sa,Vayne,Illaoi,Olaf,Swain,Twisted Fate|Draven=Infinity Edge+Spear of Shojin+Striker's Flail;Braum=Crownguard+Spirit Visage+Gargoyle Stoneplate;Kai'Sa=Giant Slayer+Kraken's Fury+Guinsoo's Rageblade;Vayne=Guinsoo's Rageblade+Last Whisper+Kraken's Fury;Swain=Warmog's Armor+Evenshroud+Spirit Visage
Jazz Jinx|C|Jinx,Shyvana,Lucian,Annie,Galio,Yuumi,Braum,Mel|Jinx=Infinity Edge+Last Whisper+Guinsoo's Rageblade;Shyvana=Crownguard+Spirit Visage+Gargoyle Stoneplate;Yuumi=Jeweled Gauntlet+Spear of Shojin+Blue Buff;Braum=Evenshroud+Gargoyle Stoneplate+Protector's Vow;Mel=Void Staff+Spear of Shojin+Morellonomicon
Ionic Spark Jinx|A|Jinx,Shyvana,Gwen,Annie,Tibbers,Miss Fortune,Elise,Aurora|Jinx=Infinity Edge+Last Whisper+Guinsoo's Rageblade;Shyvana=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor;Gwen=Jeweled Gauntlet+Void Staff+Morellonomicon;Miss Fortune=Last Whisper+Infinity Edge+Spear of Shojin;Aurora=Jeweled Gauntlet+Spear of Shojin+Morellonomicon
Gu Feng Xayah|S|Xayah,Wukong,Janna,Lee Sin,Miss Fortune,K'Sante,Leona,Lucian|Xayah=Infinity Edge+Spear of Shojin+Last Whisper;Wukong=Gargoyle Stoneplate+Spirit Visage+Protector's Vow;Janna=Morellonomicon+Red Buff+Adaptive Helm;Lee Sin=Sterak's Gage+Bloodthirster+Edge of Night
Classical Jhin|C|Jhin,Thresh,Vladimir,Lucian,Nasus,Galio,K'Sante,Mel|Jhin=Deathblade+Infinity Edge+Last Whisper;Thresh=Crownguard+Spirit Visage+Gargoyle Stoneplate;Vladimir=Spear of Shojin+Morellonomicon+Jeweled Gauntlet
Pentakill Mordekaiser|B|Mordekaiser,Yorick,Olaf,Viego,Karthus,Garen,Kayle,Nidalee|Mordekaiser=Bloodthirster+Edge of Night+Guinsoo's Rageblade;Yorick=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor;Garen=Sterak's Gage+Gargoyle Stoneplate+Warmog's Armor;Kayle=Void Staff+Jeweled Gauntlet+Red Buff;Nidalee=Jeweled Gauntlet+Rabadon's Deathcap+Void Staff
Senna Reroll|A|Senna,Yasuo,Ekko,Akali (True Damage),Amumu,Kennen,Miss Fortune,Yone|Senna=Infinity Edge+Spear of Shojin;Amumu=Gargoyle Stoneplate+Crownguard+Spirit Visage;Yasuo=Sterak's Gage+Infinity Edge+Edge of Night;Ekko=Gargoyle Stoneplate+Crownguard+Evenshroud;Akali (True Damage)=Jeweled Gauntlet+Edge of Night+Hand of Justice
Vladimir Fast 9|B|Vladimir,Smeech,Galio,Rell,K'Sante,Bard,Swain,Mel|Vladimir=Spear of Shojin+Jeweled Gauntlet+Blue Buff;Rell=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor;Smeech=Sterak's Gage+Bloodthirster+Titan's Resolve
Ashe Reroll|B|Ashe,Annie,Taric,Lulu,Ziggs,Syndra,Zac,Yorick|Ashe=Deathblade+Infinity Edge+Last Whisper;Annie=Crownguard+Gargoyle Stoneplate;Taric=Spirit Visage+Evenshroud+Sunfire Cape;Lulu=Spear of Shojin+Archangel's Staff+Blue Buff
Zeri Mundo|A|Zeri,Galio,Nunu & Willump,Jax,Vi,Smeech,Leona,Rell|Zeri=Infinity Edge+Spear of Shojin+Last Whisper;Rell=Gargoyle Stoneplate+Crownguard+Warmog's Armor;Vi=Sterak's Gage+Titan's Resolve+Bloodthirster;Smeech=Sterak's Gage+Titan's Resolve+Bloodthirster;Leona=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Viego Slayer Reroll|B|Viego,Yasuo,Kayn,Yone,Garen,Briar,Amumu,K'Sante|Viego=Infinity Edge+Hand of Justice+Deathblade;Amumu=Gargoyle Stoneplate+Spirit Visage+Crownguard;Yasuo=Infinity Edge+Hand of Justice+Deathblade;Yone=Last Whisper+Infinity Edge+Bloodthirster;Briar=Sterak's Gage+Bloodthirster+Hand of Justice
Beach Pop Taliyah|B|Taliyah,Zac,Taric,Renekton,Graves,Yuumi,Syndra,Pyke|Taliyah=Spear of Shojin+Void Staff+Jeweled Gauntlet;Zac=Gargoyle Stoneplate+Spirit Visage+Crownguard;Graves=Sterak's Gage+Hand of Justice+Last Whisper;Yuumi=Spear of Shojin+Morellonomicon+Void Staff;Pyke=Edge of Night+Hand of Justice+Sterak's Gage
Bard Reroll|B|Bard,Galio,Swain,Lucian,Mel,Jax,K'Sante,Ezreal|Bard=Jeweled Gauntlet+Spear of Shojin+Morellonomicon;Galio=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor;Swain=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage;Lucian=Infinity Edge+Spear of Shojin+Deathblade;Mel=Spear of Shojin+Morellonomicon+Void Staff
Malzahar Reroll|B|Malzahar,Ekko,Alune,Amumu,Lux,Neeko,Braum,Baron Nashor|Malzahar=Jeweled Gauntlet+Rabadon's Deathcap+Striker's Flail;Amumu=Gargoyle Stoneplate+Titan's Resolve+Spirit Visage;Ekko=Gargoyle Stoneplate+Evenshroud+Crownguard;Alune=Jeweled Gauntlet+Morellonomicon+Spear of Shojin;Baron Nashor=Sterak's Gage+Bloodthirster+Titan's Resolve
Hyperpop Reroll|A|Teemo,Kobuko,Lulu,Ziggs,Tristana,Swain,Seraphine,Garen|Teemo=Rabadon's Deathcap+Blue Buff+Jeweled Gauntlet;Kobuko=Gargoyle Stoneplate+Spirit Visage+Crownguard;Lulu=Spear of Shojin+Archangel's Staff+Blue Buff;Ziggs=Guinsoo's Rageblade+Rabadon's Deathcap+Giant Slayer;Seraphine=Spear of Shojin+Morellonomicon+Void Staff
Illaoi Reroll|C|Illaoi,Renekton,Yuumi,Galio,Sett,Braum,Renata Glasc,Swain|Illaoi=Protector's Vow+Gargoyle Stoneplate+Spirit Visage;Renekton=Hand of Justice+Adaptive Helm+Infinity Edge;Renata Glasc=Archangel's Staff+Hextech Gunblade+Blue Buff
"""

# What pros put on each champion most often, patch 19.2
BIS = """
Elise=Crownguard+Spirit Visage+Gargoyle Stoneplate
Gnar=Red Buff+Giant Slayer+Guinsoo's Rageblade
Katarina=Edge of Night+Jeweled Gauntlet+Rabadon's Deathcap
Kayn=Hand of Justice+Sterak's Gage+Infinity Edge
Kennen=Spirit Visage+Steadfast Heart+Jeweled Gauntlet
Kobuko=Gargoyle Stoneplate+Spirit Visage+Crownguard
Lillia=Ionic Spark+Titan's Resolve+Gargoyle Stoneplate
Neeko=Striker's Flail+Jeweled Gauntlet+Spear of Shojin
Olaf=Sunfire Cape+Warmog's Armor+Gargoyle Stoneplate
Sett=Evenshroud+Sunfire Cape+Gargoyle Stoneplate
Taric=Spirit Visage+Evenshroud+Sunfire Cape
Varus=Spear of Shojin+Infinity Edge+Giant Slayer
Yunara=Kraken's Fury+Guinsoo's Rageblade+Giant Slayer
Ziggs=Guinsoo's Rageblade+Rabadon's Deathcap+Giant Slayer
Zoe=Archangel's Staff+Blue Buff+Jeweled Gauntlet
Annie=Crownguard+Gargoyle Stoneplate
Ashe=Deathblade+Infinity Edge+Last Whisper
Camille=Infinity Edge+Titan's Resolve+Hand of Justice
Ezreal=Blue Buff+Deathblade+Infinity Edge
Gragas=Gargoyle Stoneplate+Evenshroud+Crownguard
Illaoi=Protector's Vow+Gargoyle Stoneplate+Spirit Visage
Jax=Bloodthirster+Spear of Shojin+Titan's Resolve
Karthus=Giant Slayer+Jeweled Gauntlet+Spear of Shojin
Lucian=Infinity Edge+Spear of Shojin+Deathblade
Lulu=Spear of Shojin+Archangel's Staff+Blue Buff
Lux=Rabadon's Deathcap+Striker's Flail+Jeweled Gauntlet
Nasus=Spirit Visage+Crownguard+Warmog's Armor
Qiyana=Deathblade+Edge of Night+Hand of Justice
Renata Glasc=Archangel's Staff+Hextech Gunblade+Blue Buff
Renekton=Hand of Justice+Adaptive Helm+Infinity Edge
Samira=Spear of Shojin+Striker's Flail+Last Whisper
Seraphine=Spear of Shojin+Morellonomicon+Void Staff
Tristana=Deathblade+Giant Slayer+Guinsoo's Rageblade
Amumu=Crownguard+Spirit Visage+Gargoyle Stoneplate
Bard=Spear of Shojin+Morellonomicon+Void Staff
Braum=Crownguard+Spirit Visage+Gargoyle Stoneplate
Briar=Sterak's Gage+Bloodthirster+Hand of Justice
Draven=Infinity Edge+Spear of Shojin+Last Whisper
Ekko=Gargoyle Stoneplate+Evenshroud+Crownguard
Evelynn=Nashor's Tooth+Jeweled Gauntlet+Rabadon's Deathcap
Galio=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
K'Sante=Spirit Visage+Gargoyle Stoneplate+Protector's Vow
Kai'Sa=Giant Slayer+Kraken's Fury+Guinsoo's Rageblade
Malzahar=Jeweled Gauntlet+Rabadon's Deathcap+Striker's Flail
Senna=Infinity Edge+Spear of Shojin
Swain=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Syndra=Rabadon's Deathcap+Jeweled Gauntlet+Blue Buff
Tibbers=Ionic Spark+Sunfire Cape+Adaptive Helm
Viego=Infinity Edge+Hand of Justice+Deathblade
Ahri=Spear of Shojin+Striker's Flail+Jeweled Gauntlet
Alistar=Protector's Vow
Alune=Jeweled Gauntlet+Morellonomicon+Spear of Shojin
Aurora=Striker's Flail+Jeweled Gauntlet+Nashor's Tooth
Garen=Sterak's Gage+Gargoyle Stoneplate
Graves=Sterak's Gage+Hand of Justice+Deathblade
Jhin=Deathblade+Infinity Edge+Last Whisper
Jinx=Infinity Edge+Last Whisper+Guinsoo's Rageblade
Kayle=Striker's Flail+Jeweled Gauntlet+Guinsoo's Rageblade
Leona=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Locke=Jeweled Gauntlet+Bloodthirster+Hand of Justice
Mel=Spear of Shojin+Morellonomicon+Void Staff
Shyvana=Crownguard+Spirit Visage+Gargoyle Stoneplate
Thresh=Crownguard+Spirit Visage+Gargoyle Stoneplate
Vayne=Infinity Edge+Kraken's Fury+Guinsoo's Rageblade
Wukong=Gargoyle Stoneplate+Spirit Visage+Protector's Vow
Xayah=Infinity Edge+Spear of Shojin+Last Whisper
Yasuo=Infinity Edge+Sterak's Gage+Hand of Justice
Yone=Infinity Edge+Sterak's Gage+Last Whisper
Yorick=Warmog's Armor+Spirit Visage+Gargoyle Stoneplate
Yuumi=Spear of Shojin+Morellonomicon+Void Staff
Zac=Warmog's Armor+Spirit Visage+Gargoyle Stoneplate
Akali (K/DA)=Red Buff+Edge of Night+Hand of Justice
Akali (True Damage)=Jeweled Gauntlet+Edge of Night+Hand of Justice
Aphelios=Infinity Edge+Kraken's Fury+Guinsoo's Rageblade
Dr. Mundo=Gargoyle Stoneplate+Warmog's Armor+Spirit Visage
Gwen=Jeweled Gauntlet+Void Staff+Morellonomicon
Janna=Morellonomicon+Blue Buff+Spear of Shojin
Lee Sin=Sterak's Gage+Bloodthirster+Edge of Night
Miss Fortune=Last Whisper+Infinity Edge+Spear of Shojin
Mordekaiser=Bloodthirster+Edge of Night+Guinsoo's Rageblade
Nidalee=Jeweled Gauntlet+Spear of Shojin+Rabadon's Deathcap
Nunu & Willump=Morellonomicon+Adaptive Helm+Bloodthirster
Pyke=Edge of Night+Hand of Justice+Sterak's Gage
Rell=Gargoyle Stoneplate+Spirit Visage+Warmog's Armor
Taliyah=Spear of Shojin+Jeweled Gauntlet+Void Staff
Teemo=Rabadon's Deathcap+Blue Buff+Jeweled Gauntlet
Twisted Fate=Guinsoo's Rageblade+Void Staff+Jeweled Gauntlet
Vi=Sterak's Gage+Bloodthirster+Titan's Resolve
Vladimir=Spear of Shojin+Jeweled Gauntlet+Blue Buff
Zeri=Infinity Edge+Spear of Shojin+Last Whisper
Baron Nashor=Sterak's Gage+Bloodthirster+Titan's Resolve
Rakan=Morellonomicon+Void Staff+Red Buff
Smeech=Sterak's Gage+Edge of Night+Bloodthirster
Sona=Adaptive Helm+Blue Buff+Jeweled Gauntlet
"""

# Most played boards per level: comp|level:units;level:units (a level can have
# more than one version)
BOARDS = """
Jazz Ahri|4:Elise,Ziggs,Kayn,Sett;5:Ziggs,Illaoi,Kobuko,Sett,Swain;6:Swain,Ziggs,Illaoi,Sett,Elise,Lux;7:Illaoi,Sett,Swain,Galio,Ziggs,Karthus,Elise;8:Ahri,Leona,Garen,K'Sante,Galio,Yuumi,Lucian,Illaoi;9:Leona,Ahri,K'Sante,Garen,Galio,Yuumi,Lucian,Illaoi,Smeech
Qiyana Reroll|4:Qiyana,Evelynn,Kennen,Gragas;5:Qiyana,Evelynn,Kennen,Gragas,Lillia;6:Evelynn,Qiyana,Kennen,Ekko,Gragas,K'Sante;7:Ekko,Evelynn,Gragas,Qiyana,Kennen,K'Sante,Aurora;8:Evelynn,Qiyana,Ekko,Gragas,Kennen,Aurora,Graves,Leona;9:Evelynn,Qiyana,Ekko,Gragas,Graves,Kennen,Aurora,Leona,Pyke
Jax Reroll|4:Seraphine,Jax,Kennen,Nasus;5:Seraphine,Jax,Lillia,Kennen,Nasus;6:Jax,Seraphine,Nasus,Kennen,Lillia,K'Sante;7:K'Sante,Nasus,Jax,Seraphine,Lillia,Kennen,Leona;8:Jax,Seraphine,Lillia,Nasus,K'Sante,Leona,Kennen,Vi;9:Jax,K'Sante,Nasus,Seraphine,Vi,Leona,Lillia,Kennen,Vladimir
Heartsteel Aphelios Yone|4:Sett,Kayn,Elise,Ezreal;5:Sett,Kayn,Ezreal,Elise,K'Sante;6:Sett,Kayn,Ezreal,K'Sante,Elise,Katarina;7:Sett,Kayn,K'Sante,Ezreal,Elise,Alune,Yone;8:K'Sante,Yone,Alune,Leona,Aphelios,Kayn,Sett,Ezreal;9:K'Sante,Aphelios,Yone,Leona,Alune,Sett,Kayn,Ezreal,Nunu & Willump
Swiftstriker Kayle|4:Yunara,Ziggs,Annie,Olaf;5:Ziggs,Yunara,Annie,Olaf,Jax;6:Ziggs,Yunara,Olaf,Annie,Karthus,Jax;7:Kayle,Ziggs,Swain,Olaf,Karthus,Bard,Annie;8:Kayle,Olaf,Yorick,Locke,Swain,Bard,Galio,Mel;9:Kayle,Yorick,Olaf,Swain,Bard,Locke,Galio,Mel,Smeech
Juggernaut Vayne|4:Olaf,Gnar,Taric,Kayn;5:Olaf,Taric,Gnar,Samira,Draven;6:Olaf,Gnar,Taric,Draven,Samira,Illaoi;7:Olaf,Gnar,Taric,Draven,Vayne,Kai'Sa,Viego;8:Vayne,Olaf,Yorick,Zac,Pyke,Taric,Graves,Gnar;9:Vayne,Olaf,Yorick,Zac,Pyke,Twisted Fate,Graves,Taric,Gnar
Rock Aurora|4:Sett,Olaf,Karthus,Yunara;5:Ziggs,Yunara,Bard,Sett,Olaf;6:Ziggs,Yunara,Bard,Annie,Sett,Karthus;7:Ziggs,Bard,Galio,Swain,Yunara,Annie,Karthus;8:Aurora,Pyke,Alistar,Bard,Galio,Swain,Locke,Mel;9:Aurora,Pyke,Alistar,Swain,Galio,Bard,Locke,Mel,Nunu & Willump
Draven Reroll|4:Olaf,Gnar,Kai'Sa,Taric;5:Olaf,Gnar,Kai'Sa,Sett,Braum;6:Olaf,Gnar,Kai'Sa,Draven,Braum,Sett;7:Braum,Kai'Sa,Draven,Vayne,Olaf,Swain,Illaoi;8:Draven,Braum,Kai'Sa,Vayne,Illaoi,Olaf,Twisted Fate,Swain;9:Draven,Braum,Kai'Sa,Vayne,Twisted Fate,Illaoi,Olaf,Swain,Gragas
Jazz Jinx|4:Elise,Yunara,Ziggs,Sett;5:Elise,Yunara,Annie,Ziggs,Sett;6:Yunara,Elise,Annie,Sett,Ziggs,Galio;7:Annie,Elise,Sett,Jinx,Galio,Yunara,Lucian;8:Shyvana,Jinx,Lucian,Galio,Annie,Yuumi,Braum,Mel;9:Jinx,Annie,Lucian,Shyvana,Galio,Braum,Yuumi,Mel,Smeech
Ionic Spark Jinx|4:Annie,Yunara,Elise,Olaf;5:Annie,Elise,Yunara,Tibbers,Lux;6:Annie,Briar,Elise,Lux,Yunara,Ziggs;7:Annie,Elise,Tibbers,Yunara,Jinx,Briar,Lux;8:Jinx,Shyvana,Elise,Annie,Gwen,Tibbers,Aurora,Miss Fortune;9:Shyvana,Gwen,Jinx,Annie,Tibbers,Miss Fortune,Elise,Nunu & Willump,Aurora
Gu Feng Xayah|4:Elise,Sett,Kayn,Kennen;5:Annie,Elise,Sett,Yunara,Ziggs;6:Xayah,Kennen,Annie,Qiyana,Taric,Elise;7:Xayah,Wukong,Sett,Lucian,Senna,Taric,Kennen;8:Xayah,Wukong,Janna,K'Sante,Leona,Lee Sin,Alune,Galio;9:Xayah,Wukong,Janna,Lee Sin,Miss Fortune,K'Sante,Leona,Alune,Lucian
Classical Jhin|4:Katarina,Nasus,Renata Glasc,Samira;5:K'Sante,Katarina,Nasus,Renata Glasc,Samira;6:Galio,K'Sante,Nasus,Renata Glasc,Samira,Thresh;7:Galio,Jhin,K'Sante,Lucian,Nasus,Thresh,Vladimir;8:Jhin,Thresh,Vladimir,Lucian,Galio,Nasus,K'Sante,Mel;9:Jhin,Thresh,Vladimir,Nasus,Lucian,Galio,K'Sante,Mel,Smeech
Pentakill Mordekaiser|4:Gnar,Olaf,Karthus,Taric;5:Gnar,Olaf,Taric,Karthus,Kennen;6:Annie,Gnar,Karthus,Kayn,Olaf,Viego;7:Olaf,Karthus,Kayle,Annie,Viego,Yorick,Gnar;8:Mordekaiser,Yorick,Olaf,Viego,Karthus,Kayle,Garen,Gnar;9:Mordekaiser,Yorick,Olaf,Viego,Karthus,Garen,Kayle,Nidalee,Mel
Senna Reroll|4:Kennen,Senna,Ekko,Qiyana;5:Senna,Kennen,Ekko,Qiyana,Amumu;6:Senna,Kennen,Ekko,Qiyana,Amumu,Lillia;7:Senna,Ekko,Amumu,Yasuo,Kennen,Qiyana,Miss Fortune;8:Senna,Yasuo,Ekko,Akali (True Damage),Amumu,Kennen,Miss Fortune,Yone;9:Senna,Akali (True Damage),Yasuo,Ekko,Amumu,Kennen,Miss Fortune,Yone,K'Sante
Vladimir Fast 9|4:Ziggs,Sett,Zoe,Katarina;5:Ziggs,Sett,Zoe,Bard,Galio;6:Ziggs,Sett,Zoe,Kobuko,Kayn,Bard;7:Ziggs,Galio,Mel,Sett,Zoe,Kobuko,Renata Glasc;8:Vladimir,K'Sante,Mel,Thresh,Shyvana,Nasus,Galio,Jax;9:Vladimir,Smeech,K'Sante,Galio,Bard,Thresh,Mel,Swain,Rell
Ashe Reroll|4:Annie,Ashe,Taric,Ziggs;5:Annie,Ashe,Lulu,Taric,Ziggs;6:Annie,Ashe,Lulu,Syndra,Taric,Ziggs;7:Annie,Ashe,Lulu,Syndra,Taric,Zac,Ziggs;8:Ashe,Taric,Lulu,Ziggs,Zac,Annie,Syndra,Yorick;9:Zac,Taric,Ashe,Ziggs,Lulu,Annie,Syndra,Taliyah,Vi
Zeri Mundo|4:Annie,Gnar,Karthus,Olaf;5:Annie,Elise,Sett,Yunara,Ziggs;6:Ekko,Evelynn,Gragas,K'Sante,Kennen,Qiyana;7:Braum,Draven,Illaoi,Kai'Sa,Olaf,Swain,Vayne;8:Bard,Dr. Mundo,Galio,Jax,Leona,Nunu & Willump,Vi,Zeri;9:Zeri,Vi,Galio,Jax,Leona,Nunu & Willump,Bard,Smeech,Dr. Mundo
Viego Slayer Reroll|4:Camille,Katarina,Kayn,Viego;5:Amumu,Briar,Camille,Kayn,Viego;6:Amumu,Briar,Camille,Katarina,Kayn,Viego;7:Amumu,Briar,Camille,Kayn,Viego,Yasuo,Yone;8:Viego,Yone,Yasuo,Kayn,Garen,K'Sante,Amumu,Briar;9:Yasuo,Yone,Viego,Kayn,Garen,K'Sante,Leona,Briar,Nidalee
Beach Pop Taliyah|4:Annie,Renekton,Taric,Zoe;5:Ashe,Renekton,Syndra,Taric,Zoe;6:Annie,Illaoi,Renekton,Syndra,Taric,Zoe;7:Ashe,Illaoi,Renekton,Syndra,Taric,Zac,Zoe;8:Zac,Taliyah,Taric,Renekton,Yuumi,Graves,Illaoi,Zoe;9:Zac,Taliyah,Taric,Graves,Renekton,Yuumi,Syndra,Pyke,Illaoi
Bard Reroll|4:Ezreal,Galio,Lucian,Sett;5:Bard,Galio,Jax,K'Sante,Swain;6:Amumu,Bard,Galio,Jax,K'Sante,Swain;7:Amumu,Bard,Galio,Jax,K'Sante,Mel,Swain;8:Bard,Galio,Swain,Mel,K'Sante,Jax,Lucian,Amumu;9:Bard,Galio,Swain,Mel,Jax,K'Sante,Lucian,Ziggs,Smeech
Malzahar Reroll|4:Amumu,Lux,Malzahar,Neeko;5:Amumu,Ekko,Lux,Malzahar,Neeko;6:Amumu,Braum,Ekko,Lux,Malzahar,Neeko;7:Alune,Amumu,Braum,Ekko,Lux,Malzahar,Neeko;8:Malzahar,Ekko,Alune,Amumu,Lux,Braum,Neeko,Baron Nashor;9:Malzahar,Ekko,Alune,Baron Nashor,Amumu,Lux,Braum,Dr. Mundo,Neeko
Hyperpop Reroll|4:Kobuko,Lulu,Seraphine,Ziggs;5:Kobuko,Lulu,Seraphine,Tristana,Ziggs;6:Kobuko,Lulu,Seraphine,Swain,Tristana,Ziggs;7:Kobuko,Lulu,Seraphine,Swain,Teemo,Tristana,Ziggs;8:Ziggs,Swain,Teemo,Kobuko,Tristana,Lulu,Seraphine,Garen;9:Teemo,Lulu,Kobuko,Ziggs,Tristana,Swain,Garen,Seraphine,Nidalee
Illaoi Reroll|4:Renekton,Zoe,Illaoi,Yunara;5:Renekton,Ashe,Illaoi,Zoe,Yunara;6:Renekton,Illaoi,Ashe,Taric,Zoe,Yunara;7:Renekton,Illaoi,Zoe,Ashe,Taric,Yunara,Renata Glasc;8:Illaoi,Renekton,Galio,Swain,Braum,Shyvana,Sett,Renata Glasc;9:Illaoi,Renekton,Yuumi,Sett,Braum,Swain,Renata Glasc,Thresh,Galio
"""

# Artifacts, radiants and emblems: tiers by the average place of the pros' boards that held
# them, pulled toward 4.45 when there are few
SPECIALS = {
 "artifact": {
  "S": "Titanic Hydra|Horizon Focus|Gambler's Blade|Blighting Jewel|Silvermere Dawn|Dawncore",
  "A": "Seeker's Armguard|Gold Collector|Hellfire Hatchet|Lich Bane|Wit's End|Eternal Pact|Death's Defiance|Fishbones|Statikk Shiv|Hullcrusher",
  "B": "Cappa Juice|Mogul's Mail|Lightshield Crest|Mittens|Manazane|Aegis of Dawn|Void Gauntlet|Zhonya's Paradox|Talisman of Ascension",
  "C": "Infinity Force|Aegis of Dusk|The Indomitable|Rapid Firecannon|Luden's Tempest|Flickerblades|Forbidden Idol"
 },
 "radiant": {
  "S": "Blue Buff|Giant Slayer|Spear of Shojin|Striker's Flail|Thief's Gloves|Nashor's Tooth|Hextech Gunblade",
  "A": "Rabadon's Deathcap|Hand of Justice|Edge of Night|Titan's Resolve|Red Buff|Infinity Edge|Kraken's Fury|Deathblade|Void Staff|Sterak's Gage|Protector's Vow",
  "B": "Gargoyle Stoneplate|Steadfast Heart|Sunfire Cape|Morellonomicon|Bloodthirster|Dragon's Claw|Evenshroud|Guinsoo's Rageblade|Crownguard|Spirit Visage",
  "C": "Jeweled Gauntlet|Archangel's Staff|Bramble Vest|Last Whisper|Quicksilver|Warmog's Armor|Ionic Spark|Adaptive Helm"
 },
 "emblem": {
  "S": "Manager|Juggernaut|Hitmaker|Bodyguard",
  "A": "K/DA|Choreographer|Frontman|Swiftstriker|Arcanist|Renegade|True Damage",
  "B": "Pentakill|Illbeats|Heartsteel|Rock|Ionic Spark|Jazz",
  "C": "Beach Pop|Prodigy|Slayer|Classical|Hyperpop"
 }
}

# What kind of champion the other artifacts are for, by what they do. Our own reading
ARTIFACT_KIND = {n: kind for kind, names in {
    "tank": "Mogul's Mail|Lightshield Crest|Void Gauntlet|The Indomitable|Aegis of Dusk|Aegis of Dawn",
    "ad": "Wit's End|Mittens|Hullcrusher|Fishbones|Flickerblades|Rapid Firecannon|Death's Defiance|Infinity Force",
    "ap": "Lich Bane|Statikk Shiv|Luden's Tempest|Seeker's Armguard|Forbidden Idol|Zhonya's Paradox"}.items() for n in names.split("|")}

# Who pros put an artifact on most, at least 5 times
ARTIFACT_USERS = {
 "Horizon Focus": "Alistar,Amumu,Braum,Zac",
 "Eternal Pact": "Ahri,Seraphine,Yuumi",
 "Titanic Hydra": "Kai'Sa,Graves",
 "Gold Collector": "Qiyana,Jinx,Aphelios,Jhin,Draven",
 "Lich Bane": "Jax,Evelynn,Yuumi,Ahri",
 "Hellfire Hatchet": "Graves,Kai'Sa",
 "Talisman of Ascension": "Seraphine,Jax,Vayne",
 "Gambler's Blade": "Kai'Sa,Kayle,Twisted Fate,Vayne,Aphelios",
 "Blighting Jewel": "Seraphine,Mel",
 "Silvermere Dawn": "Senna,Qiyana,Draven,Pyke",
 "Dawncore": "Ahri,Jax,Evelynn",
 "Mogul's Mail": "Amumu,Wukong,Yorick,Rell,Leona",
 "Wit's End": "Jax",
 "Statikk Shiv": "Kayle",
 "Mittens": "Graves,Qiyana,Nunu & Willump",
 "Lightshield Crest": "Leona,Nasus,Shyvana,Yorick,Zac",
 "Infinity Force": "Graves,Pyke,Locke,Yone",
 "Cappa Juice": "Kai'Sa",
 "Hullcrusher": "Braum",
 "Fishbones": "Qiyana,Xayah",
 "Flickerblades": "Kai'Sa,Kayle,Vayne,Jinx,Aphelios",
 "The Indomitable": "Zac",
 "Manazane": "Aurora,Seraphine",
 "Seeker's Armguard": "Jax,Evelynn,Mordekaiser",
 "Forbidden Idol": "Shyvana",
 "Aegis of Dusk": "Nasus",
 "Aegis of Dawn": "Amumu,Zac",
 "Rapid Firecannon": "Qiyana,Jax",
 "Zhonya's Paradox": "Mordekaiser",
 "Death's Defiance": "Graves,Qiyana"
}


# Champions whose items come from the pros' games. The rest have too few, so MetaTFT's ladder fills in
PRO = frozenset(['Ahri', 'Akali (True Damage)', 'Alistar', 'Alune', 'Amumu', 'Annie', 'Aphelios', 'Ashe', 'Aurora', 'Bard', 'Braum', 'Briar', 'Dr. Mundo', 'Draven', 'Ekko', 'Evelynn', 'Galio', 'Garen', 'Gragas', 'Graves', 'Gwen', 'Illaoi', 'Janna', 'Jax', 'Jhin', 'Jinx', "K'Sante", "Kai'Sa", 'Kayle', 'Kennen', 'Kobuko', 'Lee Sin', 'Leona', 'Lillia', 'Locke', 'Lucian', 'Lulu', 'Malzahar', 'Mel', 'Miss Fortune', 'Mordekaiser', 'Nasus', 'Nidalee', 'Nunu & Willump', 'Pyke', 'Qiyana', 'Rakan', 'Rell', 'Renekton', 'Senna', 'Seraphine', 'Shyvana', 'Smeech', 'Sona', 'Swain', 'Taliyah', 'Taric', 'Thresh', 'Tibbers', 'Twisted Fate', 'Vayne', 'Vi', 'Viego', 'Vladimir', 'Wukong', 'Xayah', 'Yasuo', 'Yone', 'Yorick', 'Yuumi', 'Zac', 'Zeri'])


def boards(champions):
    """{comp: {level: [units, ...]}}"""
    out = {}
    for line in BOARDS.strip().splitlines():
        name, rest = line.split("|")
        for part in rest.split(";"):
            level, units = part.split(":")
            units = [u for u in units.split(",") if u in champions]
            out.setdefault(name, {}).setdefault(int(level), []).append(units)
    return out


def parse(champions, items):
    """(comps, best items per champion), with items as recipe keys."""
    key = {name: k for k, (name, *_) in items.items()}

    def build(text):
        unit, picks = text.split("=")
        assert unit in champions, unit
        return unit, [key[i] for i in picks.split("+")]
    comps, best = [], {}
    for line in COMPS.strip().splitlines():
        name, tier, units, builds = line.split("|")
        units, builds = units.split(","), dict(build(b) for b in builds.split(";"))
        assert all(u in champions for u in units) and units[0] in builds, name
        value = "DCBAS".index(tier)
        comps.append({"name": name, "tier": tier, "value": value,
                      "units": units, "carry": units[0], "carry2": SECOND.get(name), "builds": builds})
        for u, b in builds.items():
            if len(b) > len(best.get(u, ())):    # the fullest build, best comp first
                best[u] = b
    # Everybody else gets what pros put on that champion most. A lone
    # item from a comp only makes sense inside that comp.
    best = {u: b for u, b in best.items() if len(b) > 1}
    for line in BIS.strip().splitlines():
        if line.split("=")[0] in champions:
            u, b = build(line)
            best.setdefault(u, b)
    return comps, best


# Stage plans from many players' games, patch 19.2; each comp's "source" says whose
# comp|style|what to roll for|stage 2|stage 3|stage 4 and later
PLANS = """
Jazz Ahri|fast8|Ahri,Yuumi,Garen|Level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Ahri, Yuumi, Garen. 74% of this comp's rolls are at level 8, 21% at 9
Qiyana Reroll|reroll2|Qiyana,Evelynn,Gragas,Ekko|Level 5 on 2-5. Buy Qiyana, Evelynn, Gragas, Ekko|Level 6 on 3-2. Roll at level 6 for Qiyana, Evelynn, Gragas, Ekko: 52% of this comp's rolls are there|After the 3-stars, level 7 on 4-2, level 8 on 5-5, level 9 on 6-5
Jax Reroll|reroll2|Jax,Seraphine,Nasus,Lillia,Kennen|Level 5 on 2-7. Buy Jax, Seraphine, Nasus, Lillia, Kennen|Level 6 on 3-2. Roll at level 6 for Jax, Seraphine, Nasus, Lillia, Kennen: 64% of this comp's rolls are there|After the 3-stars, level 7 on 4-5, level 8 on 5-2, level 9 on 6-1
Heartsteel Aphelios Yone|fast8|Aphelios,Yone,Leona|Level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Aphelios, Yone, Leona. 52% of this comp's rolls are at level 8, 40% at 9
Swiftstriker Kayle|fast8|Kayle,Yorick|Level 5 on 2-5. Save gold|Level 6 on 3-1, level 7 on 3-3. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Kayle, Yorick. 68% of this comp's rolls are at level 8, 27% at 9
Juggernaut Vayne|fast8|Vayne,Zac|Level 5 on 2-5. Save gold|Level 6 on 3-1, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-3. Roll for Vayne, Zac. 63% of this comp's rolls are at level 8, 29% at 9
Rock Aurora|fast8|Aurora,Alistar|Level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Aurora, Alistar. 79% of this comp's rolls are at level 8, 19% at 9
Draven Reroll|reroll3|Draven,Kai'Sa,Braum|Level 5 on 2-5. Buy Draven, Kai'Sa, Braum|Level 6 on 3-2, level 7 on 3-5. Roll at level 7 for Draven, Kai'Sa, Braum: 85% of this comp's rolls are there|After the 3-stars, level 8 on 5-5, level 9 on 6-5
Jazz Jinx|fast8|Jinx,Yuumi,Shyvana|Level 5 on 2-5. Save gold|Level 6 on 3-1, level 7 on 3-3. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Jinx, Yuumi, Shyvana. 69% of this comp's rolls are at level 8, 25% at 9
Ionic Spark Jinx|fast8|Jinx,Gwen,Shyvana|Level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Jinx, Gwen, Shyvana. 45% of this comp's rolls are at level 8, 42% at 9
Gu Feng Xayah|fast8|Xayah,Wukong|Level 4 on 2-1, level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Xayah, Wukong. 49% of this comp's rolls are at level 8, 42% at 9
Classical Jhin|fast8|Jhin,Thresh|Level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-6. Don't roll yet|Level 8 on 4-2, level 9 on 5-3. Roll for Jhin, Thresh. 63% of this comp's rolls are at level 8, 30% at 9
Pentakill Mordekaiser|fast8|Mordekaiser,Yorick|Level 4 on 2-1, level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-2. Roll for Mordekaiser, Yorick. 44% of this comp's rolls are at level 8, 44% at 9
Senna Reroll|reroll3|Senna,Amumu,Ekko|Level 5 on 2-5. Buy Senna, Amumu, Ekko|Level 6 on 3-2, level 7 on 3-5. Roll at level 7 for Senna, Amumu, Ekko: 76% of this comp's rolls are there|After the 3-stars, level 8 on 5-1, level 9 on 5-5
Vladimir Fast 9|fast9|Vladimir,Rell|Level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-1, level 9 on 5-1. Roll for Vladimir, Rell. Most rolls are at level 9 (72%)
Ashe Reroll|reroll2|Ashe,Lulu,Annie,Taric,Ziggs|Level 5 on 3-1. Buy Ashe, Lulu, Annie, Taric, Ziggs|Level 6 on 3-2. Roll at level 6 for Ashe, Lulu, Annie, Taric, Ziggs: 82% of this comp's rolls are there|After the 3-stars, level 7 on 5-1, level 8 on 6-1
Zeri Mundo|fast9|Zeri,Rell|Level 4 on 2-1, level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-1. Roll for Zeri, Rell. Most rolls are at level 9 (49%)
Viego Slayer Reroll|reroll3|Viego,Amumu,Briar|Level 4 on 2-1, level 5 on 2-5. Buy Viego, Amumu, Briar|Level 6 on 3-2, level 7 on 3-5. Roll at level 7 for Viego, Amumu, Briar: 60% of this comp's rolls are there|After the 3-stars, level 8 on 4-2, level 9 on 5-6
Beach Pop Taliyah|fast8|Taliyah,Zac|Level 4 on 2-2, level 5 on 2-5. Save gold|Level 6 on 3-2, level 7 on 3-5. Don't roll yet|Level 8 on 4-2, level 9 on 5-3. Roll for Taliyah, Zac. 57% of this comp's rolls are at level 8, 36% at 9
Bard Reroll|reroll3|Bard|Level 4 on 2-2, level 5 on 3-1. Buy Bard|Level 6 on 3-2, level 7 on 4-1. Roll at level 7 for Bard: 77% of this comp's rolls are there|After the 3-stars, level 8 on 5-5
Malzahar Reroll|reroll3|Malzahar,Amumu,Ekko|Level 4 on 2-1, level 5 on 3-1. Buy Malzahar, Amumu, Ekko|Level 6 on 3-2, level 7 on 3-6. Roll at level 7 for Malzahar, Amumu, Ekko: 77% of this comp's rolls are there|After the 3-stars, level 8 on 5-5, level 9 on 6-5
Hyperpop Reroll|reroll1|Kobuko,Ziggs,Lulu,Seraphine,Tristana|Level 5 on 3-1. Buy Kobuko, Ziggs, Lulu, Seraphine, Tristana|Level 6 on 3-5. Roll at level 6 for Kobuko, Ziggs, Lulu, Seraphine, Tristana: 50% of this comp's rolls are there|After the 3-stars, level 7 on 4-6, level 8 on 5-2, level 9 on 6-1
Illaoi Reroll|reroll2|Illaoi,Renekton|Level 4 on 2-3, level 5 on 3-1. Buy Illaoi, Renekton|Level 6 on 3-2. Roll at level 6 for Illaoi, Renekton: 72% of this comp's rolls are there|After the 3-stars, level 7 on 4-6, level 8 on 5-5, level 9 on 6-2
"""


# Level curve and roll level per comp
TIMING = {
 'Jazz Ahri': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': 'level timing: 42 recorded games of 9 strong players; roll level and shares: all ranks'},
 'Qiyana Reroll': {'curve': [((2, 5), 5), ((3, 2), 6), ((4, 2), 7), ((5, 5), 8), ((6, 5), 9)], 'roll_level': 6, 'source': 'level timing: 30 recorded games of 9 strong players; roll level and shares: all ranks'},
 'Jax Reroll': {'curve': [((2, 7), 5), ((3, 2), 6), ((4, 5), 7), ((5, 2), 8), ((6, 1), 9)], 'roll_level': 6, 'source': 'level timing: 28 recorded games of 9 strong players; roll level and shares: all ranks'},
 'Heartsteel Aphelios Yone': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': 'level timing: 31 recorded games of 8 strong players; roll level and shares: all ranks'},
 'Swiftstriker Kayle': {'curve': [((2, 5), 5), ((3, 1), 6), ((3, 3), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': 'level timing: 14 recorded games of 6 strong players; roll level and shares: all ranks'},
 'Juggernaut Vayne': {'curve': [((2, 5), 5), ((3, 1), 6), ((3, 5), 7), ((4, 2), 8), ((5, 3), 9)], 'roll_level': 8, 'source': 'level timing: 20 recorded games of 6 strong players; roll level and shares: all ranks'},
 'Rock Aurora': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': 'level timing: 24 recorded games of 7 strong players; roll level and shares: all ranks'},
 'Draven Reroll': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((5, 5), 8), ((6, 5), 9)], 'roll_level': 7, 'source': 'level timing: 25 recorded games of 7 strong players; roll level and shares: all ranks'},
 'Jazz Jinx': {'curve': [((2, 5), 5), ((3, 1), 6), ((3, 3), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': 'level timing: 15 recorded games of 7 strong players; roll level and shares: all ranks'},
 'Ionic Spark Jinx': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Gu Feng Xayah': {'curve': [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Classical Jhin': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 6), 7), ((4, 2), 8), ((5, 3), 9)], 'roll_level': 8, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Pentakill Mordekaiser': {'curve': [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 2), 9)], 'roll_level': 8, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Senna Reroll': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((5, 1), 8), ((5, 5), 9)], 'roll_level': 7, 'source': 'level timing: 14 recorded games of 6 strong players; roll level and shares: all ranks'},
 'Vladimir Fast 9': {'curve': [((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 1), 8), ((5, 1), 9)], 'roll_level': 9, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Ashe Reroll': {'curve': [((3, 1), 5), ((3, 2), 6), ((5, 1), 7), ((6, 1), 8)], 'roll_level': 6, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Zeri Mundo': {'curve': [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 1), 9)], 'roll_level': 9, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Viego Slayer Reroll': {'curve': [((2, 1), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 6), 9)], 'roll_level': 7, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Beach Pop Taliyah': {'curve': [((2, 2), 4), ((2, 5), 5), ((3, 2), 6), ((3, 5), 7), ((4, 2), 8), ((5, 3), 9)], 'roll_level': 8, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Bard Reroll': {'curve': [((2, 2), 4), ((3, 1), 5), ((3, 2), 6), ((4, 1), 7), ((5, 5), 8)], 'roll_level': 7, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Malzahar Reroll': {'curve': [((2, 1), 4), ((3, 1), 5), ((3, 2), 6), ((3, 6), 7), ((5, 5), 8), ((6, 5), 9)], 'roll_level': 7, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Hyperpop Reroll': {'curve': [((3, 1), 5), ((3, 5), 6), ((4, 6), 7), ((5, 2), 8), ((6, 1), 9)], 'roll_level': 6, 'source': "level and roll timing: all ranks, too few strong players' games"},
 'Illaoi Reroll': {'curve': [((2, 3), 4), ((3, 1), 5), ((3, 2), 6), ((4, 6), 7), ((5, 5), 8), ((6, 2), 9)], 'roll_level': 6, 'source': "level and roll timing: all ranks, too few strong players' games"},
}
# A second champion pros give three items; the comp counts when either holds them
SECOND = {'Jazz Ahri': 'Yuumi', 'Qiyana Reroll': 'Evelynn', 'Jax Reroll': 'Seraphine', 'Heartsteel Aphelios Yone': 'Yone', 'Draven Reroll': "Kai'Sa", 'Jazz Jinx': 'Yuumi', 'Ionic Spark Jinx': 'Gwen', 'Viego Slayer Reroll': 'Yasuo'}

# Who the pros really give three items in each comp: the share of their final boards where that
# champion had them, only from half up (changes/pro-comps/items.json)
FULL = {'Jazz Ahri': {'Ahri': 0.87, 'Yuumi': 0.58, 'Garen': 0.71}, 'Qiyana Reroll': {'Qiyana': 0.95, 'Evelynn': 0.92, 'Gragas': 0.64}, 'Jax Reroll': {'Jax': 0.97, 'Seraphine': 0.86, 'Nasus': 0.73}, 'Heartsteel Aphelios Yone': {'Aphelios': 0.89, 'Yone': 0.66}, 'Swiftstriker Kayle': {'Kayle': 0.99, 'Yorick': 0.79}, 'Juggernaut Vayne': {'Vayne': 0.98, 'Zac': 0.81, 'Graves': 0.69}, 'Rock Aurora': {'Aurora': 0.99, 'Alistar': 0.96}, 'Draven Reroll': {'Draven': 0.93, "Kai'Sa": 0.85, 'Braum': 0.73}, 'Jazz Jinx': {'Jinx': 0.9, 'Yuumi': 0.66, 'Shyvana': 0.82}, 'Ionic Spark Jinx': {'Jinx': 0.86, 'Gwen': 0.61, 'Shyvana': 0.88}, 'Gu Feng Xayah': {'Xayah': 0.99, 'Wukong': 0.88, 'Lee Sin': 0.58}, 'Classical Jhin': {'Jhin': 0.97, 'Thresh': 0.92, 'Vladimir': 0.71}, 'Pentakill Mordekaiser': {'Mordekaiser': 0.97, 'Yorick': 0.65}, 'Senna Reroll': {'Senna': 0.99, 'Amumu': 0.72, 'Yasuo': 0.64}, 'Vladimir Fast 9': {'Vladimir': 0.92, 'Smeech': 0.56}, 'Ashe Reroll': {'Ashe': 0.96, 'Annie': 0.85, 'Lulu': 0.78}, 'Zeri Mundo': {'Zeri': 0.99, 'Smeech': 0.54}, 'Viego Slayer Reroll': {'Viego': 0.54, 'Yasuo': 0.65, 'Yone': 0.54}, 'Beach Pop Taliyah': {'Taliyah': 0.83, 'Zac': 0.88, 'Graves': 0.63}, 'Bard Reroll': {'Bard': 0.86}, 'Malzahar Reroll': {'Malzahar': 1.0, 'Amumu': 0.78}, 'Hyperpop Reroll': {'Teemo': 0.95, 'Kobuko': 0.92, 'Seraphine': 0.74}, 'Illaoi Reroll': {'Illaoi': 0.94}}


def plans(champions):
    out = {}
    for line in PLANS.strip().splitlines():
        name, style, roll, *stages = line.split("|")
        roll = roll.split(",")
        assert all(u in champions for u in roll), name
        t = TIMING.get(name, {})
        if stages and "too few" in t.get("source", ""):
            stages[-1] += " (all ranks, not pros)"
        out[name] = {"style": style, "roll": roll, "stages": stages if any(stages) else [], **t}
    return out

# Augment grades from many players: how boards that took one placed against the average, per rarity,
# in games recorded by MetaBot Desktop. S is 0.28 places better or more, A 0.12 better, B at most 0.05
# worse, C at most 0.22 worse, D beyond that. Under 40 games an augment gets no grade and isn't listed.
# metabot.gg/en/TFT/19/augments, read December 31, 2026. Before this it was two players' tier list.

AUGMENTS = {
 "S": """All That Shimmers|Ascension|Pandora's Items II|Spirit Of Redemption|The Drop II|Backup Bows""",
 "A": """Baron's Lair|Call To Chaos|Cloning|Expected Unexpectedness|Golden Gamble|Min-Max|Soul Awakening|The Golden Egg|TONS of Stats!|All That Shimmers+|Beltsmith II|Big Grab Bag|Calculated Loss|Caretaker's Favor|Celestial Blessing II|Cognitive Overload|Cybernetic Uplink|Early Learnings|Electrocharge II|Espresso|Gold Destiny|It's Me, Baby|Jeweled Lotus|Light up the Sky|Magic Roll|Our Hearts Aligned|Promised Protection|Running Wild|Staffsmith II|Swordsmith II|Verticality II|4/4 Time|Caster Apprentice|Champ Delivery|Focused Fire|Item Grab Bag|Marksman Apprentice|Partial Ascension|Silver Destiny|Small Grab Bag|The Drop|The Tower|World Tour""",
 "B": """Belt Overflow|Buried Treasures III|Celestial Blessing III|Commerce Core|Giant and Mighty|Golden Gamble+|Golden Gamble++|Hedge Fund|Hold the Line|Invested++|Jeweled Lotus II|Mad Science|Management Track+|Nesting Anvils|One Buff Two Buff|Pandora's Items III|Prismatic Destiny+|Radiant Rascal|Radiant Relics|Verticality III|Wand Overflow|Worth the Wait II|Advanced Loan|Aim High|Arcane Viktor-y|Armed and Generous|Armor Stand|Bonus Gifts|Booster Pack|Cheat Code II|Cluttered Mind|Cybernetic Implants|Deathbringer|Epic Rolldown|Epoch+|Exclusive Customization|Fighter Flight II|Forever Burning Brighter|Frontline Foundation|Gathering Storm|Glass Cannon II|Gold Destiny+|Good FOURtune|Group Hug II|Healing Orbs II|Heart of Steel|Heroic Grab Bag+|Heroic Grab Bag++|High Rolling|Immortalized in Theater|Legion Of Threes|Lifeguard on Duty|Pandora's Items II+|Pandora's Items II++|Piñata|Plot Armor|Portable Forge|Slammin'+|Solo Plate|Speedy Double Kill|Tibbers! I Can't See the Stage|Time Skip|Worth the Wait|Woven Magic|Augmented Power|Band of Thieves|Champ Delivery+|Cheat Code|Crit Rune|Feeling Lucky|Fighter Apprentice|Flowing Tears|Iron Assets|Kick Start|Latent Forge|Missed Connections|One Twos Three|Pandora's Items|Silver Destiny+|Slice of Life|Slightly Magic Roll|Tank Apprentice|Team Building|Twin Guardians""",
 "C": """Cheat Code III|Invested+|Luxury Subscription|Money Monsoon|Nesting Anvils+|Pyramid Scheme|Royalties|Sword Overflow|Backline Blueprint|Big Solo|Birthday Reunion|Bonus Gifts+|Booster Pack+|Booster Pack++|Capital Gains II|Champion Airdrop|Construct a Companion|Cooking Pot|Cry Me A River|Death by a Thousand Cuts|Epoch|Gain 21 Gold|Gilded Steel|Heroic Grab Bag|Late Game Scaling|Max Build|Money Hungry|Money Hungry+|Patient Study|Pilfer|Replication|reroll.exe|Reunion Show II|Rock All Nite|Sacrificial Dummy|Salvage Bin|Seraphim's Staff|Solo Leveling|Spreading Roots|The Golden Dragon|Warpath|Branching Out|Branching Out+|Capital Gains|Carve a Path|Celestial Blessing|Extra Buckles|Find Your Center|Kingslayer|Punch Line|Reunion Show|Rolling For Days|Silver Spoon|Young and Wild and Free""",
 "D": """Level Up!|Lucky Gloves+|Prismatic Ticket|Sweet Treats|Urf's Grab Bag|Advanced Loan+|Duo Queue|Salvage Bin+|Trade Sector|Trade Sector+|U.R.F|Pandora's Bench""",
}


def plain(name):
    return "".join(c for c in name.lower() if c.isalnum() or c == "+")


AUGMENT_TIER = {plain(n): t for t, names in reversed(AUGMENTS.items()) for n in names.split("|")}
