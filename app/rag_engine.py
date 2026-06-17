import shutil
from pathlib import Path
from typing import Any, Dict, List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import Config


class LangChainDeepSeekRAG:
    """LangChain + ChromaDB + DeepSeek API 的 DR 知识库问答引擎。"""

    LESION_MAP = {
        "EX": {"cn": "硬性渗出", "color": "红色", "en": "Hard Exudates"},
        "HE": {"cn": "出血", "color": "绿色", "en": "Hemorrhages"},
        "MA": {"cn": "微动脉瘤", "color": "白色", "en": "Microaneurysms"},
        "SE": {"cn": "软性渗出", "color": "黄色", "en": "Soft Exudates"},
    }

    def __init__(self) -> None:
        self.knowledge_dir = Config.KNOWLEDGE_DIR
        self.vector_dir = Config.VECTOR_DB_DIR
        self.embedding_model_name = Config.EMBEDDING_MODEL
        self.top_k = Config.TOP_K

        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.embedding_model_name,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self.vector_store = self._create_vector_store()
        self.doc_count = self._collection_count()
        if self.doc_count == 0:
            self.rebuild_vector_db()

        self.llm = self._create_llm()

    @property
    def chunks(self) -> List[int]:
        """兼容旧版 /api/health 中的 len(rag.chunks)。"""
        return list(range(self.doc_count))

    def _create_vector_store(self) -> Chroma:
        self.vector_dir.mkdir(parents=True, exist_ok=True)
        return Chroma(
            collection_name=Config.CHROMA_COLLECTION,
            embedding_function=self.embeddings,
            persist_directory=str(self.vector_dir),
        )

    def _collection_count(self) -> int:
        try:
            return int(self.vector_store._collection.count())
        except Exception:
            return 0

    def _create_llm(self) -> ChatOpenAI | None:
        if not Config.DEEPSEEK_API_KEY or "替换成" in Config.DEEPSEEK_API_KEY:
            return None
        return ChatOpenAI(
            model=Config.DEEPSEEK_MODEL,
            api_key=Config.DEEPSEEK_API_KEY,
            base_url=Config.DEEPSEEK_BASE_URL,
            temperature=0.2,
            max_retries=2,
            timeout=60,
        )

    def _load_documents(self) -> List[Document]:
        if not self.knowledge_dir.exists():
            raise FileNotFoundError(f"知识库目录不存在：{self.knowledge_dir}")

        docs: List[Document] = []
        for path in sorted(self.knowledge_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8").strip()
            if not text:
                continue
            docs.append(Document(page_content=text, metadata={"source": path.name}))

        if not docs:
            raise FileNotFoundError(f"知识库目录中没有可读取的 .md 文件：{self.knowledge_dir}")
        return docs

    def rebuild_vector_db(self) -> Dict[str, Any]:
        """重新构建本地 Chroma 向量库。修改 knowledge_base 后可调用。"""
        if self.vector_dir.exists():
            shutil.rmtree(self.vector_dir)
        self.vector_dir.mkdir(parents=True, exist_ok=True)

        self.vector_store = self._create_vector_store()
        docs = self._load_documents()
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP,
            separators=["\n# ", "\n## ", "\n\n", "。", "；", "，", " ", ""],
        )
        splits = splitter.split_documents(docs)
        ids = [f"dr-doc-{i}" for i in range(len(splits))]
        self.vector_store.add_documents(splits, ids=ids)
        self.doc_count = self._collection_count()
        return {"doc_count": self.doc_count, "source_files": [d.metadata["source"] for d in docs]}

    def retrieve(self, question: str) -> List[Document]:
        return self.vector_store.similarity_search(question, k=self.top_k)

    def _format_docs(self, docs: List[Document]) -> str:
        if not docs:
            return "未检索到相关知识库内容。"
        blocks = []
        for i, doc in enumerate(docs, start=1):
            source = doc.metadata.get("source", "unknown")
            blocks.append(f"[资料{i} | {source}]\n{doc.page_content}")
        return "\n\n".join(blocks)

    def _format_patient_info(self, patient_info: Dict[str, Any]) -> str:
        if not patient_info:
            return "未提供患者信息。"
        return "；".join(f"{k}: {v}" for k, v in patient_info.items() if v not in [None, ""])

    def _normalize_segmentation(self, segmentation_result: Dict[str, Any]) -> Dict[str, bool]:
        normalized: Dict[str, bool] = {}
        for code in self.LESION_MAP:
            value = segmentation_result.get(code, False)
            if isinstance(value, dict):
                normalized[code] = bool(value.get("detected", False))
            else:
                normalized[code] = bool(value)
        return normalized

    def _format_segmentation(self, segmentation_result: Dict[str, Any]) -> str:
        normalized = self._normalize_segmentation(segmentation_result)
        lines = []
        for code, detected in normalized.items():
            item = self.LESION_MAP[code]
            status = "检测到" if detected else "未检测到"
            lines.append(f"{code} {item['cn']}（{item['color']}）：{status}")
        return "\n".join(lines)

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        if self.llm is None:
            return (
                "当前未配置 DeepSeek API Key，因此无法调用大模型生成回答。\n"
                "请复制 .env.example 为 .env，并填写 DEEPSEEK_API_KEY 后重新启动项目。"
            )
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", user_prompt),
        ])
        messages = prompt.format_messages()
        response = self.llm.invoke(messages)
        return str(response.content).strip()

    def ask(self, question: str, patient_info: Dict[str, Any] | None = None,
            segmentation_result: Dict[str, Any] | None = None) -> Dict[str, Any]:
        question = str(question or "").strip()
        if not question:
            return {"answer": "请输入问题。", "sources": []}

        docs = self.retrieve(question)
        context = self._format_docs(docs)
        patient_text = self._format_patient_info(patient_info or {})
        segmentation_text = self._format_segmentation(segmentation_result or {})

        system_prompt = (
            "你是糖尿病视网膜病变（DR）多病灶分割系统中的知识库问答助手。"
            "请严格基于给定知识库资料和当前分割结果回答。"
            "不要编造临床诊断结论，不要替代医生判断。"
            "回答要简洁、准确、适合参赛系统展示。"
            "如果资料不足，请明确说明。"
        )
        user_prompt = f"""
【用户问题】
{question}

【患者信息】
{patient_text}

【当前分割结果】
{segmentation_text}

【知识库检索内容】
{context}

请用中文回答。回答最后加一句：本系统结果仅作为辅助分析和展示参考，不能替代医生临床诊断。
""".strip()
        answer = self._call_llm(system_prompt, user_prompt)
        return {
            "answer": answer,
            "sources": [doc.metadata.get("source", "unknown") for doc in docs],
        }

    def explain_result(self, patient_info: Dict[str, Any] | None = None,
                       segmentation_result: Dict[str, Any] | None = None) -> Dict[str, Any]:
        segmentation_text = self._format_segmentation(segmentation_result or {})
        question = "请解释当前糖尿病视网膜病变四类病灶分割结果，并说明颜色对应关系。"
        docs = self.retrieve(question + " " + segmentation_text)
        context = self._format_docs(docs)

        system_prompt = (
            "你是 DR 多病灶分割系统的结果解释助手。"
            "请根据知识库和分割结果生成一段正式、简洁的结果说明。"
            "只能进行辅助解释，不要给出确诊、分级或治疗建议。"
        )
        user_prompt = f"""
【患者信息】
{self._format_patient_info(patient_info or {})}

【当前分割结果】
{segmentation_text}

【知识库检索内容】
{context}

请生成 120-180 字左右的中文说明，适合放在系统报告或参赛视频展示中。
""".strip()
        explanation = self._call_llm(system_prompt, user_prompt)
        return {
            "explanation": explanation,
            "sources": [doc.metadata.get("source", "unknown") for doc in docs],
        }

    def build_report_text(self, patient_info: Dict[str, Any] | None = None,
                          segmentation_result: Dict[str, Any] | None = None) -> str:
        patient_text = self._format_patient_info(patient_info or {})
        segmentation_text = self._format_segmentation(segmentation_result or {})
        explain = self.explain_result(patient_info or {}, segmentation_result or {}).get("explanation", "")

        return f"""# 糖尿病视网膜病变辅助分析报告

## 一、患者信息

{patient_text}

## 二、病灶分割结果

{segmentation_text}

## 三、AI 结果说明

{explain}

## 四、注意事项

本报告由糖尿病视网膜病变多病灶分割展示系统自动生成，仅作为辅助分析和展示参考，不能替代专业医生的临床诊断。
""".strip()


# 兼容旧代码中的类名引用。
SimpleDRRAG = LangChainDeepSeekRAG
