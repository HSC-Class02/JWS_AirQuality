"""Shared AirKorea configuration; never commit your API key."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "docs" / "data"
API_URL = "https://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty"
REGIONS = ("서울","부산","대구","인천","광주","대전","울산","세종","경기","강원","충북","충남","전북","전남","경북","경남","제주")
CHUNCHEON_STATIONS = ("중앙로","석사동","퇴계동","신사우동","온의동")
PAGE_SIZE = 300
MAX_REQUESTS = 25
HISTORY_DAYS = 60

def api_key():
    key = os.getenv("AIRKOREA_API_KEY","").strip()
    if not key:
        raise RuntimeError("AIRKOREA_API_KEY GitHub Secret이 설정되지 않았습니다.")
    return key
