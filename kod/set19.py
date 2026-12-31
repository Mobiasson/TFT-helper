"""TFT set 19, Prismatic Tour (live since December 2, 2026)."""
NUMBER, NAME = 19, "Set 19: Prismatic Tour"

# name|cost|traits|role|u = has to be unlocked first
CHAMPIONS = """
Elise|1|Ionic Spark,Frontman|Magic Tank
Gnar|1|Pentakill,Trickshot|Hybrid Specialist
Katarina|1|Classical,Slayer|Magic Fighter
Kayn|1|Heartsteel,Slayer|Attack Fighter
Kennen|1|True Damage,Bodyguard|Magic Tank
Kobuko|1|Hyperpop,Frontman|Magic Tank|u
Lillia|1|K/DA,Bodyguard|Magic Tank
Neeko|1|K/DA,Encore,Prodigy|Magic Caster
Olaf|1|Pentakill,Rock,Juggernaut|Attack Tank
Sett|1|Heartsteel,Frontman|Attack Tank
Taric|1|Beach Pop,Juggernaut|Magic Tank
Varus|1|Rock,Encore|Attack Caster
Yunara|1|Ionic Spark,Swiftstriker|Attack Marksman
Ziggs|1|Hyperpop,Arcanist,Swiftstriker|Magic Marksman
Zoe|1|Beach Pop,Arcanist|Magic Caster
Annie|2|Ionic Spark,Arcanist,Juggernaut|Magic Tank
Ashe|2|Beach Pop,Swiftstriker|Attack Marksman|u
Camille|2|Rock,Slayer|Attack Fighter
Ezreal|2|Heartsteel,Encore|Attack Caster
Gragas|2|K/DA,Juggernaut|Magic Tank
Illaoi|2|Illbeats,Frontman|Magic Tank
Jax|2|EDM,Bodyguard,Swiftstriker|Magic Fighter
Karthus|2|Pentakill,Arcanist|Magic Caster
Lucian|2|Jazz,Hitmaker,Encore|Attack Caster
Lulu|2|Hyperpop,Choreographer|Magic Caster|u
Lux|2|Ionic Spark,Prodigy|Magic Caster
Nasus|2|Classical,Bodyguard|Magic Tank|u
Qiyana|2|True Damage,Renegade|Attack Fighter
Renata Glasc|2|Classical,Choreographer|Magic Caster|u
Renekton|2|Beach Pop,Frontman|Attack Tank
Samira|2|Classical,Renegade,Trickshot|Attack Caster|u
Seraphine|2|Indie|Magic Caster|u
Tristana|2|Hyperpop,Hitmaker|Attack Caster|u
Amumu|3|Emo|Magic Tank
Bard|3|Jazz,Swiftstriker|Magic Marksman
Braum|3|Illbeats,Juggernaut|Magic Tank
Briar|3|Ionic Spark,Slayer|Attack Assassin
Draven|3|Illbeats,Trickshot|Attack Caster
Ekko|3|True Damage,Juggernaut,Prodigy|Magic Tank
Evelynn|3|K/DA,Renegade|Magic Fighter|u
Galio|3|Jazz,Frontman|Magic Tank|u
K'Sante|3|Heartsteel,Bodyguard|Attack Tank
Kai'Sa|3|K/DA,Trickshot|Attack Marksman
Malzahar|3|Composer,Prodigy|Magic Caster
Senna|3|True Damage,Hitmaker|Attack Caster
Swain|3|Rock,Arcanist,Frontman|Magic Tank
Syndra|3|Beach Pop,Choreographer|Magic Caster|u
Tibbers|3|Ionic Spark,Bodyguard|Attack Tank|u
Viego|3|Pentakill,Choreographer,Slayer|Attack Fighter
Ahri|4|K/DA,Choreographer|Magic Caster
Alistar|4|Country|Magic Tank|u
Alune|4|Heartsteel,Manager,Prodigy|Magic Caster|u
Aurora|4|Ionic Spark,Renegade|Magic Caster
Garen|4|Synthwave,Choreographer|Attack Tank
Graves|4|Beach Pop,Renegade|Attack Fighter
Jhin|4|Classical,Encore|Attack Specialist
Jinx|4|Ionic Spark,Hitmaker|Attack Marksman|u
Kayle|4|Pentakill,Swiftstriker|Magic Marksman|u
Leona|4|K/DA,Bodyguard,Manager|Magic Tank
Locke|4|Rock,Swiftstriker|Magic Assassin
Mel|4|R&B,Arcanist|Magic Caster
Shyvana|4|Ionic Spark,Frontman|Magic Tank
Thresh|4|Classical,Frontman|Magic Tank|u
Vayne|4|Rock,Trickshot|Attack Marksman|u
Wukong|4|Gu Feng|Attack Tank|u
Xayah|4|Gu Feng,Hitmaker|Attack Caster
Yasuo|4|True Damage,Slayer|Attack Fighter|u
Yone|4|Heartsteel,Slayer|Attack Fighter
Yorick|4|Pentakill,Juggernaut|Magic Tank
Yuumi|4|Illbeats,Encore|Magic Caster
Zac|4|Beach Pop,Juggernaut|Magic Tank|u
Akali (K/DA)|5|K/DA|Attack Assassin|u
Akali (True Damage)|5|True Damage,Freestyle|Magic Fighter|u
Aphelios|5|Heartsteel|Attack Marksman|u
Dr. Mundo|5|Record Mogul,Manager|Magic Tank
Gwen|5|Ionic Spark,Melodic Heart|Magic Fighter|u
Janna|5|Windblessed,Gu Feng,Prodigy|Magic Caster|u
Lee Sin|5|Gu Feng|Attack Fighter|u
Miss Fortune|5|8-Bit,Hitmaker|Attack Caster
Mordekaiser|5|Pentakill|Magic Fighter|u
Nidalee|5|Mariachi,Choreographer|Magic Fighter
Nunu & Willump|5|Disco,Frontman|Magic Specialist
Pyke|5|Rock,Renegade|Attack Fighter|u
Rell|5|R&B,Beat Master|Magic Tank
Taliyah|5|Beach Pop,Encore|Magic Caster|u
Teemo|5|Hyperpop,Hype Man|Magic Caster|u
Twisted Fate|5|Tango,Trickshot|Magic Marksman
Vi|5|EDM,Juggernaut|Attack Fighter
Vladimir|5|Classical,Arcanist|Magic Fighter|u
Zeri|5|Goth,Swiftstriker|Attack Caster
Baron Nashor|7|One Monster Band|Attack Fighter|u
Rakan|7|Boy Band,Choreographer|Magic Assassin|u
Smeech|7|Jazz,Slayer|Attack Specialist|u
Sona|7|Producer,Collab|Magic Specialist|u
"""

