import json
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
KEY = urllib.parse.unquote((HERE.parent / "key.txt").read_text(encoding="utf-8-sig").strip())
URL = "https://apis.data.go.kr/B553748/CertImgListServiceV3/getCertImgListServiceV3"

SEARCH = {
    "라면": ["진라면", "신라면", "짜파게티"],
    "음료": ["칠성사이다", "코카콜라", "밀키스"],
    "햄·소시지": ["스팸", "비엔나", "프랑크"],
    "과자": ["새우깡", "홈런볼", "포카칩"],
    "아이스크림": ["메로나", "투게더", "월드콘"],
}


def search(name):
    query = urllib.parse.urlencode({
        "serviceKey": KEY, "returnType": "json",
        "prdlstNm": name, "pageNo": 1, "numOfRows": 10,
    })
    text = ""
    for _ in range(3):  # 응답이 늦으면 최대 3번까지 시도
        try:
            with urllib.request.urlopen(f"{URL}?{query}", timeout=15) as res:
                text = res.read().decode("utf-8")
            break
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            break
        except OSError:
            continue
    if not text:
        return "응답 없음 -", []
    try:
        body = json.loads(text)["body"]
    except (ValueError, KeyError):
        raise SystemExit("요청 실패:\n" + text[:500])
    items = body.get("items") or []
    return body.get("totalCount"), [i.get("item", i) for i in items]


# 한 번에 4개씩 요청해서 기다리는 시간을 줄인다
all_names = [name for names in SEARCH.values() for name in names]
with ThreadPoolExecutor(4) as pool:
    found = dict(zip(all_names, pool.map(search, all_names)))

result = {}
for kind, names in SEARCH.items():
    print(f"\n===== {kind} =====")
    for name in names:
        total, items = found[name]
        result[name] = items
        print(f"\n[{name}] 검색 결과 {total}건")
        for item in items:
            print(" -", item.get("prdlstNm"), "/", item.get("prdkind"), "/", item.get("manufacture"))
            print("   원재료:", (item.get("rawmtrl") or "없음")[:300])

(HERE / "check_result.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print("\n저장 완료: check_result.json")
