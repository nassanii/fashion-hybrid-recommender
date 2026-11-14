import logging
import os
import time
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd

from backend.app.core.config import settings

logger = logging.getLogger(__name__)


def min_max_norm(score: float, min_val: float, max_val: float) -> float:
    """تطبيع القيم للمجال [0.0, 1.0] لدمج رياضي عادل"""
    if max_val == min_val:
        return 0.5
    return float(np.clip((score - min_val) / (max_val - min_val), 0.0, 1.0))


class RetrievalService:
    """
    Candidate Retrieval Service
    ----------------------------------------------------
    يحمّل نماذج الاسترجاع الثلاثة في الذاكرة (Popularity, Content-Based, CF)،
    وكل نموذج يرجع مرشحين بدرجات مطبّعة بين 0 و 1. لا يعرف شيئاً عن القمع أو الأوزان.
    """

    def __init__(self):
        self.is_ready = False
        self.load_models()

    def load_models(self):
        """تحميل النماذج لمرة واحدة فقط عند إقلاع الخدمة"""
        logger.info("Loading models into memory...")
        t0 = time.time()

        # 1. تحميل نموذج الرواج العام V1 (Popularity Baseline)
        pop_path = os.path.join(settings.MODELS_DIR, "popularity_baseline.parquet")
        self.df_pop = pd.read_parquet(pop_path)
        self.max_pop_score = float(self.df_pop["bayesian_score"].max())
        self.min_pop_score = float(self.df_pop["bayesian_score"].min())

        # درجات الرواج المطبّعة [0, 1] لكل السلع: تُحسب مرة واحدة هنا على العمود كاملاً
        # (Vectorization)، بدل حسابها صفاً صفاً بـ iterrows مع كل طلب.
        # الدرجات لا تتغير أثناء تشغيل السيرفر، فلا داعي لإعادة حسابها.
        # العمود محفوظ float32، فنحوّله float64 ليطابق الناتج حساب min_max_norm القديم بالضبط
        scores = self.df_pop["bayesian_score"].astype("float64")
        score_range = self.max_pop_score - self.min_pop_score
        if score_range == 0:
            normalized = pd.Series(0.5, index=scores.index)  # نفس سلوك min_max_norm
        else:
            normalized = ((scores - self.min_pop_score) / score_range).clip(0.0, 1.0)
        self.pop_norm_dict = dict(zip(self.df_pop["item_id"], normalized))

        # معرّفات السلع مرتبة من الأكثر رواجاً للأقل (الملف محفوظ مرتباً من نوتبوك 02)
        self.pop_ranked_ids = self.df_pop["item_id"].tolist()

        # 2. تحميل نموذج المحتوى نصوصياً V2 (Content-Based TF-IDF)
        cb_path = os.path.join(settings.MODELS_DIR, "content_based_tfidf.joblib")
        cb_artifact = joblib.load(cb_path)
        self.tfidf_matrix = cb_artifact["tfidf_matrix"]
        self.cb_item_to_idx = cb_artifact["item_to_idx"]
        self.cb_idx_to_item = cb_artifact["idx_to_item"]

        # 3. تحميل نموذج التصفية التشاركية V3 (Collaborative Filtering)
        cf_path = os.path.join(settings.MODELS_DIR, "collaborative_filtering.joblib")
        cf_artifact = joblib.load(cf_path)
        self.cf_item_factors = cf_artifact["item_factors"]
        self.cf_user_to_idx = cf_artifact["user_to_idx"]
        self.cf_idx_to_user = cf_artifact["idx_to_user"]
        self.cf_item_to_idx = cf_artifact["item_to_idx"]
        self.cf_idx_to_item = cf_artifact["idx_to_item"]
        self.cf_matrix = cf_artifact["interaction_matrix"]

        self.is_ready = True
        elapsed = time.time() - t0
        logger.info(
            f"All models loaded in {elapsed:.2f}s | Users known to CF: {len(self.cf_user_to_idx):,}"
        )

    def knows_user(self, user_id: Optional[str]) -> bool:
        """هل يعرف نموذج التصفية التشاركية هذا المستخدم؟"""
        return bool(user_id and user_id in self.cf_user_to_idx)

    def knows_item(self, item_id: Optional[str]) -> bool:
        """هل يعرف نموذج المحتوى هذه السلعة؟"""
        return bool(item_id and item_id in self.cb_item_to_idx)

    def normalized_pop_score(self, item_id: str) -> float:
        """
        درجة الرواج المطبّعة لأي سلعة (حتى لو لم تكن ضمن مرشحي الرواج).
        السلعة غير الموجودة في جدول الرواج تأخذ أقل درجة، وهي 0.0 بعد التطبيع.
        """
        return self.pop_norm_dict.get(item_id, 0.0)

    def retrieve_cf_candidates(self, user_id: str, top_n: int = 100) -> Dict[str, float]:
        """المرحلة 1: استرجاع مرشحي التصفية التشاركية عبر TruncatedSVD"""
        if user_id not in self.cf_user_to_idx:
            return {}

        u_idx = self.cf_user_to_idx[user_id]
        user_sparse = self.cf_matrix.getrow(u_idx)
        interacted_item_indices = set(user_sparse.indices)

        user_latent = user_sparse.dot(self.cf_item_factors)
        scores = self.cf_item_factors.dot(user_latent.T).flatten()
        for idx in interacted_item_indices:
            scores[idx] = -np.inf

        top_indices = np.argpartition(scores, -top_n)[-top_n:]
        top_indices = top_indices[np.argsort(-scores[top_indices])]
        s_min, s_max = scores[top_indices[-1]], scores[top_indices[0]]

        return {
            self.cf_idx_to_item[idx]: min_max_norm(scores[idx], s_min, s_max)
            for idx in top_indices if scores[idx] > -np.inf
        }

    def retrieve_cb_candidates(self, current_item_id: str, top_n: int = 100) -> Dict[str, float]:
        """المرحلة 1: استرجاع مرشحي المحتوى للقطعة الحالية عبر TF-IDF Cosine Similarity"""
        if current_item_id not in self.cb_item_to_idx:
            return {}

        q_idx = self.cb_item_to_idx[current_item_id]
        query_vec = self.tfidf_matrix[q_idx]
        sim_scores = self.tfidf_matrix.dot(query_vec.T).toarray().flatten()
        sim_scores[q_idx] = -1.0  # استبعاد السلعة المعروضة نفسها

        top_indices = np.argpartition(sim_scores, -top_n)[-top_n:]
        top_indices = top_indices[np.argsort(-sim_scores[top_indices])]

        return {
            self.cb_idx_to_item[idx]: float(np.clip(sim_scores[idx], 0.0, 1.0))
            for idx in top_indices if sim_scores[idx] > 0
        }

    def retrieve_pop_candidates(self, top_n: int = 100) -> Dict[str, float]:
        """
        المرحلة 1: استرجاع أكثر السلع رواجاً في المتجر.
        كل شيء محسوب مسبقاً في load_models، فهنا مجرد قراءة من القائمة والقاموس.
        """
        return {item_id: self.pop_norm_dict[item_id] for item_id in self.pop_ranked_ids[:top_n]}
