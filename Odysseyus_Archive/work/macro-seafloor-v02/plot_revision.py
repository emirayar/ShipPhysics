"""Create Turkish review maps from actual Blender-evaluated survey arrays.

No synthetic terrain, smoothing, or interpolation across open mouths is used.
Optional CLI: --data survey.npz --before ../macro-seafloor-v01/survey.npz
             --output-dir . --seed 849231 --section-y 0 --dpi 150
"""
from __future__ import annotations

import argparse
import json
from collections import deque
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
BG = '#f3f6f7'
INK = '#153445'
MUTED = '#5c7480'
GRID = '#d4e0e4'
TEAL = '#007a88'
COPPER = '#c76931'
HOLE = '#091c2c'
OCEAN = LinearSegmentedColormap.from_list('bathymetry_v02', [
    '#e3eeea', '#aecfc8', '#6baaa9', '#387f91', '#1a516f', '#0b2b4e'])
OCEAN.set_bad(HOLE)
CANDIDATE = LinearSegmentedColormap.from_list('transition_v02', [
    (0.00, '#102e43'), (0.30, '#17475b'), (0.55, '#528482'),
    (0.70, '#d2b278'), (0.85, '#e88845'), (1.00, '#f5d69a')])
CANDIDATE.set_bad(HOLE)
DEPTH_NORM = Normalize(50, 350)


def number(value, digits=1):
    return f'{float(value):,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def read_survey(path, require_mask=True):
    if not path.is_file():
        raise FileNotFoundError(f'Blender survey verisi bulunamadı: {path}')
    with np.load(path, allow_pickle=False) as archive:
        data = {name: np.array(archive[name], copy=True) for name in archive.files}
    required = ['x', 'y', 'z'] + (['TRANSITION_CANDIDATE'] if require_mask else [])
    for name in required:
        if name not in data:
            raise ValueError(f'{path.name}: {name} alanı yok.')
    x, y, z = data['x'], data['y'], data['z']
    for name in ('x', 'y'):
        a = data[name]
        if a.ndim != 1 or len(a) < 2 or not np.isfinite(a).all() or not (np.diff(a) > 0).all():
            raise ValueError(f'{name}: sonlu, kesin artan 1D koordinatlar gerekir.')
    if z.shape != (len(y), len(x)) or np.isinf(z).any() or not np.isfinite(z).any():
        raise ValueError(f'z: geçersiz şekil/değerler {z.shape}.')
    if require_mask:
        candidate = data['TRANSITION_CANDIDATE']
        if candidate.shape != z.shape or np.isinf(candidate).any():
            raise ValueError('TRANSITION_CANDIDATE z ile aynı şekilde olmalıdır.')
        finite = candidate[np.isfinite(candidate)]
        if not len(finite) or finite.min() < -1e-5 or finite.max() > 1.00001:
            raise ValueError('TRANSITION_CANDIDATE değerleri 0–1 aralığında olmalıdır.')
    return data


def components(binary, data):
    """Connected NaN footprints, in observed grid coordinates; no invented zones."""
    unseen = set(np.flatnonzero(binary).tolist())
    ny, nx = binary.shape
    out = []
    while unseen:
        first = unseen.pop()
        pending, group = deque([first]), [first]
        while pending:
            p = pending.popleft()
            row, col = divmod(p, nx)
            neighbors = []
            if row > 0:
                neighbors.append(p - nx)
            if row < ny - 1:
                neighbors.append(p + nx)
            if col > 0:
                neighbors.append(p - 1)
            if col < nx - 1:
                neighbors.append(p + 1)
            for q in neighbors:
                if q in unseen:
                    unseen.remove(q)
                    pending.append(q)
                    group.append(q)
        rows, cols = np.divmod(group, nx)
        # Border gaps are not automatically interpreted as transition mouths.
        if len(group) >= 3 and rows.min() > 0 and rows.max() < ny - 1 and cols.min() > 0 and cols.max() < nx - 1:
            out.append({'x_m': float(np.mean(data['x'][cols])),
                        'y_m': float(np.mean(data['y'][rows])),
                        'grid_samples': len(group)})
    return sorted(out, key=lambda g: (-g['y_m'], g['x_m']))


