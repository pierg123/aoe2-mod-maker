"""Every number of the mod. Whatever is written in capitals here can be used in engine.xs as @NAME@; a place such as GATE = (x, y) becomes @GATEX@ and @GATEY@."""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = 'Starter'
VERSION = 'v0.1.0'
FILE = 'starter'  # FILE names the script file and its arrays
AUTHOR = 'Your name'  # shown in the game's list of mods
MAP = 80  # tiles, one side. Tiny is 120
CAMP = (40, 40)
CAMPR = 14.0  # open ground around the middle
GATES = [(40, 14), (66, 40), (40, 66), (14, 40)]
PATHW = 2  # the enemies start here; a path five tiles wide leads to the camp
BIN = (5, 74)  # hidden corner where things are thrown away
HERO, FOE = 629, 74  # Joan of Arc, Militia
RUNNER, TC1, TC2, SW1, SW2, SHOP = 11, 12, 13, 14, 15, 16  # units with fixed numbers, so that the script finds them
TC1AT, TC2AT, SW1AT, SW2AT = (
    (70, 8),
    (72, 72),
    (60, 8),
    (62, 72),
)  # each player needs a Town Center and a Siege Workshop, or he is defeated in the first second
WAVES = [4, 8, 14]
NWAVES = len(WAVES)
HEROHP = 800
HEROHIT = 12
HEROARM = 2  # health, attack and armor of the hero
PAUSE = 25
KILLGOLD = 10  # seconds between two waves; gold for every enemy
# the shop: a building with buttons that the script makes. Place on the panel (0 to 14), the unit whose picture it wears, price, how much the price grows each time, how often it can be bought, and the text
SHOPID, SHOPAT = 1665, (44, 36)  # Donjon
GOODS = [
    (0, 567, 60, 40, 5, 'Sharper blade: <price> gold. Your hero hits harder by 4.'),
    (1, 93, 60, 40, 5, 'Better armor: <price> gold. Your hero takes 2 less from every blow.'),
    (2, 125, 30, 0, 99, 'Rest: <price> gold. Heals your hero and his helpers.'),
    (5, 75, 50, 10, 20, 'Helper: <price> gold. A Man-at-Arms fights beside you.'),
]
NGOODS = len(GOODS)
LAST = 14  # the last place always holds a button (next wave, or how you stand): the script needs one to make the game draw the panel anew
# button units: two for every place, from lines of units that this mod never uses; the classes they belong to; the keys of the places as in the game's own grid (Q W E R, A S D F G, Z X C V B; T belongs to the gather point)
TOK = [
    11,
    1007,
    873,
    879,
    882,
    1010,
    36,
    1370,
    41,
    73,
    275,
    493,
    771,
    827,
    866,
    869,
    1013,
    1234,
    1374,
    1570,
    1655,
    1701,
    1735,
    1751,
    1800,
    1817,
    361,
    894,
    1258,
    440,
]
TOKC = [900, 906, 912, 913, 923, 935, 936]
NTOKC = len(TOKC)
HOTKEY = [16344, 16157, 16487, 16464, 16179, 16149, 16131, 16161, 16138, 16176, 16164, 16182, 16142, 16445, 416016]
BTNNAME = 10020  # 10020 is the game's own word "Menu"
OFFU = [
    35,
    93,
    279,
    280,
    542,
    550,
    588,
    1105,
    1263,
    1709,
    1744,
    1746,
    1904,
    1907,
    1923,
    1942,
    1962,
    1980,
    2431,
    2444,
    358,
    359,
    1658,
    1659,
    1660,
    1661,
    1786,
    1787,
    1788,
]
OFFT = [96, 239, 255, 257, 320, 787, 838, 980, 197, 429, 753, 22]  # what the building could train or research by itself
assert len(TOK) == 30 == len(set(TOK)) and not set(TOK) & {HERO, FOE, SHOPID, 75, *OFFU, *(g[1] for g in GOODS)} and LAST not in [g[0] for g in GOODS]
# effects: pictures of your own in the place of a prop that nobody uses. name: (number of the prop, its file, how many pictures the game expects). mod/art needs <file>_x1.sld and <file>_x2.sld,
# made with: python3 make.py sparks as s_athens_flag_S 90     (in the folder art). In the script: fx(0, x, y) shows the first one, fx(@FX_SPARKS@, x, y) the one of that name
FX = {}  # FX = {'SPARKS': (2257, 's_athens_flag_S', 90)}
FXSECS = 2
NFX = len(FX)
# tables for the script: name in engine.xs -> (type, values)
TABLES = dict(
    waveN=('int', WAVES),
    tok=('int', TOK),
    tokC=('int', TOKC),
    hkey=('int', HOTKEY),
    gdAt=('int', [g[0] for g in GOODS]),
    gdPic=('int', [g[1] for g in GOODS]),
    gdCost=('int', [g[2] for g in GOODS]),
    gdMore=('int', [g[3] for g in GOODS]),
    gdMax=('int', [g[4] for g in GOODS]),
    gdA=('string', [g[5].split('<price>')[0] for g in GOODS]),
    gdB=('string', [g[5].split('<price>')[1] for g in GOODS]),
    gateX=('float', [g[0] + 0.5 for g in GATES]),
    gateY=('float', [g[1] + 0.5 for g in GATES]),
    fxP=('int', [v[0] for v in FX.values()] or [-1]),
)
VARS = {
    1: 'Wave',
    2: 'Enemies left',
    3: 'Fallen',
    19: 'Startup',
}  # trigger variables, shown on the screen by their names. 19 is the step of the start-up, 99 when it is done
