"""Draw the contribution snake from the same GitHub calendar as the cards."""

from datetime import timedelta

WEEKS = 53
STEP_MS = 105
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
THEMES = {
    # Gradient, empty cell through highest activity, snake head and tail.
    "dark": (("#131730", "#392865"), ("#39395b", "#307f84", "#27b491", "#4cdea2", "#99ffbc"),
             ("#ffbf6b", "#ff9460", "#ff785e", "#f16979", "#df6295", "#c264ad")),
    "light": (("#f7f5ff", "#ebe6ff"), ("#dcd7f0", "#80d9b7", "#3bb995", "#158670", "#005942"),
              ("#ffaf55", "#ff8559", "#f16365", "#dc547f", "#af4f99", "#87489e")),
}


def calendar_cells(levels, today):
    """Align columns to Sundays. Leave future dates in this week blank."""
    start = today - timedelta(weeks=WEEKS - 1, days=(today.weekday() + 1) % 7)
    for i in range((today - start).days + 1):
        day = start + timedelta(days=i)
        yield divmod(i, 7), LEVELS.index(levels.get(day, "NONE"))


def route(active):
    """Cross each active week once, then return in a clear lane above the grid."""
    points = [(-1, 0)]
    row = 0
    for x in sorted({x for x, _ in active}):
        points.append((x, row))
        row = 6 - row
        points.append((x, row))
    points.extend([(WEEKS, row), (WEEKS, -1), (-1, -1)])

    # Expand corners to unit steps so bites and body segments share one clock.
    path = []
    for (x, y), (a, b) in zip(points, points[1:] + points[:1]):
        length = abs(a - x) + abs(b - y)
        for i in range(length):
            path.append((x + i * (a - x) // length, y + i * (b - y) // length))
    return path


def center(x, y):
    return 32 + 16 * x, 38 + 16 * y


def snake_svg(levels, today, theme):
    background, cells, scales = THEMES[theme]
    grid = dict(calendar_cells(levels, today))
    active = {pos for pos, level in grid.items() if level}
    path = route(active)
    step = {pos: i for i, pos in enumerate(path)}
    # Start near the first contribution, even for a newly created account.
    start = max(0, min((step[pos] for pos in active), default=0) - 12)

    def percent(i):
        return f"{100 * i / len(path):.3f}%"

    def motion(name, offset=0):
        delay = -((start - offset) % len(path)) * STEP_MS
        return f"animation:{name} {len(path) * STEP_MS}ms {delay}ms linear infinite"

    css = ["@keyframes travel{"]
    for i, pos in enumerate(path + path[:1]):
        x, y = center(*pos)
        css.append(f"{percent(i)}{{transform:translate({x}px,{y}px)}}")
    css.append("}")
    tiles = []
    for (col, row), level in grid.items():
        x, y = center(col, row)
        style = ""
        if level:
            # The head eats a tile on the outward pass. Restore it behind
            # the snake as it passes above that column on the way home.
            eat = step[col, row]
            restore = step[col, -1]
            name = f"day{eat}"
            css.append(
                f"@keyframes {name}{{0%,{percent(eat - 0.5)},"
                f"{percent(restore + 1)},100%{{fill:{cells[level]}}}"
                f"{percent(eat)},{percent(restore)}{{fill:{cells[0]}}}}}"
            )
            style = f' style="{motion(name)}"'
        tiles.append(
            f'<rect x="{x-6}" y="{y-6}" rx="3" width="12" height="12" fill="{cells[level]}"{style}/>'
        )

    body = []
    for i in reversed(range(len(scales))):
        radius = 8 - i * 0.65
        x, y = center(*path[(start - i) % len(path)])
        shape = (f'<rect x="{-radius:.2f}" y="{-radius:.2f}" width="{2*radius:.1f}" height="{2*radius:.1f}" '
                 f'rx="{radius * 0.65:.1f}" fill="{scales[i]}" stroke="#382447" stroke-width="1"/>')
        if i == 0:
            shape += ('<path d="M-4 -2v2M4 -2v2M-1 3h2" stroke="#291935" '
                      'stroke-width="2" stroke-linecap="round"/>')
        body.append(f'<g transform="translate({x} {y})" style="{motion("travel", i)}">{shape}</g>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="896" height="164" viewBox="0 0 896 164" role="img">
<title>Contribution snake through {today.isoformat()}</title>
<defs><linearGradient id="sky" x2="1" y2="1">
<stop stop-color="{background[0]}"/><stop offset="1" stop-color="{background[1]}"/>
</linearGradient></defs>
<style>
{''.join(css)}
@media (prefers-reduced-motion: reduce) {{g,rect {{animation:none!important}}}}
</style>
<rect width="896" height="164" fill="url(#sky)" rx="14"/>
{''.join(tiles)}
{''.join(body)}
</svg>
"""
