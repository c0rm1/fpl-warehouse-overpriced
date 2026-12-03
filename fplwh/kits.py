"""Home-shirt colours for the 2026-27 Premier League clubs, drawn as plain shirts (no crests or sponsors).
(body, trim, stripes) where stripes is a second colour for striped shirts, or None."""
import numpy as np
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path

KITS = {
    "ARS": ("#EF0107", "#FFFFFF", None), "AVL": ("#670E36", "#95BFE5", None), "BOU": ("#DA291C", "#000000", "#000000"),
    "BRE": ("#E30613", "#FFFFFF", "#FFFFFF"), "BHA": ("#0057B8", "#FFFFFF", "#FFFFFF"), "CHE": ("#034694", "#FFFFFF", None),
    "COV": ("#67B7E6", "#FFFFFF", None), "CRY": ("#1B458F", "#C4122E", "#C4122E"), "EVE": ("#003399", "#FFFFFF", None),
    "FUL": ("#FFFFFF", "#000000", None), "HUL": ("#F5A12D", "#000000", "#000000"), "IPS": ("#3A64A3", "#FFFFFF", None),
    "LEE": ("#FFFFFF", "#1D428A", None), "LIV": ("#C8102E", "#F6EB61", None), "MCI": ("#6CABDD", "#FFFFFF", None),
    "MUN": ("#DA291C", "#FBE122", None), "NEW": ("#FFFFFF", "#241F20", "#241F20"), "NFO": ("#DD0000", "#FFFFFF", None),
    "TOT": ("#FFFFFF", "#132257", None), "SUN": ("#EB172B", "#FFFFFF", "#FFFFFF"),
}
# a T-shirt outline on a unit box centred at (0, 0)
_SHIRT = np.array([(-.5, .5), (-.18, .5), (0, .38), (.18, .5), (.5, .5), (.78, .2), (.6, .02), (.42, .18), (.42, -.55),
                   (-.42, -.55), (-.42, .18), (-.6, .02), (-.78, .2), (-.5, .5)])


def shirt(ax, x, y, size, club, zorder=3, flip_y=False):
    """Draw a shirt centred on (x, y). flip_y=True for axes with an inverted y-axis, so the shirt still reads right way up."""
    body, trim, stripes = KITS.get(club, ("#8a97ab", "#e8edf5", None))
    sy = -1 if flip_y else 1
    pts = _SHIRT * size * np.array([1, sy]) + np.array([x, y])
    path = Path(pts, [Path.MOVETO] + [Path.LINETO] * (len(pts) - 2) + [Path.CLOSEPOLY])
    patch = PathPatch(path, facecolor=body, edgecolor=trim, lw=2, zorder=zorder); ax.add_patch(patch)
    if stripes:
        for k in np.linspace(-.3, .3, 4):
            r = Rectangle((x + k * size - .06 * size, y - sy * .55 * size), .12 * size, sy * 1.05 * size, color=stripes, zorder=zorder + .1)
            r.set_clip_path(patch); ax.add_patch(r)
    collar = PathPatch(Path(np.array([(-.18, .5), (0, .38), (.18, .5)]) * size * np.array([1, sy]) + np.array([x, y])), fill=False, edgecolor=trim, lw=2.5, zorder=zorder + .2)
    ax.add_patch(collar)