def style_axis(ax):
    ax.set_facecolor(HOLE)
    ax.tick_params(colors=MUTED, labelsize=9, length=3)
    for s in ax.spines.values():
        s.set_color('#bacbd2')
        s.set_linewidth(.65)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)


def style_map(ax, data):
    style_axis(ax)
    ax.set_aspect('equal')
    ax.set_xlim(data['x'][0] / 1000, data['x'][-1] / 1000)
    ax.set_ylim(data['y'][0] / 1000, data['y'][-1] / 1000)
    ax.xaxis.set_major_locator(MultipleLocator(2))
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.set_xlabel('X (km) · batı → doğu', fontsize=10, labelpad=7)
    ax.set_ylabel('Y (km) · güney → kuzey', fontsize=10, labelpad=7)
    ax.grid(color='white', alpha=.12, lw=.5)


def bathymetry(ax, data, labels=True):
    x, y, depth = data['x'] / 1000, data['y'] / 1000, -data['z']
    mapped = ax.pcolormesh(x, y, np.ma.masked_invalid(depth), shading='nearest',
                          cmap=OCEAN, norm=DEPTH_NORM, rasterized=True)
    finite = depth[np.isfinite(depth)]
    levels = [d for d in range(75, 350, 25) if finite.min() < d < finite.max()]
    if levels:
        ax.contour(x, y, depth, levels=levels, colors='#e1f4f3', linewidths=.35, alpha=.32)
    levels = [d for d in (100, 150, 200, 250, 300) if finite.min() < d < finite.max()]
    if levels and labels:
        lines = ax.contour(x, y, depth, levels=levels, colors='#d4eeee', linewidths=.5, alpha=.70)
        texts = ax.clabel(lines, fmt='%d', inline=True, fontsize=7, inline_spacing=5)
        for t in texts:
            t.set_bbox(dict(facecolor='#28586a', alpha=.78, edgecolor='none', pad=1.))
    style_map(ax, data)
    return mapped


def mark_mouths(ax, data, mouths):
    holes = ~np.isfinite(data['z'])
    if holes.any() and (~holes).any():
        ax.contour(data['x'] / 1000, data['y'] / 1000, holes.astype(float),
                   levels=[.5], colors='#f3c184', linewidths=1.0)
    for i, mouth in enumerate(mouths, 1):
        xy = (mouth['x_m'] / 1000, mouth['y_m'] / 1000)
        ax.annotate(f'G{i}', xy=xy, xytext=(13, 15), textcoords='offset points',
                    fontsize=9, fontweight='bold', color='#fce8c7',
                    bbox=dict(facecolor='#152e3d', edgecolor='#dfa969', linewidth=.7, pad=3),
                    arrowprops=dict(arrowstyle='-', color='#dfa969', lw=.8))


def colorbar(fig, mapped, rect, title, ticks, inverted=False):
    cax = fig.add_axes(rect)
    bar = fig.colorbar(mapped, cax=cax, ticks=ticks)
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=9, colors=MUTED, length=3)
    if inverted:
        bar.ax.invert_yaxis()
    bar.ax.set_title(title, fontsize=10, color=INK, pad=13, linespacing=1.5)


def header(fig, title, subtitle, right):
    fig.text(.055, .954, title, fontsize=22, fontweight='bold', va='top')
    fig.text(.056, .916, subtitle, fontsize=10, color=MUTED, va='top')
    fig.text(.95, .95, right, fontsize=9, color=MUTED, ha='right', va='top', linespacing=1.6)


