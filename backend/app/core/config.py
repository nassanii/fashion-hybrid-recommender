import os 
from pydantic import BaseModel


class Settings(BaseModel):
    PROJECT_NAME: str = "Fashion E-Commerce Recommendation Engine API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"



    # العناوين المسموح لها بالاتصال بالـ API من المتصفح (CORS)
    # Origins allowed to call the API from a browser (CORS)
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


    # تحديد مسار جذر المشروع ديناميكياً
    # Resolve the project root path dynamically
    BASE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__) , ".." , ".." , ".."))


    # مسارات ملفات الذكاء الاصطناعي والموديلات
    # Paths to the AI data and model files
    MODELS_DIR: str = os.path.join(BASE_DIR , "ai" , "models")
    PROCESSED_DIR : str = os.path.join(BASE_DIR , "ai" , "data" , "processed")

    # مسار قاعدة بيانات التفاعل اللحظي (SQLite)
    # Path to the real-time interactions database (SQLite)
    DATABASE_PATH: str = os.path.join(BASE_DIR, "backend", "interactions.db")


    # ثوابت تشغيل القمع الخماسي المعتمدة
    # Operating constants of the 5-stage funnel
    DEFAULT_TOP_K: int = 10
    # عدد المرشحين من كل نموذج في المرحلة 1. قياس T-05: في الـ cold start يبقى 61 من 100
    # بعد قواعد العمل، وهذا يكفي لـ top_k=50. كبّره إذا ظهر إنذار "Returned X of Y" في الـ log.
    # Candidates taken from each model in stage 1. T-05 measurement: in cold start, 61 of 100
    # survive the business rules, enough for top_k=50. Raise it if "Returned X of Y" warnings appear in the log.
    CANDIDATE_POOL_SIZE: int = 100
    MAX_PER_BRAND: int = 2
    MIN_PRICE: float = 1.0

    
# كائن إعدادات عام مستخدم في كامل النظام
# Global settings object used across the whole system
settings = Settings()
    




