"""Review V03 using only Blender-evaluated survey arrays.

Shared lighting, depth colour scale and spatial extent are used for V02/V03.
Missing surface samples are filled only for numerical slope calculation and
masked out in every displayed image. The geology classes are measured from
the stored GEOLOGY_ZONE attribute, rather than inferred from the colour map.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

DEPS = Path(r'C:\Users\emira\AppData\Local\Temp\odysseyus-macro-plot-deps')
if DEPS.is_dir():
    sys.path.insert(0, str(DEPS))

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LightSource, LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator

ROOT = Path(__file__).resolve().parent
BG, INK, MUTED, HOLE = '#f3f6f6', '#173644', '#627680', '#0b2435'
TEAL, COPPER = '#007d8a', '#c87945'
COLORS = ['#dce8d4', '#83b6b1', '#4c748d', '#c78058']
ZONES = ['Sakin sediment', 'Secondary jeoloji', 'Güçlü makro jeoloji', 'Dramatik oluşumlar']
TARGETS = [(20, 30), (40, 50), (15, 25), (5, 10)]
OCEAN = LinearSegmentedColormap.from_list('bathymetry_v03',
    ['#e2e9d9', '#b0d1c1', '#74aea9', '#408293', '#23576f', '#143754'])
DEPTH_NORM = Normalize(50, 350)
ZONE_CMAP = ListedColormap(COLORS)
ZONE_CMAP.set_bad(HOLE)
ZONE_NORM = BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4)
DIFF_CMAP = LinearSegmentedColormap.from_list('signed_relief', ['#256a84', '#edf2ee', '#c57546'])
DIFF_CMAP.set_bad(HOLE)


def number(value, digits=1):
    return f'{float(value):,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def read_survey(path, secondary=False):
    with np.load(path, allow_pickle=False) as source:
        data = {key: np.array(source[key], copy=True) for key in source.files}
    required = ['x', 'y', 'z', 'TRANSITION_CANDIDATE']
    if secondary:
        required += ['primary_protection', 'secondary_delta_m', 'GEOLOGY_ZONE', 'secondary_density']
    for key in required:
        if key not in data:
            raise ValueError(f'{path.name}: missing {key}')
    for key in ['x', 'y']:
        if data[key].ndim != 1 or not np.isfinite(data[key]).all() or not (np.diff(data[key]) > 0).all():
            raise ValueError(f'{key}: expected increasing finite 1D coordinates')
    shape = (len(data['y']), len(data['x']))
    for key in required[2:]:
        if data[key].shape != shape or np.isinf(data[key]).any():
            raise ValueError(f'{key}: invalid shape/values')
    if not np.isfinite(data['z']).any():
        raise ValueError('No surface samples')
    if secondary:
        valid = np.isfinite(data['z'])
        if not np.isfinite(data['GEOLOGY_ZONE'][valid]).all():
            raise ValueError('GEOLOGY_ZONE missing on evaluated terrain')
        if not np.isin(np.round(data['GEOLOGY_ZONE'][valid]), [0, 1, 2, 3]).all():
            raise ValueError('GEOLOGY_ZONE must contain classes 0–3')
    return data


def fill_for_gradient(z):
    """Temporary numerical fill. The original z array is never modified."""
    filled = np.array(z, dtype=np.float64, copy=True)
    for _ in range(sum(z.shape)):
        missing = ~np.isfinite(filled)
        if not missing.any():
            return filled
        padded = np.pad(filled, 1, mode='edge')
        adjacent = np.stack([padded[:-2, 1:-1], padded[2:, 1:-1],
                             padded[1:-1, :-2], padded[1:-1, 2:]])
        count = np.sum(np.isfinite(adjacent), axis=0)
        eligible = missing & (count > 0)
        filled[eligible] = np.nansum(adjacent, axis=0)[eligible] / count[eligible]
    raise ValueError('Could not fill missing data for slope calculation')


def shared_shading(sources, exaggeration):
    """LightSource operates once on both surfaces for identical normalization."""
    normals = []
    for data in sources:
        filled = fill_for_gradient(data['z'])
        dzdy, dzdx = np.gradient(filled, data['y'], data['x'], edge_order=2)
        n = np.stack([-dzdx * exaggeration, -dzdy * exaggeration, np.ones_like(filled)], axis=-1)
        n /= np.sqrt(np.sum(n * n, axis=-1))[..., None]
        normals.append(n)
    joined = np.concatenate(normals, axis=0)
    shades = LightSource(azdeg=315, altdeg=35).shade_normals(joined, fraction=1)
    result = []
    row = 0
    for data in sources:
        h = data['z'].shape[0]
        shade = shades[row:row+h]
        depth_rgb = OCEAN(DEPTH_NORM(-data['z']))[..., :3]
        # A fixed soft illumination transfer keeps the bathymetry readable.
        lit = np.clip(depth_rgb * (.57 + .73 * shade[..., None]), 0, 1)
        lit[~np.isfinite(data['z'])] = matplotlib.colors.to_rgb(HOLE)
        gray = np.repeat((.19 + .76 * shade)[..., None], 3, axis=-1)
        gray[~np.isfinite(data['z'])] = matplotlib.colors.to_rgb(HOLE)
        result.append({'bathymetry': lit, 'gray': gray})
        row += h
    return result


def style_axis(ax):
    ax.set_facecolor(HOLE)
    ax.tick_params(colors=MUTED, labelsize=9, length=3)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)
    for spine in ax.spines.values():
        spine.set_color('#bdcdd1')
        spine.set_linewidth(.6)


def style_map(ax, data, limits=None):
    style_axis(ax)
    ax.set_aspect('equal')
    if limits is None:
        limits = [data['x'][0]/1000, data['x'][-1]/1000, data['y'][0]/1000, data['y'][-1]/1000]
    ax.set_xlim(*limits[:2])
    ax.set_ylim(*limits[2:])
    ax.xaxis.set_major_locator(MultipleLocator(2 if limits[1]-limits[0] > 4 else 1))
    ax.yaxis.set_major_locator(MultipleLocator(2 if limits[3]-limits[2] > 4 else 1))
    ax.set_xlabel('X (km) · batı → doğu', fontsize=10, labelpad=6)
    ax.set_ylabel('Y (km) · güney → kuzey', fontsize=10, labelpad=6)


def rgb_map(ax, data, rgb, limits=None):
    extent = [data['x'][0]/1000, data['x'][-1]/1000, data['y'][0]/1000, data['y'][-1]/1000]
    ax.imshow(rgb, extent=extent, origin='lower', interpolation='nearest', zorder=1)
    style_map(ax, data, limits)


def mouths(ax, data):
    missing = ~np.isfinite(data['z'])
    if missing.any():
        ax.contour(data['x']/1000, data['y']/1000, missing.astype(float), levels=[.5],
                   colors='#eec18b', linewidths=.8, zorder=3)


def protected_outline(ax, data, color='#143d50', width=.55):
    protect = data['primary_protection']
    if np.nanmin(protect) < .999 < np.nanmax(protect):
        ax.contour(data['x']/1000, data['y']/1000, protect, levels=[.999],
                   colors=color, linewidths=width, alpha=.8, zorder=3)


def horizontal_bar(fig, mappable, rect, label, ticks):
    bar = fig.colorbar(mappable, cax=fig.add_axes(rect), orientation='horizontal', ticks=ticks)
    bar.outline.set_visible(False)
    bar.ax.tick_params(colors=MUTED, labelsize=9, length=3)
    bar.set_label(label, fontsize=9, color=MUTED, labelpad=4)


def header(fig, title, subtitle, label='DEĞERLENDİRİLMİŞ\nBLENDER GEOMETRİSİ'):
    fig.text(.057, .961, title, fontsize=22, fontweight='bold', va='top')
    fig.text(.059, .923, subtitle, fontsize=10, color=MUTED, va='top')
    fig.text(.946, .958, label, fontsize=9, color=MUTED, ha='right', va='top', linespacing=1.6)


def save(fig, path, dpi):
    fig.savefig(path, dpi=dpi, facecolor=BG)
    plt.close(fig)
    print(f'SAVED {path.resolve()}', flush=True)


def metrics(data, before):
    if data['z'].shape != before['z'].shape or any(not np.allclose(data[k], before[k], atol=.001) for k in ['x', 'y']):
        raise ValueError('V02/V03 comparison requires matching X/Y coordinates and grid')
    finite = np.isfinite(data['z'])
    joint = finite & np.isfinite(before['z'])
    delta = np.where(joint, data['z'] - before['z'], np.nan)
    weights = np.ones_like(data['z'], dtype=np.float64)
    weights[[0, -1], :] *= .5
    weights[:, [0, -1]] *= .5
    weights *= np.median(np.diff(data['x'])) * np.median(np.diff(data['y'])) / 1e6
    area = float(np.sum(weights[finite]))
    zones = np.round(data['GEOLOGY_ZONE'])
    shares = [float(np.sum(weights[finite & (zones == i)]) / area * 100) for i in range(4)]
    protected = joint & (data['primary_protection'] >= .999)
    quiet = joint & (zones == 0)
    outer = joint & ((abs(data['x'])[None, :] >= 4000) | (abs(data['y'])[:, None] >= 4000))
    out = {
        'depth_min_m': float(np.nanmin(-data['z'])), 'depth_max_m': float(np.nanmax(-data['z'])),
        'before_depth_min_m': float(np.nanmin(-before['z'])), 'before_depth_max_m': float(np.nanmax(-before['z'])),
        'dx_m': float(np.median(np.diff(data['x']))), 'dy_m': float(np.median(np.diff(data['y']))),
        'surface_area_plan_km2': area, 'zone_percent': dict(zip(ZONES, shares)),
        'density_targets_met': all(lo <= val <= hi for (lo, hi), val in zip(TARGETS, shares)),
        'delta_z_min_m': float(np.nanmin(delta)), 'delta_z_max_m': float(np.nanmax(delta)),
        'delta_z_abs_p95_m': float(np.nanpercentile(abs(delta), 95)),
        'stored_delta_max_error_m': float(np.nanmax(abs(delta - data['secondary_delta_m']))),
        'primary_protected_samples': int(protected.sum()),
        'primary_protected_max_abs_change_m': float(np.max(abs(delta[protected]))) if protected.any() else None,
        'quiet_delta_rms_m': float(np.sqrt(np.mean(delta[quiet]**2))) if quiet.any() else None,
        'outer_delta_rms_m': float(np.sqrt(np.mean(delta[outer]**2))),
        'missing_surface_samples': int((~finite).sum()),
        'open_surface_footprints_unchanged': bool(np.array_equal(finite, np.isfinite(before['z']))),
        'transition_mask_max_abs_change': float(np.nanmax(abs(data['TRANSITION_CANDIDATE']-before['TRANSITION_CANDIDATE']))),
        'local_detail_selection': 'Fixed west rectangle X=[-5,-2]km, Y=[-1.5,1.5]km. Cross-section Y=0km.',
        'area_method': 'Plan-view regular grid trapezoidal sample weighting, finite terrain samples only.',
        'shading_method': 'One shared LightSource normalization; NaN samples filled only for slope arithmetic and masked from displayed images.'}
    return out, delta, shares


def overview(data, shade, args, measured, shares):
    fig = plt.figure(figsize=(18, 13.7))
    header(fig, 'ODYSSEYUS / İKİNCİL JEOLOJİ',
           f'AŞAMA 03    ·    10 × 10 km    ·    WORLD_SEED {args.seed}    ·    50–350 m derinlik sınırı')
    left = fig.add_axes([.060, .325, .410, .539])
    rgb_map(left, data, shade['bathymetry'])
    mouths(left, data)
    left.set_title('DENİZ TABANI / BATİMETRİ + RÖLYEF', loc='left', fontsize=12, fontweight='bold', pad=12)
    left.add_patch(Rectangle((-5, -1.5), 3, 3, fill=False, lw=1, edgecolor='#f0d09e', ls=(0, (4, 3))))
    right = fig.add_axes([.540, .325, .410, .539])
    classes = np.ma.masked_where(~np.isfinite(data['z']), data['GEOLOGY_ZONE'])
    right.pcolormesh(data['x']/1000, data['y']/1000, classes, shading='nearest',
                    cmap=ZONE_CMAP, norm=ZONE_NORM, rasterized=True)
    style_map(right, data)
    mouths(right, data)
    right.set_title('JEOLOJİ YOĞUNLUĞU / SAKLANAN ALAN', loc='left', fontsize=12, fontweight='bold', pad=12)
    horizontal_bar(fig, ScalarMappable(norm=DEPTH_NORM, cmap=OCEAN), [.060, .263, .410, .012],
                   'Derinlik (m) · 0 m = deniz yüzeyi', [50, 100, 150, 200, 250, 300, 350])
    fig.text(.060, .200, f"ÖLÇÜLEN DERİNLİK   {number(measured['depth_min_m'], 2)}–{number(measured['depth_max_m'], 2)} m",
             fontsize=13, fontweight='bold')
    fig.text(.060, .169, f"Grid {len(data['x'])} × {len(data['y'])}   ·   {number(measured['dx_m'])} m örnek aralığı",
             fontsize=10, color=MUTED)
    fig.text(.060, .139, f"Dış 1 km kuşakta eklenen rölyef RMS: {number(measured['outer_delta_rms_m'], 2)} m",
             fontsize=10, color=MUTED)
    fig.text(.060, .106, f'Gölgelemede rölyef {number(args.shade_exaggeration, 0)}× vurgulanır; renkler gerçek derinliktir.\n'
             'Kesik çerçeve, sabit batı inceleme alanıdır. Açık geçiş izleri koyu gösterilir.',
             fontsize=9, color=MUTED, linespacing=1.65)
    table_ax = fig.add_axes([.537, .075, .418, .215])
    table_ax.set_axis_off()
    table_ax.text(.02, .99, 'YATAY ALAN PAYLARI', fontsize=11, fontweight='bold', va='top')
    table_ax.text(.72, .99, 'Ölçülen', fontsize=9, color=MUTED, ha='right', va='top')
    table_ax.text(.98, .99, 'Hedef', fontsize=9, color=MUTED, ha='right', va='top')
    for i, (name, share, target) in enumerate(zip(ZONES, shares, TARGETS)):
        yy = .77 - .185*i
        table_ax.add_patch(Rectangle((.02, yy-.045), .03, .065, facecolor=COLORS[i], edgecolor='none'))
        table_ax.text(.075, yy, name, fontsize=10, va='center')
        table_ax.text(.72, yy, f'%{number(share, 1)}', fontsize=11, fontweight='bold', ha='right', va='center')
        table_ax.text(.98, yy, f'%{target[0]}–{target[1]}', fontsize=10, color=MUTED, ha='right', va='center')
    fig.text(.060, .041, 'Kaynak: Blender değerlendirilmiş Geometry Nodes yüzeyi ve GEOLOGY_ZONE özniteliği. Alan oranları açık ağızları dışarıda bırakır.',
             fontsize=9, color=MUTED)
    save(fig, args.output_dir/'Secondary_Geology_Overview.png', args.dpi)


def comparison(data, before, shades, args, measured, delta):
    fig = plt.figure(figsize=(19, 15))
    header(fig, 'AYNI DÜNYA / V02 → V03',
           'Aynı 10 × 10 km alan · Aynı 50–350 m renk ölçeği · Aynı ışık yönü ve gölgeleme hesabı')
    for i, (source, image, title) in enumerate([(before, shades[0], 'V02 / MAKRO İSKELET'),
                                               (data, shades[1], 'V03 / SECONDARY + TERTIARY')]):
        ax = fig.add_axes([.058+i*.477, .370, .410, .519])
        rgb_map(ax, source, image['bathymetry'])
        mouths(ax, source)
        ax.set_title(title, loc='left', fontsize=12, fontweight='bold', pad=11)
    horizontal_bar(fig, ScalarMappable(norm=DEPTH_NORM, cmap=OCEAN), [.36, .315, .38, .010],
                   'Ortak derinlik ölçeği (m)', [50, 100, 150, 200, 250, 300, 350])
    dax = fig.add_axes([.058, .064, .224, .284])
    lim = max(1., float(np.ceil(np.nanmax(abs(delta))/5)*5))
    mapped = dax.pcolormesh(data['x']/1000, data['y']/1000, np.ma.masked_invalid(delta),
                            cmap=DIFF_CMAP, vmin=-lim, vmax=lim, shading='nearest', rasterized=True)
    style_map(dax, data)
    protected_outline(dax, data)
    dax.set_title('EKLENEN DÜŞEY DEĞİŞİM / ΔZ', loc='left', fontsize=10, fontweight='bold', pad=10)
    cb = fig.colorbar(mapped, cax=fig.add_axes([.292, .095, .011, .209]), ticks=[-lim, 0, lim])
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=MUTED, labelsize=9)
    cb.set_label('ΔZ (m)', fontsize=9, color=MUTED)
    ax = fig.add_axes([.383, .142, .562, .128])
    fixed_col = int(np.argmin(abs(data['x'] + 4500)))
    style_axis(ax)
    ax.set_facecolor('#eaf0ed')
    ax.plot(before['y']/1000, before['z'][:, fixed_col], color=COPPER, lw=1.3, label='V02')
    ax.plot(data['y']/1000, data['z'][:, fixed_col], color=TEAL, lw=1, label='V03')
    ax.set_xlim(-5, 5)
    ax.set_ylim(-350, -50)
    ax.set_yticks([-350, -250, -150, -50])
    ax.grid(color='#cad7d8', lw=.5)
    ax.set_xlabel('Y (km) · güney → kuzey', fontsize=9)
    ax.set_ylabel('Z (m)', fontsize=9)
    ax.set_title(f"SABİT BATI KENARI KESİTİ   ·   X = {number(data['x'][fixed_col]/1000, 3)} km",
                 loc='left', fontsize=10, fontweight='bold', pad=12)
    ax.legend(loc='lower right', fontsize=9, frameon=False, ncol=2)
    delta_min, delta_max = measured['delta_z_min_m'], measured['delta_z_max_m']
    fig.text(.383, .093, f"Yüzey değişimi: {number(delta_min, 2)} / +{number(delta_max, 2)} m   ·   "
             f"%95 |ΔZ| ≤ {number(measured['delta_z_abs_p95_m'], 2)} m", fontsize=10, fontweight='bold')
    fig.text(.383, .061, 'Fark haritasında sıcak renkler yükselme, soğuk renkler alçalma gösterir.\n'
             'Koyu çizgi: primary_protection ≥ 0,999 sınırı. Kesit sabit konumludur.',
             fontsize=9, color=MUTED, linespacing=1.7)
    fig.text(.058, .020, f'Gölgeleme rölyefi {number(args.shade_exaggeration, 0)}× vurgular. Geometri değiştirilmez. '
             'Kesitte düşey ölçek görsel olarak abartılır. Harita boşlukları kapatılmaz.', fontsize=9, color=MUTED)
    save(fig, args.output_dir/'Before_After_v02_v03.png', args.dpi)


def western_detail(data, before, shades, args):
    fig = plt.figure(figsize=(17, 13))
    header(fig, 'BATI SEDİMENT ALANI / YAKINDAN',
           'Sabit örnekleme alanı · X: −5…−2 km / Y: −1,5…+1,5 km · 3 × 3 km')
    rect = [-5, -2, -1.5, 1.5]
    for i, (source, shade, title) in enumerate([(before, shades[0], 'V02 / ÖNCE'), (data, shades[1], 'V03 / SONRA')]):
        ax = fig.add_axes([.058+i*.475, .340, .410, .536])
        rgb_map(ax, source, shade['gray'], rect)
        ax.axhline(0, color='#e5b679', lw=.9, ls=(0, (5, 4)))
        ax.set_title(title, loc='left', fontsize=12, fontweight='bold', pad=11)
    ax = fig.add_axes([.077, .122, .851, .129])
    style_axis(ax)
    ax.set_facecolor('#edf2ee')
    row = int(np.argmin(abs(data['y'])))
    sel = (data['x'] >= -5000) & (data['x'] <= -2000)
    vals = np.concatenate([before['z'][row, sel], data['z'][row, sel]])
    lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
    pad = max(2, .15*(hi-lo))
    ax.plot(before['x'][sel]/1000, before['z'][row, sel], color=COPPER, lw=1.5, label='V02')
    ax.plot(data['x'][sel]/1000, data['z'][row, sel], color=TEAL, lw=1.2, label='V03')
    ax.set_xlim(-5, -2)
    ax.set_ylim(lo-pad, hi+pad)
    ax.set_xlabel('X (km)', fontsize=9)
    ax.set_ylabel('Z (m)', fontsize=9)
    ax.grid(color='#cedbdb', lw=.5)
    ax.legend(loc='lower right', ncol=2, fontsize=9, frameon=False)
    ax.set_title('AYNI KESİT / Y = 0 km   ·   Yerel düşey aralık gerçek Z değerleriyle gösterilir',
                 loc='left', fontsize=10, fontweight='bold', pad=12)
    fig.text(.058, .058, f'Gri rölyef: aynı ışık ve normalizasyon, {number(args.shade_exaggeration, 0)}× gölgeleme vurgusu. '
             'Kesitte yatay km / düşey m; görsel oran fiziksel oran değildir.', fontsize=9, color=MUTED)
    fig.text(.058, .033, 'Bölge, sonuçlara göre seçilmemiştir: 10 km dünyanın batı kenarında önceden belirlenen 3 × 3 km pencere kullanılır.',
             fontsize=9, color=MUTED)
    save(fig, args.output_dir/'Secondary_Western_Detail.png', args.dpi)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT/'survey.npz')
    parser.add_argument('--before', type=Path, default=ROOT.parent/'macro-seafloor-v02'/'survey.npz')
    parser.add_argument('--output-dir', type=Path, default=ROOT)
    parser.add_argument('--seed', type=int, default=849231)
    parser.add_argument('--dpi', type=int, default=150)
    parser.add_argument('--shade-exaggeration', type=float, default=3.)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    data, before = read_survey(args.data, True), read_survey(args.before)
    measured, delta, shares = metrics(data, before)
    measured.update({'source_npz': str(args.data.resolve()), 'before_npz': str(args.before.resolve()),
                     'shade_vertical_exaggeration': args.shade_exaggeration, 'world_seed': args.seed})
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10, 'text.color':INK,
                         'axes.titlecolor':INK, 'figure.facecolor':BG, 'savefig.facecolor':BG})
    shades = shared_shading([before, data], args.shade_exaggeration)
    overview(data, shades[1], args, measured, shares)
    comparison(data, before, shades, args, measured, delta)
    western_detail(data, before, shades, args)
    (args.output_dir/'secondary_plot_metrics.json').write_text(json.dumps(measured, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(measured, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
