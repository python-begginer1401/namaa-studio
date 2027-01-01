"""One private family workspace. Provision the container and queue before startup."""
import time
import os, json, secrets, uuid, tempfile, datetime, re
from pathlib import Path
from functools import lru_cache
import requests
from fastapi import Request
from starlette.concurrency import run_in_threadpool
from documents import extract
from azure.storage.blob import BlobServiceClient,ContentSettings
from azure.storage.queue import QueueClient
from azure.core.exceptions import ResourceNotFoundError
from fastapi import FastAPI,Depends,HTTPException,Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field
from engine import render,speak
from plan import phrases,kind

def authorize(auth=Depends(HTTPBearer())):
    key=os.environ.get('FAMILY_TOKEN','')
    if len(key)<32 or not secrets.compare_digest(auth.credentials.encode(),key.encode()):
        raise HTTPException(403)

app=FastAPI(dependencies=[Depends(authorize)],docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(CORSMiddleware,allow_origins=['https://python-begginer1401.github.io'],
                   allow_methods=['GET','POST','DELETE'],allow_headers=['Authorization','Content-Type'])

@lru_cache
def storage():
    conn=os.environ['STORAGE_CONNECTION']
    return (BlobServiceClient.from_connection_string(conn).get_container_client('lessons'),
            QueueClient.from_connection_string(conn,'render'))

def save(path,data):
    storage()[0].upload_blob(path,json.dumps(data,ensure_ascii=False).encode(),overwrite=True)

def read(path):
    try:return json.loads(storage()[0].download_blob(path).readall())
    except ResourceNotFoundError:raise HTTPException(404)

class Lesson(BaseModel):
    title:str=Field(default='',max_length=150)
    text:str=Field(min_length=1,max_length=100000)
    voice:str=Field(default='ar-SA-ZariyahNeural',pattern=r'^(ar|en)-[A-Z]{2}-[A-Za-z]+Neural$')
    theme:int=Field(default=1,ge=0,le=6)
    captions:bool=True
    pen:bool=True

@app.get('/voices')
def voices():
    return voice_list(int(time.time()//3600))

@lru_cache(maxsize=1)
def voice_list(hour):
    region=os.getenv('AZURE_SPEECH_REGION','germanywestcentral')
    r=requests.get(f'https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list',
        headers={'Ocp-Apim-Subscription-Key':os.environ['AZURE_SPEECH_KEY']},timeout=15)
    r.raise_for_status()
    return [v['ShortName'] for v in r.json() if v['Gender']=='Female' and re.fullmatch(
        r'(ar|en)-[A-Z]{2}-[A-Za-z]+Neural',v['ShortName'])]

@app.post('/preview')
def preview(item:Lesson):
    try:
        lines=phrases(item.text)
    except ValueError:
        raise HTTPException(422)
    if not lines:raise HTTPException(422)
    return Response(speak(lines[0],item.voice),media_type='audio/wav',
                    headers={'Cache-Control':'no-store'})

@app.post('/import/{extension}')
async def document(extension:str,request:Request):
    data=bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>5_000_000:raise HTTPException(413)
        data.extend(chunk)
    try:return {'text':await run_in_threadpool(extract,data,extension)}
    except Exception:raise HTTPException(422)

@app.post('/jobs')
def submit(item:Lesson):
    try:lines=phrases(item.text)
    except ValueError:raise HTTPException(422)
    if not lines:raise HTTPException(422)
    uid=uuid.uuid4().hex
    save(uid+'/script',item.model_dump())
    save(uid+'/state',dict(id=uid,title=item.title,status='queued',progress=0,
        created=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    storage()[1].send_message(uid)
    return {'id':uid}

@app.get('/jobs')
def jobs():
    return sorted([read(b.name) for b in storage()[0].list_blobs() if b.name.endswith('/state')],
                  key=lambda j:j['created'],reverse=True)

@app.get('/jobs/{job}')
def job_status(job:uuid.UUID):
    return read(job.hex+'/state')

@app.delete('/jobs/{job}')
def delete(job:uuid.UUID):
    uid=job.hex
    for blob in storage()[0].list_blobs(name_starts_with=uid+'/'):
        storage()[0].delete_blob(blob.name)

types={'mp4':'video/mp4','srt':'application/x-subrip','vtt':'text/vtt'}
@app.get('/jobs/{job}/{ext}')
def download(job:uuid.UUID,ext:str):
    uid=job.hex
    if ext=='script':return read(uid+'/script')
    if ext not in types or read(uid+'/state')['status']!='ready':raise HTTPException(404)
    blob=storage()[0].download_blob(uid+'/lesson.'+ext)
    return StreamingResponse(blob.chunks(),media_type=types[ext],headers={'Cache-Control':'no-store'})

def process():
    bucket,queue=storage()
    msg=next(iter(queue.receive_messages(messages_per_page=1,visibility_timeout=600)),None)
    if not msg:return
    uid=uuid.UUID(msg.content).hex
    receipt=msg.pop_receipt
    try:
        state=read(uid+'/state')
        if state['status']=='ready' or msg.dequeue_count>3:
            if state['status']!='ready':save(uid+'/state',{**state,'status':'failed'})
        else:
            item=read(uid+'/script')
            last_write=renewed=time.monotonic()
            def update(index,total):
                nonlocal receipt,last_write,renewed
                now=time.monotonic()
                if index not in (0,total-1,total) and now-last_write<6:return
                if now-renewed>=120:
                    receipt=queue.update_message(msg.id,receipt,visibility_timeout=600).pop_receipt
                    renewed=now
                if not bucket.get_blob_client(uid+'/script').exists():raise HTTPException(404)
                save(uid+'/state',{**state,'progress':int(100*index/total),
                                   'status':'ready' if index==total else 'rendering'})
                last_write=now
            scenes=[(line,(line,kind(line),[]),.25)
                    for line in phrases(item['text'])]
            with tempfile.TemporaryDirectory() as tmp:
                render(tmp,item,scenes,progress=update)
                for ext,mime in types.items():
                    name='lesson.'+ext
                    with (Path(tmp)/name).open('rb') as f:
                        bucket.upload_blob(uid+'/'+name,f,overwrite=True,
                                           content_settings=ContentSettings(content_type=mime))
                update(1,1)
    except HTTPException as e:
        if e.status_code!=404:raise
        for blob in bucket.list_blobs(name_starts_with=uid+'/'):
            bucket.delete_blob(blob.name)
    queue.delete_message(msg.id,receipt)

if __name__=='__main__':process()
