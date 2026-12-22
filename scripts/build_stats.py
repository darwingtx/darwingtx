#!/usr/bin/env python3
"""Draws dist/stats-{light,dark}.svg from the GitHub API. Runs daily in .github/workflows/snake.yml.

    GH_TOKEN=$(gh auth token) python3 scripts/build_stats.py darwingtx
"""
import json, os, sys, urllib.request
from collections import Counter
from pathlib import Path
import build_assets as art

# shortcut: reads the first 100 repos, paginate when the account has more.
QUERY = '''query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions}}
  pullRequests{totalCount}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount
    languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}'''
HIDDEN = {'Jupyter Notebook'}  # notebook outputs are counted as code and bury everything else


def fetch(login):
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': QUERY, 'variables': {'login': login}}).encode(),
                                 {'Authorization': f'Bearer {os.environ["GH_TOKEN"]}'})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get('errors'):
        sys.exit(f'GitHub API: {data["errors"]}')  # fail the job: the last good card stays published
    return data['data']['user']


def top_languages(repos, n=6):
    sizes = Counter()
    for repo in repos:
        for e in repo['languages']['edges']:
            if e['node']['name'] not in HIDDEN:
                sizes[e['node']['name']] += e['size']
    total = sum(sizes.values())
    return [(name, size / total) for name, size in sizes.most_common(n)]


def draw(mode, t, user):
    repos = user['repositories']
    numbers = [(user['contributionsCollection']['contributionCalendar']['totalContributions'], 'contributions in the last year'),
               (user['pullRequests']['totalCount'], 'pull requests'), (repos['totalCount'], 'public repos'),
               (sum(r['stargazerCount'] for r in repos['nodes']), 'stars')]
    body = art.panel(986, 316, t, t['red'], 'p') + f'<g clip-path="url(#p)">{art.web(986, 0, 230, t["ink"], .25, 11)}</g>'
    for (value, label), x in zip(numbers, (195, 460, 665, 850)):
        body += art.misprint(str(value), x, 100, 84, t['ink'], 'middle') + art.COMIC.text(label, x, 136, 23, t['muted'], 'middle')
    langs = top_languages(repos['nodes'])
    colors = [t['red'], art.CYAN, art.YELLOW, art.PINK, art.VIOLET, t['muted']]
    x, scale = 40, 910 / sum(share for _, share in langs)
    for (_, share), c in zip(langs, colors):
        body += f'<rect x="{x:.1f}" y="172" width="{share * scale:.1f}" height="30" fill="{c}"/>'
        x += share * scale
    body += f'<rect x="40" y="172" width="910" height="30" fill="none" stroke="{t["ink"]}" stroke-width="3"/>'
    for i, ((name, share), c) in enumerate(zip(langs, colors)):
        x, y = 40 + i % 3 * 310, 244 + i // 3 * 40
        body += (f'<rect x="{x}" y="{y - 20}" width="22" height="22" fill="{c}" stroke="{t["ink"]}" stroke-width="2"/>'
                 + art.BANGERS.text(f'{name}  {share:.0%}', x + 34, y, 27, t['ink'], track=1))
    body += f'<rect x="2" y="2" width="986" height="316" fill="none" stroke="{t["ink"]}" stroke-width="4"/>'
    art.svg(f'stats-{mode}', 1000, 330, 'GitHub stats and most used languages', body)


if __name__ == '__main__':
    lang = lambda n, s: {'size': s, 'node': {'name': n}}
    assert top_languages([{'languages': {'edges': [lang('Java', 1), lang('Jupyter Notebook', 96)]}},
                          {'languages': {'edges': [lang('Python', 3)]}}]) == [('Python', .75), ('Java', .25)]
    user = fetch(sys.argv[1])
    art.OUT = Path('dist')
    art.OUT.mkdir(exist_ok=True)
    for mode, theme in art.THEMES.items():
        draw(mode, theme, user)
