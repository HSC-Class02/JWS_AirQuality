# Air Quality Atlas — 대한민국 대기질 자동분석

한국환경공단 에어코리아 API를 이용한 전국 17개 시도 실시간 측정소 대시보드입니다.
Python → GitHub Actions → JSON → GitHub Pages 구조입니다.

## 시작하기

1. 저장소 Settings → Secrets and variables → Actions → New repository secret
   - Name: AIRKOREA_API_KEY
   - Secret: 공공데이터포털에서 발급받은 일반 인증키(디코딩)
2. Actions → Collect and analyze AirKorea observations → Run workflow
3. Settings → Pages → Build and deployment → Source: GitHub Actions
4. Actions → Deploy Air Quality Atlas → Run workflow

Pages 공개 주소 (배포 이후): https://hsc-class02.github.io/JWS_AirQuality/

## 로컬 실행
Python 3.11 이상에서 requests 패키지를 설치한 뒤 환경변수 AIRKOREA_API_KEY를 설정하고 다음 명령을 실행합니다.

    pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python -m src.pipeline --test-region 서울
    python -m src.pipeline
    python -m http.server 8000 --directory docs

브라우저 주소: http://localhost:8000/

## 데이터 품질과 갱신
- 전국 17개 시도를 2시간마다 수집 (12회/일)
- 1회 실행당 최대 25회 요청, 정기 실행 기준 최대 300회/일
- 실패 지역은 stale 또는 unavailable 표시, 전국 평균에서 제외
- 6시간 초과 측정값과 결측치를 평균에서 제외
- 최근 60일 자체 수집 추세 유지
- 지역/전국 평균은 측정소 산술평균이며 인구 가중 평균이 아닙니다.
- 첫 수집 전에는 실제 데이터나 가상 수치가 표시되지 않습니다.

## 원본 출처
https://www.data.go.kr/data/15073861/openapi.do

API 키는 GitHub Secret으로만 저장하고 공개 코드나 채팅에 공유하지 마세요.
