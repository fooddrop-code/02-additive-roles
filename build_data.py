# 제품, 역할, 첨가물 설명, 사진 주소를 합쳐 화면에서 읽는 data.js를 만든다.
# 제품이나 역할을 고친 뒤 이 파일을 실행하면 화면에 반영된다.
import json
from pathlib import Path

HERE = Path(__file__).parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def records(x):
    """조회 결과 안에서 제품 기록만 차례로 꺼낸다."""
    if isinstance(x, dict) and "prdlstReportNo" in x:
        yield x
    elif isinstance(x, (dict, list)):
        for v in x.values() if isinstance(x, dict) else x:
            yield from records(v)


products, roles, about = read("products.json"), read("roles.json"), read("about.json")
photos = {}
for r in records(read("check_result.json")):
    url = (r.get("imgurl1") or "").strip().replace("http://", "https://", 1)
    photos.setdefault(str(r["prdlstReportNo"]), url)
for p in products:
    p["photo"] = photos.get(p["id"], "")
    for a in p["additives"]:
        if a["status"] == "이름 표시" and a["name"] not in about:
            print("설명 없음:", a["name"])

data = json.dumps({"products": products, "roles": roles, "about": about}, ensure_ascii=False, indent=1)
(HERE / "data.js").write_text("const DATA = " + data + ";\n", encoding="utf-8")
print(f"data.js 저장: 제품 {len(products)}개, 사진 {sum(bool(p['photo']) for p in products)}개, 역할 {len(roles)}개, 설명 {len(about)}개")
