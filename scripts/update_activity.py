"""Generate a local SVG from public GitHub repository metadata."""
import json, os, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
user='Techlead-ANKAN'
headers={'Accept':'application/vnd.github+json','User-Agent':'profile-activity'}
if os.getenv('GH_TOKEN'): headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=30) as r: return json.load(r)
repos=[]
for page in range(1,101):
    batch=get(f'https://api.github.com/users/{user}/repos?per_page=100&page={page}&type=owner')
    repos.extend(batch)
    if len(batch)<100: break
else: raise RuntimeError('Pagination limit reached')
owned=[r for r in repos if not r['fork']]
metrics=[('Public repositories',len(repos)),('Original repositories',len(owned)),('Stars on original repos',sum(r['stargazers_count'] for r in owned)),('Forks of original repos',sum(r['forks_count'] for r in owned))]
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="180" viewBox="0 0 900 180"><rect x="1" y="1" width="898" height="178" rx="12" fill="#101b2a" stroke="#26384c"/><text x="28" y="32" fill="#5eead4" font-family="monospace" font-size="13">PUBLIC REPOSITORY TELEMETRY</text>']
for i,(label,value) in enumerate(metrics):
    x=28+i*216
    svg.append(f'<rect x="{x}" y="48" width="196" height="94" rx="8" fill="#080c14" stroke="#26384c"/><text x="{x+14}" y="89" fill="#f1f5f9" font-size="30" font-family="Arial,sans-serif" font-weight="bold">{value}</text><text x="{x+14}" y="116" fill="#94a3b8" font-family="Arial,sans-serif" font-size="12">{escape(label)}</text>')
svg.append('<text x="28" y="165" fill="#94a3b8" font-family="monospace" font-size="10">SOURCE: GITHUB PUBLIC API / PRIVATE ACTIVITY EXCLUDED</text></svg>')
Path('assets/generated/activity.svg').write_text(''.join(svg)+'\n')
