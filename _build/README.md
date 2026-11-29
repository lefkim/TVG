# 테오화랑 사이트 원본 (_build)

2026.11.29 복원판. 9월 이후 원본이 사라져, 배포된 HTML에서 데이터를 되살리고
생성기를 다시 맞췄습니다. 다시 빌드하면 배포본과 똑같은 페이지가 나오는 것을 파일 단위로 확인했습니다.

## 고치는 법

1. `content/` 안의 JSON을 고칩니다.
2. 사이트 폴더(이 `_build`의 바로 위)에서 실행합니다.

```
python3 _build/build.py            # 페이지를 다시 씁니다
python3 _build/build.py --check    # 쓰지 않고, 바뀔 파일 목록만 봅니다
```

3. **HTML과 `_build`를 함께** 올립니다. 원본을 빼고 HTML만 올리면 이번처럼 원본이 사라집니다.

HTML을 직접 고치지 마세요. 다음 빌드 때 덮어써집니다.
`404.html`, `robots.txt`, `assets/`는 빌드가 건드리지 않습니다.

## 파일

| 파일 | 내용 |
|---|---|
| `content/site.json` | 화랑 정보, 메뉴, 검색 노출(`indexable`), 구조화 데이터 |
| `content/about.json` · `about_en.json` | 화랑 소개 (국문 · 영문) |
| `content/exhibitions/*.json` | 전시 하나에 파일 하나 |
| `content/artists/*.json` | 작가 하나에 파일 하나 |
| `content/visit.json` · `guide.json` · `rental.json` | 오시는 길 · 가이드 테오 · 대관 문의 |
| `images.json` | 이미지 목록 (원본 크기, 만들어진 폭). 자동 갱신 |
| `images/` | 새 원본 사진을 넣는 곳 |
| `templates/` | 로고, 달항아리 SVG |

## 새 전시 올리기

1. 원본 사진을 `images/exhibitions/<slug>/view-01.jpg`처럼 넣습니다.
2. `content/exhibitions/<slug>.json`을 만듭니다. 기존 파일 하나를 복사해 고치는 게 가장 쉽습니다.
3. 빌드하면 400/800/1400 폭 이미지가 사이트 `images/`에 만들어지고 `images.json`에 기록됩니다.

전시 상태(예정 · 진행 중 · 종료)와 홈 화면은 **날짜로 자동 결정**됩니다.
전시가 끝난 뒤 한 번 다시 빌드하면 "종료"가 붙습니다.

## 데이터 메모

- 전시 `participants`: 작가 slug(`kim-intae`)는 작가 페이지로 링크되고, 이름(`오세문`)은 글자로 나옵니다.
- 전시 `artists`: "테오화랑과 함께한 전시"를 만드는 목록입니다.
- 서문은 `statement_html`(그대로 넣는 HTML) 또는 `statement_ko`(문단 목록) 중 하나로 씁니다.
- 가이드 항목에 `"hidden": true`를 넣으면 화면에서 감춰집니다. 지금은 화장실 항목이 내용이 비어 감춰져 있습니다.
- 작가 `born`이 비어 있으면 생년 줄이 나오지 않습니다.
