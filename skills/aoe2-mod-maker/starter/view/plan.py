"""A plain drawing of the finished map, turned the way the game shows it."""

import sys, os, io, contextlib

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H + '/../mod')
from data import *
from PIL import Image, ImageDraw
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario
from AoE2ScenarioParser.datasets.terrains import TerrainId as T

with contextlib.redirect_stdout(io.StringIO()):
    s = AoE2DEScenario.from_file(os.path.join(HERE, 'out', NAME + '.aoe2scenario'))
C = {
    T.ROAD: '#9a9283',
    T.ROAD_BROKEN: '#8f8a72',
    T.DIRT_2: '#a98a5a',
    T.DIRT_3: '#b39a68',
    T.GRASS_DRY: '#9c9a55',
    T.DIRT_SAVANNAH: '#a88f55',
    T.GRASS_1: '#6f9a48',
    T.GRASS_2: '#648f42',
    T.UNDERBRUSH_LEAVES: '#5a6a35',
    T.FOREST_OAK: '#4d6330',
}
P = 14
W = MAP * P
im = Image.new('RGB', (W * 2, W), '#111')
d = ImageDraw.Draw(im)
q = lambda x, y: ((x + y) * P, W / 2 + (y - x) * P / 2)
for t in s.map_manager.terrain:
    x, y = t.x, t.y
    d.polygon([q(x, y), q(x + 1, y), q(x + 1, y + 1), q(x, y + 1)], fill=C.get(t.terrain_id, '#f0f'))
U = sorted(((u.x, u.y, u.unit_const, p) for p in range(3) for u in s.unit_manager.units[p]), key=lambda u: u[1] - u[0])
for x, y, o, p in U:
    a, b = q(x, y)
    if o in (411, 349, 350):
        d.polygon([(a - 9, b), (a, b - 26), (a + 9, b)], fill='#2c4a24' if o != 411 else '#3b5e2a', outline='#1d3018')
    elif 600 <= o < 605:
        d.rectangle([a - 1, b - 40, a + 1, b], fill='#fff')
        d.polygon([(a, b - 40), (a + 20, b - 33), (a, b - 26)], fill=['#e33', '#39f', '#fa3', '#4c4', '#ff4'][o - 600])
    elif o in (109, 49):
        d.rectangle([a - 28, b - 40, a + 28, b + 10], fill='#3a62d8' if p == 1 else '#c33', outline='#fff')
    elif o == 66:
        d.ellipse([a - 9, b - 9, a + 9, b + 5], fill='#ffd24a')
    elif o == 448:
        d.ellipse([a - 7, b - 18, a + 7, b], fill='#3a62d8', outline='#fff')
im.resize((1680, 840), Image.LANCZOS).save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'plan.png'))
