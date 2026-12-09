#!/usr/bin/env python3
"""Transcrit la voix off d'une version avec whisper.cpp (mots horodatés) et, si script.txt
existe, recale l'orthographe sur le script (le texte du script fait foi, les temps viennent de whisper).
Usage : python3 -I transcribe.py <dossier_version>   (attend voice.wav|voice.mp3|voice.m4a… dedans)
Écrit words.json : {"dur":…, "words":[{"w","t","e"}], "sentences":[{"i","text","t","e","w0","w1"}]}"""
import csv, difflib, glob, json, os, re, subprocess, sys, unicodedata

MODEL = os.environ.get('WHISPER_MODEL', os.path.expanduser('~/.cache/whisper-cpp/ggml-large-v3-turbo-q5_0.bin'))
WHISPER = os.environ.get('WHISPER_BIN', 'whisper-cli')

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))

def main():
    V = os.path.abspath(sys.argv[1])
    src = next((f for f in sorted(glob.glob(os.path.join(V, 'voice.*'))) if not f.endswith(('.json', '.csv', '.16k.wav'))), None)
    if not src: sys.exit('Pas de voice.* dans ' + V)
    wav = os.path.join(V, 'voice.16k.wav')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-ar', '16000', '-ac', '1', wav], check=True)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    base = os.path.join(V, 'whisper')
    subprocess.run([WHISPER, '-m', MODEL, '-l', 'fr', '-f', wav, '-ml', '1', '-sow', '-ocsv', '-of', base], capture_output=True, check=True)
    ws = []
    for r in csv.reader(open(base + '.csv')):
        if r[0] == 'start': continue
        w = r[2].strip().strip('"').strip()
        if w: ws.append(dict(w=w, t=int(r[0]) / 1000, e=int(r[1]) / 1000))
    sp = os.path.join(V, 'script.txt')
    if os.path.exists(sp):
        sw = []
        for tok in open(sp, encoding='utf-8').read().split():
            if sw and re.fullmatch(r'[?!:;»]+', tok): sw[-1] += '\u00a0' + tok   # ponctuation française détachée → collée au mot
            elif sw and sw[-1] == '«': sw[-1] += '\u00a0' + tok
            else: sw.append(tok)
        a = [norm(x['w']) for x in ws]; b = [norm(x) for x in sw]
        out = []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
                for k in range(j2 - j1): out.append(dict(w=sw[j1 + k], t=ws[i1 + k]['t'], e=ws[i1 + k]['e']))
            elif op in ('replace', 'insert'):
                t0 = ws[i1]['t'] if i1 < len(ws) else (out[-1]['e'] if out else 0)
                t1 = ws[i2 - 1]['e'] if i2 > i1 else (ws[i1]['t'] if i1 < len(ws) else dur)
                n = j2 - j1; step = max(t1 - t0, 0.12 * n) / n
                for k in range(n): out.append(dict(w=sw[j1 + k], t=round(t0 + k * step, 3), e=round(t0 + (k + 1) * step, 3)))
            # 'delete' : mot entendu par whisper mais absent du script → ignoré
        ws = out
    sents = []; cur = []
    for i, w in enumerate(ws):
        cur.append(i)
        if re.search(r'[.!?…]$', w['w']) or i == len(ws) - 1:
            sents.append(dict(i=len(sents) + 1, text=' '.join(ws[j]['w'] for j in cur), t=ws[cur[0]]['t'], e=ws[cur[-1]]['e'], w0=cur[0], w1=cur[-1])); cur = []
    json.dump(dict(dur=round(dur, 3), words=ws, sentences=sents), open(os.path.join(V, 'words.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'Voix : {dur:.2f}s, {len(ws)} mots, {len(sents)} phrases')
    for s in sents: print(f"  P{s['i']}  {s['t']:6.2f} → {s['e']:6.2f}  {s['text']}")

if __name__ == '__main__':
    main()
