"""知识库管理模块 - 文档解析、分块、Embedding、ChromaDB 存储"""
import os
from pathlib import Path
from typing import List, Optional
from langchain_core.documents import Document

from backend.config import config


class KnowledgeBaseManager:
    """知识库管理器：文档加载 → 分块 → Embedding → 向量存储"""

    def __init__(self):
        self._embedding_model = None
        self._chroma_client = None
        self._collection_name = config.get("vector_store.collection_name", "cs_knowledge_base")
        self._persist_dir = config.get("vector_store.persist_dir", "./data/chroma_db")
        self._chunk_size = config.get("chunking.chunk_size", 512)
        self._chunk_overlap = config.get("chunking.chunk_overlap", 64)

    @property
    def embedding_model(self):
        """懒加载 Embedding 模型"""
        if self._embedding_model is None:
            import os
            # 设置 HuggingFace 镜像源，解决国内网络访问问题
            os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
            from langchain_huggingface import HuggingFaceEmbeddings
            model_name = config.get("embedding.model_name", "BAAI/bge-large-zh-v1.5")
            device = config.get("embedding.device", "cpu")
            self._embedding_model = HuggingFaceEmbeddings(
                model_name=model_name,
                model_kwargs={"device": device},
                encode_kwargs={"normalize_embeddings": True},
            )
        return self._embedding_model

    @property
    def chroma_client(self):
        """懒加载 ChromaDB 客户端"""
        if self._chroma_client is None:
            from chromadb import PersistentClient
            os.makedirs(self._persist_dir, exist_ok=True)
            self._chroma_client = PersistentClient(path=self._persist_dir)
        return self._chroma_client

    def get_or_create_collection(self, collection_name: str = None):
        """获取或创建 ChromaDB 集合"""
        from langchain_chroma import Chroma
        name = collection_name or self._collection_name
        return Chroma(
            collection_name=name,
            embedding_function=self.embedding_model,
            client=self.chroma_client,
        )

    def load_document(self, file_path: str) -> List[Document]:
        """根据文件类型加载文档"""
        from langchain_community.document_loaders import (
            PyPDFLoader, TextLoader, Docx2txtLoader, UnstructuredMarkdownLoader,
        )
        ext = Path(file_path).suffix.lower()
        if ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif ext in (".md", ".markdown"):
            loader = UnstructuredMarkdownLoader(file_path)
        elif ext == ".txt":
            loader = TextLoader(file_path, encoding="utf-8")
        elif ext == ".docx":
            loader = Docx2txtLoader(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
        return loader.load()

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """文本分块"""
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self._chunk_size,
            chunk_overlap=self._chunk_overlap,
            separators=["\n\n", "\n", "。", "，", " ", ""],
        )
        return splitter.split_documents(documents)

    def build_knowledge_base(
        self,
        file_paths: List[str],
        collection_name: str = None,
    ) -> tuple[int, int]:
        """
        构建知识库：加载 → 分块 → Embedding → 存储
        返回: (文档数, 分块数)
        """
        all_documents = []
        for fp in file_paths:
            try:
                docs = self.load_document(fp)
                all_documents.extend(docs)
            except Exception as e:
                print(f"加载文件失败 [{fp}]: {e}")

        if not all_documents:
            return 0, 0

        chunks = self.split_documents(all_documents)

        vector_store = self.get_or_create_collection(collection_name)
        vector_store.add_documents(chunks)

        return len(all_documents), len(chunks)

    def list_knowledge_bases(self) -> List[dict]:
        """列出所有知识库"""
        collections = self.chroma_client.list_collections()
        result = []
        for col in collections:
            result.append({
                "name": col.name,
                "document_count": col.count(),
                "status": "active" if col.name == self._collection_name else "inactive",
            })
        return result

    def delete_collection(self, collection_name: str) -> bool:
        """删除知识库"""
        try:
            self.chroma_client.delete_collection(collection_name)
            return True
        except Exception as e:
            print(f"删除知识库失败: {e}")
            return False

    def get_document_count(self, collection_name: str = None) -> int:
        """获取知识库文档数量"""
        name = collection_name or self._collection_name
        try:
            col = self.chroma_client.get_collection(name)
            return col.count()
        except Exception:
            return 0


# 全局单例
kb_manager = KnowledgeBaseManager()