def profile(ax, data, row, before=None, before_row=None):
    style_axis(ax)
    ax.set_facecolor('#e9f2f5')
    ax.axhspan(-50, 0, color='#cee6ed')
    ax.axhline(-50, color='#498799', lw=.8, ls=(0, (5, 3)))
    ax.axhline(0, color='#397d94', lw=1.)
    ax.fill_between(data['x'] / 1000, data['z'][row], -360, color='#d5dfdb')
    ax.plot(data['x'] / 1000, data['z'][row], color=TEAL, lw=1.5, label='V02 · güçlendirilmiş yüzey')
    if before is not None:
        ax.plot(before['x'] / 1000, before['z'][before_row], color=COPPER, lw=1.3,
                alpha=.95, label='V01 · önceki yüzey')
        ax.legend(loc='lower left', fontsize=9, frameon=True, facecolor='white', edgecolor='none')
    ax.set_xlim(data['x'][0] / 1000, data['x'][-1] / 1000)
    ax.set_ylim(-360, 10)
    ax.set_yticks([0, -50, -150, -250, -350])
    ax.xaxis.set_major_locator(MultipleLocator(2))
    ax.set_xlabel('X (km)', fontsize=9)
    ax.set_ylabel('Z (m)', fontsize=9)
    ax.grid(axis='x', color=GRID, lw=.6)
    ax.text(.99, .91, '0–50 m · gemi için ayrılmış su sütunu', transform=ax.transAxes,
            ha='right', va='center', color='#37748a', fontsize=8)


def save(fig, path, dpi):
    fig.savefig(path, dpi=dpi, facecolor=BG)
    plt.close(fig)
    print(f'SAVED {path.resolve()}', flush=True)


def create_bathymetry(data, mouths, row, args, metrics):
    fig = plt.figure(figsize=(15.5, 13))
    header(fig, 'ODYSSEYUS / ÜST KATMAN JEOLOJİSİ',
           f'AŞAMA 02     ·     10 × 10 km     ·     WORLD_SEED {args.seed}',
           'BLENDER YÜZEYİNDEN\nBATİMETRİ + KESİT')
    ax = fig.add_axes([.06, .31, .65, .56])
    mapped = bathymetry(ax, data)
    mark_mouths(ax, data, mouths)
    sy = data['y'][row] / 1000
    ax.axhline(sy, color='#ecae72', lw=1.1, ls=(0, (6, 4)))
    colorbar(fig, mapped, [.72, .365, .017, .405], 'Derinlik\n(m)', [50, 100, 150, 200, 250, 300, 350], True)
    side = fig.add_axes([.81, .345, .16, .485])
    side.set_axis_off()
    side.text(0, 1, 'ÖLÇÜLEN YÜZEY', fontweight='bold', fontsize=11, va='top')
    items = [('Derinlik aralığı', f"{number(metrics['surface_depth_min_m'])}–{number(metrics['surface_depth_max_m'])} m"),
             ('Toplam düşey fark', f"{number(metrics['surface_relief_m'])} m"),
             ('Yatay örnekleme', f"{number(metrics['dx_m'])} m"),
             ('Grid', f"{len(data['x'])} × {len(data['y'])}"),
             ('Açık ağız izi', f'{len(mouths)} bölge')]
    for i, (label, value) in enumerate(items):
        yy = .91 - i * .12
        side.text(0, yy, label, fontsize=9, color=MUTED, va='top')
        side.text(0, yy - .039, value, fontsize=13, fontweight='bold', va='top')
    side.text(0, .235, 'G1, G2…', fontsize=10, fontweight='bold', va='top', color=COPPER)
    side.text(0, .19, 'Yüzeyde açık bırakılmış\njeolojik giriş izleri.\n\nKoyu boşluklar yüzey\nölçümü içermez; taban\nderinliği gösterilmez.', fontsize=9, color=MUTED, va='top', linespacing=1.6)
    pax = fig.add_axes([.079, .112, .862, .135])
    profile(pax, data, row)
    pax.set_title(f'BATI → DOĞU KESİTİ   ·   Y = {number(data["y"][row] / 1000, 3)} km',
                  loc='left', fontsize=10, fontweight='bold', pad=12)
    fig.text(.06, .062, 'ÖLÇEK', fontsize=9, fontweight='bold')
    fig.text(.115, .062, 'Haritada X/Y ölçeği eşittir. Kesitte yatay km, düşey m kullanılır; yükseklik görsel olarak abartılır.', fontsize=9, color=MUTED)
    fig.text(.06, .035, 'Kaynak: Blender değerlendirilmiş Geometry Nodes yüzeyi. Kontur aralığı 25 m. 0 m = deniz yüzeyi.', fontsize=9, color=MUTED)
    save(fig, args.output_dir / 'Macro_Bathymetry_v02.png', args.dpi)


