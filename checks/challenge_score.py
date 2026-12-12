# SPDX-License-Identifier: GPL-2.0-or-later
"""Approximate silhouette IoU at fixed camera framing, using a hand-traced target."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

folder = Path(__file__).resolve().parents[1] / "out/challenge"
# Reference photo coordinates, including both mirrors and visible tires.
outline = [
    (35,442),(49,429),(46,411),(53,384),(63,368),(87,352),(114,340),
    (177,299),(239,260),(322,219),(378,205),(473,194),(590,189),
    (710,190),(792,198),(840,211),(914,279),(1006,365),(1007,346),
    (1018,329),(1036,326),(1048,338),(1044,356),(1021,371),
    (1062,379),(1180,386),(1289,400),(1370,425),(1434,476),(1489,528),
    (1497,553),(1490,631),(1501,647),(1499,662),(1466,676),(1446,712),
    (1400,736),(1364,776),(1326,790),(1250,793),(1174,778),(1001,781),
    (914,784),(835,774),(806,763),(783,808),(746,841),(690,854),
    (642,850),(605,828),(574,792),(555,752),(543,727),(369,679),
    (287,650),(268,675),(242,692),(170,686),(138,665),(112,620),
    (98,569),(92,514),(67,490),(54,456),(41,456)
]


def target():
    x = np.arange(1536) + .5
    y = np.arange(1024)[:, None] + .5
    inside = np.zeros((1024, 1536), dtype=bool)
    for (a, b), (c, d) in zip(outline, outline[1:]+outline[:1]):
        if b != d:
            inside ^= ((b > y) != (d > y)) & (x < (c-a)*(y-b)/(d-b)+a)
    return inside


if __name__ == "__main__":
    ref = target()
    report = {}
    for key in ("direct","normal"):
        alpha = np.asarray(Image.open(folder/key/"silhouette.png"))[:,:,3]
        mask = alpha > 127
        y, x = np.where(mask)
        report[key] = dict(
            outline_iou=round(int((mask & ref).sum()) / int((mask | ref).sum()), 5),
            projected_bounds=[int(x.min()), int(y.min()), int(x.max()), int(y.max())])
    print(report)
    (folder/"outline.json").write_text(json.dumps(report,indent=2))
