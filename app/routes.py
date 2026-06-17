from datetime import datetime
from pathlib import Path
from flask import Blueprint, jsonify, render_template, request

from .config import Config
from .rag_engine import LangChainDeepSeekRAG

bp = Blueprint("main", __name__)
rag = LangChainDeepSeekRAG()

# 演示账号。正式项目不要把账号密码写死在代码里。
DEMO_USERS = {
    "admin": "123456",
    "doctor": "123456",
    "student": "123456",
}


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "success": True,
        "message": "DR AI QA service is running.",
        "knowledge_chunks": rag.doc_count,
        "llm_model": Config.DEEPSEEK_MODEL,
        "embedding_model": Config.EMBEDDING_MODEL,
        "deepseek_ready": bool(Config.DEEPSEEK_API_KEY) and "替换成" not in Config.DEEPSEEK_API_KEY,
    })


@bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()

    if username in DEMO_USERS and DEMO_USERS[username] == password:
        return jsonify({
            "success": True,
            "message": "登录成功",
            "user": {"username": username},
        })
    return jsonify({"success": False, "message": "账号或密码错误"}), 401


@bp.route("/api/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = data.get("question", "")
    patient_info = data.get("patient_info", {})
    segmentation_result = data.get("segmentation_result", {})

    result = rag.ask(question, patient_info, segmentation_result)
    return jsonify({"success": True, "data": result})


@bp.route("/api/explain-result", methods=["POST"])
def explain_result():
    data = request.get_json(silent=True) or {}
    patient_info = data.get("patient_info", {})
    segmentation_result = data.get("segmentation_result", {})

    result = rag.explain_result(patient_info, segmentation_result)
    return jsonify({"success": True, "data": result})


@bp.route("/api/generate-report", methods=["POST"])
def generate_report():
    data = request.get_json(silent=True) or {}
    patient_info = data.get("patient_info", {})
    segmentation_result = data.get("segmentation_result", {})

    report_text = rag.build_report_text(patient_info, segmentation_result)
    Config.OUTPUT_DIR.mkdir(exist_ok=True)
    filename = f"dr_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    file_path = Config.OUTPUT_DIR / filename
    file_path.write_text(report_text, encoding="utf-8")

    return jsonify({
        "success": True,
        "data": {
            "report_text": report_text,
            "filename": filename,
        },
    })


@bp.route("/api/examples", methods=["GET"])
def examples():
    return jsonify({
        "success": True,
        "data": [
            "红色区域代表什么？",
            "EX、HE、MA、SE 分别是什么意思？",
            "微动脉瘤一般说明什么？",
            "请解释当前分割结果。",
            "这个系统生成的报告包括哪些内容？",
        ],
    })


@bp.route("/api/rebuild-kb", methods=["POST"])
def rebuild_kb():
    result = rag.rebuild_vector_db()
    return jsonify({"success": True, "message": "知识库重建完成", "data": result})
