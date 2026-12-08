"""Refresh the metrics SVG from the public GitHub API with Python 3."""

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen


OWNER = 'L-Trunks'
OUTPUT = Path(__file__).resolve().parents[1] / 'assets' / 'github-metrics.svg'


def render(repositories, followers, date):
    public = [repo for repo in repositories if not repo['private']]
    stats = [
        ('公开仓库', len(public)),
        ('非 Fork 仓库', sum(not repo['fork'] for repo in public)),
        ('获星合计', sum(repo['stargazers_count'] for repo in public)),
        ('关注者', followers),
    ]
    description = '，'.join(f'{label} {value:,}' for label, value in stats)
    cells = []
    for index, (label, value) in enumerate(stats):
        x = 25 + index % 2 * 186
        y = 102 + index // 2 * 73
        cells.append(f'''    <text x="{x}" y="{y}" font-size="33" font-weight="700">{value:,}</text>
    <text x="{x}" y="{y + 27}" font-size="17" fill="#B8B8B8">{label}</text>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="408" height="249" viewBox="0 0 408 249" role="img" aria-labelledby="title desc">
  <title id="title">GitHub 公开数据</title>
  <desc id="desc">{description}。公开数据快照 {date:%Y-%m-%d}。</desc>
  <rect x=".5" y=".5" width="407" height="248" rx="10" fill="#141414" stroke="#3A3A3A"/>
  <path d="M25 61H383M25 141H383M25 211H383M203 73V200" fill="none" stroke="#3D3D3D"/>
  <path d="M369 38l14-14m-10 0h10v10" fill="none" stroke="#D4D4D4" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
  <g fill="#F5F5F5" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif">
    <text x="25" y="41" font-size="24" font-weight="700">GitHub 公开数据</text>
{chr(10).join(cells)}
    <text x="25" y="231" fill="#B8B8B8" font-size="16">快照  {date:%Y-%m-%d} UTC</text>
  </g>
</svg>
'''


def get_json(path):
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'github-profile-stats',
        'X-GitHub-Api-Version': '2022-11-28',
    }
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    request = Request(f'https://api.github.com/{path}', headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response), response.headers.get('Link', '')


def main():
    repositories = []
    page = 1
    while True:
        batch, links = get_json(f'users/{OWNER}/repos?type=owner&per_page=100&page={page}')
        repositories.extend(batch)
        if 'rel="next"' not in links:
            break
        page += 1
    user, _ = get_json(f'users/{OWNER}')
    svg = render(repositories, user['followers'], datetime.now(timezone.utc).date())
    if OUTPUT.exists():
        previous = OUTPUT.read_text(encoding='utf-8')
        snapshot_date = r'(?<=快照) +\d{4}-\d{2}-\d{2}'
        if re.sub(snapshot_date, '', previous) == re.sub(snapshot_date, '', svg):
            print('Public GitHub snapshot is current.')
            return
    with NamedTemporaryFile('w', dir=OUTPUT.parent, suffix='.tmp', encoding='utf-8', newline='\n', delete=False) as temp:
        temp.write(svg)
    Path(temp.name).replace(OUTPUT)
    print(f'Updated {OUTPUT.name}.')


if __name__ == '__main__':
    main()
