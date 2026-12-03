"""Draw the four-model leaderboard radar as a resolution-independent SVG."""

from io import StringIO

from matplotlib import rc_context
from matplotlib.figure import Figure


BACKGROUND = "#101522"
FOREGROUND = "#edf0ff"
MUTED = "#aab5d1"
GRID = "#394359"
AXES = ((0, 1), (1, 0), (0, -1), (-1, 0))
AREA_LABELS = (
    (0, 111, "Activity & vitals", "center", "bottom"),
    (112, 0, "Nutrition", "left", "center"),
    (0, -111, "Sleep & recovery", "center", "top"),
    (-112, 0, "Cross-domain\n& app behavior", "right", "center"),
)


def outline(values):
    points = [(x * value, y * value) for (x, y), value in zip(AXES, values, strict=True)]
    points.append(points[0])
    return tuple(zip(*points, strict=True))


def render_radar(series):
    """Render (model, color, ordered area scores) triples on a shared 0–100 scale."""
    with rc_context({"font.family": "DejaVu Sans", "svg.hashsalt": "coachbench-leaderboard"}):
        figure = Figure(figsize=(7.2, 5.4), facecolor=BACKGROUND)
        plot = figure.add_axes((0.08, 0.18, 0.84, 0.68), facecolor=BACKGROUND)
        plot.set(xlim=(-155, 155), ylim=(-128, 127), aspect="equal")
        plot.set_axis_off()

        for tick in (25, 50, 75, 100):
            plot.plot(*outline([tick] * len(AXES)), color=GRID, linewidth=0.85, zorder=0)
        for x, y in AXES:
            plot.plot((0, x * 100), (0, y * 100), color=GRID, linewidth=0.7, zorder=0)
        for x, y, label, horizontal, vertical in AREA_LABELS:
            plot.text(x, y, label, ha=horizontal, va=vertical, color=FOREGROUND, fontsize=12, weight="medium")

        styles = (("solid", "o", 7), ((0, (4, 3)), "D", 4.7), ("solid", "s", 5), ((0, (3, 2)), "^", 5))
        handles = []
        for index, (name, color, values) in enumerate(series):
            dash, marker, size = styles[index]
            x, y = outline(values)
            plot.fill(x, y, color=color, alpha=0.04, linewidth=0, zorder=1)
            line, = plot.plot(
                x, y, color=color, linestyle=dash, linewidth=1.8, label=name, marker=marker,
                markevery=range(len(AXES)), markersize=size, markerfacecolor="none",
                markeredgecolor=color, markeredgewidth=1.25, zorder=2 + index,
            )
            handles.append(line)

        for tick in (25, 50, 75, 100):
            plot.text(7, tick, str(tick), va="center", color=MUTED, fontsize=8, zorder=6)

        title = "Scores by benchmark area"
        figure.text(0.5, 0.94, title, ha="center", va="center", color=FOREGROUND, fontsize=17, weight="semibold")
        figure.text(0.5, 0.89, "0–100 score · 250 turns per area", ha="center", color=MUTED, fontsize=10)
        figure.legend(handles=handles[::2] + handles[1::2], loc="lower center", bbox_to_anchor=(0.5, 0.05),
                      ncols=2, frameon=False, labelcolor=FOREGROUND, fontsize=12,
                      handlelength=2.4, labelspacing=0.85, columnspacing=2.1)

        output = StringIO()
        figure.savefig(output, format="svg", metadata={"Title": title, "Date": None})
        return "\n".join(line.rstrip() for line in output.getvalue().splitlines()) + "\n"
