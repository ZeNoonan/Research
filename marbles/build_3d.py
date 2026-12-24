"""Build 3d.html, each stage in 3D, from the design in design.py.

    python3 build_3d.py      (build_site.py also runs it, after index.html)

The page is template_3d.html with the stages written into its <!--CONTENT--> slot: one panel
per level and one per stage's tests, in the build page's own words and with its own 2D maps,
plus the scene as JSON for the page's three.js drawing. test_design.py checks all of it against
index.html.
"""
import json
from pathlib import Path

import build_site as B
import design as D

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'template_3d.html'
OUT = HERE / '3d.html'
SLOT = '<!--CONTENT-->'
LEVEL_HEIGHT = 0.3   # a tube's height, in track lengths (pillar spacings): an estimate


def pieces():
    out = {}
    for table in (D.TRACK_PIECES, D.SINGLE_PIECES, D.EXTRA_PIECES, D.BASES):
        for key in table:
            out[key] = dict(name=B.name(key), colour=B.colour(key), ink=B.ink_on(B.colour(key)))
    return out


def scene():
    pillars = {p: dict(x=D.spot(p)[0], y=D.spot(p)[1], base=b, levels=D.base_levels(p), catches=D.BASES[b][5])
               for p, (_, _, b) in D.PILLARS.items()}
    items = []
    for t in D.TRACKS:
        item = dict(kind='track', id=t['id'], piece=t['piece'], start=t['start'],
                    finish=t['finish'], level=t['level'])
        if t.get('cup'):
            item.update(cup=t['cup'], cupAt=list(D.cup_spot(t)), topper=t.get('topper'))
        if t.get('spokes'):
            item['spokes'] = True
        if t.get('jump'):
            item['jump'] = True
        if t.get('bulge'):
            item['bulge'] = t['bulge']
        if t['start'] and D.start_level(t) != t['level']:
            item['startLevel'] = D.start_level(t)
        items.append(item)
    for p, lv, piece, extra in D.SINGLES:
        item = dict(kind='single', id=f'single-{p}{lv}', pillar=p, piece=piece, level=lv)
        if 'toward' in extra:
            item['toward'] = extra['toward']
        items.append(item)
    for p in D.PILLARS:
        for lv, it in sorted(B.FULL[p].items()):
            if it['kind'] == 'tube':
                items.append(dict(kind='tube', id=f'tube-{p}{lv}', pillar=p, level=lv))
    stages = []
    for st in D.plan():
        no, (lo, hi) = st['number'], st['levels']
        stacks = D.stacks_upto(hi)
        tests = []
        for i, test in enumerate(st['tests']):
            lines, end, _ = B.narrate(test['start'], test['path'], stacks)
            tests.append(dict(id=f'{no}{chr(ord("a") + i)}', start=test['start'],
                              path=[tid for tid, _ in lines], dish=end))
        stages.append(dict(number=no, levels=[lo, hi], tests=tests))
    return dict(levelHeight=LEVEL_HEIGHT, geometry=D.GEOMETRY, pillars=pillars,
                pieces=pieces(), items=items, stages=stages)


def level_panel(stage_no, level):
    steps = ''.join(f'<li{attrs}>{text}</li>' for _, attrs, text in B.level_items(level))
    return (f'<section class="panel" data-stage="{stage_no}" data-step="level-{level}" '
            f'data-level="{level}" hidden><div class="level-top">{B.level_map(level)}<div>'
            f'<h3>Level {level}</h3>{B.level_note(level)}<p class="quiet">The map is this level '
            f'seen from straight above, front at the bottom.</p></div></div>'
            f'<ul class="steps">{steps}</ul></section>')


def test_panel(stage):
    no, (lo, hi) = stage['number'], stage['levels']
    stacks = D.stacks_upto(hi)
    cards = ''.join(
        B.test_card(no, chr(ord('a') + i), test, stacks,
                    f'<button class="roll" type="button" data-roll="{no}{chr(ord("a") + i)}">'
                    f'Roll test {no}{chr(ord("a") + i)} in 3D</button>')
        for i, test in enumerate(stage['tests']))
    return (f'<section class="panel" data-stage="{no}" data-step="test" hidden><h3>Test it</h3>'
            f'<p class="quiet">Stage {no} is built. Roll each test here to see the marble\'s '
            f'way down, then try it for real.</p>{cards}</section>')


