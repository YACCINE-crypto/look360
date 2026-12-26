"""Rendu « motion design » d'une version : plans de plan.json + calque animé image par image.
  python3 -I motion.py render <dossier_version>          # vidéo complète
  python3 -I motion.py preview <dossier_version> t1,t2…  # images fixes du calque aux instants donnés (contrôle rapide)

plan.json garde le même format que render.py (shots, end_card, music) et ajoute :
  "motion": [ éléments animés ]  → types : badge, stamp, counter, grid, card, cta (voir SKILL.md)
  "karaoke": {"y": 1560, "words_max": 3}   → sous-titres karaoké (mot dit en jaune)
  "top_text": petite mention en haut (facultatif)
  "theme": "piment" ou {"kit": "brut", "c1": "#…", …}  → identité visuelle du produit (voir SKILL.md)
  "grade": filtre ffmpeg d'étalonnage appliqué à tous les plans (ou par plan)
Le calque est dessiné par motion_overlay.html (fonction render(t)), capturé par Chrome à chaque image
et incrusté directement sur les plans par ffmpeg.
"""
import json, os, sys, shutil, subprocess, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

HERE = os.path.dirname(os.path.abspath(__file__))

CAPTURE = r'''
const {chromium}=require('playwright');const {spawn}=require('child_process');
(async()=>{const [,,html,W,H,fps,total,base,out,times,prevdir]=process.argv;
const b=await chromium.launch();const p=await b.newPage({viewport:{width:+W,height:+H},deviceScaleFactor:1});
await p.goto('file://'+html);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
if(times){for(const t of times.split(',')){await p.evaluate(t=>render(t),+t);await p.screenshot({path:prevdir+'/ov_'+(+t).toFixed(2)+'.png',omitBackground:true});}await b.close();return;}
const ff=spawn('ffmpeg',['-y','-v','error','-i',base,'-f','image2pipe','-framerate',fps,'-c:v','png','-i','-',
 '-filter_complex','[0:v][1:v]overlay=0:0:format=auto:eof_action=repeat,format=yuv420p[v]','-map','[v]','-r',fps,
 '-c:v','libx264','-crf','18','-preset','veryfast',out],{stdio:['pipe','inherit','inherit']});
const n=Math.round(+total*+fps);
for(let i=0;i<n;i++){await p.evaluate(t=>render(t),i/+fps);const buf=await p.screenshot({omitBackground:true,type:'png'});
 if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));
 if(i%150==0)process.stdout.write(`  calque ${i}/${n}\r`);}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();})();
'''

def spec(V):
    P, lib, plan, words, shots = R.load(V)
    F = dict(R.DEF, **plan.get('format', {})); W, H, fps = F['w'], F['h'], F['fps']
    ec = plan.get('end_card'); vdur = words['dur']; total = vdur + (ec.get('dur', 1.0) if ec else 0)
    k = plan.get('karaoke', {})
    caps = []
    for c in R.chunks(words, k.get('words_max', 3)):
        ws = [dict(w=w['w'], t=w['t'], e2=(c[i + 1]['t'] if i + 1 < len(c) else c[-1]['_end'])) for i, w in enumerate(c)]
        caps.append(dict(t=c[0]['t'], e=c[-1]['_end'], w=ws))
    def fix(e):  # chemins d'images relatifs à la version → file://
        for key in ('img',):
            if key in e and not e[key].startswith(('file:', 'http')):
                pth = e[key] if os.path.isabs(e[key]) else os.path.join(V, e[key])
                e[key] = 'file://' + os.path.abspath(pth)
        return e
    return dict(W=W, H=H, fps=fps, total=total, vdur=vdur, cap_y=k.get('y', 1560), caps=caps,
                motion=[fix(dict(e)) for e in plan.get('motion', [])], top=plan.get('top_text'),
                hide_caps_in=k.get('hide_in'), theme=plan.get('theme'),
                fontdir='file://' + os.path.join(os.path.dirname(HERE), 'fonts')), plan, shots, F

def page(V, S, T):
    html = os.path.join(T, 'motion.html')
    tpl = open(os.path.join(HERE, 'motion_overlay.html')).read()
    open(html, 'w').write(tpl.replace('__W__', str(S['W'])).replace('__H__', str(S['H'])).replace('__SPEC__', json.dumps(S, ensure_ascii=False)))
    cj = os.path.join(T, 'cap.js'); open(cj, 'w').write(CAPTURE)
    env = dict(os.environ); env['NODE_PATH'] = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
    return html, cj, env

def preview(V, times):
    S, plan, shots, F = spec(V)
    T = os.path.join(V, 'preview'); os.makedirs(T, exist_ok=True)
    html, cj, env = page(V, S, T)
    R.sh(['node', cj, html, str(S['W']), str(S['H']), str(S['fps']), str(S['total']), '', '', times, T], env=env)
    print('Aperçus :', T)

