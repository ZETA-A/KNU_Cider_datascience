# 전국 방문자 수 전처리 코드

## 사용방법

[한국관광공사_빅데이터_지역별 방문자수_GW](https://www.data.go.kr/data/15101972/openapi.do)에서 데이터를 신청하여 `preprocessing/.env` 파일에 API 키를 넣는다.

이후 아래 코드를 실행하여 종속성을 설치한다.

```python
python3 -m pip install -r requirements.txt
```

`collection_visitors.py`를 먼저 실행하여 데이터랩에서 데이터를 전부 다운받는다.


이후 `preprocess_visitors.py`에서 전처리를 시행한다.


결과는 `data/`폴더에 저장된다.
