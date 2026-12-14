"""Turn an evidence-linked JSON model into editable SVG. See examples/."""
import json
import math
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree, indent
from export import export

INK, TEAL, MUTED = '#162e47', '#007b76', '#455e73'
# Colour, weight and arrow shape survive SVG readers that discard dashes.
STYLE = {
    'flow': ('物料', TEAL, 3.5), 'light': ('光路', '#b66400', 2),
    'energy': ('能量', '#ad4c14', 4), 'signal': ('信号', '#6845a6', 2),
    'step': ('先后', INK, 3), 'depends': ('依赖', '#245e9a', 2),
    'return': ('回流', '#ac4831', 3), 'waste': ('废物流', '#89552b', 2),
    'link': ('连接（无向）', '#596978', 2)
}


def tag(parent, name, **attrs):
    return SubElement(parent, name, {k.replace('_', '-'): str(v) for k, v in attrs.items()})


def text(g, x, y, s, size=18, color=INK, anchor='middle', weight='normal'):
    tag(g, 'text', x=x, y=y, font_size=size, fill=color, text_anchor=anchor,
        font_weight=weight).text = str(s)


def length(s, size):
    return size * sum(1 if unicodedata.east_asian_width(c) in 'WF' else .6 for c in str(s))


def wire(g, d, x, y, kind):
    _, col, width = STYLE[kind]
    tag(g, 'path', d=d, fill='none', stroke=col, stroke_width=width, stroke_linejoin='round')
    if kind in ('signal', 'depends'):
        tag(g, 'path', d=f'M{x-12} {y-7}l11 7 -11 7', stroke=col, stroke_width=3, fill='none')
    elif kind != 'link':
        tag(g, 'path', d=f'M{x} {y}l-12 -6v12Z', fill=col)
        if kind == 'return':
            tag(g, 'path', d=f'M{x-18} {y-6}v12', stroke=col, stroke_width=3)


def part(g, n, x, y):
    """All symbols use the same side anchors. Captions stay editable."""
    shape = n.get('shape', 'box')
    style = dict(stroke=TEAL, stroke_width=2.6, fill='#e5f5f2')
    if shape == 'tank':
        tag(g, 'path', d=f'M{x-46} {y-36}v72a46 11 0 0 0 92 0v-72Z', **style)
        tag(g, 'ellipse', cx=x, cy=y-36, rx=46, ry=11, **style)
    elif shape == 'pump':
        tag(g, 'circle', cx=x, cy=y, r=42, **style)
        for a in range(0, 360, 120):
            tag(g, 'path', d=f'M{x} {y}q-18 -30 6 -30q23 4 -6 30', fill=TEAL,
                transform=f'rotate({a} {x} {y})')
    elif shape == 'cell':
        tag(g, 'rect', x=x-38, y=y-47, width=76, height=94, rx=5, **style)
        for i in (-27, 27):
            tag(g, 'path', d=f'M{x+i} {y-38}v76', stroke=TEAL, stroke_width=2)
    elif shape == 'decision':
        tag(g, 'path', d=f'M{x-90} {y}l90 -61 90 61 -90 61Z', **style)
    else:
        if shape == 'milestone':
            style.update(fill=INK, stroke=INK)
        else:
            style.update(fill='#f3f7fa', stroke='#8da6b9', stroke_width=1.8)
        tag(g, 'rect', x=x-90, y=y-50, width=180, height=100, rx=13, **style)
    device = shape in ('tank', 'pump', 'cell')
    lines = n['label'].splitlines()
    y0 = y + 73 if device else y + 7 - 12*(len(lines)-1) - (11 if n.get('note') else 0)
    for i, line in enumerate(lines):
        text(g, x, y0 + 24*i, line, 20, 'white' if shape == 'milestone' else INK, weight='bold')
    if n.get('note'):
        text(g, x, y0+24*len(lines), n['note'], 16, '#c6eae8' if shape == 'milestone' else MUTED)