def render(V):
    if not R.check(V, quiet=True): R.check(V); sys.exit('Corrige plan.json avant le rendu.')
    S, plan, shots, F = spec(V); W, H, fps = S['W'], S['H'], S['fps']; total, vdur = S['total'], S['vdur']
    T = os.path.join(V, '.mbuild'); shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
    ec = plan.get('end_card')
    seq = [dict(s) for s in plan['shots']]
    if ec: seq.append(dict(shot=ec['shot'], **{'from': vdur, 'to': total}, move=ec.get('move', 'zoom_in'), **{k: ec[k] for k in ('mask', 'in', 'fit', 'grade') if ec.get(k) is not None}))
    parts = []
    for i, s in enumerate(seq):
        x = shots[s['shot']]; img = x['end'] is None; d = s['to'] - s['from']
        rw, rh = x['rush']['w'], x['rush']['h']
        fit = s.get('fit') or ('blur' if abs(rw / rh - W / H) > 0.08 else None)
        out = os.path.join(T, f'seg{i:03d}.mp4')
        R.seg(x['file'], out, s.get('in', x['start']), d, F, s.get('move'), img, fit, s.get('rotate', 0), s.get('mask', plan.get('mask')), s.get('grade', plan.get('grade')), s.get('fx'))
        parts.append(out); print(f'  plan {i+1}/{len(seq)}', end='\r', flush=True)
    with open(os.path.join(T, 'segs.txt'), 'w') as f:
        for p in parts: f.write(f"file '{p}'\n")
    base = os.path.join(T, 'base.mp4')
    R.sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(T, 'segs.txt'), '-c', 'copy', base])
    html, cj, env = page(V, S, T)
    vid = os.path.join(T, 'video.mp4')
    R.sh(['node', cj, html, str(W), str(H), str(fps), f'{total:.3f}', base, vid, '', ''], env=env)
    voice = next(os.path.join(V, f) for f in sorted(os.listdir(V)) if f.startswith('voice.') and not f.endswith(('.16k.wav', '.json', '.csv')))
    mus = plan.get('music', {}); mfile = mus.get('file')
    if mfile: mfile = os.path.join(V, mfile) if not os.path.isabs(mfile) else mfile
    else: mfile = os.path.join(T, 'pad.wav'); R.pad(mfile, total + 1)
    mdb = mus.get('db', -11); out = os.path.join(V, 'pub.mp4')
    fc = (f"[1:a]aresample=48000,loudnorm=I=-14:TP=-2:LRA=11,apad=whole_dur={total:.3f}[vo];"
          f"[2:a]aresample=48000,loudnorm=I=-20:TP=-9,volume={mdb}dB,atrim=0:{total:.3f},afade=t=out:st={max(total - 1.2, 0):.3f}:d=1.2[mu];"
          f"[vo][mu]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.79:level=false[a]")
    R.sh(['ffmpeg', '-y', '-v', 'error', '-i', vid, '-i', voice, '-stream_loop', '-1', '-i', mfile, '-filter_complex', fc,
          '-map', '0:v', '-map', '[a]', '-t', f'{total:.3f}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out])
    def ts(s):
        ms = int(round(s * 1000)); return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    with open(os.path.join(V, 'pub.srt'), 'w') as f:
        for i, c in enumerate(S['caps'], 1): f.write(f"{i}\n{ts(c['t'])} --> {ts(c['e'])}\n{' '.join(w['w'] for w in c['w'])}\n\n")
    # planche : un instant par élément animé (+ milieu des plans sans élément)
    pts = sorted({round(min(e.get('t', e.get('t0', 0)) + 0.6, total - .05), 2) for e in S['motion']} |
                 {round((s['from'] + s['to']) / 2, 2) for s in seq})
    St = os.path.join(V, 'stills'); shutil.rmtree(St, ignore_errors=True); os.makedirs(St)
    for i, t in enumerate(pts):
        R.sh(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i', out, '-frames:v', '1', '-vf', f"scale=216:-2,drawtext=text='{t:.1f}':fontcolor=yellow:fontsize=22:x=6:y=6", os.path.join(St, f'{i:03d}.jpg')])
    n = len(pts); cols = min(n, 10)
    R.sh(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(St, '%03d.jpg'), '-vf', f'tile={cols}x{math.ceil(n / cols)}', '-frames:v', '1', os.path.join(V, 'contact.jpg')])
    lo = R.sh(['ffmpeg', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    I = re.findall(r'I:\s+(-?[0-9.]+) LUFS', lo.stderr)
    shutil.rmtree(T, ignore_errors=True)
    print(f"\nRendu : {out}  ({total:.1f}s, {W}x{H}, {I[-1] if I else '?'} LUFS)\nplanche : {V}/contact.jpg")

if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('render', 'preview'): sys.exit(__doc__)
    V = os.path.abspath(sys.argv[2])
    if sys.argv[1] == 'preview': preview(V, sys.argv[3])
    else: render(V)
