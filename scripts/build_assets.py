#!/usr/bin/env python3
"""Draws the README art (assets/*.svg) with the visual system of chewi.dev.

    pip install fonttools && python3 scripts/build_assets.py

Text becomes outlines because GitHub never loads web fonts inside an <img>.
"""
import base64, json, math, random, re, urllib.request
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent.parent / 'assets'
SRC = OUT / 'src'

# Same tokens as MyWeb/src/styles/global.css
THEMES = {
    'light': dict(paper='#f8f5ef', ink='#111111', muted='#45413c', line='#ddd6ca', card='#ffffff', red='#d0101a'),
    'dark': dict(paper='#0e0e13', ink='#f3efe6', muted='#c4beb4', line='#2c2a33', card='#17171e', red='#ff4757'),
}
COAL, PINK, CYAN, VIOLET, YELLOW = '#111111', '#ff2e88', '#00d1ea', '#7b2cff', '#ffe14d'

PROJECTS = [
    ('smartpot', 'SmartPot', 'IoT · AI · Hydroponics', '2024 – now', CYAN, 'THWIP!',
     'ESP32 sensors stream crop data over encrypted MQTT. An AI assistant diagnoses the plant and predicts when to water or ventilate.',
     ['Spring Boot', 'React 19', 'FastAPI', 'MQTT', 'Docker']),
    ('synproof', 'SynProof', '3rd place · GDC Fusion Hackathon', '2025', PINK, 'ZAP!',
     'Machine records nobody can alter, kept in smart contracts on a custom Avalanche network. MVP built and pitched in 48 hours.',
     ['Next.js', 'TypeScript', 'Avalanche', 'Ethers.js']),
    ('leetcode-streak', 'LeetCode Streak', 'API + Mobile app', '2025', YELLOW, 'BLIP!',
     "LeetCode's streak ignores your time zone. This API and app compute it in yours and keep the full history.",
     ['NestJS', 'GraphQL', 'PostgreSQL', 'React Native']),
    ('hypr-wallpaper-picker', 'Hypr Wallpaper Picker', 'Linux · Open source', '2026', VIOLET, 'SWISH!',
     'A GTK4 wallpaper gallery for Hyprland. Pick an image and the terminal, apps and desktop recolor to match it.',
     ['Python', 'GTK4', 'Bash', 'matugen']),
]

# (label, simple-icons slug or None)
SKILLS = [
    ('Languages', [('TypeScript', 'typescript'), ('JavaScript', 'javascript'), ('Java', 'openjdk'), ('Python', 'python'), ('SQL', None), ('MicroPython', 'micropython'), ('Bash', 'gnubash')]),
    ('AI & automation', [('Claude Code', 'claude'), ('MCP', 'modelcontextprotocol'), ('n8n', 'n8n'), ('RAG', None), ('AnythingLLM', None), ('llama.cpp', None)]),
    ('Backend', [('NestJS', 'nestjs'), ('Spring Boot', 'springboot'), ('FastAPI', 'fastapi'), ('Node.js', 'nodedotjs'), ('GraphQL', 'graphql'), ('MQTT', 'mqtt')]),
    ('Frontend', [('React', 'react'), ('React Native', 'react'), ('Next.js', 'nextdotjs'), ('Astro', 'astro'), ('Tailwind CSS', 'tailwindcss'), ('GTK4', 'gtk')]),
    ('Cloud & infra', [('Linux', 'linux'), ('Docker', 'docker'), ('Kubernetes', 'kubernetes'), ('Terraform', 'terraform'), ('AWS', None), ('Google Cloud', 'googlecloud'), ('Cloudflare Tunnel', 'cloudflare'), ('GitHub Actions', 'githubactions')]),
    ('Databases', [('PostgreSQL', 'postgresql'), ('MongoDB', 'mongodb'), ('MariaDB', 'mariadb'), ('Oracle', None), ('Prisma', 'prisma'), ('Firestore', 'firebase')]),
]

CSS = '''
@keyframes draw{from{stroke-dashoffset:1}}
@keyframes pop{from{opacity:0;transform:scale(.2) rotate(-25deg)}}
@keyframes thud{from{opacity:0;transform:scale(1.7)}}
@keyframes wobble{50%{transform:rotate(7deg) scale(1.06)}}
@keyframes dangle{50%{transform:translateY(70px)}}
.w path{stroke-dasharray:1;animation:draw 1.1s ease-out both}
.pop,.thud,.wobble{transform-box:fill-box;transform-origin:center}
.pop{animation:pop .4s steps(5) both}
.thud{animation:thud .35s steps(4) both}
.wobble{animation:wobble 1.6s steps(6) infinite}
.dangle{animation:dangle 5s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
'''


