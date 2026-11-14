import os 
from pydantic import BaseModel


class Settings(BaseModel):
    PROJECT_NAME: str = "Fashion E-Commerce Recommendation Engine API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"



    # العناوين المسموح لها بالاتصال بالـ API من المتصفح (CORS)
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


    # تحديد مسار جذر المشروع ديناميكياً
    BASE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__) , ".." , ".." , ".."))


    # مسارات ملفات الذكاء الاصطناعي والموديلات
    MODELS_DIR: str = os.path.join(BASE_DIR , "ai" , "models")
    PROCESSED_DIR : str = os.path.join(BASE_DIR , "ai" , "data" , "processed")

    # مسار قاعدة بيانات التفاعل اللحظي (SQLite)
    DATABASE_PATH: str = os.path.join(BASE_DIR, "backend", "interactions.db")


    # ثوابت تشغيل القمع الخماسي المعتمدة
    DEFAULT_TOP_K: int = 10
    # عدد المرشحين من كل نموذج في المرحلة 1. قياس T-05: في الـ cold start يبقى 61 من 100
    # بعد قواعد العمل، وهذا يكفي لـ top_k=50. كبّره إذا ظهر إنذار "Returned X of Y" في الـ log.
    CANDIDATE_POOL_SIZE: int = 100
    MAX_PER_BRAND: int = 2
    MIN_PRICE: float = 1.0

    
# كائن إعدادات عام مستخدم في كامل النظام
settings = Settings()
    




