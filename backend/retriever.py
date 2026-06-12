"""混合检索引擎 - Dense 向量检索 + BM25 稀疏检索 + RRF 融合 + bge-reranker 精排"""
from typing import List
from collections import defaultdict
from langchain_core.documents import Document

from backend.config import config
from backend.kb_manager import kb_manager


class HybridRetriever:
    """混合检索器：Dense(语义) + Sparse(BM25) → RRF融合 → Reranker精排"""

    def __init__(self):
        self._reranker = None
        self._top_k_dense = config.get("retrieval.top_k_dense", 20)
        self._top_k_sparse = config.get("retrieval.top_k_sparse", 20)
        self._final_top_k = config.get("retrieval.final_top_k", 5)
        self._rrf_k = config.get("retrieval.rrf_k", 60)

    @property
    def reranker(self):
        """懒加载 bge-reranker"""
        if self._reranker is None:
            try:
                from FlagEmbedding import FlagReranker
                model_name = config.get("reranker.model_name", "BAAI/bge-reranker-large")
                use_fp16 = config.get("reranker.use_fp16", True)
                self._reranker = FlagReranker(model_name, use_fp16=use_fp16)
            except ImportError:
                print("警告: FlagEmbedding 未安装，reranker 将使用简单评分降级")
                self._reranker = None
        return self._reranker

    def _dense_retrieve(self, query: str, k: int = None) -> List[Document]:
        """语义向量检索 (Dense)"""
        k = k or self._top_k_dense
        vector_store = kb_manager.get_or_create_collection()
        return vector_store.similarity_search(query, k=k)

    def _sparse_retrieve(self, query: str, k: int = None) -> List[Document]:
        """BM25 关键词检索 (Sparse)"""
        import jieba
        from rank_bm25 import BM25Okapi

        k = k or self._top_k_sparse

        try:
            collection = kb_manager.chroma_client.get_collection(
                kb_manager._collection_name
            )
            all_data = collection.get()
            all_docs = all_data.get("documents", [])
            if not all_docs:
                return []
        except Exception:
            return []

        tokenized_docs = [list(jieba.cut(doc)) for doc in all_docs]
        bm25 = BM25Okapi(tokenized_docs)
        tokenized_query = list(jieba.cut(query))
        scores = bm25.get_scores(tokenized_query)

        indexed_scores = list(enumerate(scores))
        indexed_scores.sort(key=lambda x: x[1], reverse=True)
        top_indices = [idx for idx, _ in indexed_scores[:k]]

        metadatas = all_data.get("metadatas", [])
        results = []
        for idx in top_indices:
            doc = Document(
                page_content=all_docs[idx],
                metadata=metadatas[idx] if idx < len(metadatas) else {},
            )
            results.append(doc)
        return results

    def _rrf_fusion(
        self,
        dense_results: List[Document],
        sparse_results: List[Document],
    ) -> List[Document]:
        """RRF (Reciprocal Rank Fusion) 融合去重"""
        rrf_scores = defaultdict(float)
        doc_map = {}

        for rank, doc in enumerate(dense_results, start=1):
            doc_id = doc.page_content
            doc_map[doc_id] = doc
            rrf_scores[doc_id] += 1.0 / (self._rrf_k + rank)

        for rank, doc in enumerate(sparse_results, start=1):
            doc_id = doc.page_content
            if doc_id not in doc_map:
                doc_map[doc_id] = doc
            rrf_scores[doc_id] += 1.0 / (self._rrf_k + rank)

        sorted_doc_ids = sorted(rrf_scores, key=rrf_scores.get, reverse=True)
        return [doc_map[doc_id] for doc_id in sorted_doc_ids]

    def _rerank(self, query: str, documents: List[Document]) -> List[Document]:
        """bge-reranker 精排"""
        if not documents:
            return []

        if self.reranker is None:
            return documents[:self._final_top_k]

        pairs = [[query, doc.page_content] for doc in documents]
        try:
            scores = self.reranker.compute_score(pairs)
            if isinstance(scores, float):
                scores = [scores]
            ranked = sorted(
                zip(documents, scores), key=lambda x: x[1], reverse=True
            )
            return [doc for doc, _ in ranked[:self._final_top_k]]
        except Exception as e:
            print(f"Reranker 错误: {e}，使用降级方案")
            return documents[:self._final_top_k]

    def retrieve(self, query: str, top_k: int = None) -> List[Document]:
        """混合检索主流程"""
        final_k = top_k or self._final_top_k
        dense_results = self._dense_retrieve(query)
        sparse_results = self._sparse_retrieve(query)
        merged = self._rrf_fusion(dense_results, sparse_results)
        return self._rerank(query, merged)

    def get_context(self, query: str, top_k: int = None) -> str:
        """获取检索上下文"""
        docs = self.retrieve(query, top_k)
        return "\n\n---\n\n".join(
            [f"[来源] {doc.page_content}" for doc in docs]
        )


hybrid_retriever = HybridRetriever()