#!/usr/bin/env python3
"""Vérifie, affiche et rend le plan de montage d'une version.
  python3 -I render.py check  <dossier_version>   # contrôle le plan.json
  python3 -I render.py table  <dossier_version>   # découpage plan par plan (markdown) à montrer
  python3 -I render.py render <dossier_version>   # rendu final → pub.mp4 + pub.srt (+ stills/)
La version vit dans <produit>/versions/vN/ ; la bibliothèque des rushes dans <produit>/library.json."""
import json, math, os, re, shutil, subprocess, sys, wave

HERE = os.path.dirname(os.path.abspath(__file__))
DEF = dict(w=1080, h=1920, fps=30)

def sh(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, text=True, **k)
    if r.returncode: sys.exit('ÉCHEC : ' + ' '.join(map(str, cmd))[:300] + '\n' + r.stderr[-1500:])
    return r

def load(V):
    P = os.path.dirname(os.path.dirname(V))
    lib = json.load(open(os.path.join(P, 'library.json')))
    plan = json.load(open(os.path.join(V, 'plan.json')))
    words = json.load(open(os.path.join(V, 'words.json')))
    shots = {s['id']: dict(s, file=os.path.join(P, 'rushes', r['file']), rush=r) for r in lib['rushes'].values() for s in r['shots']}
    return P, lib, plan, words, shots

def check(V, quiet=False):
    P, lib, plan, words, shots = load(V)
    err, warn = [], []
    seq = plan['shots']; dur = words['dur']
    if abs(seq[0]['from']) > 0.01: err.append('le premier plan doit commencer à 0')
    for i, s in enumerate(seq):
        if s['shot'] not in shots: err.append(f"plan {i+1} : {s['shot']} inconnu"); continue
        d = s['to'] - s['from']
        if d < 0.4: err.append(f"plan {i+1} : trop court ({d:.2f}s)")
        if i and abs(seq[i-1]['to'] - s['from']) > 0.01: err.append(f"plan {i+1} : trou/chevauchement avec le plan {i}")
        sh_ = shots[s['shot']]
        if sh_['end'] is not None:
            a = s.get('in', sh_['start']); d = d * float((s.get('fx') or {}).get('speed', 1) or 1)  # durée lue dans le rush
            if a + d > sh_['rush']['dur'] + 0.01: err.append(f"plan {i+1} : {s['shot']} trop court ({a:.2f}+{d:.2f} > {sh_['rush']['dur']}s)")
            elif a + d > sh_['end'] + 0.05: warn.append(f"plan {i+1} : déborde sur le plan suivant du rush ({s['shot']} finit à {sh_['end']}s)")
        if i and seq[i-1]['shot'] == s['shot'] and abs(seq[i-1].get('in', 0) + seq[i-1]['to'] - seq[i-1]['from'] - s.get('in', 0)) > .05:
            warn.append(f"plan {i+1} : même plan que le précédent (saut visible)")
    if abs(seq[-1]['to'] - dur) > 0.05: err.append(f"le dernier plan doit finir à la fin de la voix ({dur}s), il finit à {seq[-1]['to']}s")
    if not quiet:
        for e in err: print('ERREUR  ' + e)
        for w in warn: print('alerte  ' + w)
        print('Plan OK' if not err else f'{len(err)} erreur(s)')
    return not err

def table(V):
    P, lib, plan, words, shots = load(V)
    W = words['words']
    def said(a, b):
        return ' '.join(w['w'] for w in W if w['t'] >= a - 0.05 and w['t'] < b - 0.05)
    print('| # | Temps | Plan (rush) | À l\'écran | Voix |\n|---|---|---|---|---|')
    for i, s in enumerate(plan['shots'], 1):
        sh_ = shots.get(s['shot'], {})
        mv = {'zoom_in': ', zoom avant', 'zoom_out': ', zoom arrière'}.get(s.get('move'), '')
        print(f"| {i} | {s['from']:.1f} → {s['to']:.1f} s | {s['shot']} ({sh_.get('rush', {}).get('file', '?')}) | {s.get('why') or sh_.get('desc', '')}{mv} | « {said(s['from'], s['to'])} » |")
    if plan.get('end_card'):
        ec = plan['end_card']; t = words['dur']
        print(f"| {len(plan['shots'])+1} | {t:.1f} → {t+ec.get('dur',1):.1f} s | {ec['shot']} | plan de fin (produit) | (musique) |")
    tot = words['dur'] + (plan.get('end_card') or {}).get('dur', 0)
    cta = plan.get('cta')
    print(f"\nDurée totale : {tot:.1f} s · format {plan.get('format', DEF)['w']}×{plan.get('format', DEF)['h']}")
    if cta: print(f"CTA « {cta['text']} » à partir de {cta['from']:.1f} s")
    if plan.get('top_text'): print(f"Texte en haut : « {plan['top_text']} »")

