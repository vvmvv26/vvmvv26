from pathlib import Path
from html.parser import HTMLParser
from datetime import date,timedelta
import urllib.request,re,json,os,sys
ROOT=Path(__file__).resolve().parents[1]
class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__();self.days={};self.tips={};self.current=None;self.buf=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='td' and a.get('data-date') and a.get('id','').startswith('contribution-day-component-'):
            self.days[a['id']]=(a['data-date'],int(a['data-level']))
        if tag=='tool-tip' and a.get('for','').startswith('contribution-day-component-'):
            self.current=a['for'];self.buf=[]
    def handle_data(self,data):
        if self.current:self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=='tool-tip' and self.current:
            self.tips[self.current]=''.join(self.buf).strip();self.current=None
def parse_calendar(html):
    p=CalendarParser();p.feed(html)
    if len(p.days)<350 or len(p.days)>380:raise ValueError('Unexpected public contribution graph size')
    entries=[]
    for key,(day,level) in p.days.items():
        tip=p.tips.get(key,'')
        m=re.match(r'(No|[\d,]+) contributions? on ',tip)
        if not m:raise ValueError('Missing public contribution count for '+day)
        count=0 if m[1]=='No' else int(m[1].replace(',',''))
        if not 0<=level<=4:raise ValueError('Unexpected activity level')
        entries.append({'date':day,'level':level,'count':count})
    entries.sort(key=lambda e:e['date'])
    if len({x['date'] for x in entries})!=len(entries):raise ValueError('Duplicate dates')
    total=sum(x['count'] for x in entries)
    match=re.search(r'([\d,]+) contributions?\s+in the last year',html)
    if match and int(match[1].replace(',',''))!=total:raise ValueError('Public calendar total differs')
    return entries
def fetch_cal():
    with urllib.request.urlopen(urllib.request.Request('https://github.com/users/vvmvv26/contributions',headers={'User-Agent':'vvmvv26-profile'}),timeout=30) as f:
        return parse_calendar(f.read().decode('utf-8'))

def metrics():
 token=os.environ.get('GITHUB_TOKEN','')
 headers={'Accept':'application/vnd.github+json','User-Agent':'vvmvv26-profile'}
 if token:headers['Authorization']='Bearer '+token
 def get(path):
  with urllib.request.urlopen(urllib.request.Request('https://api.github.com'+path,headers=headers),timeout=15) as f:return json.load(f)
 user=get('/users/vvmvv26')
 repos=[];page=1
 while True:
  batch=get(f'/users/vvmvv26/repos?type=owner&per_page=100&page={page}')
  if not isinstance(batch,list):raise ValueError('Public repository query invalid')
  repos.extend(r for r in batch if not r['private'])
  if len(batch)<100:break
  page+=1
 languages={}
 for repo in repos:
  if repo['fork'] or repo['name'].lower()=='vvmvv26':continue
  name=repo['name']
  from urllib.parse import quote
  try:vals=get('/repos/vvmvv26/'+quote(name,safe='')+'/languages')
  except Exception:continue
  for language,count in vals.items():
   if language not in {'Shell','Dockerfile','Makefile','Batchfile','PowerShell','VBScript','Inno Setup'}:languages[language]=languages.get(language,0)+count
 return {'stars':sum(r['stargazers_count'] for r in repos if not r['fork']),'repos':len(repos),'followers':user['followers'],'languages':sorted(languages.items(),key=lambda x:-x[1])[:7]}
def shape(days,m):
 end=date.fromisoformat(days[-1]['date']); start=end-timedelta(days=(end.weekday()+1)%7+14)
 lookup={date.fromisoformat(x['date']):x['count'] for x in days}
 weeks=[]
 for w in range(3):
  week=[]
  for d in range(7):
   day=start+timedelta(days=w*7+d)
   week.append({'c':lookup[day],'day':day.day,'today':day==end} if day in lookup else None)
  weeks.append(week)
 best=run=0
 for x in days:
  run=run+1 if x['count'] else 0
  best=max(best,run)
 current=0
 for x in reversed(days[:-1] if days[-1]['count']==0 else days):
  if not x['count']:break
  current+=1
 return {'contributions':sum(x['count'] for x in days),'days':weeks,'streak':{'current':current,'longest':best},'pins':[],'all':[],**m}
if __name__=='__main__':
 if '--html' in sys.argv:
  days=parse_calendar(Path(sys.argv[sys.argv.index('--html')+1]).read_text())
  m={'repos':1,'stars':0,'followers':'—','languages':[]}
 else:
  days=fetch_cal()
  try:m=metrics()
  except Exception as e:
   print('Public repo metrics unavailable:',type(e).__name__)
   m={'repos':'—','stars':'—','followers':'—','languages':[]}
 data=shape(days,m)
 (ROOT/'public-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
