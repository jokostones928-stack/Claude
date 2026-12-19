"""Render a first cut from the supplied stills, timeline and captions.
Usage from the project directory: python3 Video/render.py [mix.wav]
Requires ffmpeg with libass, libx264 and Python 3.9 or later.
No network access or Python packages required. Output names are unique.
"""
from pathlib import Path
import json, re, shutil, subprocess, sys
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parents[1]
video=root/'Video'
spec=json.loads((video/'Timeline.json').read_text(encoding='utf-8'))
scenes=spec['adegan']
fps=spec['fps']
nframes=scenes[-1]['akhir_frame']
duration=nframes/fps
def ass_time(t):
    m,c=divmod(round(t*100),6000)
    s,c=divmod(c,100)
    return f'0:{m:02}:{s:02}.{c:02}'
def seconds(s):
    h,m,v=s.split(':')
    return int(h)*3600+int(m)*60+float(v.replace(',','.'))
def ass_text(t):
    return t.replace('{','(').replace('}',')').replace('\n',r'\N')
ass=['[Script Info]','ScriptType: v4.00+','PlayResX: 1080','PlayResY: 1920',
     'WrapStyle: 0','ScaledBorderAndShadow: yes','', '[V4+ Styles]',
     'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding']
def style(name,font,size,color,italic=0,space=0):
    ass.append(f'Style: {name},{font},{size},&H00{color},&H00FFFFFF,&H00000000,&H00000000,0,{italic},0,0,100,100,{space},0,1,0,0,5,0,0,0,1')
style('Title','Fraunces',92,'EAF2FA')
style('Cover','Fraunces',143,'EAF2FA')
style('Time','DM Mono',36,'84CAFF',space=2)
style('Main','Lora',68,'EAF2FA')
style('Inner','Lora',70,'84CAFF',italic=-1)
style('One','Fraunces',112,'84CAFF',italic=-1)
ass.extend(['','[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text'])
def event(t1,t2,sty,y,txt):
    ass.append(f'Dialogue: 0,{ass_time(t1)},{ass_time(t2)},{sty},,0,0,0,,'
               +r'{\an5\pos(540,'+str(y)+r')\fad(85,75)}'+txt)
def concat_line(sc):
    if not re.fullmatch(r'Ilustrasi/[0-9]{2}\.jpg', sc['ilustrasi']):
        raise ValueError(sc['ilustrasi'])
    return "file '../"+sc['ilustrasi']+"'\noption framerate "+str(fps)
concat=['ffconcat version 1.0']
for sc in scenes:
    a,b=sc['mulai_frame']/fps,sc['akhir_frame']/fps
    concat.extend([concat_line(sc), f'duration {b-a:.8f}'])
    event(a,b,'Time',255,ass_text(sc['waktu_cerita'].upper()))
    title=sc['judul'].split()
    if len(title)>1:
        title[-1]=r'{\i1}'+title[-1]+r'{\i0}'
    event(a,b,'Cover' if sc['adegan']==1 else 'Title',400,' '.join(title))
concat.append(concat_line(scenes[-1]))
captions=(video/'Little_Voices_ID.srt').read_text(encoding='utf-8-sig').strip().split('\n\n')
for cue in captions:
    num,interval,body=cue.split('\n',2)
    a,b=map(seconds,interval.split(' --> '))
    sty='One' if body in ('Kita.','“Kamu kapan?”','Plung.') else 'Inner' if int(num) in (12,13,34,35,39,44,45,69,70,83,88) else 'Main'
    event(a,b,sty,1380,ass_text(body))
if not shutil.which('ffmpeg'):
    sys.exit('FFmpeg dengan libass dan libx264 diperlukan.')
audio=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if audio and not audio.is_file():sys.exit('Berkas audio tidak ditemukan.')
target=root/'Hasil'
target.mkdir(exist_ok=True)
out=target/'Little_Voices.mp4'
suffix=1
while out.exists():
    suffix+=1
    out=target/f'Little_Voices_{suffix:02}.mp4'
with TemporaryDirectory(dir=root,prefix='render_') as work:
    tmp=Path(work)
    (tmp/'list.ffconcat').write_text('\n'.join(concat)+'\n',encoding='utf-8')
    (tmp/'text.ass').write_text('\n'.join(ass)+'\n',encoding='utf-8')
    # Scale the fifteen stills before duplicating frames. Keep the aspect ratio.
    vf=('scale=1080:620:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos,'
        "crop=1080:620:x='if(eq(n,8),0,(iw-ow)/2)':y='(ih-oh)/2',setsar=1,format=yuv420p,"
        'pad=1080:1920:0:550:color=0x101F30,'
        f'fps={fps},ass=text.ass:fontsdir=../Font')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-n','-f','concat','-safe','0','-i','list.ffconcat']
    if audio:cmd.extend(['-i',str(audio),'-map','0:v:0','-map','1:a:0','-af','apad','-c:a','aac','-b:a','192k'])
    else:cmd.append('-an')
    cmd.extend(['-vf',vf,'-t',str(duration),'-c:v','libx264','-preset','veryfast','-crf','17',
                '-threads','6','-pix_fmt','yuv420p','-movflags','+faststart',str(out)])
    subprocess.run(cmd,cwd=tmp,check=True)
print(out)
