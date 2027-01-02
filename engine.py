import io, os, math, wave, json, subprocess, tempfile
from pathlib import Path
from functools import lru_cache
from xml.sax.saxutils import escape
import requests
from PIL import Image, ImageDraw, ImageFont,features
from svg.path import parse_path, Path as SVGPath, Move
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import time
from plan import phrases,subtitles,kind
from art import paths,palettes

RATE=25

@lru_cache(200)
def font(size,heading=False,latin=False):
    name="Noto Sans" if latin else ("Amiri" if heading else "Noto Sans Arabic")
    return ImageFont.truetype(font_path(name),size)

@lru_cache(4)
def font_path(name):
    return subprocess.check_output(['fc-match','-f','%{file}',name],text=True)


@lru_cache(16)
def traces(name):
    out=[]
    for d in paths[name]:
        p=parse_path(d)
        parts=[]
        for seg in p:
            if isinstance(seg,Move):
                parts.append(SVGPath())
            else:
                parts[-1].append(seg)
        for part in parts:
            out.append([(z.real,z.imag) for z in (part.point(i/300) for i in range(301))])
    return out

def clamp(t):
    return min(1,max(0,t))

@lru_cache(16)
def text_layer(text,size,heading,latin,width,color):
    f=font(size,heading,latin)
    while f.getlength(text)>width and size>12:
        size-=2
        f=font(size,heading,latin)
    box=f.getbbox(text)
    w,h=box[2]-box[0]+10,box[3]-box[1]+10
    layer=Image.new('RGBA',(w,h))
    ImageDraw.Draw(layer).text((5-box[0],5-box[1]),text,font=f,fill=color)
    return layer,size

@lru_cache(2)
def background(theme):
    paper,ink,gold=['#'+c for c in palettes[theme]]
    im=Image.new('RGB',(1280,720),paper)
    draw=ImageDraw.Draw(im)
    if theme==3:
        for y in range(90,600,45):
            draw.line((0,y,1280,y),'#e6ddd0')
    draw.text((1230,47),'مختصر جامع السعادات',font=font(31,True),anchor='rm',fill=ink,direction='rtl')
    draw.line((60,55,936,55),gold,1)
    return im

