"""Update the animated GitHub activity card from the public streak feed."""
from pathlib import Path
import subprocess
from xml.etree import ElementTree
from xml.sax.saxutils import escape

FEED = "https://streak-stats.demolab.com/?user=lybaimm&locale=en&date_format=M+j"
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "github-activity-fire.svg"


def fetch_activity():
    response = subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--location", "--max-time", "25", FEED],
        timeout=30,
    )
    root = ElementTree.fromstring(response)
    values = ["".join(node.itertext()).strip() for node in root.findall(".//{*}text")]
    expected = {1: "Total Contributions", 3: "Current Streak", 7: "Longest Streak"}
    if len(values) != 9 or any(values[index] != label for index, label in expected.items()):
        raise ValueError("Unexpected response from GitHub Readme Streak Stats")
    return (
        (int(values[0].replace(",", "")), values[1], values[2]),
        (int(values[5].replace(",", "")), values[3], values[4]),
        (int(values[6].replace(",", "")), values[7], values[8]),
    )


def counter(value, x):
    if value == 0:
        return f'<text class="number" x="{x}" y="91">0</text>'

    # Show every integer for short streaks and sample larger counts to keep the SVG compact.
    steps = min(value, 24)
    duration = 1000
    frames = []
    for step in range(steps):
        number = value * step // steps
        start = duration * step // steps
        end = duration * (step + 1) // steps
        frames.append(
            f'<text class="number frame" x="{x}" y="91" '
            f'style="--start:{start}ms;--length:{end - start}ms">{number:,}</text>'
        )
    frames.append(f'<text class="number final" x="{x}" y="91">{value:,}</text>')
    return "\n".join(frames)


def flame_ring(x):
    return f'''<g transform="translate({x - 260} 0)">
<circle cx="260" cy="80" r="44" fill="none" stroke="#ffad2d" stroke-opacity=".38" stroke-width="6"/>
<circle class="ring" cx="260" cy="80" r="44" pathLength="100" transform="rotate(-90 260 80)" fill="none" stroke="url(#heat)" stroke-width="6" stroke-linecap="round"/>
<g class="flame">
  <path d="M263 8c1 8 9 12 9 21a12 12 0 1 1-24 0c0-5 3-9 7-12-1 5 1 7 3 8-1-6 3-10 5-17Z" fill="url(#heat)"/>
  <path d="M260 26c2 4 5 6 5 10a5 5 0 1 1-10 0c0-3 2-6 5-10Z" fill="#fff09b"/>
</g>
</g>'''


def render(metrics):
    description = escape(". ".join(f"{label}: {value}" for value, label, _ in metrics))
    columns = []
    for x, (value, label, date) in zip((90, 260, 430), metrics):
        columns.append(
            f'{flame_ring(x)}\n{counter(value, x)}\n'
            f'<text class="label" x="{x}" y="151">{escape(label)}</text>\n'
            f'<text class="date" x="{x}" y="175">{escape(date)}</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="200" viewBox="0 0 520 200" role="img" aria-labelledby="title description">
<title id="title">GitHub Activity</title>
<desc id="description">{description}</desc>
<defs>
  <linearGradient id="heat" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop stop-color="#ffd748"/><stop offset=".55" stop-color="#ffa526"/><stop offset="1" stop-color="#f76821"/>
  </linearGradient>
</defs>
<style>
  text {{ font-family: "Segoe UI", Arial, sans-serif; text-anchor: middle; }}
  .number {{ fill: #2355c7; font-size: 29px; font-weight: 700; }}
  .label {{ fill: #1f2328; font-size: 15px; font-weight: 650; }}
  .date {{ fill: #59636e; font-size: 12px; }}
  .label,.date {{ animation: fade 540ms ease-out 850ms both; }}
  .frame {{ opacity: 0; animation: tick var(--length) steps(1,end) var(--start); }}
  .final {{ animation: fade 1ms linear 1000ms both; }}
  .ring {{ stroke-dasharray: 100; animation: circle 1120ms cubic-bezier(.25,.7,.2,1) both; }}
  .flame {{ transform-box: fill-box; transform-origin: bottom center; animation: ignite 420ms cubic-bezier(.2,.7,.3,1) 1120ms both; }}
  @keyframes tick {{ from {{ opacity: 1; }} to {{ opacity: 0; }} }}
  @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  @keyframes circle {{ from {{ stroke-dashoffset: 100; }} to {{ stroke-dashoffset: 0; }} }}
  @keyframes ignite {{ from {{ opacity: 0; transform: translateY(5px) scale(.74); }} to {{ opacity: 1; transform: translateY(0) scale(1); }} }}
  @media (prefers-color-scheme: dark) {{
    .number {{ fill: #9cb9ff; }} .label {{ fill: #e6edf3; }} .date {{ fill: #a4afbf; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .frame {{ display: none; }} .final,.label,.date,.ring,.flame {{ animation: none; }}
  }}
</style>
{chr(10).join(columns)}
</svg>
'''


if __name__ == "__main__":
    OUTPUT.write_text(render(fetch_activity()), encoding="utf-8", newline="\n")
