#!/usr/bin/env python3
"""Indexe les rushes d'un produit : métadonnées, découpe en plans (détection de coupes),
une planche contact numérotée par rush. Écrit/complète <produit>/library.json.
Usage : python3 -I analyze.py <dossier_produit> [--scene 0.3] [--min 0.8]
Les rushes déjà indexés (même nom + même taille) sont sautés."""
import json, os, re, subprocess, sys, argparse

VID = ('.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi')
IMG = ('.jpg', '.jpeg', '.png', '.webp')

def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def probe(p):
    r = json.loads(sh(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', p]).stdout)
    v = next((s for s in r['streams'] if s['codec_type'] == 'video'), None)
    a = any(s['codec_type'] == 'audio' for s in r['streams'])
    w, h = int(v['width']), int(v['height'])
    rot = 0
    for sd in v.get('side_data_list', []) or []:
        if 'rotation' in sd: rot = abs(int(sd['rotation']))
    if rot in (90, 270): w, h = h, w
    dur = float(r['format'].get('duration') or v.get('duration') or 0)
    return dict(w=w, h=h, dur=round(dur, 3), audio=a)

def cuts(p, th):
    r = sh(['ffmpeg', '-hide_banner', '-i', p, '-vf', f"select='gt(scene,{th})',showinfo", '-an', '-f', 'null', '-'])
    return [float(m) for m in re.findall(r'pts_time:([0-9.]+)', r.stderr)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prod'); ap.add_argument('--scene', type=float, default=0.3); ap.add_argument('--min', type=float, default=0.8)
    a = ap.parse_args()
    P = os.path.abspath(a.prod); R = os.path.join(P, 'rushes'); L = os.path.join(P, 'library'); os.makedirs(L, exist_ok=True)
    libf = os.path.join(P, 'library.json')
    lib = json.load(open(libf)) if os.path.exists(libf) else {'rushes': {}}
    files = sorted(f for f in os.listdir(R) if f.lower().endswith(VID + IMG))
    n = len(lib['rushes'])
    for f in files:
        fp = os.path.join(R, f); size = os.path.getsize(fp)
        old = lib['rushes'].get(f)
        if old and old.get('size') == size: continue
        rid = old['id'] if old else f"R{n + 1:02d}"; n += 0 if old else 1
        if f.lower().endswith(IMG):
            m = probe(fp); m['dur'] = None
            shots = [dict(id=f"{rid}.1", start=0, end=None, desc='', tags=[], note='image fixe : zoom lent conseillé')]
            sh(['ffmpeg', '-y', '-v', 'error', '-i', fp, '-vf', 'scale=360:-2', '-frames:v', '1', os.path.join(L, f'{rid}.jpg')])
        else:
            m = probe(fp)
            cs = [0.0] + [c for c in cuts(fp, a.scene) if 0.3 < c < m['dur'] - 0.3] + [m['dur']]
            shots = []
            for i in range(len(cs) - 1):
                s, e = cs[i], cs[i + 1]
                if shots and e - s < a.min:  # trop court : fusionne avec le précédent
                    shots[-1]['end'] = round(e, 3); continue
                shots.append(dict(id=f"{rid}.{len(shots) + 1}", start=round(s, 3), end=round(e, 3), desc='', tags=[]))
            # planche : 3 vignettes par plan (début, milieu, fin), étiquetées
            tiles = []; idx = 0
            for s in shots:
                L_ = s['end'] - s['start']
                ts_ = (s['start'] + .15, (s['start'] + s['end']) / 2, max(s['start'], s['end'] - .2)) if L_ <= 7 else \
                      [s['start'] + .15 + k * (L_ - .35) / (min(int(L_ / 3), 24) - 1) for k in range(min(int(L_ / 3), 24))]
                for k, t in enumerate(ts_):
                    out = os.path.join(L, f".{rid}_{idx:03d}.jpg"); idx += 1
                    lab = f"{s['id']}  {t:.1f}s"
                    sh(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i', fp, '-frames:v', '1', '-vf',
                        f"scale=240:-2,pad=240:ih+34:0:34:black,drawtext=text='{lab}':fontcolor=white:fontsize=20:x=6:y=7", out])
                    tiles.append(out)
            cols = min(6, len(tiles)); rows = (len(tiles) + cols - 1) // cols
            sheet = os.path.join(L, f'{rid}.jpg')
            sh(['ffmpeg', '-y', '-v', 'error', '-pattern_type', 'glob', '-i', os.path.join(L, f'.{rid}_*.jpg'),
                '-vf', f'scale=240:-2,tile={cols}x{rows}:padding=4:color=white', '-frames:v', '1', sheet])
            for t in tiles: os.remove(t)
        lib['rushes'][f] = dict(id=rid, file=f, size=size, **m, sheet=f'library/{rid}.jpg', shots=shots, desc=old.get('desc', '') if old else '')
        print(f"{rid}  {f}  {m['w']}x{m['h']}  {str(m['dur']) + 's' if m['dur'] else 'image'}  son={'oui' if m['audio'] else 'non'}  {len(shots)} plan(s)  → library/{rid}.jpg")
    json.dump(lib, open(libf, 'w'), ensure_ascii=False, indent=1)
    todo = [s['id'] for r in lib['rushes'].values() for s in r['shots'] if not s['desc']]
    print(f"\n{len(lib['rushes'])} rush(es) indexé(s). Plans sans description : {len(todo)}" + (f" ({', '.join(todo[:12])}{'…' if len(todo) > 12 else ''})" if todo else ''))

if __name__ == '__main__':
    main()
