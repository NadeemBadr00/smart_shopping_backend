import os
import json
from typing import List, Optional, Dict
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
import google.generativeai as genai
import firebase_admin
from firebase_admin import credentials, firestore

# --- 1. CONFIGURATION & SETUP ---

# تحذير: يفضل استخدام متغيرات البيئة في الإنتاج (.env)
GEMINI_API_KEY = "AIzaSyC1YC5FFYe16W0QpfAA1PCDmwSlULPYwQw"

# إعداد مكتبة Gemini
genai.configure(api_key=GEMINI_API_KEY)

# إعداد نموذج Gemini
model = genai.GenerativeModel('gemini-2.5-flash-preview-09-2025')

# إعداد تطبيق FastAPI
app = FastAPI(
    title="Smart Shopping Assistant API",
    description="API لمساعد تسوق ذكي يدعم اللهجات العربية وتعدد المتاجر",
    version="1.0.0"
)

# --- 2. DATABASE SIMULATION (FIREBASE) ---

USE_REAL_DB = False 

# بيانات وهمية تحاكي هيكلية (Multi-tenant)
MOCK_DB = {
    "store_123": [
        {"id": "p1", "name": "ساعة رولكس دايتونا", "price": 25000, "category": "ساعات", "tags": ["فاخر", "رجالي"]},
        {"id": "p2", "name": "حقيبة شانيل كلاسيك", "price": 8000, "category": "حقائب", "tags": ["فاخر", "نسائي"]},
        {"id": "p3", "name": "عطر توم فورد عود", "price": 350, "category": "عطور", "tags": ["ع للجنسين", "مسائي"]},
        {"id": "p4", "name": "نظارة كارتييه", "price": 900, "category": "اكسسوارات", "tags": ["صيفي", "رسمي"]},
        {"id": "p5", "name": "حذاء نايكي جوردن", "price": 200, "category": "أحذية", "tags": ["رياضي", "شبابي"]}
    ],
    "store_456": [
        {"id": "p6", "name": "لابتوب ماك بوك برو", "price": 2000, "category": "الكترونيات", "tags": ["عمل", "تصميم"]}
    ]
}

def get_store_products(store_id: str):
    """جلب المنتجات الخاصة بمتجر معين (Multi-tenant Logic)"""
    if USE_REAL_DB:
        # هنا يتم وضع منطق الربط مع Firebase Admin SDK
        pass
    return MOCK_DB.get(store_id, [])

# --- 3. DATA MODELS (Pydantic) ---

class UserRequest(BaseModel):
    store_id: str = "store_123"
    user_message: str
    budget: Optional[float] = None
    history: Optional[List[Dict[str, str]]] = []

class ProductRecommendation(BaseModel):
    id: str
    name: str
    price: float
    reason: str

class AIResponse(BaseModel):
    assistant_reply: str
    recommendations: List[ProductRecommendation]
    total_bundle_price: float

# --- 4. ENDPOINTS ---

@app.get("/")
async def root():
    """صفحة ترحيبية تعرض حالة السيرفر"""
    return {
        "message": "Smart Shopping Assistant API is running 🚀",
        "documentation": "/docs",
        "status": "active"
    }

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    """منع ظهور خطأ 404 للأيقونة"""
    return {}

@app.post("/api/chat", response_model=AIResponse)
async def chat_endpoint(request: UserRequest):
    
    products = get_store_products(request.store_id)
    
    if not products:
        raise HTTPException(status_code=404, detail="Store not found or empty inventory")

    inventory_str = json.dumps(products, ensure_ascii=False)
    
    system_prompt = f"""
    You are a smart, luxurious shopping assistant for an e-commerce store.
    
    **Your Persona:**
    - You speak in a friendly, professional Arabic dialect (mix of Egyptian and Gulf).
    - You are a sales expert who knows how to cross-sell and up-sell based on budget.
    
    **Current Inventory:**
    {inventory_str}
    
    **User Input:**
    "{request.user_message}"
    
    **User Budget:** {request.budget if request.budget else "Not specified"}
    
    **Task:**
    1. Analyze user intent.
    2. Select matching products.
    3. Create a "Smart Bundle" fitting the budget.
    4. Respond in engaging Arabic.
    
    **Output Format (Strict JSON):**
    {{
        "assistant_reply": "text response here",
        "recommendations": [
            {{ "id": "p_id", "name": "p_name", "price": 0.0, "reason": "why you picked this" }}
        ],
        "total_bundle_price": 0.0
    }}
    """

    try:
        response = model.generate_content(
            system_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                response_mime_type="application/json"
            )
        )
        return json.loads(response.text)

    except Exception as e:
        print(f"Error calling Gemini: {e}")
        raise HTTPException(status_code=500, detail="AI Service Error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
