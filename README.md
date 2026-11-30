# Air Quality Atlas

대한민국 17개 시도 대기질 데이터를 OpenAPI로 수집하고 GitHub Actions로 갱신하는 블루·네이비 대시보드입니다.

- 데이터: [한국환경공단 에어코리아](https://www.data.go.kr/data/15073861/openapi.do)
- 인증: Repository Settings → Secrets and variables → Actions → New repository secret, Name: `AIRKOREA_API_KEY`, Secret: 일반 인증키(디코딩)
- 자동화: Actions → Collect and analyze AirKorea observations → Run workflow
- 공개: Settings → Pages → Source: GitHub Actions

**API 키는 소스에 넣지 마세요.** 데이터는 첫 수집 전까지 수집 대기 상태입니다.
