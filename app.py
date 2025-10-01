from flask import Flask, request, jsonify
import requests, os
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

@app.route('/')
def home():
    return "✅ KCSC 필터링 서버 정상 작동"


# -----------------------------
# CodeList 전체 검색/필터링
# -----------------------------
@app.route('/kcsc_filter', methods=['GET'])
def kcsc_filter():
    try:
        kcsc_api_key = os.getenv("KCSC_API_KEY")
        query = request.args.get("query", "").strip()

        # 1. KCSC CodeList API 호출
        kcsc_url = f"https://kcsc.re.kr/OpenApi/CodeList?key={kcsc_api_key}"
        resp = requests.get(kcsc_url)
        if resp.status_code != 200:
            return jsonify({"error": "KCSC API 호출 실패"}), 500

        kcsc_data = resp.json()
        items = kcsc_data.get("items", kcsc_data.get("list", []))

        # 2. 검색 필터링
        if query:
            filtered = [
                item for item in items 
                if query.lower() in str(item.get("code", "")).lower()
                or query.lower() in str(item.get("title", "")).lower()
            ]
        else:
            filtered = items[:200]  # 기본적으로 앞부분 일부만 반환

        # 3. 구조화된 JSON (GPT가 요약하기 쉽게)
        structured = [
            {"code": item.get("code"), "title": item.get("title")}
            for item in filtered
        ]

        return jsonify({
            "query": query,
            "count": len(structured),
            "results": structured
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -----------------------------
# CodeViewer 상세 (특정 코드 ID)
# -----------------------------
@app.route('/kcsc_detail', methods=['GET'])
def kcsc_detail():
    try:
        kcsc_api_key = os.getenv("KCSC_API_KEY")
        code_id = request.args.get("code")

        if not code_id:
            return jsonify({"error": "code 파라미터 필요"}), 400

        kcsc_url = f"https://kcsc.re.kr/OpenApi/CodeViewer?key={kcsc_api_key}&code={code_id}"
        resp = requests.get(kcsc_url)
        if resp.status_code != 200:
            return jsonify({"error": "KCSC CodeViewer API 호출 실패"}), 500

        # CodeViewer 원문 그대로 반환 → Custom GPT에서 요약+체크리스트 생성
        return jsonify({
            "code": code_id,
            "raw_content": resp.text
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -----------------------------
# Full Summary용: CodeList 간단 정리 + 대표 코드 3개 추출
# -----------------------------
@app.route('/kcsc_full', methods=['GET'])
def kcsc_full():
    try:
        kcsc_api_key = os.getenv("KCSC_API_KEY")

        list_url = f"https://kcsc.re.kr/OpenApi/CodeList?key={kcsc_api_key}"
        resp = requests.get(list_url)
        if resp.status_code != 200:
            return jsonify({"error": "KCSC CodeList API 호출 실패"}), 500

        kcsc_data = resp.json()
        items = kcsc_data.get("items", kcsc_data.get("list", []))

        simplified = [{"code": item.get("code"), "title": item.get("title")} for item in items]

        # Custom GPT가 받으면 → 요약 + 중요 코드 선택 + CodeViewer 세부 요약을 이어서 실행 가능
        return jsonify({
            "list_preview": simplified[:100],   # 리스트 중 일부만 제공 (너무 크면 GPT 토큰 낭비)
            "note": "Custom GPT에서 list_preview를 요약하고 중요한 코드 3개를 선택 후 /kcsc_detail API로 상세 내용 조회 가능"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -----------------------------
# KCSC API 원본 응답 그대로 보기 (디버깅용)
# -----------------------------
@app.route('/kcsc_filter_raw', methods=['GET'])
def kcsc_filter_raw():
    try:
        kcsc_api_key = os.getenv("KCSC_API_KEY")
        kcsc_url = f"https://kcsc.re.kr/OpenApi/CodeList?key={kcsc_api_key}"
        resp = requests.get(kcsc_url)
        return resp.json(), resp.status_code
    except Exception as e:
        return str(e), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
