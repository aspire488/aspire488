#!/usr/bin/env python3
"""Render a GitHub-style full-year contribution heatmap."""
from __future__ import annotations
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

LOGIN = "aspire488"
OUT = Path("assets/profile")
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
DARK = {
    "bg":"#0d1117","border":"#30363d","text":"#c9d1d9","muted":"#8b949e",
    "empty":"#161b22","levels":["#161b22","#0e4429","#006d32","#26a641","#39d353"]
}
LIGHT = {
    "bg":"#ffffff","border":"#d0d7de","text":"#1f2328","muted":"#656d76",
    "empty":"#ebedf0","levels":["#ebedf0","#9be9a8","#40c463","#30a14e","#216e39"]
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

def render(calendar,today,theme):
    year=today.year
    jan1=dt.date(year,1,1); dec31=dt.date(year,12,31)
    start=jan1-dt.timedelta(days=(jan1.weekday()+1)%7)
    end=dec31+dt.timedelta(days=(5-dec31.weekday())%7)
    dates=[]; d=start
    while d<=end:
        dates.append(d); d+=dt.timedelta(days=1)
    weeks=[dates[i:i+7] for i in range(0,len(dates),7)]
    actual={x["date"]:x for w in calendar["weeks"] for x in w["contributionDays"]}
    elapsed=[actual.get(d.isoformat(),{"contributionCount":0}) for d in dates if jan1<=d<=today]
    current,longest=streaks(elapsed)
    total=calendar["totalContributions"]
    cell=12; gap=4; step=cell+gap
    left=48; top=48
    width=left+len(weeks)*step+24
    height=top+7*step+56
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="GitHub-style contribution calendar for {LOGIN}: {total} contributions in {year}, through {today.isoformat()}.">',
      '<title>GitHub contribution calendar</title>',
      f'<desc>Standard GitHub-style weekly contribution heatmap for calendar year {year}. Weeks run left to right and weekdays top to bottom. Future dates are empty.</desc>',
      f'<rect width="{width}" height="{height}" rx="8" fill="{theme["bg"]}"/>']
    # Month labels at the first visible week containing each month.
    seen=set()
    for wi,week in enumerate(weeks):
        for day in week:
            if day.year==year and day.day<=7 and day.month not in seen:
                seen.add(day.month)
                out.append(f'<text x="{left+wi*step}" y="27" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="12">{day.strftime("%b")}</text>')
    for label,row in [("Mon",1),("Wed",3),("Fri",5)]:
        out.append(f'<text x="4" y="{top+row*step+10}" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="11">{label}</text>')
    for wi,week in enumerate(weeks):
        for di,day in enumerate(week):
            item=actual.get(day.isoformat(),{})
            level=LEVELS.get(item.get("contributionLevel","NONE"),0) if jan1<=day<=today else 0
            fill=theme["levels"][level]
            x=left+wi*step; y=top+di*step
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{fill}"/>')
    legend_y=top+7*step+20
    out.append(f'<text x="{left+len(weeks)*step-180}" y="{legend_y+10}" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="10">Less</text>')
    lx=left+len(weeks)*step-145
    for i,color in enumerate(theme["levels"]):
        out.append(f'<rect x="{lx+i*16}" y="{legend_y}" width="12" height="12" rx="2" fill="{color}"/>')
    out.append(f'<text x="{lx+5*16+5}" y="{legend_y+10}" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="10">More</text>')
    out.append(f'<text x="{left}" y="{height-8}" fill="{theme["muted"]}" font-family="Arial,sans-serif" font-size="10">{total} contributions in {year} · current streak {current} days · longest streak {longest} days</text>')
    out.append('</svg>')
    return "".join(out)

def main():
    calendar,today=graphql()
    OUT.mkdir(parents=True,exist_ok=True)
    for name,theme in (("activity.dark.svg",DARK),("activity.light.svg",LIGHT)):
        (OUT/name).write_text(render(calendar,today,theme),encoding="utf-8")

if __name__=="__main__": main()
