# 11개 제품의 원재료명에서 첨가물을 골라 products.json과 additive_check.csv로 저장한다.
# 분류는 Claude가 만든 초안이다. additive_check.csv를 보고 사람이 확인해야 한다.
import csv
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent

# 품목보고번호: (화면에 쓸 이름, 유형)
PRODUCTS = {
    "19860309018680": ("오뚜기 진라면 순한맛", "라면"),
    "19860360007203": ("올리브짜파게티", "라면"),
    "1984022101049": ("칠성사이다", "음료"),
    "1997061408357": ("코카콜라 제로", "음료"),
    "1978036800228": ("밀키스", "음료"),
    "2008040501561": ("스팸클래식", "햄·소시지"),
    "2008040501522": ("The더건강한미니비엔나소시지", "햄·소시지"),
    "1984022100896": ("홈런볼초코", "과자"),
    "20010549541132": ("쫄병 짜파게티맛", "과자"),
    "199805750012": ("메로나", "아이스크림"),
    "199805750019": ("투게더", "아이스크림"),
}

# 라벨에 적힌 이름 -> 통일한 이름
NAMED = {
    "변성전분": "변성전분", "면류첨가알칼리제": "면류첨가알칼리제", "구아검": "구아검",
    "비타민B2": "비타민B2", "카라멜색소": "카라멜색소", "효소처리스테비아": "효소처리스테비아",
    "5'-리보뉴클레오티드이나트륨": "5'-리보뉴클레오티드이나트륨",
    "이산화탄소": "이산화탄소", "탄산가스": "이산화탄소", "구연산": "구연산", "인산": "인산",
    "아스파탐": "아스파탐", "아세설팜칼륨": "아세설팜칼륨", "구연산삼나트륨": "구연산삼나트륨",
    "카페인": "카페인", "비타민C": "비타민C", "아질산나트륨": "아질산나트륨",
    "카라기난": "카라기난", "폴리인산나트륨": "폴리인산나트륨",
    "피로인산나트륨": "피로인산나트륨", "메타인산나트륨": "메타인산나트륨",
    "젖산나트륨": "젖산나트륨", "초산나트륨": "초산나트륨", "이산화규소": "이산화규소",
    "락색소": "락색소", "글리신": "글리신", "아라비아검": "아라비아검",
    "로커스트콩검": "로커스트콩검", "티바민B1염산염": "비타민B1염산염",  # 원문 오타
    "셀룰로오스검": "셀룰로오스검", "치자청색소": "치자청색소", "심황색소": "심황색소",
    "안나토색소": "안나토색소", "비트레드": "비트레드",
    "말티톨시럽": "말티톨액",  # 2024년 고시에서 품목명 변경
    "레몬라임향": "향료", "천연착향료": "향료", "합성착향료": "향료",
    "합성향료": "향료", "스모크향": "스모크향", "천연바닐라향": "향료",
}
# 물질 이름 없이 용도만 적힌 것
USE_ONLY = ["산도조절제", "향미증진제", "영양강화제", "유화제"]
# 첨가물 여부를 자료로 정하지 못한 것 (근거: check_11.csv)
# 글루텐, 덱스트린, 한천, 대두다당류, 유화유지, 콜라겐케이싱은 식품 원료로 보고 뺐다.
CHECK = ["난각분말", "난각칼슘", "야채발효균", "베지스테이블502"]


def tokens(raw):
    """원재료명을 (이름, 앞에 있던 글자, 시작 위치)으로 잘게 나눈다."""
    for m in re.finditer(r"[^,\[\]{}()/:]+", raw):
        name = re.sub(r"[\d.]+%$", "", m.group().strip(" .*●")).strip()
        for part in re.split(r"\s+(?=스프류)", name):
            if part:
                yield part, raw[:m.start()], m.start() + m.group().index(part)


data = json.loads((HERE / "check_result.json").read_text(encoding="utf-8"))
records = {i["prdlstReportNo"]: i for items in data.values() for i in items}

products, rows, others = [], [], {}
for number, (name, kind) in PRODUCTS.items():
    raw = records[number]["rawmtrl"]
    found, rest, marks = [], [], []
    for token, before, start in tokens(raw):
        if token in NAMED:
            status, title = "이름 표시", NAMED[token]
        elif token in USE_ONLY:
            # "면류첨가알칼리제(산도조절제)"처럼 이름 뒤 괄호는 용도 설명이므로 뺀다
            owner = re.search(r"([^,\[\]{}()/:]+)\($", before)
            if owner and owner.group(1).strip() in NAMED:
                continue
            status, title = "용도만 표시", token
        elif token in CHECK:
            status, title = "판단 보류", token
        else:
            rest.append(token)
            continue
        marks.append({"start": start, "end": start + len(token), "name": title})
        old = next((f for f in found if f["name"] == title and f["status"] == status), None)
        if old:
            old["count"] += 1
        else:
            found.append({"name": title, "label": token, "status": status, "count": 1})
    products.append({
        "id": number, "name": name, "type": kind,
        "legalType": records[number]["prdkind"], "raw": raw,
        "source": "HACCP 제품이미지 및 포장지표기정보", "labelChecked": False,
        "additives": found, "marks": marks,
    })
    others[name] = rest
    rows += [[kind, name, f["label"], f["name"], f["status"], f["count"], ""] for f in found]

(HERE / "products.json").write_text(
    json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8")
CHECK_FILE = HERE / "additive_check.csv"
filled = False
if CHECK_FILE.exists():
    with open(CHECK_FILE, encoding="utf-8-sig") as f:
        filled = any(r["확인(O/X)"].strip() for r in csv.DictReader(f))
if filled:
    print("확인 칸이 채워져 있어 additive_check.csv는 그대로 둡니다.")
else:
    with open(CHECK_FILE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["유형", "제품", "라벨 표기", "통일한 이름", "상태", "나온 횟수", "확인(O/X)"])
        w.writerows(rows)

if __name__ == "__main__":
    for p in products:
        print(f"\n[{p['type']}] {p['name']}")
        for s in ["이름 표시", "용도만 표시", "판단 보류"]:
            print(f"  {s}:", ", ".join(a["name"] for a in p["additives"] if a["status"] == s) or "-")
        print("  고르지 않은 것:", ", ".join(others[p["name"]]))
    print("\n상태별:", Counter(r[4] for r in rows))
