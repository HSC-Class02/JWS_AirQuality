"""Collect 17 provinces and publish JSON snapshots atomically."""
from __future__ import annotations
import argparse,json,logging
from datetime import datetime
from pathlib import Path
from .analysis import KST,assemble,update_history
from .client import AirKoreaClient,APIError,RequestBudgetExceeded
from .config import REGIONS,MAX_REQUESTS,DATA_DIR,api_key

def read(path,default):
    try:return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:return default

def save(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+".tmp")
    temporary.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    temporary.replace(path)

def run(client,folder=DATA_DIR,regions=REGIONS,now=None):
    now=now or datetime.now(KST);folder=Path(folder)
    latest=folder/"latest.json";history=folder/"history.json"
    old=read(latest,{"regions":[],"stations":[]})
    historic=read(history,{"series":[]})
    collected={};failed={}
    for name in regions:
        try:collected[name]=client.fetch_region(name)
        except RequestBudgetExceeded as ex:
            failed[name]=str(ex)
            logging.warning("%s 요청 예산 초과",name)
            break
        except (APIError,RuntimeError,ValueError) as ex:
            failed[name]=str(ex)
            logging.warning("%s API 수집 실패: %s",name,ex)
    if not collected:raise RuntimeError("모든 지역 API 요청이 실패하여 기존 게시 자료를 보존합니다.")
    snap=assemble(collected,old,at=now,failed=failed)
    save(latest,snap)
    save(history,update_history(historic,snap))
    logging.info("수집 %s/%s, API 호출 %s회",len(collected),len(regions),client.used)
    return snap

def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument("--test-region",choices=REGIONS)
    parser.add_argument("--data-dir",default=str(DATA_DIR))
    args=parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(message)s")
    api=AirKoreaClient(api_key())
    if args.test_region:
        items=api.fetch_region(args.test_region)
        print(json.dumps({"region":args.test_region,"count":len(items),
            "fields":sorted(items[0]),"sample":{k:items[0].get(k) for k in
                ("stationName","dataTime","pm10Value","pm25Value","khaiGrade")}},ensure_ascii=False,indent=2))
    else:
        snap=run(api,args.data_dir)
        print("최신 관측 요약:",snap["summary"],"실패 지역:",snap["health"]["failed_regions"])

if __name__=="__main__":main()