def create_candidate(data, mouths, args, metrics):
    fig = plt.figure(figsize=(15.5, 11.6))
    header(fig, 'TRANSITION_CANDIDATE', 'PROCEDURAL MASKE     ·     Gelecekteki Middle Rock Layer geçişleri için',
           f'WORLD_SEED {args.seed}\nDEĞER ARALIĞI 0–1')
    ax = fig.add_axes([.06, .115, .64, .725])
    mapped = ax.pcolormesh(data['x'] / 1000, data['y'] / 1000,
                          np.ma.masked_invalid(data['TRANSITION_CANDIDATE']),
                          shading='nearest', cmap=CANDIDATE, vmin=0, vmax=1, rasterized=True)
    depth = -data['z']
    ax.contour(data['x'] / 1000, data['y'] / 1000, depth, levels=[100, 200, 300],
               colors='#d7eceb', linewidths=.35, alpha=.18)
    style_map(ax, data)
    mark_mouths(ax, data, mouths)
    colorbar(fig, mapped, [.72, .275, .017, .44], 'Geçiş\nuygunluğu', [0, .25, .50, .65, .85, 1])
    side = fig.add_axes([.807, .14, .165, .675])
    side.set_axis_off()
    side.text(0, 1, 'SEYREK GEÇİŞ ADAYLARI', fontsize=10, fontweight='bold', va='top')
    side.text(0, .94, f"%{number(metrics['candidate_fraction_ge_065'] * 100, 2)}", fontsize=28, color=COPPER, fontweight='bold', va='top')
    side.text(0, .858, 'Ölçülen maskede ≥ 0,65\nolan örneklerin oranı.', fontsize=9, color=MUTED, va='top', linespacing=1.6)
    side.text(0, .748, 'MASKEYİ BESLEYEN ALANLAR', fontsize=9, fontweight='bold', va='top')
    side.text(0, .701, 'Derinlik\nEğim\nKanyon derinliği\nFay yoğunluğu\nJeolojik aktivite\nEğrilik\nAçık kaya yüzeyi\nYerel çöküntü',
              fontsize=10, color=MUTED, va='top', linespacing=1.9)
    side.text(0, .274, '0  ·  Uygun değil\n1  ·  Çok uygun', fontsize=10, va='top', linespacing=1.8)
    side.text(0, .17, 'Maske ayrı bir veri alanıdır.\nYüksek değer, otomatik\nmağara bağlantısı değildir.\n\nG1, G2… açık yüzey izleri.',
              fontsize=9, color=MUTED, va='top', linespacing=1.6)
    fig.text(.06, .052, 'Yalnızca jeolojik giriş altyapısı ve uygunluk alanı gösterilir. Detaylı mağara geometrisi bu aşamaya dahil değildir.', fontsize=9, color=MUTED)
    fig.text(.06, .031, 'Veri kaynağı: Blender yüzeyinde saklanan TRANSITION_CANDIDATE özniteliği. Harita yeniden tasarlanmamıştır.', fontsize=9, color=MUTED)
    save(fig, args.output_dir / 'Transition_Candidate_Map.png', args.dpi)


