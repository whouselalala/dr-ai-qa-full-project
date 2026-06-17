from app.rag_engine import LangChainDeepSeekRAG


if __name__ == "__main__":
    rag = LangChainDeepSeekRAG()
    result = rag.rebuild_vector_db()
    print("知识库向量化完成：")
    print(result)
