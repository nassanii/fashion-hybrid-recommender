from fastapi import APIRouter 
from fastapi import Request
from backend.app.schemas.recommendation import RecommendationResponse

router = APIRouter()

@router.get("/recommendations" , response_model= RecommendationResponse)

def recommend( requests: Request  ,  user_id:str | None = None ,current_item_id:str | None = None , top_k :int = 10 ):
    recommender = requests.app.state.recommender
    results , metadata = recommender.get_recommendations(user_id= user_id , current_item_id=current_item_id , top_k= top_k)
    return {"results" : results  , "metadata" : metadata}




