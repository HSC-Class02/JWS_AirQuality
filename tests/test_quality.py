"""Air Quality Atlas offline tests. No API token or network traffic."""
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from src.analysis import value,KST,reduce_region,assemble,update_history
from src.client import AirKoreaClient,APIError,RequestBudgetExceeded
from src.pipeline import run

NOW=datetime(2026,11,30,11,30,tzinfo=KST)
def row(name,pm25="15",pm10="30",when="2026-11-30 11:00"):
    return {"stationName":name,"dataTime":when,"pm25Value":pm25,"pm10Value":pm10,
            "o3Value":"0.03","khaiGrade":"2"}

class Response:
    def __init__(self,payload):self.payload=payload
    def raise_for_status(self):pass
    def json(self):return self.payload
class Session:
    def __init__(self,*payloads):self.headers={};self.payloads=iter(payloads);self.calls=[]
    def get(self,url,params=None,timeout=None):
        self.calls.append(params)
        return Response(next(self.payloads))
def result(items,total=None,code="00"):
    return {"response":{"header":{"resultCode":code,"resultMsg":"NORMAL SERVICE"},
                        "body":{"items":items,"totalCount":len(items) if total is None else total}}}

class QualityTests(unittest.TestCase):
    def test_null_values(self):
        self.assertIsNone(value("-"))
        self.assertIsNone(value("점검중"))
        self.assertEqual(value("0"),0)
        self.assertEqual(value("12.5"),12.5)
    def test_region_validation(self):
        r,stations=reduce_region("서울",[row("A"),row("B","-","40"),
            row("C","50","70","2026-11-29 02:00")],NOW)
        self.assertEqual(r["pm25_mean"],15)
        self.assertEqual(r["pm10_mean"],35)
        self.assertEqual(r["timely_count"],2)
        self.assertFalse(next(s for s in stations if s["name"]=="C")["timely"])
    def test_stale_region_excluded(self):
        old=assemble({"강원":[row("중앙로","999")]},at=datetime(2026,11,29,11,30,tzinfo=KST))
        cur=assemble({"서울":[row("A","10")]},previous=old,at=NOW)
        self.assertEqual(cur["summary"]["pm25_mean"],10)
        self.assertEqual(cur["summary"]["regions_fresh"],1)
        self.assertEqual(next(r for r in cur["regions"] if r["name"]=="강원")["status"],"stale")
    def test_history_dedup(self):
        snap=assemble({"서울":[row("A")]},at=NOW)
        hist=update_history({"series":[]},snap)
        self.assertEqual(len(update_history(hist,snap)["series"]),1)
    def test_paginated_client(self):
        session=Session(result([row("A")],2),result([row("B")],2))
        client=AirKoreaClient("test",budget=2,session=session,delay=0)
        self.assertEqual(len(client.fetch_region("서울")),2)
        self.assertEqual(client.used,2)
        self.assertEqual(session.calls[0]["sidoName"],"서울")
    def test_error_status(self):
        client=AirKoreaClient("test",session=Session(result([],code="30")),delay=0)
        with self.assertRaises(APIError):client.fetch_region("서울")
    def test_request_budget(self):
        client=AirKoreaClient("test",session=Session(result([row("A")],2)),budget=1,delay=0)
        with self.assertRaises(RequestBudgetExceeded):client.fetch_region("서울")
    def test_pipeline_persistence(self):
        class Collector:
            used=0
            def __init__(self,fail=False):self.fail=fail
            def fetch_region(self,name):
                if self.fail:raise RuntimeError("temporary failure")
                self.used+=1
                return [row("중앙로" if name=="강원" else "A")]
        with TemporaryDirectory() as temp:
            folder=Path(temp)
            snap=run(Collector(),folder,regions=("서울","강원"),now=NOW)
            self.assertEqual(snap["summary"]["regions_fresh"],2)
            old=(folder/"latest.json").read_bytes()
            with self.assertRaises(RuntimeError):
                run(Collector(True),folder,regions=("서울","강원"),now=NOW)
            self.assertEqual((folder/"latest.json").read_bytes(),old)

if __name__=="__main__":unittest.main()