class Font:
    def __init__(self, file):
        self.f = TTFont(SRC / file)
        self.glyphs, self.cmap = self.f.getGlyphSet(), self.f.getBestCmap()
        self.upm = self.f['head'].unitsPerEm

    def width(self, s, size, track=0):
        return sum(self.glyphs[self.cmap[ord(c)]].width for c in s) * size / self.upm + track * len(s)

    def letters(self, s, x, y, size, track=0):
        """One path per character; a character the font lacks raises KeyError."""
        k = size / self.upm
        for c in s:
            g = self.glyphs[self.cmap[ord(c)]]
            pen = SVGPathPen(self.glyphs, lambda n: f'{n:.0f}')
            g.draw(pen)
            if pen.getCommands():
                yield f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})" d="{pen.getCommands()}"/>'
            x += g.width * k + track

    def text(self, s, x, y, size, fill, anchor='start', track=0, extra=''):
        x -= self.width(s, size, track) * {'start': 0, 'middle': .5, 'end': 1}[anchor]
        return f'<g fill="{fill}" {extra}>{"".join(self.letters(s, x, y, size, track))}</g>'

    def wrap(self, s, size, width):
        lines = ['']
        for word in s.split():
            trial = f'{lines[-1]} {word}'.strip()
            if self.width(trial, size) > width:
                lines.append(word)
            else:
                lines[-1] = trial
        return lines


BANGERS, COMIC = Font('bangers-latin-400-normal.woff'), Font('comic-neue-latin-700-normal.woff')


def misprint(s, x, y, size, ink, anchor='start'):
    """Out-of-register print: pink and cyan plates behind the ink."""
    return ''.join(BANGERS.text(s, x + dx, y + dy, size, c, anchor, size * .03, e) for dx, dy, c, e in
                   [(3, 3, PINK, 'opacity=".7"'), (-3, -2, CYAN, 'opacity=".7"'), (0, 0, ink, '')])


def web(cx, cy, R, color, opacity, seed, spokes=13, rings=7, perfect=False):
    """Port of MyWeb/src/components/SpiderWeb.astro: spokes first, rings second."""
    r, J, step = random.Random(seed), 0 if perfect else 1, math.tau / spokes
    ang = [i * step + J * r.uniform(-.35, .35) * step for i in range(spokes)]
    length = [R * (1 if perfect else r.uniform(.7, 1)) for _ in ang]
    pt = lambda a, d: f'{cx + math.cos(a) * d:.1f},{cy + math.sin(a) * d:.1f}'
    out = [f'<path pathLength="1" d="M{cx},{cy}L{pt(a, l)}"/>' for a, l in zip(ang, length)]
    for k in range(1, rings + 1):
        rad, d, prev = [R * (k + J * r.uniform(-.3, .3)) / rings for _ in ang], '', None
        for i in range(spokes + 1):
            j = i % spokes
            a, q = ang[j] + (math.tau if i == spokes else 0), rad[j]
            if q > length[j] + .01:
                prev = None
                continue
            if prev is None or (J and r.random() < .07):
                d += f'M{pt(a, q)}'
            else:
                sag = 1 - (.14 if perfect else r.uniform(.07, .22)) * min(1, (a - prev[0]) / step)
                d += f'Q{pt((prev[0] + a) / 2, (prev[1] + q) / 2 * sag)} {pt(a, q)}'
            prev = a, q
        if 'Q' in d:
            out.append(f'<path pathLength="1" style="animation-delay:{.5 + k * .12:.2f}s" d="{d}"/>')
    return f'<g class="w" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" opacity="{opacity}">{"".join(out)}</g>'


def sticker(s, x, y, size, bg, fg, rot=0, pad=12):
    w, h = BANGERS.width(s, size, 1) + pad * 2, size * 1.2
    return (f'<g transform="translate({x} {y}) rotate({rot})"><rect width="{w:.0f}" height="{h:.0f}" fill="{bg}"/>'
            f'{BANGERS.text(s, pad, size * .97, size, fg, track=1)}</g>')


