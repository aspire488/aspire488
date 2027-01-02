#!/usr/bin/env python3
"""Render a full-year isometric GitHub contribution calendar."""
from __future__ import annotations
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

LOGIN = "aspire488"
OUT = Path("assets/profile")
WIDTH, HEIGHT = 846, 512
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
DARK = {
    "bg":"#0d1117","border":"#3d444d","text":"#f0f6fc","muted":"#8b949e",
    "panel":"#151b23","panel_border":"#262c34","empty":"#161b22",
    "top":["#161b22","#0e4429","#006d32","#26a641","#39d353"],
    "left":["#23272e","#00391f","#04602c","#068c2e","#0db83a"],
    "right":["#1c2026","#002814","#014d22","#026d2d","#0a9e35"],
}
LIGHT = {
    "bg":"#ffffff","border":"#d0d7de","text":"#1f2328","muted":"#656d76",
    "panel":"#f6f8fa","panel_border":"#d8dee4","empty":"#ebedf0",
    "top":["#ebedf0","#9be9a8","#40c463","#30a14e","#216e39"],
    "left":["#d8dee4","#7bc88f","#2da44e","#238636","#196c2e"],
    "right":["#c9d1d9","#6fbd82","#238636","#1f883d","#145c27"],
}

def graphql():
    today = dt.datetime.now(dt.timezone.utc).date()
    start = dt.date(today.year, 1, 1)
    query = """query($login:String!, $from:DateTime!, $to:DateTime!) {
      user(login:$login) { contributionsCollection(from:$from,to:$to) {
        contributionCalendar { totalContributions weeks { contributionDays { date contributionCount contributionLevel } } }
      } }
    }"""
    payload = json.dumps({"query":query,"variables":{"login":LOGIN,"from":f"{start.isoformat()}T00:00:00Z","to":f"{today.isoformat()}T23:59:59Z"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql",data=payload,headers={
        "Authorization":"bearer "+os.environ["GITHUB_TOKEN"],"Accept":"application/vnd.github+json",
        "Content-Type":"application/json","User-Agent":"aspire488-profile-cards"},method="POST")
    with urllib.request.urlopen(req,timeout=30) as response: body=json.load(response)
    if body.get("errors"): raise RuntimeError(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"],today

def streaks(days):
    longest=run=0
    for day in days:
        run=run+1 if day["contributionCount"] else 0
        longest=max(longest,run)
    current=0
    for day in reversed(days):
        if not day["contributionCount"]: break
        current+=1
    return current,longest

def render(calendar, today, theme):
    year=today.year
    jan1=dt.date(year,1,1)
    dec31=dt.date(year,12,31)
    start=jan1-dt.timedelta(days=(jan1.weekday()+1)%7)
    end=dec31+dt.timedelta(days=(5-dec31.weekday())%7)
    dates=[]; d=start
    while d<=end: dates.append(d); d+=dt.timedelta(days=1)
    weeks=[dates[i:i+7] for i in range(0,len(dates),7)]
    actual={x["date"]:x for w in calendar["weeks"] for x in w["contributionDays"]}
    days=[actual.get(d.isoformat(),{"date":d.isoformat(),"contributionCount":0,"contributionLevel":"NONE"}) for d in dates if jan1<=d<=today]
    current,longest=streaks(days)
    total=calendar["totalContributions"]
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="Contribution history for {LOGIN}: {total} contributions in {year}, through {today.isoformat()}.">',
      '<title>Contribution history</title>',
      f'<desc>Full-year isometric contribution calendar for {LOGIN}. Updated through {today.isoformat()}; future dates are empty.</desc>',
      '<defs><linearGradient id="glow" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#39d353" stop-opacity=".07"/><stop offset="1" stop-color="#39d353" stop-opacity="0"/></linearGradient></defs>',
      f'<rect width="846" height="512" rx="12" fill="{theme["bg"]}" stroke="{theme["border"]}"/>',
      '<rect width="846" height="512" rx="12" fill="url(#glow)"/>',
      f'<text x="24" y="39" fill="{theme["text"]}" font-family="Arial,sans-serif" font-size="17" font-weight="700">CONTRIBUTIONS · {year}</text>',
      f'<text x="822" y="39" text-anchor="end" fill="{theme["muted"]}" font-family="monospace" font-size="9">CALENDAR YEAR · THROUGH {today.isoformat()}</text>']
    stats=[("CONTRIBUTIONS",str(total)),("CURRENT STREAK",f"{current} days"),("LONGEST STREAK",f"{longest} days")]
    for (label,value),x in zip(stats,[24,300,576]):
        out += [f'<rect x="{x}" y="60" width="246" height="86" rx="10" fill="{theme["panel"]}" stroke="{theme["panel_border"]}"/>',
                f'<text x="{x+16}" y="85" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="10">{label}</text>',
                f'<text x="{x+16}" y="122" fill="{theme["text"]}" font-family="Arial,sans-serif" font-size="27" font-weight="700">{value}</text>']
    # Isometric ground plane: each week advances right/down, each weekday left/down.
    out += [f'<polygon points="147,226 783,438 699,466 63,254" fill="{theme["panel"]}" opacity=".9"/>',
            f'<polygon points="63,254 699,466 699,474 63,262" fill="{theme["border"]}" opacity=".55"/>',
            f'<polygon points="699,466 783,438 783,446 699,474" fill="{theme["border"]}" opacity=".4"/>']
    month_seen=set()
    for wi,week in enumerate(weeks):
        # Month labels follow the first day of each month.
        for di,date in enumerate(week):
            if date.year==year and date.day<=7 and date.month not in month_seen:
                month_seen.add(date.month)
                x=147+12*wi-12*di
                y=202+4*wi+4*di
                out.append(f'<text x="{x}" y="{y}" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="9">{date.strftime("%b").upper()}</text>')
        for di,date in enumerate(week):
            item=actual.get(date.isoformat(),{})
            level=LEVELS.get(item.get("contributionLevel","NONE"),0) if jan1<=date<=today else 0
            x=147+12*wi-12*di
            y=226+4*wi+4*di
            top=theme["top"][level]
            out.append(f'<polygon points="{x},{y} {x+10.8},{y+3.6} {x},{y+7.2} {x-10.8},{y+3.6}" fill="{top}"/>')
            if level:
                h=10+level*5
                out.append(f'<polygon points="{x-10.8},{y+3.6} {x},{y+7.2} {x},{y+7.2+h} {x-10.8},{y+3.6+h}" fill="{theme["left"][level]}"/>')
                out.append(f'<polygon points="{x},{y+7.2} {x+10.8},{y+3.6} {x+10.8},{y+3.6+h} {x},{y+7.2+h}" fill="{theme["right"][level]}"/>')
    out.append(f'<text x="24" y="496" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="10">LESS</text>')
    for i in range(5):
        out.append(f'<rect x="{58+i*14}" y="487" width="10" height="10" rx="2" fill="{theme["top"][i]}"/>')
    out.append(f'<text x="136" y="496" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="10">MORE</text>')
    out.append(f'<text x="822" y="496" text-anchor="end" fill="{theme["muted"]}" font-family="monospace" font-size="9">REFRESHED {today.isoformat()}</text></svg>')
    return "".join(out)

def main():
    calendar,today=graphql()
    OUT.mkdir(parents=True,exist_ok=True)
    files={"activity.dark.svg":render(calendar,today,DARK),"activity.light.svg":render(calendar,today,LIGHT)}
    for name,svg in files.items(): (OUT/name).write_text(svg,encoding="utf-8")

if __name__=="__main__": main()
