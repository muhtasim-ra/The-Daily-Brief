import re,time,calendar,feedparser,requests
from concurrent.futures import ThreadPoolExecutor
U={
"ProthomAlo en feed":"https://en.prothomalo.com/feed/","ProthomAlo en stories":"https://en.prothomalo.com/stories.rss","ProthomAlo bd":"https://en.prothomalo.com/feed/bangladesh","ProthomAlo bn":"https://www.prothomalo.com/feed/",
"DailyStar bd":"https://www.thedailystar.net/news/bangladesh/rss.xml","DailyStar front":"https://www.thedailystar.net/frontpage/rss.xml","DailyStar biz":"https://www.thedailystar.net/business/rss.xml",
"DhakaTribune":"https://www.dhakatribune.com/feed","DhakaTribune bd":"https://www.dhakatribune.com/feed/bangladesh","DhakaTribune biz":"https://www.dhakatribune.com/feed/business",
"TBS":"https://www.tbsnews.net/rss.xml","TBS bd":"https://www.tbsnews.net/bangladesh/rss.xml","TBS eco":"https://www.tbsnews.net/economy/rss.xml",
"bdnews24":"https://bdnews24.com/?widgetName=rssfeed&widgetId=1150&getXmlFeed=true","NewAge":"https://www.newagebd.net/feed","NewAge bd":"https://www.newagebd.net/rss/rss.xml",
"FE":"https://thefinancialexpress.com.bd/feed","FE rss":"https://thefinancialexpress.com.bd/rss","UNB":"https://unb.com.bd/feed","BSS":"https://www.bssnews.net/feed","BSS rss":"https://www.bssnews.net/rss.xml","DhakaPost":"https://www.dhakapost.com/rss/rss.xml","Jago en":"https://www.jagonews24.com/en/rss/rss.xml","Jago bn":"https://www.jagonews24.com/rss/rss.xml","DailySun":"https://www.daily-sun.com/rss","BBC Bangla":"https://feeds.bbci.co.uk/bengali/rss.xml","Observer":"https://www.observerbd.com/rss.xml",
"BBC biz":"https://feeds.bbci.co.uk/news/business/rss.xml","CNBC":"https://www.cnbc.com/id/100003114/device/rss/rss.html","CNBC world":"https://www.cnbc.com/id/100727362/device/rss/rss.html","CNBC biz":"https://www.cnbc.com/id/10001147/device/rss/rss.html","NYT biz":"https://rss.nytimes.com/services/xml/rss/nyt/Business.xml","WSJ biz":"https://feeds.content.dowjones.io/public/rss/WSJcomUSBusiness","WSJ mkts":"https://feeds.content.dowjones.io/public/rss/RSSMarketsMain","DW biz":"https://rss.dw.com/rdf/rss-en-bus","CBS money":"https://www.cbsnews.com/latest/rss/moneywatch",
"NPR world":"https://feeds.npr.org/1004/rss.xml","France24":"https://www.france24.com/en/rss","UN News":"https://news.un.org/feed/subscribe/en/news/all/rss.xml","Sky world":"https://feeds.skynews.com/feeds/rss/world.xml","ABC":"https://abcnews.go.com/abcnews/internationalheadlines","SCMP":"https://www.scmp.com/rss/91/feed","Euronews":"https://www.euronews.com/rss",
}
import json
for s in json.load(open("sources.json"))["sections"]:
    for n,u in s["feeds"].items(): U[f"NOW {s['name'][:6]} {n}"]=u
def go(kv):
    n,u=kv
    try:
        r=requests.get(u,headers={"User-Agent":"Mozilla/5.0 (compatible; TheDailyBrief/2.0; RSS reader)"},timeout=20)
        e=feedparser.parse(r.content).entries
        now=time.time()
        ages=[(now-calendar.timegm(x.published_parsed or x.updated_parsed))/3600 for x in e if x.get("published_parsed") or x.get("updated_parsed")]
        k={}
        ex=""
        for x in e:
            f=[]
            if x.get("media_content"): f.append("content"); ex=ex or str(x.media_content[-1])
            if x.get("media_thumbnail"): f.append("thumb"); ex=ex or str(x.media_thumbnail[-1])
            if x.get("enclosures"): f.append("encl"); ex=ex or str(x.enclosures[0])
            h=(x.get("summary","")+"".join(c.value for c in x.get("content",[])))
            m=re.search(r'<img[^>]+src="([^"]+)',h)
            if m: f.append("img"); ex=ex or m[1]
            if x.get("media_credit"): f.append("credit")
            for i in f: k[i]=k.get(i,0)+1
        return f"{n} | {r.status_code} n={len(e)} dated={len(ages)} fresh30={sum(a<30 for a in ages)} | {k} | {ex[:230]} | {e[0].title[:50] if e else ''}"
    except Exception as x: return f"{n} | ERR {type(x).__name__}"
with ThreadPoolExecutor(12) as p:
    for l in p.map(go,U.items()): print("PROBE",l)
print("PROBE FX",requests.get("https://open.er-api.com/v6/latest/BDT",timeout=20).text[:400])
