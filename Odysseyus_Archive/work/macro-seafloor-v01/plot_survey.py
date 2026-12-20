"""Plot Blender-evaluated survey.npz; no reconstruction or synthetic terrain.

Run with Python after survey.npz has been exported. Optional arguments:
  --data survey.npz --output Macro_Bathymetry.png --seed 849231
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

DEPS = Path(r'C:\Users\emira\AppData\Local\Temp\odysseyus-macro-plot-deps')
if DEPS.is_dir():
    sys.path.insert(0, str(DEPS))

import numpy as np
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import MultipleLocator


ROOT = Path(__file__).resolve().parent
INK = '#173044'
MUTED = '#5c7380'
GRID = '#dce5e8'
ORANGE = '#cd6028'
TEAL = '#008c8c'
BG = '#f7fafb'


def tr_number(value: float, decimals: int = 1) -> str:
    return f'{value:,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def read_survey(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f'Blender survey verisi henüz yok: {path}')
    with np.load(path, allow_pickle=False) as archive:
        required = ('x', 'y', 'z', 'bedrock', 'sediment_plain', 'canyon', 'trench')
        missing = [name for name in required if name not in archive]
        if missing:
            raise ValueError(f'Survey alanları eksik: {missing}')
        result = {key: np.array(archive[key], dtype=np.float64, copy=True) for key in required}
    x, y, z = result['x'], result['y'], result['z']
    if x.ndim != 1 or y.ndim != 1 or len(x) < 2 or len(y) < 2:
        raise ValueError('x ve y en az iki elemanlı 1D koordinatlar olmalıdır.')
    if not np.all(np.diff(x) > 0) or not np.all(np.diff(y) > 0):
        raise ValueError('x ve y kesin artan sırada olmalıdır.')
    shape = (len(y), len(x))
    for key, values in result.items():
        if not np.all(np.isfinite(values)):
            raise ValueError(f'{key}: sonlu olmayan veri var.')
        if key not in ('x', 'y') and values.shape != shape:
            raise ValueError(f'{key}: {shape} bekleniyordu; bulunan {values.shape}.')
    return result


def style_axis(ax):
    ax.set_facecolor('white')
    ax.tick_params(colors=MUTED, labelsize=9, length=3, width=.6)
    for spine in ax.spines.values():
        spine.set_edgecolor('#c5d2d8')
        spine.set_linewidth(.8)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)


def draw_profile(fig, rect, coordinates, heights, title, color, axis_name):
    ax = fig.add_axes(rect)
    style_axis(ax)
    ax.axhspan(-50, 0, color='#d9edf3', alpha=.9, zorder=0)
    ax.axhline(0, color='#3a879b', lw=1., zorder=2)
    ax.axhline(-50, color='#599aab', lw=.8, ls=(0, (4, 3)), zorder=2)
    ax.fill_between(coordinates / 1000., heights, -365, color='#dde4e3', zorder=1)
    ax.plot(coordinates / 1000., heights, color=color, lw=1.5, zorder=3)
    ax.set_xlim(coordinates[0] / 1000., coordinates[-1] / 1000.)
    ax.set_ylim(-365, 15)
    ax.set_yticks([-350, -250, -150, -50, 0])
    ax.xaxis.set_major_locator(MultipleLocator(2))
    ax.grid(axis='x', color=GRID, lw=.55, zorder=0)
    ax.set_xlabel(f'{axis_name} (km)', fontsize=9, labelpad=4)
    ax.set_ylabel('Z (m)', fontsize=9, labelpad=6)
    ax.set_title(title, loc='left', color=INK, fontsize=10, fontweight='bold', pad=11)
    ax.text(.99, .895, '0–50 m · ayrılmış su sütunu', color='#40798a',
            ha='right', va='center', fontsize=8, transform=ax.transAxes,
            bbox=dict(facecolor='#d9edf3', edgecolor='none', pad=1.5))
    return ax


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'survey.npz')
    parser.add_argument('--output', type=Path, default=ROOT / 'Macro_Bathymetry.png')
    parser.add_argument('--seed', type=int, default=849231)
    args = parser.parse_args()
    data = read_survey(args.data)
    x, y, z = data['x'], data['y'], data['z']
    depth = -z
    xkm, ykm = x / 1000., y / 1000.
    ix, iy = int(np.argmin(abs(x))), int(np.argmin(abs(y)))
    dx, dy = float(np.median(np.diff(x))), float(np.median(np.diff(y)))
    shallow, deep = float(depth.min()), float(depth.max())

    plt.rcParams.update({
        'font.family': 'DejaVu Sans',
        'font.size': 10,
        'axes.unicode_minus': True,
        'savefig.facecolor': BG,
        'figure.facecolor': BG,
        'text.color': INK,
    })
    fig = plt.figure(figsize=(17, 14), dpi=100)
    fig.text(.064, .965, 'ODYSSEYUS / MAKRO DENİZ TABANI',
             fontsize=23, fontweight='bold', ha='left', va='top')
    fig.text(.065, .932, f'AŞAMA 01     ·     10 × 10 km     ·     WORLD_SEED {args.seed}',
             fontsize=11, color=MUTED, ha='left', va='top')
    fig.text(.959, .951, 'BLENDER VERİSİNDEN\nBATİMETRİ + KESİTLER',
             ha='right', va='center', fontsize=9, color=MUTED, linespacing=1.5)

    # Equal horizontal axes preserve the actual top-down shape and distance.
    ax = fig.add_axes([.062, .299, .663, .606])
    style_axis(ax)
    ocean = LinearSegmentedColormap.from_list('macro_bathymetry', [
        (0., '#e3edf0'), (.20, '#a8d3db'), (.43, '#62acbd'),
        (.67, '#327897'), (.85, '#184c70'), (1., '#102d4f'),
    ])
    norm = Normalize(vmin=55., vmax=345., clip=False)
    ocean.set_under('#f8f4d9')
    ocean.set_over('#140f30')
    mapped = ax.pcolormesh(xkm, ykm, depth, shading='nearest', cmap=ocean,
                          norm=norm, rasterized=True, zorder=0)
    minor_levels = np.arange(75., 350., 25.)
    major_levels = np.arange(100., 350., 50.)
    minor_levels = [v for v in minor_levels if shallow < v < deep and v not in major_levels]
    major_levels = [v for v in major_levels if shallow < v < deep]
    if minor_levels:
        ax.contour(xkm, ykm, depth, levels=minor_levels,
                   colors='#f6fbfc', linewidths=.35, alpha=.30, zorder=1)
    if major_levels:
        contour = ax.contour(xkm, ykm, depth, levels=major_levels,
                             colors='#ecf7fa', linewidths=.65, alpha=.75, zorder=2)
        labels = ax.clabel(contour, fmt=lambda value: f'{value:.0f} m',
                           inline=True, fontsize=8, colors='#f5fbfc', inline_spacing=6)
        for label in labels:
            label.set_bbox(dict(facecolor='#1d5067', alpha=.72, edgecolor='none', pad=1.4))
    ax.axhline(ykm[iy], color=ORANGE, lw=1.2, ls=(0, (6, 4)), zorder=4)
    ax.axvline(xkm[ix], color=TEAL, lw=1.2, ls=(0, (6, 4)), zorder=4)
    for label, lx, ly, color in [
        ('A', xkm[0] + .13, ykm[iy] + .12, ORANGE),
        ('A′', xkm[-1] - .30, ykm[iy] + .12, ORANGE),
        ('B', xkm[ix] + .10, ykm[0] + .15, TEAL),
        ('B′', xkm[ix] + .10, ykm[-1] - .30, TEAL),
    ]:
        ax.text(lx, ly, label, color=color, fontsize=10, fontweight='bold', zorder=5,
                bbox=dict(facecolor='white', alpha=.9, edgecolor='none', pad=2.))
    ax.set_aspect('equal', adjustable='box')
    ax.set_xlim(xkm[0], xkm[-1])
    ax.set_ylim(ykm[0], ykm[-1])
    ax.xaxis.set_major_locator(MultipleLocator(1))
    ax.yaxis.set_major_locator(MultipleLocator(1))
    ax.set_xlabel('X (km) · batı → doğu', fontsize=10, labelpad=8)
    ax.set_ylabel('Y (km) · güney → kuzey', fontsize=10, labelpad=8)
    ax.grid(color='white', linewidth=.4, alpha=.17)

    cax = fig.add_axes([.720, .385, .015, .432])
    extension = 'both' if shallow < 55 and deep > 345 else 'min' if shallow < 55 else 'max' if deep > 345 else 'neither'
    cbar = fig.colorbar(mapped, cax=cax, extend=extension,
                        ticks=[55, 100, 150, 200, 250, 300, 345])
    cbar.ax.invert_yaxis()
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(labelsize=9, length=3, color=MUTED, labelcolor=MUTED)
    cbar.ax.set_title('Derinlik\n(m)', color=INK, fontsize=10, pad=15, linespacing=1.5)

    side = fig.add_axes([.799, .342, .163, .51])
    side.set_axis_off()
    side.text(0, 1., 'ÖLÇÜLEN ARAZİ', fontsize=11, fontweight='bold', va='top')
    metrics = [
        ('En sığ nokta', f'{tr_number(shallow)} m'),
        ('En derin nokta', f'{tr_number(deep)} m'),
        ('Düşey fark', f'{tr_number(deep - shallow)} m'),
        ('Yatay örnekleme', f'{tr_number(dx)} × {tr_number(dy)} m'),
        ('Örnek noktası', f'{len(x)} × {len(y)}'),
    ]
    sy = .92
    for label, value in metrics:
        side.text(0, sy, label, color=MUTED, fontsize=9, va='top')
        side.text(0, sy - .037, value, color=INK, fontsize=14, fontweight='bold', va='top')
        sy -= .117
    side.text(0, .30, 'KESİT İZLERİ', fontsize=10, fontweight='bold', va='top')
    side.text(0, .248, 'A–A′  ·  Batı → doğu', color=ORANGE, fontsize=10, va='top')
    side.text(0, .204, 'B–B′  ·  Güney → kuzey', color=TEAL, fontsize=10, va='top')
    side.text(0, .125, 'Derinlik eğrileri: 25 m\nEtiketli eğriler: 50 m\n\nKaynak: değerlendirilmiş\nGeometry Nodes yüzeyi',
              color=MUTED, fontsize=9, linespacing=1.65, va='top')

    draw_profile(fig, [.074, .096, .406, .143], x, z[iy, :],
                 f'A–A′ / BATI → DOĞU   ·   Y = {tr_number(y[iy] / 1000., 3)} km', ORANGE, 'X')
    draw_profile(fig, [.556, .096, .406, .143], y, z[:, ix],
                 f'B–B′ / GÜNEY → KUZEY   ·   X = {tr_number(x[ix] / 1000., 3)} km', TEAL, 'Y')

    fig.text(.065, .047, 'KESİT ÖLÇEĞİ', fontsize=9, fontweight='bold', va='top')
    fig.text(.160, .047,
             'Yatay eksen km, düşey eksen m: kesitlerde yükseklik görsel olarak abartılır. '
             'Haritanın X/Y ölçeği eşittir.', color=MUTED, fontsize=9, va='top')
    fig.text(.065, .025,
             '0 m = deniz yüzeyi. İlk 50 m gemi için ayrılmıştır. '
             'Renkler ve konturlar doğrudan Blender örneklerinden hesaplanmıştır.',
             color=MUTED, fontsize=9, va='top')

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=100, facecolor=BG)
    plt.close(fig)
    print(f'BATHYMETRY_SAVED {args.output.resolve()}', flush=True)
    print(f'SURVEY depth_min_m={shallow:.6f} depth_max_m={deep:.6f} '
          f'grid={len(x)}x{len(y)} dx_m={dx:.6f} dy_m={dy:.6f}', flush=True)


if __name__ == '__main__':
    main()
