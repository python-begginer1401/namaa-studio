import re

def phrases(text):
    result=[]
    for part in re.split(r'(?<=[.!?؟،,؛])\s+|\n+',text.strip()):
        line=''
        for word in part.split():
            if len(word)>65:
                raise ValueError('Long unbroken word')
            if len(line)+len(word)>61:
                result.append(line)
                line=''
            line=(line+' '+word).strip()
        if line:
            result.append(line)
    return result

def stamp(t,sep='.'):
    s,ms=divmod(round(t*1000),1000)
    m,s=divmod(s,60)
    return f'{m//60:02}:{m%60:02}:{s:02}{sep}{ms:03}'

def subtitles(rows,vtt=False):
    sep='.' if vtt else ','
    return ('WEBVTT\n\n' if vtt else '')+''.join(
        f'{i}\n{stamp(a,sep)} --> {stamp(b,sep)}\n{line}\n\n'
        for i,(a,b,line) in enumerate(rows,1))

def kind(line):
    for pattern,name in [('آثار|الطمأنينة|صدقًا','map'),('الرياء|بين|versus','compare'),
                         ('يساعد|شكرًا|المحتاج|help','hands'),
                         ('هو |القلب|heart','heart')]:
        if re.search(pattern,line,re.I):
            return name
    return 'book'

from art import topics

def normalized(line):
    line=re.sub(r'[\u0640\u064b-\u065f\u0670\u06d6-\u06ed]','',line.lower())
    return re.sub('[أإآٱ]','ا',line)

def matches(line):
    words=normalized(line)
    return [name for name,pattern in topics if re.search(pattern,words)]

def storyboard(text,title=''):
    context=matches(title)
    previous=None
    for line in phrases(text):
        direct=matches(line)
        choices=direct or context or [previous or 'book']
        icon=next((x for x in choices if x!=previous),choices[0])
        previous=icon
        yield line,(line,icon,[]),.25