def stage_nav():
    return ''.join(f'<a href="#stage-{i}" data-stage-link="{i}">Stage {i}</a>'
                   for i in range(1, len(D.STAGES) + 1))


def content():
    bare = [p for p in D.PILLARS if D.base_levels(p) == 0]
    panels = []
    for stage in D.plan():
        lo, hi = stage['levels']
        panels += [level_panel(stage['number'], lv) for lv in range(lo, hi + 1)]
        panels.append(test_panel(stage))
    data = json.dumps(scene(), separators=(',', ':')).replace('<', '\\u003c')
    return f'''<h1>The long way down in 3D</h1>
<p class="lede">Each stage built up level by level, just as the build page does it: the pieces
for a level drop into place, in the same colours, with the same 2D map underneath. Drag the
picture to turn it round; pinch or scroll to zoom.</p>
<nav class="stages" aria-label="Stages">{stage_nav()}</nav>
<div class="viewer" id="viewer"><canvas id="view" aria-label="The run in 3D"></canvas>
<p class="badge" id="badge"></p><p class="caption" id="caption" aria-live="polite"></p>
<p class="nogl" id="nogl" hidden>The 3D picture needs WebGL and an internet connection (it loads
three.js). The steps and maps below still work.</p></div>
<div class="bar"><button type="button" id="prev">Back</button><p id="where"></p>
<button type="button" id="next">Next</button></div>
<div class="tools"><button type="button" id="above" aria-pressed="false">Look from above</button>
<button type="button" id="labels" aria-pressed="false">Show labels</button>
<button type="button" id="home">Reset the view</button></div>
<div id="panels">{"".join(panels)}</div>
<details><summary>How to read the picture</summary><ul>
<li>A <b>level</b> is one tube's height. The bases fill the first one or two levels; every
tube, track end and topper above them fills one more. {" and ".join(bare)} {"has" if len(bare) == 1
else "have"} no base: a ring on the table marks where {"its" if len(bare) == 1 else "their"} bottom
tube stands.</li>
<li>Grey see-through pieces are plain <b>tubes</b>. A coloured band in a pillar is a
<b>track's end</b>, in that track's colour.</li>
<li>Each track joins two pillars at the same level, except a grey arc and a blue dish: a grey
arc's end ring, and a blue dish's spout ring, sit a level higher. A track's dark arrow points
the way the marble rolls: from the <b>start</b> end to the <b>finish</b> end, like the arrows on
the maps.</li>
<li>The pieces for the level you are on are bright; earlier ones are paler. <b>Show labels</b>
puts the pillar letters over the pillars, as on the maps, and names the new pieces.</li>
<li>The pale blue sheet marks the foot of that level: its new pieces go on the pillars there.</li>
<li><b>Look from above</b> turns the picture to match the map, front at the bottom.</li>
<li>When you roll a test, the marble is red with a ring round it, so you can follow it down
inside a pillar, and the track it is on lights up.</li>
<li>The shapes are drawn simply, after your photos of the pieces, and the sizes are
estimates: check each piece against yours and against its picture in the manual.</li>
</ul></details>
<p class="back"><a href="index.html#stage-1" id="back">Back to the build steps</a></p>
<script type="application/json" id="scene">{data}</script>'''


def main():
    template = TEMPLATE.read_text(encoding='utf-8')
    if template.count(SLOT) != 1:
        raise SystemExit(f'template_3d.html must contain {SLOT} exactly once')
    OUT.write_text(template.replace(SLOT, content()), encoding='utf-8')
    print(f'wrote {OUT.name}: {len(D.STAGES)} stages, '
          f'{sum(hi - lo + 1 for lo, hi in D.STAGES)} levels in 3D')


if __name__ == '__main__':
    main()
