"""Deploy only Namaa resources in the approved student subscription."""
import secrets, time, os, requests, pathlib, sys, hashlib
from azure.identity import DeviceCodeCredential
if os.getenv('NAMAA_DEPLOY')!='approved':
    raise SystemExit('Provisioning disabled. Review cost and subscription before enabling.')
access_path=pathlib.Path(os.environ['NAMAA_ACCESS_FILE'])
if not access_path.is_absolute() or access_path.resolve().is_relative_to(pathlib.Path(__file__).resolve().parents[1]):
    raise SystemExit('Set an absolute private access file outside the repository.')
auth=DeviceCodeCredential(prompt_callback=lambda url,code,expiry:print(url,code,expiry,flush=True),timeout=850)
location='austriaeast'
speech_region='germanywestcentral'
def arm(method,path,version,body=None,missing=False):
    token=auth.get_token('https://management.azure.com/.default').token
    r=requests.request(method,'https://management.azure.com'+path,params={'api-version':version},
      headers={'Authorization':'Bearer '+token},json=body,timeout=110)
    if missing and r.status_code==404:return None
    if not r.ok:
        e=r.json().get('error',{})
        print('ARM error',r.status_code,path.split('/')[-1],e.get('code'),[d.get('code') for d in e.get('details',[])],flush=True)
        if e.get('code') in ('RequestDisallowedByPolicy','InvalidTemplate','InvalidParameter','OperationNotAllowed','SubscriptionIsOverQuotaForSku'):
            print(e.get('message','')[:160],flush=True)
        raise RuntimeError('Azure request rejected')
    return r.json() if r.content else {}
def ready(path,ver):
    for _ in range(120):
        x=arm('GET',path,ver,missing=True)
        state=(x or {}).get('properties',{}).get('provisioningState','')
        if state=='Succeeded':return x
        if state in ['Failed','Canceled']:raise RuntimeError(state)
        time.sleep(5)
    raise RuntimeError('provisioning timeout')
sub=next(s for s in arm('GET','/subscriptions','2022-12-01')['value'] if s['displayName']=='Azure for Students' and s['state']=='Enabled')
assert sub['subscriptionPolicies']['spendingLimit']=='On'
root=sub['id']
group=root+'/resourceGroups/namaa-studio-1401'
sa='namaa'+hashlib.sha256(root.encode()).hexdigest()[:14]
provider=root+'/providers/'
for namespace in ['Microsoft.App','Microsoft.Storage']:
    if arm('GET',provider+namespace,'2021-04-01')['registrationState']!='Registered':
        arm('POST',provider+namespace+'/register','2021-04-01')
        print('Registering',namespace,flush=True)
for _ in range(80):
    if all(arm('GET',provider+n,'2021-04-01')['registrationState']=='Registered' for n in ['Microsoft.App','Microsoft.Storage']):break
    time.sleep(5)
else:raise RuntimeError('Registration timeout')
print('Providers ready',flush=True)
ver='2025-01-01'
sv='2023-05-01'
rg=arm('GET',group,'2022-09-01',missing=True)
if rg:assert rg.get('tags',{}).get('project')=='namaa-studio-1401'
else:arm('PUT',group,'2022-09-01',dict(location=location,tags={'project':'namaa-studio-1401'}))
base=group+'/providers/Microsoft.App/'
env=base+'managedEnvironments/namaa-austria'
ev='2026-07-01'
if not arm('GET',env,ev,missing=True):
    props={'environmentMode':'WorkloadProfiles','workloadProfiles':[dict(name='Consumption',workloadProfileType='Consumption')]}
    arm('PUT',env,ev,dict(location=location,properties=props))
envinfo=ready(env,ev)['properties']
assert str(envinfo.get('environmentMode')).lower()!='express'
store=group+'/providers/Microsoft.Storage/storageAccounts/'+sa
if not arm('GET',store,sv,missing=True):
    arm('PUT',store,sv,dict(location='germanywestcentral',sku={'name':'Standard_LRS'},kind='StorageV2',
      properties=dict(allowBlobPublicAccess=False,minimumTlsVersion='TLS1_2',supportsHttpsTrafficOnly=True,accessTier='Hot')))
ready(store,sv)
arm('PUT',store+'/blobServices/default/containers/lessons',sv,dict(properties={'publicAccess':'None'}))
arm('PUT',store+'/queueServices/default/queues/render',sv,dict(properties={}))
print('Private storage ready',flush=True)
key=arm('POST',store+'/listKeys',sv)['keys'][0]['value']
conn=f'DefaultEndpointsProtocol=https;AccountName={sa};AccountKey={key};EndpointSuffix=core.windows.net'
accounts=arm('GET',root+'/resources','2021-04-01')['value']
speech=next(a for a in accounts if a.get('kind')=='SpeechServices' and a['location']==speech_region and a['sku']['name']=='F0')
speechkey=arm('POST',speech['id']+'/listKeys','2023-05-01')['key1']
path=pathlib.Path(os.environ['NAMAA_ACCESS_FILE'])
if not path.exists():
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:
        f.write(secrets.token_urlsafe(32))
family=path.read_text().strip()
assert len(family)>=32
secrets_config=[dict(name='storage',value=conn),dict(name='speech',value=speechkey)]
variables=[dict(name='STORAGE_CONNECTION',secretRef='storage'),dict(name='AZURE_SPEECH_KEY',secretRef='speech'),dict(name='AZURE_SPEECH_REGION',value=speech_region)]
import re
image=os.environ['NAMAA_IMAGE']
assert re.fullmatch(r'ghcr.io/python-begginer1401/namaa-studio@sha256:[0-9a-f]{64}',image)
job=base+'jobs/namaa-worker'
worker=dict(name='worker',image=image,command=['python','server.py'],env=variables,resources={'cpu':1,'memory':'2Gi'})
rule=dict(name='render',type='azure-queue',metadata={'queueName':'render','queueLength':'1','accountName':sa},
          auth=[{'secretRef':'storage','triggerParameter':'connection'}])
config=dict(secrets=secrets_config,triggerType='Event',replicaTimeout=7200,replicaRetryLimit=0,
            eventTriggerConfig=dict(replicaCompletionCount=1,parallelism=1,scale=dict(minExecutions=0,maxExecutions=1,pollingInterval=10,rules=[rule])))
arm('PUT',job,ver,dict(location=location,properties=dict(environmentId=env,workloadProfileName='Consumption',configuration=config,template=dict(containers=[worker]))))
ready(job,ver)
print('Worker ready',flush=True)
api=base+'containerApps/namaa-api'
container=dict(name='api',image=image,env=variables+[dict(name='FAMILY_TOKEN',secretRef='family')],resources={'cpu':0.5,'memory':'1Gi'})
cfg=dict(secrets=secrets_config+[dict(name='family',value=family)],ingress=dict(external=True,targetPort=8000,allowInsecure=False,transport='auto'),activeRevisionsMode='Single')
arm('PUT',api,ver,dict(location=location,properties=dict(environmentId=env,workloadProfileName='Consumption',configuration=cfg,template=dict(containers=[container],scale=dict(minReplicas=0,maxReplicas=1)))))
url='https://'+ready(api,ver)['properties']['configuration']['ingress']['fqdn']
print('API ready',url,flush=True)