def svg(name, w, h, title, body):
    (OUT / f'{name}.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f'<title>{title.replace("&", "&amp;")}</title><style>{CSS}</style>{body}</svg>\n')


def panel(w, h, t, shadow, pid):
    """Comic panel with a flat shadow. Returns the opening of a clipped group."""
    return (f'<defs><clipPath id="{pid}"><rect x="2" y="2" width="{w}" height="{h}"/></clipPath>'
            f'<pattern id="dots" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(37)">'
            f'<circle cx="5" cy="5" r="1.7" fill="{t["red"]}"/></pattern></defs>'
            f'<rect x="12" y="12" width="{w}" height="{h}" fill="{shadow}"/>'
            f'<rect x="2" y="2" width="{w}" height="{h}" fill="{t["card"]}"/>')


def hero(mode, t):
    w, h = 986, 466
    photo = base64.b64encode((SRC / 'avatar.jpg').read_bytes()).decode()
    name = 'Darwin Castaño'
    size, track = 82, 2
    x0 = 265 - BANGERS.width(name, size, track) / 2
    letters = ''.join(l.replace('<path', f'<g class="pop" style="animation-delay:{.5 + i * .09:.2f}s"><path', 1) + '</g>'
                      for i, l in enumerate(BANGERS.letters(name, x0, 188, size, track)))
    legs = ''.join(f'<path d="M0,{y}Q{s * 17},{y - 14 + i * 5} {s * 21},{y + 3 + i * 6}"/>' for s in (-1, 1) for i, y in enumerate((-4, -1, 2, 5)))
    svg(f'hero-{mode}', 1000, 480, 'Darwin Castaño, Backend Developer, Infrastructure and AI', f'''{panel(w, h, t, t["ink"], "p")}
<rect x="2" y="2" width="{w}" height="{h}" fill="{t["paper"]}"/>
<g clip-path="url(#p)"><path d="M560 0H1000V480H700Z" fill="url(#dots)" opacity=".22"/>
{web(880, 60, 420, t["ink"], .4, 7)}{web(30, 450, 210, t["red"], .6, 21, 10, 5)}</g>
<g transform="translate(52 62) rotate(-3)"><rect x="9" y="9" width="530" height="246" rx="20" fill="{t["ink"]}"/>
<rect width="530" height="246" rx="20" fill="{THEMES["light"]["red"]}"/>
{COMIC.text("Hello", 265, 54, 58, "#fff", "middle")}{COMIC.text("my name is", 265, 82, 24, "#fff", "middle")}
<rect y="98" width="530" height="122" fill="#fff"/><g fill="{COAL}">{letters}</g></g>
<g class="thud" style="animation-delay:1.9s">{sticker("Backend Developer · Infrastructure & AI", 58, 346, 32, YELLOW, COAL, -1, 14)}</g>
{COMIC.text("Medellín, Colombia  ·  chewi.dev", 62, 425, 25, t["muted"])}
<g transform="translate(666 106)"><rect x="12" y="12" width="268" height="268" fill="{CYAN}"/><rect x="-12" y="-12" width="268" height="268" fill="{PINK}"/>
<image width="268" height="268" href="data:image/jpeg;base64,{photo}"/><rect width="268" height="268" fill="none" stroke="{t["ink"]}" stroke-width="3"/></g>
<g transform="translate(818 74) rotate(10)"><g class="wobble"><rect width="140" height="52" fill="{YELLOW}" stroke="{COAL}" stroke-width="3"/>{BANGERS.text("DEPLOY!", 70, 39, 37, COAL, "middle", 1)}</g></g>
<g clip-path="url(#p)"><g class="dangle"><path d="M622 -90V312" stroke="{t["ink"]}" stroke-width="2"/><g transform="translate(622 320)"><g fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linecap="round">{legs}</g>
<ellipse cy="9" rx="9" ry="12" fill="{t["red"]}" stroke="{t["ink"]}" stroke-width="2"/><circle cy="-5" r="6.5" fill="{t["ink"]}"/></g></g></g>
<rect x="2" y="2" width="{w}" height="{h}" fill="none" stroke="{t["ink"]}" stroke-width="4"/>''')


def heading(mode, t, slug, label):
    end = 6 + BANGERS.width(label, 58, 58 * .03)
    svg(f'title-{slug}-{mode}', 1000, 76, label,
        f'{misprint(label, 6, 60, 58, t["ink"])}<path d="M{end + 24:.0f} 54H996" stroke="{t["ink"]}" stroke-width="3"/>')


def card(mode, t, p, i):
    slug, title, tag, year, accent, sfx, desc, stack = p
    y = 158
    body = ''
    for line in COMIC.wrap(desc, 22, 440):
        body += COMIC.text(line, 28, y, 22, t['muted'])
        y += 30
    x = 28
    for s in stack:
        cw = BANGERS.width(s, 20, 1) + 18
        assert x + cw < 484, f'{title}: stack does not fit'
        body += (f'<rect x="{x:.0f}" y="286" width="{cw:.0f}" height="32" fill="{t["paper"]}" stroke="{t["line"]}" stroke-width="2"/>'
                 + BANGERS.text(s, x + 9, 309, 20, t['ink'], track=1))
        x += cw + 8
    svg(f'card-{slug}-{mode}', 500, 370, f'{title}: {desc}', f'''<g transform="translate(0 22)">{panel(484, 334, t, accent, "p")}
<g clip-path="url(#p)">{web(484, 334, 140, accent, .45, 40 + i, 12, 6)}</g>
<rect x="2" y="2" width="484" height="334" fill="none" stroke="{t["ink"]}" stroke-width="4"/>
{BANGERS.text(tag.upper(), 28, 50, 19, t["muted"], track=1.2)}{BANGERS.text(year, 28, 76, 19, t["muted"], track=1.2)}
{BANGERS.text(title, 28, 124, 46, t["ink"], track=1)}{body}</g>
<g transform="rotate({-6 if i % 2 else 6} 430 34)"><g class="thud" style="animation-delay:{.4 + i * .25}s">{BANGERS.text(sfx, 474, 48, 46, accent, "end", 1.5, f'stroke="{COAL}" stroke-width="90" paint-order="stroke" stroke-linejoin="round"')}</g></g>''')


def icons():
    cache = SRC / 'icons.json'
    data = json.loads(cache.read_text()) if cache.exists() else {}
    for slug in {s for _, row in SKILLS for _, s in row if s} - data.keys():
        raw = urllib.request.urlopen(f'https://cdn.jsdelivr.net/npm/simple-icons@16.41.0/icons/{slug}.svg').read().decode()
        data[slug] = re.search(r' d="([MmLlHhVvCcSsQqTtAaZz0-9eE.,\s+-]+)"', raw)[1]
    cache.write_text(json.dumps(data, sort_keys=True, indent=0) + '\n')
    return data


def skills(mode, t, icon):
    y, body = 10, ''
    for group, row in SKILLS:
        body += BANGERS.text(group, 6, y + 38, 32, t['ink'], track=1)
        x = 236
        for label, slug in row:
            pre = 34 if slug else 0
            cw = BANGERS.width(label, 25, 1) + 26 + pre
            if x + cw > 994:
                x, y = 236, y + 58
            body += f'<rect x="{x:.0f}" y="{y}" width="{cw:.0f}" height="46" fill="{t["card"]}" stroke="{t["ink"]}" stroke-width="2"/>'
            if slug:
                body += f'<path transform="translate({x + 12:.1f} {y + 11})" fill="{t["red"]}" d="{icon[slug]}"/>'
            body += BANGERS.text(label, x + 13 + pre, y + 32, 25, t['ink'], track=1)
            x += cw + 10
        y += 66
        body += f'<path d="M0 {y}H1000" stroke="{t["line"]}" stroke-width="2"/>'
        y += 20
    svg(f'skills-{mode}', 1000, y - 14, 'Skills', body)


def contact(mode, t):
    svg(f'contact-{mode}', 1000, 330, "Let's make it real: darwingtx@gmail.com", f'''{panel(986, 316, t, t["red"], "p")}
<rect x="2" y="2" width="986" height="316" fill="{t["paper"]}"/>
<g clip-path="url(#p)">{web(495, 160, 560, t["ink"], .28, 1, 16, 9, True)}</g>
{misprint("Let's make it real", 495, 130, 98, t["ink"], "middle")}
{COMIC.text("Open to backend, automation and AI opportunities.", 495, 178, 26, t["muted"], "middle")}
<rect x="303" y="217" width="396" height="66" fill="{t["ink"]}"/><rect x="295" y="209" width="396" height="66" fill="{YELLOW}" stroke="{COAL}" stroke-width="3"/>
{BANGERS.text("darwingtx@gmail.com", 493, 254, 36, COAL, "middle", 1)}
<rect x="2" y="2" width="986" height="316" fill="none" stroke="{t["ink"]}" stroke-width="4"/>''')


if __name__ == '__main__':
    icon = icons()
    for mode, t in THEMES.items():
        hero(mode, t)
        for slug, label in [('about', 'About me'), ('projects', 'Projects'), ('skills', 'Skills'), ('activity', 'Activity')]:
            heading(mode, t, slug, label)
        for i, p in enumerate(PROJECTS):
            card(mode, t, p, i)
        skills(mode, t, icon)
        contact(mode, t)