# ---------- rendu ----------
def chunks(words, nmax):
    W = words['words']; out = []; cur = []
    for i, w in enumerate(W):
        cur.append(w)
        if len(cur) >= nmax or re.search(r'[.,;:!?…]$', w['w']): out.append(cur); cur = []
    if cur: out.append(cur)
    for k, c in enumerate(out):
        nxt = out[k+1][0]['t'] if k + 1 < len(out) else None
        end = c[-1]['e'] + .35
        c_end = min(nxt, end + .6) if nxt is not None else end
        if nxt is not None and nxt - c[-1]['e'] < .6: c_end = nxt
        for w in c: w['_end'] = round(min(c_end, words['dur']), 3)
    return out

def pad(path, T):
    import numpy as np
    sr = 48000; t = np.arange(int(sr * T)) / sr
    ch = [[220, 261.63, 329.63], [174.61, 220, 261.63], [130.81, 196, 261.63, 329.63], [196, 246.94, 293.66]]
    L = 5.75; out = np.zeros_like(t)
    for i in range(int(T / L) + 1):
        s = i * L; f = ch[i % 4]
        env = np.clip((t - s + 1.5) / 1.5, 0, 1) * np.clip((s + L + 1.5 - t) / 1.5, 0, 1); m = env > 0
        for k, fr in enumerate(f):
            ph = 2 * np.pi * fr * t[m]
            out[m] += env[m] * (np.sin(ph) + .3 * np.sin(2 * ph) + .12 * np.sin(3 * ph)) * (1 + .15 * np.sin(2 * np.pi * .2 * t[m] + k))
        out[m] += env[m] * .6 * np.sin(np.pi * f[0] * t[m])
    out *= np.clip(t / 2, 0, 1) * np.clip((T - t) / 2.5, 0, 1); out /= np.abs(out).max() * 1.2
    st = np.stack([out, np.roll(out, 240)], 1)
    w = wave.open(path + '.raw.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((st * 32767).astype('<i2').tobytes()); w.close()
    sh(['ffmpeg', '-y', '-v', 'error', '-i', path + '.raw.wav', '-af', 'lowpass=f=1800,aecho=0.8:0.6:120|260:0.3|0.2,loudnorm=I=-20:TP=-9', '-ar', '48000', path])
    os.remove(path + '.raw.wav')

def src_size(p):
    r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', p], capture_output=True, text=True).stdout)['streams'][0]
    return r['width'], r['height']

def seg(src, out, a, d, F, move=None, image=False, fit=None, rotate=0, mask=None, grade=None, fx=None):
    W, H, fps = F['w'], F['h'], F['fps']
    nf = max(int(round(d * fps)), 1)
    zoom = {'zoom_in': f"1+0.08*on/{nf}", 'zoom_out': f"1.08-0.08*on/{nf}"}.get(move)
    if image and not zoom: zoom = f"1+0.06*on/{nf}"
    def frame(w, h, mode):  # mode 'cover' remplit l'écran, 'fit' tient entier dedans
        if zoom:
            return (f"scale={2*w}:{2*h}:force_original_aspect_ratio={'increase' if mode == 'cover' else 'decrease'}" + (f",crop={2*w}:{2*h}" if mode == 'cover' else '') +
                    f",zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:fps={fps}:s=" + ('{W}x{H}' if mode == 'cover' else 'FIT'))
        return f"scale={w}:{h}:force_original_aspect_ratio={'increase' if mode == 'cover' else 'decrease'}" + (f",crop={w}:{h}" if mode == 'cover' else '')
    if fit == 'blur':
        fg = f"scale={W}:{H}:force_original_aspect_ratio=decrease"
        if zoom: fg += f",scale=iw*2:ih*2,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:fps={fps}:s=" + "{fw}x{fh}"
        vf = (f"[0:v]fps={fps},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:2,eq=brightness=-0.08[bg];"
              f"[b]{fg}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[v]")
        if zoom:
            rw, rh = src_size(src); k = min(W / rw, H / rh); fw, fh = int(rw * k) // 2 * 2, int(rh * k) // 2 * 2
            vf = vf.replace('{fw}', str(fw)).replace('{fh}', str(fh))
    else:
        vf = f"[0:v]fps={fps}," + frame(W, H, 'cover').replace('{W}', str(W)).replace('{H}', str(H)) + ",setsar=1,format=yuv420p[v]"
    rot = {90: 'transpose=1,', -90: 'transpose=2,', 270: 'transpose=2,', 180: 'hflip,vflip,'}.get(int(rotate or 0), '')
    fx = fx or {}; sp = float(fx.get('speed', 1) or 1); pre = ''
    if fx.get('flip'): pre += 'hflip,'
    if fx.get('punch'):  # [cx, cy, z] : recadrage serré centré sur (cx, cy) en fractions de l'image
        cx, cy, z = fx['punch']
        pre += f"crop=iw/{z}:ih/{z}:max(0\\,min(iw-iw/{z}\\,iw*{cx}-iw/{z}/2)):max(0\\,min(ih-ih/{z}\\,ih*{cy}-ih/{z}/2)),"
    if sp != 1 and not image: pre += f'setpts=(PTS-STARTPTS)/{sp},'
    vf = vf.replace('[0:v]', '[0:v]' + rot + pre, 1)
    if mask:  # bande(s) floutée(s) pleine largeur [y, h] ou [[y, h], …] : cache des sous-titres déjà incrustés
        for k, (my, mh) in enumerate(mask if isinstance(mask[0], (list, tuple)) else [mask]):
            my, mh = int(my), int(mh); r = max(2, min(30, mh // 4 - 2))
            vf = vf[:-3] + f"[m{k}];[m{k}]split[m{k}a][m{k}b];[m{k}b]crop={W}:{mh}:0:{my},boxblur={r}:4,eq=brightness=-0.12[mb{k}];[m{k}a][mb{k}]overlay=0:{my}[v]"
    if grade:  # étalonnage (filtre ffmpeg), ex. 'colorbalance=rs=.12:bs=-.1,eq=saturation=1.15'
        vf = vf[:-3] + f"[g];[g]{grade},format=yuv420p[v]"
    inp = ['-loop', '1', '-framerate', str(fps), '-t', f'{d:.3f}', '-i', src] if image else ['-ss', f'{a:.3f}', '-t', f'{d * sp + 0.05:.3f}', '-i', src]
    sh(['ffmpeg', '-y', '-v', 'error', *inp, '-filter_complex', vf, '-map', '[v]', '-t', f'{d:.3f}', '-r', str(fps),
        '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-an', out])

HTML = '''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:__W__px;height:__H__px;background:transparent;overflow:hidden;font-family:Inter,"Inter Display","Noto Sans",sans-serif}
#top{position:absolute;top:__TOPY__px;left:50%;transform:translateX(-50%);background:rgba(0,0,0,.55);color:#fff;font-size:__TOPSIZE__px;font-weight:700;line-height:1.25;padding:12px 30px;border-radius:26px;text-align:center;width:max-content;max-width:1000px}
#cap{position:absolute;left:0;right:0;display:flex;justify-content:center}
#capb{background:#000;color:#fff;font-weight:800;font-size:72px;line-height:1.15;padding:14px 34px 18px;border-radius:28px;max-width:940px;text-align:center}
#cta{position:absolute;left:50%;transform:translateX(-50%);background:#16a34a;color:#fff;font-weight:900;font-size:68px;padding:20px 42px;border-radius:36px;white-space:nowrap;box-shadow:0 14px 40px rgba(0,0,0,.35)}
</style></head><body><div id="top"></div><div id="cap"><div id="capb"></div></div><div id="cta"></div>
<script>
window.show=function(s){
 const top=document.getElementById('top'); top.style.display=s.top?'block':'none'; top.innerHTML=s.top||'';
 const cap=document.getElementById('cap'); cap.style.display=s.cap?'flex':'none'; cap.style.top=s.capY+'px';
 document.getElementById('capb').innerHTML=(s.cap||[]).map((w,i)=>`<span style="${i<s.n?'':'visibility:hidden;position:absolute'}">${w}</span>`).join(' ');
 const c=document.getElementById('cta'); c.style.display=s.cta?'block':'none'; c.textContent=s.cta||''; c.style.top=s.ctaY+'px';
};
</script></body></html>'''

CAPTURE = r'''
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [,,html,states,dir,W,H]=process.argv;const S=JSON.parse(fs.readFileSync(states));
const b=await chromium.launch();const p=await b.newPage({viewport:{width:+W,height:+H},deviceScaleFactor:1});
await p.goto('file://'+html);await p.evaluate(()=>document.fonts.ready);
for(const [k,s] of Object.entries(S)){await p.evaluate(x=>window.show(x),s);await p.screenshot({path:`${dir}/${k}.png`,omitBackground:true});}
await b.close();})();'''

def render(V):
    if not check(V, quiet=True): check(V); sys.exit('Corrige plan.json avant le rendu.')
    P, lib, plan, words, shots = load(V)
    F = dict(DEF, **plan.get('format', {})); W, H, fps = F['w'], F['h'], F['fps']
    T = os.path.join(V, '.build'); shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
    vdur = words['dur']; ec = plan.get('end_card'); total = vdur + (ec.get('dur', 1.0) if ec else 0)
    # 1. plans vidéo
    parts = []
    seq = [dict(s) for s in plan['shots']]
    if ec: seq.append(dict(shot=ec['shot'], **{'from': vdur, 'to': total}, move=ec.get('move', 'zoom_in'), **{k: ec[k] for k in ('mask', 'in', 'fit', 'grade') if ec.get(k) is not None}))
    for i, s in enumerate(seq):
        x = shots[s['shot']]; img = x['end'] is None; d = s['to'] - s['from']
        rw, rh = (x['rush']['h'], x['rush']['w']) if int(s.get('rotate', 0)) in (90, -90, 270) else (x['rush']['w'], x['rush']['h'])
        fit = s.get('fit') or ('blur' if abs(rw / rh - W / H) > 0.08 else None)
        out = os.path.join(T, f'seg{i:03d}.mp4'); seg(x['file'], out, s.get('in', x['start']), d, F, s.get('move'), img, fit, s.get('rotate', 0), s.get('mask', plan.get('mask')), s.get('grade', plan.get('grade')), s.get('fx')); parts.append(out)
        print(f'  plan {i+1}/{len(seq)}', end='\r', flush=True)
    with open(os.path.join(T, 'segs.txt'), 'w') as f:
        for p in parts: f.write(f"file '{p}'\n")
    base = os.path.join(T, 'base.mp4')
    sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(T, 'segs.txt'), '-c', 'copy', base])
    # 2. calques texte (états figés, capturés une fois chacun)
    cap = plan.get('captions', {}); capY = cap.get('y', 1380); nmax = cap.get('words_max', 3)
    cta = plan.get('cta'); top = plan.get('top_text')
    ch = chunks(words, nmax)
    capY_at = lambda t: next((s.get('caption_y', capY) for s in plan['shots'] if s['from'] <= t < s['to']), capY)
    bounds = {0.0, round(total, 3)}
    for c in ch:
        for w in c: bounds.add(round(w['t'], 3))
        bounds.add(c[-1]['_end'])
    for s in plan['shots']: bounds.add(round(s['from'], 3))
    if cta: bounds.add(round(cta['from'], 3))
    bounds = sorted(b for b in bounds if 0 <= b <= total)
    timeline, states = [], {}
    for a, b in zip(bounds, bounds[1:]):
        if b - a < 1e-3: continue
        t = (a + b) / 2; st = dict(top=top, cap=None, n=0, capY=capY_at(t), cta=None, ctaY=cta.get('y', 1700) if cta else 0)
        for c in ch:
            if c[0]['t'] <= t < c[-1]['_end'] and t < vdur:
                st['cap'] = [w['w'] for w in c]; st['n'] = sum(1 for w in c if w['t'] <= t); break
        if cta and t >= cta['from']: st['cta'] = cta['text']
        key = json.dumps(st, sort_keys=True, ensure_ascii=False)
        sid = states.setdefault(key, f's{len(states):03d}')
        if timeline and timeline[-1][0] == sid: timeline[-1][2] = b
        else: timeline.append([sid, a, b])
    html = os.path.join(T, 'ov.html')
    open(html, 'w').write(HTML.replace('__W__', str(W)).replace('__H__', str(H)).replace('__TOPY__', str(plan.get('top_y', 150))).replace('__TOPSIZE__', str(plan.get('top_size', 34))))
    sj = os.path.join(T, 'states.json'); json.dump({v: json.loads(k) for k, v in states.items()}, open(sj, 'w'), ensure_ascii=False)
    cj = os.path.join(T, 'cap.js'); open(cj, 'w').write(CAPTURE)
    env = dict(os.environ); env['NODE_PATH'] = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
    sh(['node', cj, html, sj, T, str(W), str(H)], env=env)
    with open(os.path.join(T, 'ov.txt'), 'w') as f:
        for sid, a, b in timeline: f.write(f"file '{T}/{sid}.png'\nduration {b - a:.3f}\n")
        f.write(f"file '{T}/{timeline[-1][0]}.png'\n")
    # 3. son : voix (-14 LUFS) + musique douce très basse
    voice = next(os.path.join(V, f) for f in sorted(os.listdir(V)) if f.startswith('voice.') and not f.endswith(('.16k.wav', '.json', '.csv')))
    mus = plan.get('music', {}); mfile = mus.get('file')
    if mfile: mfile = os.path.join(V, mfile) if not os.path.isabs(mfile) else mfile
    else: mfile = os.path.join(T, 'pad.wav'); pad(mfile, total + 1)
    mdb = mus.get('db', -11)
    out = os.path.join(V, 'pub.mp4')
    fc = (f"[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:eof_action=repeat,format=yuv420p[v];"
          f"[2:a]aresample=48000,loudnorm=I=-14:TP=-2:LRA=11,apad=whole_dur={total:.3f}[vo];"
          f"[3:a]aresample=48000,loudnorm=I=-20:TP=-9,volume={mdb}dB,atrim=0:{total:.3f},afade=t=out:st={max(total - 1.2, 0):.3f}:d=1.2[mu];"
          f"[vo][mu]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.79:level=false[a]")
    sh(['ffmpeg', '-y', '-v', 'error', '-i', base, '-f', 'concat', '-safe', '0', '-i', os.path.join(T, 'ov.txt'), '-i', voice,
        '-stream_loop', '-1', '-i', mfile, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-t', f'{total:.3f}',
        '-c:v', 'libx264', '-crf', str(plan.get('crf', 20)), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(fps),
        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out])
    # 4. SRT + vignettes de contrôle
    def ts(s):
        ms = int(round(s * 1000)); return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    with open(os.path.join(V, 'pub.srt'), 'w') as f:
        for i, c in enumerate(ch, 1): f.write(f"{i}\n{ts(c[0]['t'])} --> {ts(c[-1]['_end'])}\n{' '.join(w['w'] for w in c)}\n\n")
    S = os.path.join(V, 'stills'); shutil.rmtree(S, ignore_errors=True); os.makedirs(S)
    for i, s in enumerate(seq):
        t = min((s['from'] + s['to']) / 2, total - .05)
        sh(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i', out, '-frames:v', '1', '-vf', 'scale=270:-2', os.path.join(S, f'{i:03d}.jpg')])
    n = len(seq); cols = min(n, 7)
    sh(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(S, '%03d.jpg'), '-vf', f'tile={cols}x{math.ceil(n / cols)}', '-frames:v', '1', os.path.join(V, 'contact.jpg')])
    lo = sh(['ffmpeg', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    I = re.findall(r'I:\s+(-?[0-9.]+) LUFS', lo.stderr); pk = re.findall(r'Peak:\s+(-?[0-9.]+)', lo.stderr)
    shutil.rmtree(T, ignore_errors=True)
    print(f"\nRendu : {out}  ({total:.1f}s, {W}x{H}, {I[-1] if I else '?'} LUFS, crête {pk[-1] if pk else '?'} dB)\nSRT : {V}/pub.srt · planche : {V}/contact.jpg")

if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('check', 'table', 'render'): sys.exit(__doc__)
    V = os.path.abspath(sys.argv[2])
    {'check': check, 'table': table, 'render': render}[sys.argv[1]](V)
