"""OpenAPI client with strict request budget and response validation."""
import logging
import time
import requests
from .config import API_URL, PAGE_SIZE, MAX_REQUESTS
LOG = logging.getLogger(__name__)

class APIError(RuntimeError): pass
class RequestBudgetExceeded(APIError): pass

class AirKoreaClient:
    def __init__(self, key, *, budget=MAX_REQUESTS, session=None, delay=0.2):
        self.key = key
        self.budget = budget
        self.used = 0
        self.session = session or requests.Session()
        self.delay = delay
        self.session.headers.update({"User-Agent":"AirQualityAtlas/1.0"})

    def _get(self, region, page):
        if self.used >= self.budget:
            raise RequestBudgetExceeded("일일 요청 한도를 보호하기 위해 이번 실행을 중단했습니다")
        self.used += 1
        if self.delay: time.sleep(self.delay)
        params = {"serviceKey":self.key, "returnType":"json", "numOfRows":PAGE_SIZE,
                  "pageNo":page, "sidoName":region, "ver":"1.0"}
        try:
            res = self.session.get(API_URL,params=params,timeout=30)
            res.raise_for_status()
            payload = res.json()
        except (requests.RequestException,ValueError) as ex:
            raise APIError(f"{region} 통신/JSON 오류 ({type(ex).__name__})") from ex
        envelope = payload.get("response") if isinstance(payload,dict) else None
        if not isinstance(envelope,dict):
            raise APIError(f"{region} 예상하지 못한 응답 형식")
        header = envelope.get("header") or {}
        if str(header.get("resultCode")) not in ("00","0"):
            raise APIError(f"{region} API 코드 {header.get('resultCode')}: {header.get('resultMsg')}")
        body=envelope.get("body")
        if not isinstance(body,dict):
            raise APIError(f"{region} API 응답에 body가 없습니다")
        return body

    def fetch_region(self, region):
        rows=[];page=1
        while True:
            body=self._get(region,page)
            batch=body.get("items") or []
            if isinstance(batch,dict):batch=batch.get("item") or []
            if not isinstance(batch,list):raise APIError("items 형식 오류")
            rows.extend(batch)
            try:total=int(body.get("totalCount",len(rows)))
            except (ValueError,TypeError):total=len(rows)
            if len(rows)>=total or not batch:break
            page+=1
        if not rows:raise APIError(f"{region} 측정소 자료가 없습니다")
        LOG.info("%s %s records, %s requests",region,len(rows),self.used)
        return rows