# Every game gives the trait Collab to one of these groups (and always to Sona).
# Read December 25, 2026 from mobalytics.gg/tft/guides/set-19-collab-combinations
COLLABS = [set(line.split(", ")) for line in """\
Taric, Camille, Ezreal, Senna, Tibbers, Dr. Mundo
Gnar, Camille, Nasus, Yuumi, Shyvana
Kennen, Sett, Karthus, Bard, Evelynn, Twisted Fate
Lillia, Karthus, Camille, Braum, Aurora
Taric, Kayn, Renata Glasc, Bard, Shyvana
Gnar, Kennen, Gragas, Amumu, Aurora
Kayn, Varus, Karthus, Illaoi, Tibbers, Graves
Elise, Kayn, Karthus, Malzahar, Jhin
Sett, Yunara, Qiyana, Braum, Xayah
Kennen, Gnar, Ezreal, Renata Glasc, Evelynn, Locke
Kayn, Yunara, Nasus, Senna, Evelynn, Nunu & Willump
Gnar, Yunara, Gragas, Qiyana, Syndra, Vladimir
Varus, Zoe, Nasus, Bard, Draven
Elise, Gnar, Gragas, Qiyana, Ezreal, Jinx
Katarina, Lux, Renekton, K'Sante, Evelynn, Rell
Lillia, Illaoi, Renata Glasc, Briar, Mel
Katarina, Zoe, Gragas, Malzahar, Garen
Lillia, Sett, Renata Glasc, Draven, Jinx, Vi
Lillia, Ezreal, Renekton, Malzahar, Jinx, Zeri
Katarina, Yunara, Renekton, Draven, Ahri
Katarina, Taric, Karthus, Galio, Xayah
Sett, Zoe, Renata Glasc, Senna, Tibbers, Rell
Yunara, Zoe, Illaoi, K'Sante, Jhin
Varus, Lux, Renekton, Braum, Garen
Sett, Gragas, Karthus, Briar, Yuumi
Lillia, Lux, Qiyana, Bard, Yorick
Elise, Gragas, Renata Glasc, Draven, Graves
Gnar, Taric, Illaoi, Malzahar, Ahri
Katarina, Varus, Illaoi, Senna, Tibbers, Twisted Fate
Elise, Zoe, Nasus, Braum, Yone
Taric, Varus, Qiyana, Briar, Vayne, Miss Fortune
Lillia, Yunara, Ezreal, Galio, Garen
Gnar, Gragas, Renekton, K'Sante, Mel
Kennen, Karthus, Renekton, Draven, Yone
Sett, Varus, Nasus, Malzahar, Aurora
Kennen, Zoe, Lux, Galio, Evelynn, Dr. Mundo
Katarina, Lillia, Karthus, Syndra, Jinx, Nunu & Willump
Kayn, Renata Glasc, Renekton, Braum, Evelynn, Dr. Mundo
Zoe, Camille, Illaoi, Bard, Xayah
Elise, Karthus, Qiyana, K'Sante, Ahri
""".strip().splitlines()]

# K/DA counts star levels, not champions. Who has Collab changes every game.
# Seraphine's own trait is renamed as she grows
RENAMED = {"Rising Star": "Indie", "Superstar": "Indie"}
STAR_TRAITS = ["K/DA"]
SHARED_TRAITS = ["Collab"]

# every other trait belongs to a single champion and is active at 1
BREAKPOINTS = {
    "Beach Pop": [3, 5, 7], "Classical": [2, 4, 6], "Collab": [3, 5], "EDM": [2], "Gu Feng": [2, 3, 4],
    "Heartsteel": [1, 3, 5, 7], "Hyperpop": [2, 3, 4, 5], "Illbeats": [2, 3, 4],
    "Ionic Spark": [3, 5, 7, 10], "Jazz": [2, 3, 4], "K/DA": [3, 5, 7, 10],
    "Pentakill": [3, 5, 7], "R&B": [1, 2], "Rock": [3, 4, 5, 7], "True Damage": [3, 5],
    "Arcanist": [2, 4, 6], "Bodyguard": [2, 4, 6], "Choreographer": [2, 3, 4, 5],
    "Encore": [2, 4], "Frontman": [2, 4, 6], "Hitmaker": [2, 4], "Juggernaut": [2, 4, 6],
    "Manager": [2, 3, 4], "Prodigy": [2, 3, 4, 5], "Renegade": [2, 3, 4, 5],
    "Slayer": [2, 4, 6], "Swiftstriker": [2, 3, 4, 5], "Trickshot": [2, 3, 4],
}
