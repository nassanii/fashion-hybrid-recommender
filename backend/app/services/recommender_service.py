import os
import time
import joblib
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from backend.app.core.config import settings


class RecommenderService:
    """
    Production Recommender Service Interface
    ----------------------------------------------------
    تغليف القمع الخماسي المعتمد وتحميل كافة النماذج في الذاكرة
    لضمان استجابة استعلام فائقة السرعة (< 15ms).
    """

    def __init__(self):
        self.is_ready = False
        self.load_artifacts()

    def load_artifacts(self):
        """تحميل النماذج وقواميس الذاكرة لمرة واحدة فقط عند إقلاع الخدمة"""
        print("[RecommenderService] Loading models into memory...")
        t0 = time.time()

        # 1. تحميل نموذج الرواج العام V1 (Popularity Baseline)
        pop_path = os.path.join(settings.MODELS_DIR, "popularity_baseline.parquet")
        self.df_pop = pd.read_parquet(pop_path)
        self.pop_score_dict = dict(zip(self.df_pop["item_id"], self.df_pop["bayesian_score"]))
        self.max_pop_score = float(self.df_pop["bayesian_score"].max())
        self.min_pop_score = float(self.df_pop["bayesian_score"].min())
        self.top_pop_100 = self.df_pop.head(100)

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

        # 4. قاموس تفاصيل السلع فائق السرعة في الذاكرة (186k Items)
        products_path = os.path.join(settings.PROCESSED_DIR, "products.parquet")
        df_products = pd.read_parquet(products_path)
        self.product_meta_dict = df_products.drop_duplicates("item_id").set_index("item_id")[
            ["title", "brand", "price", "image_url"]
        ].to_dict("index")

        self.is_ready = True
        elapsed = time.time() - t0
        print(f"[RecommenderService] All models loaded successfully in {elapsed:.2f}s!")
        print(f"   Catalog: {len(self.product_meta_dict):,} items | Users: {len(self.cf_user_to_idx):,}")

    def min_max_norm(self, score: float, min_val: float, max_val: float) -> float:
        """تطبيع القيم للمجال [0.0, 1.0] لدمج رياضي عادل"""
        if max_val == min_val:
            return 0.5
        return float(np.clip((score - min_val) / (max_val - min_val), 0.0, 1.0))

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
            self.cf_idx_to_item[idx]: self.min_max_norm(scores[idx], s_min, s_max)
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
        """المرحلة 1: استرجاع أكثر السلع رواجاً في المتجر"""
        top_df = self.top_pop_100.head(top_n) if top_n <= 100 else self.df_pop.head(top_n)
        return {
            row["item_id"]: self.min_max_norm(row["bayesian_score"], self.min_pop_score, self.max_pop_score)
            for _, row in top_df.iterrows()
        }

    def get_recommendations(
        self,
        user_id: Optional[str] = None,
        current_item_id: Optional[str] = None,
        top_k: int = settings.DEFAULT_TOP_K,
        session_exclude_ids: Optional[List[str]] = None,
        purchased_item_ids: Optional[List[str]] = None,
        out_of_stock_ids: Optional[List[str]] = None,
        max_per_brand: int = settings.MAX_PER_BRAND,
        min_price: float = settings.MIN_PRICE,
    ) -> Tuple[List[dict], dict]:
        """
        واجهة القمع الخماسي المعتمدة للإنتاج (5-Stage Production Recommender)
        """
        t_start = time.time()
        session_exclude = set(session_exclude_ids or [])
        out_of_stock = set(out_of_stock_ids or [])
        purchased = set(purchased_item_ids or [])

        if current_item_id:
            session_exclude.add(current_item_id)

        is_known_user = bool(user_id and user_id in self.cf_user_to_idx)
        has_current_item = bool(current_item_id and current_item_id in self.cb_item_to_idx)

        # -------------------------------------------------------------
        # الأوزان التكيفية المعتمدة (Optimal Grid Search Weights)
        # -------------------------------------------------------------
        if is_known_user and has_current_item:
            alpha, beta, gamma = 0.60, 0.30, 0.10  # Context Heavy (أعلى دقة و NDCG)
            scenario = "Registered User + Active Item"
        elif is_known_user and not has_current_item:
            alpha, beta, gamma = 0.85, 0.00, 0.15  # Home Feed لمستخدم مسجل
            scenario = "Registered User (Home Feed)"
        elif not is_known_user and has_current_item:
            alpha, beta, gamma = 0.00, 0.75, 0.25  # زائر مجهول يتصفح قطعة
            scenario = "Cold Start User + Active Item"
        else:
            alpha, beta, gamma = 0.00, 0.00, 1.00  # زائر جديد كلياً
            scenario = "Pure Cold Start (Global Popularity)"

        # 
        # STAGE 1: Candidate Generation (Retrieval Pool)

        
        cf_pool = self.retrieve_cf_candidates(user_id, 100) if alpha > 0 else {}
        cb_pool = self.retrieve_cb_candidates(current_item_id, 100) if beta > 0 else {}
        pop_pool = self.retrieve_pop_candidates(100) if gamma > 0 else {}
        candidate_pool = set(cf_pool.keys()) | set(cb_pool.keys()) | set(pop_pool.keys())

        # STAGE 2: Adaptive Linear Fusion
        
        fused_candidates = []
        for item in candidate_pool:
            s_cf = cf_pool.get(item, 0.0)
            s_cb = cb_pool.get(item, 0.0)
            s_pop = pop_pool.get(
                item,
                self.min_max_norm(
                    self.pop_score_dict.get(item, self.min_pop_score),
                    self.min_pop_score,
                    self.max_pop_score,
                ),
            )
            base_score = (alpha * s_cf) + (beta * s_cb) + (gamma * s_pop)
            fused_candidates.append({
                "item_id": item,
                "base_score": base_score,
                "cf_score": s_cf,
                "cb_score": s_cb,
                "pop_score": s_pop,
            })

        
        # STAGE 3: Contextual Re-Ranking & Session Deduplication
        
        ranked_candidates = []
        for cand in fused_candidates:
            item = cand["item_id"]
            if item in session_exclude:
                continue
            quality_boost = 1.0 + (0.05 * cand["pop_score"])
            boosted = (cand["base_score"] * quality_boost) / 1.05
            cand["final_score"] = float(np.clip(boosted, 0.0, 1.0))
            ranked_candidates.append(cand)

        ranked_candidates.sort(key=lambda x: x["final_score"], reverse=True)

       
        # STAGE 4: Strict Business Rules & Title Deduplication
        
        valid_items = []
        brand_counts = {}
        seen_titles = set()

        for cand in ranked_candidates:
            item = cand["item_id"]
            if item not in self.product_meta_dict:
                continue

            meta = self.product_meta_dict[item]
            title = meta.get("title", "")
            image_url = meta.get("image_url", "")
            price = meta.get("price", None)

            if not title or pd.isna(title) or not image_url or pd.isna(image_url):
                continue
            if price is None or pd.isna(price) or float(price) < min_price:
                continue
            if item in out_of_stock or item in purchased:
                continue

            # استبعاد تطابق العناوين والخيارات المكررة
            norm_title = " ".join(title.strip().lower().split())
            if norm_title in seen_titles:
                continue

            # نافذة تنوع الماركات
            brand = meta.get("brand", "Generic")
            if brand_counts.get(brand, 0) >= max_per_brand and brand != "Generic":
                continue

            seen_titles.add(norm_title)
            brand_counts[brand] = brand_counts.get(brand, 0) + 1
            cand["title"] = title
            cand["brand"] = brand
            cand["price"] = float(price)
            cand["image_url"] = image_url
            valid_items.append(cand)

       
        # STAGE 5: Final Top-K Slice & Delivery
        
        top_items = valid_items[:top_k]
        latency_ms = round((time.time() - t_start) * 1000, 2)

        results = [
            {
                "item_id": it["item_id"],
                "title": it["title"],
                "brand": it["brand"],
                "price": it["price"],
                "image_url": it["image_url"],
                "hybrid_score": round(it["final_score"], 4),
                "cf_score": round(it["cf_score"], 4),
                "cb_score": round(it["cb_score"], 4),
                "pop_score": round(it["pop_score"], 4),
            }
            for it in top_items
        ]

        metadata = {
            "scenario": scenario,
            "weights": {"alpha_cf": alpha, "beta_cb": beta, "gamma_pop": gamma},
            "candidates_evaluated": len(candidate_pool),
            "latency_ms": latency_ms,
        }
        return results, metadata