def board(scene,t,line,settings):
    theme=settings.get('theme',1)
    paper,ink,gold=['#'+c for c in palettes[theme]]
    im=background(theme).copy()
    draw=ImageDraw.Draw(im)
    rtl=any('\u0600'<=c<='\u06ff' for c in scene[0])
    def write(text,x,y,size,progress=1,color=ink,width=1150,head=True):
        if not text or progress<=0:return
        layer,size=text_layer(text,size,head and rtl,not rtl,width,color)
        w,h=layer.size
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
    write(title,640,165,78,t/.27)
    draw.line((895,228,895-510*clamp((t-.25)*5),232),gold,6)
    if icon in ('map','compare'):
        sketch(icon,640,404,1.55,(t-.18)*3)
        for i,label in enumerate(labels):
            write(label,960 if i%2==0 else 320,435+90*(i//2),49,(t-.32-.085*i)*6,ink if i<2 else gold,540)
    else:
        # Align the motion of each symbol to the spoken phrase.
        phase=clamp((t-.15)/.77)
        pulse=math.sin(phase*math.pi)
        x,y,scale=640,400,1.35
        if icon in ('plant','flower'):
            scale=.65+.7*phase
            y+=int((1.35-scale)*80)
        elif icon in ('heart','home','hands'):
            scale+=.09*math.sin(phase*math.pi*4)*pulse
        elif icon=='pen':
            x+=int((1-phase)*130*(1 if rtl else -1))
        elif icon=='water':
            y-=int(48*(1-phase)**2)
        elif icon in ('moon','lantern'):
            for radius in (130,151):
                draw.arc((x-radius,y-radius,x+radius,y+radius),200,200+140*phase,gold,3)
        if labels:
            x,y,scale=640,365,1.1
        sketch(icon,x,y,scale,phase*1.25)
        if icon=='clock':
            theta=phase*math.pi*1.8
            draw.line((x,y,x+72*math.sin(theta),y-72*math.cos(theta)),gold,4)
        elif icon=='road':
            # Trace the journey along the winding centerline.
            draw.ellipse((x+65*pulse-8,y+103-160*phase-8,x+65*pulse+8,y+103-160*phase+8),fill=gold)
        elif icon=='scales':
            for side in (-1,1):
                cx=x+side*119
                draw.ellipse((cx-9,y+9-35*pulse,cx+9,y+27-35*pulse),fill=gold)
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


class SpeechWindow:
    """One worker. Leave four F0 transactions per minute for previews."""
    def __init__(self, clock=time.monotonic, sleep=time.sleep):
        self.clock,self.sleep=clock,sleep
        self.calls=deque()

    def reserve(self):
        if len(self.calls)>=16:
            self.sleep(max(0, self.calls.popleft()+61-self.clock()))
        self.calls.append(self.clock())

def narrate(segments,voice,synth):
    # Only the next two clips are prefetched. Results always preserve script order.
    window=SpeechWindow()
    @lru_cache(12)
    def clip(line):
        for attempt in range(3):
            window.reserve()
            try:
                return synth(line,voice)
            except requests.HTTPError as exc:
                if attempt==2 or exc.response.status_code not in (429,502,503,504):
                    raise
                delay=exc.response.headers.get('Retry-After','')
                time.sleep(min(65,int(delay)) if delay.isdigit() else 5*(attempt+1))
    with ThreadPoolExecutor(max_workers=1) as executor:
        pending=deque()
        items=iter(segments)
        for line,_,_ in segments[:2]:
            pending.append(executor.submit(clip,next(items)[0]))
        while pending:
            data=pending.popleft().result()
            upcoming=next(items,None)
            if upcoming:
                pending.append(executor.submit(clip,upcoming[0]))
            yield data

def render(folder,settings,segments,synth=speak,progress=lambda i,n:None):
    assert features.check('raqm')
    root=Path(folder)
    rows=[]
    count=frame=0
    total=2*len(segments)+1
    progress(0,total)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'voice.wav'
        video=Path(tmp)/'silent.mp4'
        cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s','1280x720','-r',str(RATE),'-i','-','-c:v','libx264','-threads','2',
             '-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(video)]
        with wave.open(str(wav),'wb') as out, subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
            clips=narrate(segments,settings.get('voice','ar-SA-ZariyahNeural'),synth)
            for i,clip in enumerate(clips):
                line,scene,pause=segments[i]
                with wave.open(io.BytesIO(clip),'rb') as audio:
                    if i==0:
                        sr=audio.getframerate()
                        out.setparams((1,2,sr,0,'NONE','NONE'))
                    assert (1,2,sr)==audio.getparams()[:3]
                    pcm=audio.readframes(audio.getnframes())
                    assert len(pcm)>sr//4
                    start=count/sr
                    out.writeframes(pcm)
                    count+=len(pcm)//2
                    end=count/sr
                    rows.append((start,end,line))
                    out.writeframes(bytes(2*int(sr*pause)))
                    count+=int(sr*pause)
                progress(2*i+1,total)
                duration=min(5,end-start)
                previous=None
                while frame<round(count/sr*RATE):
                    now=frame/RATE
                    caption=line if now<end else ''
                    t=min(1,(now-start)/duration)
                    key=(t if t<.92 or scene[2] else 1,caption)
                    if key!=previous:
                        raw=board(scene,key[0],caption,settings).tobytes()
                        previous=key
                    enc.stdin.write(raw)
                    frame+=1
                progress(2*i+2,total)
            enc.stdin.close()
            if enc.wait():raise RuntimeError('Video encoding failed')
        for ext in ['srt','vtt']:
            (root/f'lesson.{ext}').write_text(subtitles(rows,ext=='vtt'))
        dest=root/'lesson.mp4'
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(video),'-i',str(wav),
                        '-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',str(dest)],check=True)
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(dest)]))
        assert {s['codec_name'] for s in info['streams']}=={'h264','aac'}
        assert all(abs(float(s['duration'])-count/sr)<.15 for s in info['streams'])
        print('seconds',count/sr,'frames',frame,flush=True)
