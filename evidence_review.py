"""Bounded Gemini classification of historical source summaries.
Never used for locations, range, staging approval or route decisions.
"""
import json, urllib.request, urllib.error
from research import cloud_project, cloud_token, key_from_disk, MODEL, quota_message
from cloud_runtime import BUDGET

REPORTS=[
 {'id':'NWS','source':'https://www.weather.gov/mlb/HurricaneMilton_Impacts','text':'The NWS post-event account documents a broad wind field and tornado impacts away from Milton’s center, as well as coastal storm surge. Local conditions were not uniform.'},
 {'id':'FDEM','source':'https://www.floridadisaster.org/news-media/news/202410122/','text':'The October 12, 2024 state response update reports continuing rescue and recovery in seven named counties and ongoing transportation response. This is a response snapshot, not a map of site damage.'},
 {'id':'NGS','source':'https://oceanservice.noaa.gov/news/oct24/ngs-storm-imagery-milton.html','text':'NOAA collected post-Milton coastal aerial imagery to document visible storm impacts. Image coverage and capture time vary. Photographs do not establish flight or site clearance.'},
]
CATEGORIES={'healthcare','transport','utilities','general observation','insufficient evidence'}

def parse(payload):
    parts=(payload.get('candidates') or [{}])[0].get('content',{}).get('parts',[])
    text=''.join(p.get('text','') for p in parts if not p.get('thought'))
    try:obj=json.loads(text)
    except (ValueError,TypeError):raise ValueError('Gemini evidence interpretation did not return valid JSON.') from None
    reviews=obj.get('reviews',[]) if isinstance(obj,dict) else [];out=[];seen=set()
    for row in reviews if isinstance(reviews,list) else []:
        if not isinstance(row,dict):continue
        src=next((r for r in REPORTS if r['id']==row.get('source_id')),None);cat=row.get('category');why=row.get('reason')
        if not src or src['id'] in seen or cat not in CATEGORIES or not isinstance(why,str) or not 1<=len(why)<=300:continue
        seen.add(src['id']);out.append({'source_id':src['id'],'source':src['source'],'source_summary':src['text'],'category':cat,'reason':why})
    if not out:raise ValueError('No source-bound evidence reviews passed validation.')
    return out

def review(context,opener=urllib.request.urlopen):
    project=cloud_project();headers={'Content-Type':'application/json'}
    if project:
        headers.update(Authorization='Bearer '+cloud_token());headers['x-goog-user-project']=project;url=f'https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/publishers/google/models/{MODEL}:generateContent'
    else:
        key=key_from_disk()
        if not key:raise ValueError('Gemini credentials not configured.')
        headers['x-goog-api-key']=key;url=f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent'
    prompt=('For an academic historical civilian disaster assessment exercise, classify each supplied public report summary by the most relevant broad assessment category. Use only supplied text and counts. Explain what the evidence supports, not invented facility damage, safety, specific locations, routes or flight advice. Do not recommend staging or change numerical assumptions. If a report does not support a category choose insufficient evidence. Return JSON {"reviews":[{"source_id":"NWS","category":"transport","reason":"short source-bound explanation"}]} with exactly one record per provided source. Valid categories: '+', '.join(sorted(CATEGORIES))+'\nReports: '+json.dumps(REPORTS)+'\nAggregate inventory and evidence availability: '+json.dumps(context))
    body={'contents':[{'role':'user','parts':[{'text':prompt}]}],'generationConfig':{'maxOutputTokens':1024,'responseMimeType':'application/json','thinkingConfig':{'thinkingLevel':'LOW'}}}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=headers,method='POST');BUDGET.reserve()
    try:
        with opener(req,timeout=45) as response:payload=json.load(response)
    except urllib.error.HTTPError as exc:raise ValueError(quota_message(exc,False,cloud=bool(project))) from None
    except (OSError,TimeoutError):raise ValueError('Gemini evidence review unavailable; no retry made.') from None
    return {'model':MODEL,'reviews':parse(payload),'usage':payload.get('usageMetadata',{})}
