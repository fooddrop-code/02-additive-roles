# 제품, 역할, 첨가물 설명, 사진 주소, 모구 앱의 도감(mogu.json)을 합쳐 화면에서 읽는 data.js를 만든다.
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


products, roles, about, mogu = (read(f) for f in ("products.json", "roles.json", "about.json", "mogu.json"))
photos = {}
for r in records(read("check_result.json")):
    url = (r.get("imgurl1") or "").strip().replace("http://", "https://", 1)
    photos.setdefault(str(r["prdlstReportNo"]), url)
for p in products:
    p["photo"] = photos.get(p["id"], "")
    for a in p["additives"]:
        if a["status"] == "이름 표시" and a["name"] not in about:
            print("설명 없음:", a["name"])

# 도감: 첨가물마다 설명, 공식 용도, 라벨에 적히는 다른 이름, 평가 자료를 한곳에 모은다
additives = []
for name, info in {**about, **mogu["newAdditives"]}.items():
    uses = list(info.get("uses", []))
    for r in roles:
        if r["additive"] == name:
            uses += [u for u in r["officialUse"] if u not in uses]
    names = list(info.get("aliases", [])) + mogu["aliases"].get(name, [])
    for p in products:
        names += [a["label"] for a in p["additives"] if a["name"] == name]
    names = sorted({x for label in names for x in label.split("|")} - {name})
    additives.append({"name": name, "text": info["text"], "sources": info["sources"], "uses": uses,
                      "aliases": names, "evaluation": mogu["evaluations"].get(name)})

data = json.dumps({"products": products, "roles": roles, "additives": additives}, ensure_ascii=False, indent=1)
(HERE / "data.js").write_text("const DATA = " + data + ";\n", encoding="utf-8")
print(f"data.js 저장: 첨가물 {len(additives)}종, 제품 {len(products)}개, 역할 {len(roles)}개, "
      f"평가 자료 {sum(bool(a['evaluation']) for a in additives)}종")
