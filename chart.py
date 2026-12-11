"""Render a GitHub-friendly figure from aggregate results only."""
import json
from pathlib import Path

data = json.loads(Path('metrics.json').read_text())
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 354" font-family="Arial,sans-serif" fill="#f7f6ff">',
       '<rect width="840" height="354" rx="20" fill="#141321"/>',
       '<text x="36" y="47" font-size="25" font-weight="bold">How often was the ETA within five minutes?</text>',
       '<text x="36" y="78" fill="#bcb8d4" font-size="16">June 2016   /   234,136 trips   /   Straight-line distance</text>']
for i, (label, group) in enumerate(zip(['Under 2 km','2 to <5 km','5 to <10 km','10 km or more'], data['distance'])):
    y = 120 + i*57
    pct = group['within5']
    shade = '#67e2c9' if i == 0 else '#b497ff'
    svg.extend([f'<text x="36" y="{y+14}" font-size="17">{label.replace("<","&lt;")}</text>',
                f'<rect x="185" y="{y-2}" width="522" height="20" rx="5" fill="#302d45"/>',
                f'<rect x="185" y="{y-2}" width="{5.22*pct}" height="20" rx="5" fill="{shade}"/>',
                f'<text x="800" y="{y+14}" font-size="18" text-anchor="end">{pct:.2f}%</text>'])
Path('accuracy.svg').write_text('\n'.join(svg+['</svg>'])+'\n',encoding='utf8')
