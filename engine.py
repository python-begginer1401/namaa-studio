import io, os, math, wave, json, subprocess, tempfile
from pathlib import Path
from functools import lru_cache
from xml.sax.saxutils import escape
import requests
from PIL import Image, ImageDraw, ImageFont,features
from svgpathtools import parse_path
from plan import phrases,subtitles,kind
from art import paths,palettes

RATE=25

@lru_cache(200)
def font(size,heading=False,latin=False):
    name="Noto Sans" if latin else ("Amiri" if heading else "Noto Sans Arabic")
    file=subprocess.check_output(['fc-match','-f','%{file}',name],text=True)
    return ImageFont.truetype(file,size)

@lru_cache(16)
def traces(name):
    out=[]
    for d in paths[name]:
        p=parse_path(d)
        for part in p.continuous_subpaths():
            out.append([(z.real,z.imag) for z in (part.point(i/300) for i in range(301))])
    return out

def clamp(t):
    return min(1,max(0,t))

def board(scene,t,line,settings):
    theme=settings.get('theme',1)
    paper,ink,gold=['#'+c for c in palettes[theme]]
    im=Image.new('RGB',(1280,720),paper)
    draw=ImageDraw.Draw(im)
    rtl=bool(any('\u0600'<=c<='\u06ff' for c in scene[0]))
    if theme==3:
        for y in range(90,600,45):
            draw.line((0,y,1280,y),'#e6ddd0')
    def write(text,x,y,size,progress=1,color=ink,width=1150,head=True):
        if not text or progress<=0:return
        f=font(size,head and rtl,not rtl)
        while f.getlength(text)>width and size>12:
            size-=2
            f=font(size,head and rtl,not rtl)
        box=draw.textbbox((0,0),text,font=f)
        w,h=box[2]-box[0]+10,box[3]-box[1]+10
        layer=Image.new('RGBA',(w,h))
        ImageDraw.Draw(layer).text((5-box[0],5-box[1]),text,font=f,fill=color)
        extent=int(w*clamp(progress))
        start=w-extent if rtl else 0
        layer=layer.crop((start,0,start+extent,h))
        left=int(x-w/2+start)
        im.paste(layer,(left,int(y-h/2)),layer)
        if progress<1 and settings.get('pen',True):
            px=left if rtl else left+extent
            py=y+size*.17+7*math.sin(progress*42)
            draw.line((px+7,py-10,px+64,py-95),ink,17)
            draw.line((px+7,py-10,px+18,py-26),gold,18)
            draw.polygon([(px,py),(px+3,py-18),(px+15,py-10)],ink)
    def sketch(name,x,y,scale,p):
        strokes=traces(name)
        for i,points in enumerate(strokes):
            coords=[(x+(a-150)*scale,y+(b-100)*scale) for a,b in points[:int(301*clamp(p*len(strokes)-i))]]
            if len(coords)>1:
                draw.line(coords,ink if i==0 else gold,6,joint='curve')
    title,icon,labels=scene
    brand='مختصر جامع السعادات'
    draw.text((1230,47),brand,font=font(31,True),anchor='rm',fill=ink,direction='rtl')
    draw.line((60,55,936,55),gold,1)
    write(title,640,165,78,t/.27)
    draw.line((895,228,895-510*clamp((t-.25)*5),232),gold,6)
    if icon in ('map','compare'):
        sketch(icon,640,404,1.55,(t-.18)*3)
        for i,label in enumerate(labels):
            write(label,960 if i%2==0 else 320,435+90*(i//2),49,(t-.32-.085*i)*6,ink if i<2 else gold,540)
    else:
        sketch(icon,640,365,1.1,(t-.18)*2)
        if labels:
            write(labels[0],640,522,52,(t-.53)*4)
            if len(labels)>1:
                write(labels[1],640,580,42,(t-.61)*5,gold)
        if icon=='hands' and t>.72:
            draw.line((865,568,865-450*clamp((t-.72)*5),570),gold,5)
    if line and settings.get('captions',True):
        draw.rounded_rectangle((35,620,1245,703),20,ink)
        write(line,640,661,36,1,paper,1160,False)
    return im

def speak(line,voice):
    region=os.environ.get('AZURE_SPEECH_REGION','germanywestcentral')
    ssml=f'<speak version="1.0" xml:lang="{voice[:5]}"><voice name="{voice}"><prosody rate="-8%">{escape(line)}</prosody></voice></speak>'
    r=requests.post(f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1',
        headers={'Ocp-Apim-Subscription-Key':os.environ['AZURE_SPEECH_KEY'],
        'Content-Type':'application/ssml+xml','X-Microsoft-OutputFormat':'riff-24khz-16bit-mono-pcm',
        'User-Agent':'NamaaStudio'},data=ssml.encode(),timeout=60)
    r.raise_for_status()
    return r.content

def render(folder,settings,segments,synth=speak,progress=lambda i,n:None):
    assert features.check('raqm')
    root=Path(folder)
    rows=[]
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'voice.wav'
        with wave.open(str(wav),'wb') as out:
            for i,(line,scene,pause) in enumerate(segments):
                progress(i,2*len(segments))
                with wave.open(io.BytesIO(synth(line,settings.get('voice','ar-SA-ZariyahNeural')))) as audio:
                    if i==0:
                        sr=audio.getframerate()
                        out.setparams((1,2,sr,0,'NONE','NONE'))
                    assert (1,2,sr)==audio.getparams()[:3]
                    pcm=audio.readframes(audio.getnframes())
                    assert len(pcm)>sr//4
                    start=count/sr
                    out.writeframes(pcm)
                    count+=len(pcm)//2
                    rows.append((start,count/sr,line))
                    out.writeframes(bytes(2*int(sr*pause)))
                    count+=int(sr*pause)
        for ext in ['srt','vtt']:
            (root/f'lesson.{ext}').write_text(subtitles(rows,ext=='vtt'))
        cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','25','-i','-','-i',str(wav),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(root/'lesson.mp4')]
        frame=0
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
            for i,(_,scene,_) in enumerate(segments):
                progress(len(rows)+i,2*len(rows))
                a,b,line=rows[i]
                until=rows[i+1][0] if i+1<len(rows) else count/sr
                origin=i
                while origin and segments[origin-1][1]==scene:origin-=1
                begin=rows[origin][0]
                duration=min(5,rows[origin][1]-begin)
                while frame<round(until*RATE):
                    now=frame/RATE
                    im=board(scene,(now-begin)/duration,line if now<b+.2 else '',settings)
                    enc.stdin.write(im.tobytes())
                    frame+=1
            enc.stdin.close()
            if enc.wait(): raise RuntimeError('Video encoding failed')
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(root/'lesson.mp4')]))
        assert {s['codec_name'] for s in info['streams']}=={'h264','aac'}
        assert all(abs(float(s['duration'])-count/sr)<.15 for s in info['streams'])
        print('seconds',count/sr,'frames',frame,flush=True)