def draw(model, target):
    nodes, edges = model['nodes'], model['edges']
    warnings = []
    cols = {n['id']: n.get('col', 0) for n in nodes}
    fixed = {n['id'] for n in nodes if 'col' in n}
    # Longest path on forward dependencies, respecting explicitly placed components.
    for _ in nodes:
        old = cols.copy()
        for e in edges:
            a, b = e['from'], e['to']
            if a in cols and b in cols and b not in fixed and e['kind'] not in ('return', 'link'):
                cols[b] = max(cols[b], cols[a]+1)
        if old == cols:
            break
    else:
        warnings.append('Cycle in forward edges. Mark a return or specify col. Using input order.')
        cols = {n['id']: n.get('col', i) for i, n in enumerate(nodes)}
    groups = [[k for k in cols if cols[k] == c] for c in sorted(set(cols.values()))]
    rows = max(map(len, groups))
    gap = model.get('gap', 110)
    pitch = 180 + gap
    outer_lane = any(e['kind'] == 'return' or cols.get(e['from'],0) >= cols.get(e['to'],1)
                     for e in edges)
    width = max(540, (312 if outer_lane else 252) + pitch*(len(groups)-1))
    base = 185 + 100*(rows-1)
    xy = {}
    for i, group in enumerate(groups):
        for j, k in enumerate(group):
            xy[k] = (width/2 + (i-(len(groups)-1)/2)*pitch, base+100*(2*j-len(group)+1))
    floor = base + 100*(rows-1) + 137
    svg = Element('svg', xmlns='http://www.w3.org/2000/svg', version='1.1',
                  attrib={'font-family': 'sans-serif'})
    tag(svg, 'title').text = model['title']
    bg = tag(svg, 'rect', width=width, fill='white')
    heading = tag(svg, 'g', id='layer-title')
    tag(heading, 'rect', x=36, y=29, width=6, height=27, fill=TEAL)
    text(heading, 56, 52, model['title'], 27, INK, 'start', 'bold')
    if length(model['title'], 27) > width-90:
        warnings.append('Long title')
    links = tag(svg, 'g', id='layer-links')
    parts = tag(svg, 'g', id='layer-parts')
    labels = tag(svg, 'g', id='layer-labels')
    legend = tag(svg, 'g', id='layer-legend')
    seen, kinds = set(), []
    shapes = {n['id']: n.get('shape', 'box') for n in nodes}

    def reach(key, dy):
        shape = shapes[key]
        if shape == 'decision':
            return round(90*(1-abs(dy)/61), 2)
        if shape == 'pump':
            return round(math.sqrt(42**2-dy**2), 2)
        return dict(tank=46, cell=38).get(shape, 90)
    for obj in nodes+edges:
        k = obj['id']
        if k in seen or not obj.get('src'):
            warnings.append(f'{k}: duplicate ID or missing source')
        seen.add(k)
    for n in nodes:
        k, shape = n['id'], n.get('shape', 'box')
        x, y = xy[k]
        g = tag(parts, 'g', id=k, data_src=n.get('src', ''))
        part(g, n, x, y)
        limit = 116 if shape == 'decision' else 164
        if any(length(s, 20)>limit for s in n['label'].splitlines()) or length(n.get('note',''),16)>164:
            warnings.append(f'{k}: inspect text width')
    # Spread distinct incoming and outgoing lines at a shared face.
    faces = defaultdict(list)
    for e in edges:
        a, b = e['from'], e['to']
        if a in xy and b in xy and e['kind'] in STYLE:
            outer = floor if e['kind'] == 'return' or xy[a][0]>=xy[b][0] else 0
            faces[a, 'out'].append((outer or xy[b][1], e['id']))
            faces[b, 'in'].append((outer or xy[a][1], e['id']))
    shifts = {}
    for (node, side), items in faces.items():
        step = min(36, 60/max(1,len(items)-1))
        for i, (_, key) in enumerate(sorted(items)):
            shifts[key, side] = (i-(len(items)-1)/2)*step
    for e in edges:
        a, b, kind, k = e['from'], e['to'], e['kind'], e['id']
        if a not in xy or b not in xy or kind not in STYLE:
            warnings.append(f'{k}: skipped, check endpoints or kind')
            continue
        if kind not in kinds:
            kinds.append(kind)
        x, y = xy[a]
        u, v = xy[b]
        y += shifts[k, 'out']
        v += shifts[k, 'in']
        x, u = x+reach(a, shifts[k, 'out']), u-reach(b, shifts[k, 'in'])
        mx, my = (x+u)/2, (y+v)/2
        outside = u <= x or kind == 'return'
        if outside:
            my = floor
            floor += 46
            d = f'M{x} {y}h30V{my}H{u-30}V{v}H{u}'
            if rows > 1:
                warnings.append(f'{k}: inspect outer lane against other branches')
        else:
            d = f'M{x} {y}C{mx} {y} {mx} {v} {u} {v}'
            if any(x < cx < u and min(y,v)-54 <= cy <= max(y,v)+54 for cx,cy in xy.values()):
                warnings.append(f'{k}: inspect intervening nodes')
        g = tag(links, 'g', id=k, data_src=e.get('src',''), data_from=a, data_to=b, data_kind=kind)
        wire(g, d, u, v, kind)
        if e.get('label'):
            w = math.ceil(length(e['label'], 16))+10
            if w > abs(x-u)-12:
                warnings.append(f'{k}: inspect label or increase gap')
            ly = my-13 if outside else (my if abs(y-v)>46 else min(y,v)-13)
            caption = tag(labels, 'g', id='label-'+k, data_edge=k)
            if ly == my:
                tag(caption, 'rect', x=mx-w/2, y=ly-13, width=w, height=23, fill='white')
            text(caption, mx, ly+5, e['label'], 16, STYLE[kind][1])
    if kinds:
        tag(legend, 'path', d=f'M36 {floor-12}H{width-36}', stroke='#ccd9de', stroke_width=1.5)
        lx = 36
        for kind in kinds:
            name = model.get('legend', {}).get(kind, STYLE[kind][0])
            span = length(name, 17)+88
            if lx + span > width:
                floor += 36
                lx = 36
            wire(legend, f'M{lx} {floor+22}h44', lx+44, floor+22, kind)
            text(legend, lx+56, floor+28, name, 17, INK, 'start')
            lx += span
        floor += 58
    mm = model.get('width_mm', 180)
    svg.set('viewBox', f'0 0 {width} {floor}')
    svg.set('width', f'{mm}mm')
    svg.set('height', f'{floor*mm/width:.3f}mm')
    bg.set('height', str(floor))
    if 16*mm*72/25.4/width < 6:
        warnings.append('Small print. Consider splitting panels or a wider canvas.')
    indent(svg)
    ElementTree(svg).write(target, encoding='utf-8', xml_declaration=True)
    export(target, model.get('dpi', 300), warnings)


if __name__ == '__main__':
    path = Path(sys.argv[1])
    draw(json.loads(path.read_text(encoding='utf-8-sig')), path.with_suffix('.svg'))