def create_comparison(data, before, row, args):
    fig = plt.figure(figsize=(17, 12))
    header(fig, 'MAKRO TOPOGRAFİ / V01 → V02',
           'Aynı 10 × 10 km alan · Aynı 50–350 m renk ölçeği · Ölçülmüş yüzeyler',
           'ÖNCE / SONRA\nBLENDER GEOMETRİSİ')
    b_row = int(np.argmin(abs(before['y'] - data['y'][row])))
    for i, (source, title, rr) in enumerate([(before, 'V01 / İLK DENİZ TABANI', b_row),
                                           (data, 'V02 / GÜÇLENDİRİLMİŞ JEOLOJİ', row)]):
        ax = fig.add_axes([.059 + i * .45, .355, .412, .525])
        mapped = bathymetry(ax, source, labels=False)
        ax.axhline(source['y'][rr] / 1000, color='#eeb373', lw=1, ls=(0, (6, 4)))
        ax.set_title(title, loc='left', fontsize=12, fontweight='bold', pad=12)
    colorbar(fig, mapped, [.965, .435, .010, .33], 'm', [50, 150, 250, 350], True)
    pax = fig.add_axes([.069, .123, .865, .157])
    profile(pax, data, row, before, b_row)
    y1 = number(before['y'][b_row] / 1000, 3)
    y2 = number(data['y'][row] / 1000, 3)
    # Blender float32 grid rounding can differ by a fraction of a millimetre.
    same_section = abs(float(before['y'][b_row]) - float(data['y'][row])) < .001
    title = f'BATI → DOĞU / AYNI KESİT   ·   Y = {y2} km' if same_section else f'BATI → DOĞU / EN YAKIN GRID KESİTLERİ   ·   V01 Y = {y1} km, V02 Y = {y2} km'
    pax.set_title(title, loc='left', fontsize=11, fontweight='bold', pad=12)
    fig.text(.06, .067, 'Karşılaştırma doğrudan iki sürümün değerlendirilmiş yüzeylerini kullanır. Boşluklar interpolasyon ile kapatılmaz.', fontsize=9, color=MUTED)
    fig.text(.06, .042, 'Haritalarda gerçek yatay oran korunur. Kesitteki düşey ölçek, kilometre ölçeğindeki rölyefi okumak için abartılır.', fontsize=9, color=MUTED)
    save(fig, args.output_dir / 'Before_After_v01_v02.png', args.dpi)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'survey.npz')
    parser.add_argument('--before', type=Path, default=ROOT.parent / 'macro-seafloor-v01' / 'survey.npz')
    parser.add_argument('--output-dir', type=Path, default=ROOT)
    parser.add_argument('--seed', type=int, default=849231)
    parser.add_argument('--section-y', type=float, default=None, help='X kesiti için Y metre; varsayılan en geniş yüzde 5–95 rölyefli satır.')
    parser.add_argument('--dpi', type=int, default=150)
    args = parser.parse_args()
    data = read_survey(args.data)
    before = read_survey(args.before, False)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'figure.facecolor': BG, 'savefig.facecolor': BG,
                         'text.color': INK, 'axes.titlecolor': INK})
    if args.section_y is None:
        spread = np.nanpercentile(data['z'], 95, axis=1) - np.nanpercentile(data['z'], 5, axis=1)
        spread[np.mean(np.isfinite(data['z']), axis=1) < .9] = -np.inf
        row = int(np.argmax(spread))
    else:
        row = int(np.argmin(abs(data['y'] - args.section_y)))
    mouths = components(~np.isfinite(data['z']), data)
    depth = -data['z']
    candidate = data['TRANSITION_CANDIDATE']
    finite_mask = np.isfinite(candidate)
    metrics = {'source_npz': str(args.data.resolve()), 'before_npz': str(args.before.resolve()),
               'surface_depth_min_m': float(np.nanmin(depth)),
               'surface_depth_max_m': float(np.nanmax(depth)),
               'surface_relief_m': float(np.nanmax(depth) - np.nanmin(depth)),
               'dx_m': float(np.median(np.diff(data['x']))),
               'dy_m': float(np.median(np.diff(data['y']))),
               'candidate_fraction_ge_065': float(np.mean(candidate[finite_mask] >= .65)),
               'candidate_fraction_ge_085': float(np.mean(candidate[finite_mask] >= .85)),
               'candidate_max': float(np.nanmax(candidate)),
               'section_y_m': float(data['y'][row]),
               'section_selection': 'widest row p05-p95 relief' if args.section_y is None else 'nearest row to requested Y',
               'open_surface_footprints': mouths,
               'note': 'Surface grid only. Open shafts are NaN; no collar/floor depth is inferred from these missing samples.'}
    create_bathymetry(data, mouths, row, args, metrics)
    create_candidate(data, mouths, args, metrics)
    create_comparison(data, before, row, args)
    output = args.output_dir / 'plot_metrics.json'
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(metrics, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
