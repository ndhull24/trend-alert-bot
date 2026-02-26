from typing import Dict, Any, Tuple, List
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

class RelevanceScorer:
    def __init__(self):
        self.model = SentenceTransformer(MODEL_NAME)

    def _cosine(self, a: np.ndarray, b: np.ndarray) -> float:
        a = a / (np.linalg.norm(a) + 1e-9)
        b = b / (np.linalg.norm(b) + 1e-9)
        return float(np.dot(a, b))

    def score(self, item: Dict[str, Any], watch: Dict[str, Any]) -> Tuple[float, str]:
        title = (item.get("title") or "").lower()
        summary = (item.get("summary") or "").lower()
        text = f"{item.get('title','')} \n {item.get('summary','')}".strip()

        companies = [c.lower() for c in watch.get("companies", [])]
        industries = [i.lower() for i in watch.get("industries", [])]
        keywords = [k.lower() for k in watch.get("keywords", [])]

        # 1) Keyword/company matching (fast signal)
        hits: List[str] = []
        for c in companies:
            if c and (c in title or c in summary):
                hits.append(f"company:{c}")
        for k in keywords:
            if k and (k in title or k in summary):
                hits.append(f"keyword:{k}")
        for i in industries:
            if i and (i in title or i in summary):
                hits.append(f"industry:{i}")

        keyword_score = min(1.0, 0.15 * len(hits))  # 0.15 per hit, capped

        # 2) Embedding similarity vs watchlist “profile”
        profile = " | ".join(watch.get("companies", []) + watch.get("industries", []) + watch.get("keywords", []))
        emb_item = self.model.encode([text], normalize_embeddings=True)[0]
        emb_prof = self.model.encode([profile], normalize_embeddings=True)[0]
        sim = float(np.dot(emb_item, emb_prof))  # cosine since normalized

        # 3) Combine -> confidence
        # sim is ~[-1..1] but typically [0..1] for related text; map gently
        sim_score = max(0.0, min(1.0, (sim + 0.05)))  # small bias upward
        confidence = 0.55 * sim_score + 0.45 * keyword_score

        reason = f"sim={sim_score:.2f}, keyword_score={keyword_score:.2f}, hits={hits[:8]}"
        return confidence, reason
