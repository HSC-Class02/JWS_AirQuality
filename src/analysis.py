"""Data validation, regional means and 60-day collection history."""
from __future__ import annotations
from datetime import datetime,timezone,timedelta
from statistics import fmean
from .config import REGIONS,CHUNCHEON_STATIONS,HISTORY_DAYS

KST=timezone(timedelta(hours=9))

def value(x):
    if x is None or isinstance(x,bool):return None
    try:
        s=str(x).strip()
        if s in ("","-","null","None","정보없음","점검중"):return None
        n=float(s)
        return n if -1e7<n<1e7 else None
    except (ValueError,TypeError):return None

def timestamp(s):
    if not s:return None
    s=str(s).replace("T"," ").split("+")[0].strip()
    for fmt in ("%Y-%m-%d %H:%M:%S","%Y-%m-%d %H:%M","%Y-%m-%d %H시"):
        try:return datetime.strptime(s,fmt).replace(tzinfo=KST)
        except ValueError:pass
    return None

def station(item,region,now):
    measured=str(item.get("dataTime") or "")
    dt=timestamp(measured)
    hours=(now-dt).total_seconds()/3600 if dt else None
    timely=(hours is not None and -0.5<=hours<=6)
    return {"region":region,"name":str(item.get("stationName") or "").strip(),
            "network":str(item.get("mangName") or "").strip(),
            "measured_at":measured,"timely":timely,
            "pm25":value(item.get("pm25Value")),"pm10":value(item.get("pm10Value")),
            "o3":value(item.get("o3Value")),"no2":value(item.get("no2Value")),
            "co":value(item.get("coValue")),"so2":value(item.get("so2Value")),
            "khai":value(item.get("khaiValue")),"khai_grade":str(item.get("khaiGrade") or "").strip()}

def mean(rows,key):
    good=[s[key] for s in rows if s.get("timely") and s.get(key) is not None]
    return round(fmean(good),3) if good else None

def reduce_region(name,items,now):
    candidates=[station(x,name,now) for x in items if isinstance(x,dict) and x.get("stationName")]
    candidates.sort(key=lambda x:x.get("measured_at") or "",reverse=True)
    dedup={}
    for s in candidates:dedup.setdefault(s["name"],s)
    rows=sorted(dedup.values(),key=lambda x:x["name"])
    fresh=[s for s in rows if s["timely"]]
    return ({
        "name":name,"status":"fresh","station_count":len(rows),"timely_count":len(fresh),
        "pm25_valid_count":sum(s["pm25"] is not None for s in fresh),
        "pm10_valid_count":sum(s["pm10"] is not None for s in fresh),
        "pm25_mean":mean(rows,"pm25"),"pm10_mean":mean(rows,"pm10"),"o3_mean":mean(rows,"o3"),
        "khai_bad_count":sum(s["khai_grade"] in ("3","4") for s in fresh),
        "data_time_latest":max((s["measured_at"] for s in fresh),default=None),
        "collected_at_kst":now.isoformat(timespec="seconds")
    },rows)

def assemble(by_region,previous=None,at=None,failed=None):
    at=at or datetime.now(KST)
    previous=previous or {}
    old={x["name"]:x for x in previous.get("regions",[]) if "name" in x}
    old_st={}
    for s in previous.get("stations",[]):old_st.setdefault(s.get("region"),[]).append(s)
    regions=[];stations=[]
    for name in REGIONS:
        if name in by_region:
            r,s=reduce_region(name,by_region[name],at)
        elif name in old:
            r={**old[name],"status":"stale"};s=[{**item,"timely":False} for item in old_st.get(name,[])]
        else:
            r={"name":name,"status":"unavailable","station_count":0,"timely_count":0,
               "pm25_valid_count":0,"pm10_valid_count":0,"pm25_mean":None,
               "pm10_mean":None,"o3_mean":None,"khai_bad_count":0,
               "data_time_latest":None,"collected_at_kst":None}
            s=[]
        regions.append(r);stations.extend(s)
    valid_regions={r["name"] for r in regions if r["status"]=="fresh"}
    fresh=[s for s in stations if s.get("region") in valid_regions and s.get("timely")]
    summary={"regions_fresh":len(valid_regions),"stations_fresh":len(fresh),
             "stations_pm25_valid":sum(s["pm25"] is not None for s in fresh),
             "pm25_mean":mean(fresh,"pm25"),"pm10_mean":mean(fresh,"pm10"),
             "o3_mean":mean(fresh,"o3"),"khai_bad_count":sum(s["khai_grade"] in ("3","4") for s in fresh)}
    return {"schema_version":1,
        "source":{"provider":"한국환경공단 에어코리아","dataset":"공공데이터포털 15073861",
            "url":"https://www.data.go.kr/data/15073861/openapi.do",
            "method":"관측소 유효값 산술평균 (인구 가중치 없음)"},
        "generated_at_kst":at.isoformat(timespec="seconds"),
        "generated_at_utc":at.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "health":{"complete":len(by_region)==len(REGIONS),
                  "failed_regions":[r for r in REGIONS if r not in by_region],
                  "failures":failed or {}},
        "summary":summary,"regions":regions,"stations":stations,
        "chuncheon_station_names":list(CHUNCHEON_STATIONS)}

def update_history(previous,snapshot):
    now=timestamp(snapshot["generated_at_kst"])
    cutoff=(now or datetime.now(KST))-timedelta(days=HISTORY_DAYS)
    rows=[r for r in previous.get("series",[]) if (timestamp(r.get("collected_at_kst")) or datetime.min.replace(tzinfo=KST))>=cutoff]
    for reg in snapshot["regions"]:
        if reg.get("status")!="fresh" or not reg.get("timely_count"):continue
        rows.append({"collected_at_kst":snapshot["generated_at_kst"],"region":reg["name"],
            "pm25_mean":reg["pm25_mean"],"pm10_mean":reg["pm10_mean"],
            "station_count":reg["station_count"],"valid_pm25":reg["pm25_valid_count"]})
    distinct={(r["collected_at_kst"],r["region"]):r for r in rows}
    return {"schema_version":1,"source":"AirKorea 관측값 단순 평균","history_scope":"첫 수집 이후 최대 60일",
            "series":sorted(distinct.values(),key=lambda x:(x["collected_at_kst"],x["region"]))}
