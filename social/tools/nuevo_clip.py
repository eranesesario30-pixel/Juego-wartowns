#!/usr/bin/env python3
"""Graba una partida real de Parche con un tablero DISTINTO cada vez y arma reel + historia.
Uso: python3 nuevo_clip.py <nombre>   (ej. 1215a)  -> ../reel_partida_<nombre>.mp4 y ../historia_partida_<nombre>.mp4
Requiere three r128 en /tmp/promo/lib/three (npm i three@0.128.0). Elige el primer tablero de tableros.txt que no esté en tableros_usados.txt
(si ya se usaron todos, reinicia la lista) y lo anota en tableros_usados.txt (hay que subir ese archivo con git push origin HEAD:social-media)."""
import os, sys, subprocess, shutil
here=os.path.dirname(os.path.abspath(__file__)); nombre=sys.argv[1]
tabs=[l.strip() for l in open(here+'/tableros.txt') if l.strip()]
usados=[l.strip() for l in open(here+'/tableros_usados.txt') if l.strip()]
libres=[t for t in tabs if t not in usados]
if not libres: usados=[]; open(here+'/tableros_usados.txt','w').write(''); libres=tabs
b=libres[0]; print('tablero:',b)
shutil.rmtree('/tmp/promo/clipA',ignore_errors=True)
modos=['ffa','2v2','1v1']; modo=os.environ.get('MODE') or modos[len(usados)%len(modos)]; print('modo:',modo)
env=dict(os.environ,BOARD=b,MODE=modo,SEEDN=nombre)
subprocess.run(['python3','cap.py','8'],cwd=here,env=env,check=True,timeout=300)
out=os.path.abspath(here+'/..')
E=['-c:v','libx264','-crf','20','-preset','veryfast','-pix_fmt','yuv420p']
subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-i','/tmp/promo/clipA/f%04d.jpg','-vf','scale=1080:1920,format=yuv420p']+E+['/tmp/_r.mp4'],check=True)
os.replace('/tmp/_r.mp4',f'{out}/reel_partida_{nombre}.mp4')
subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',here+'/bg.png','-framerate','30','-i','/tmp/promo/clipA/f%04d.jpg','-loop','1','-i',here+'/banner.png','-filter_complex','[1:v]scale=864:1536[g];[0:v][g]overlay=108:96:shortest=1[a];[a][2:v]overlay=0:0:shortest=1,format=yuv420p','-t','8']+E+['/tmp/_h.mp4'],check=True)
os.replace('/tmp/_h.mp4',f'{out}/historia_partida_{nombre}.mp4')
open(here+'/tableros_usados.txt','a').write(b+'\n')
print('listo',nombre,b)
