from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
import os
import httpx
import uuid

app = FastAPI()

# CORS configuration
cors_origins = os.environ.get('CORS_ORIGINS', '*').split(',')
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# Pydantic Models
class BitcoinPurchase(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    data_compra: str  # ISO date string
    valor_usd: float
    quantidade_satoshi: int
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class BitcoinPurchaseCreate(BaseModel):
    data_compra: str
    valor_usd: float
    quantidade_satoshi: int

class BitcoinPrice(BaseModel):
    price_usd: float
    last_updated: str

class DashboardData(BaseModel):
    bitcoin_price: float
    total_purchases: int
    total_invested_usd: float
    total_satoshi: int
    current_value_usd: float
    profit_loss_usd: float
    profit_loss_percentage: float
    purchases: List[BitcoinPurchase]

# Helper functions
def prepare_for_mongo(data):
    """Convert Pydantic model to MongoDB-safe dict"""
    if isinstance(data, dict):
        return data
    return data.dict()

# API Endpoints
@app.get("/")
async def root():
    return {"message": "Bitcoin Dashboard API"}

@app.get("/api/bitcoin-price", response_model=BitcoinPrice)
async def get_bitcoin_price():
    """Get current Bitcoin price from CoinGecko API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_last_updated_at=true"
            )
            data = response.json()
            
            return BitcoinPrice(
                price_usd=data["bitcoin"]["usd"],
                last_updated=datetime.now(timezone.utc).isoformat()
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao buscar preço do Bitcoin: {str(e)}")

@app.post("/api/purchases", response_model=BitcoinPurchase)
async def create_purchase(purchase: BitcoinPurchaseCreate):
    """Create a new Bitcoin purchase record"""
    try:
        new_purchase = BitcoinPurchase(**purchase.dict())
        purchase_dict = prepare_for_mongo(new_purchase)
        
        await db.bitcoin_purchases.insert_one(purchase_dict)
        return new_purchase
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao criar compra: {str(e)}")

@app.get("/api/purchases", response_model=List[BitcoinPurchase])
async def get_purchases():
    """Get all Bitcoin purchases"""
    try:
        purchases = await db.bitcoin_purchases.find().to_list(length=None)
        return [BitcoinPurchase(**purchase) for purchase in purchases]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao buscar compras: {str(e)}")

@app.delete("/api/purchases/{purchase_id}")
async def delete_purchase(purchase_id: str):
    """Delete a Bitcoin purchase"""
    try:
        result = await db.bitcoin_purchases.delete_one({"id": purchase_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Compra não encontrada")
        return {"message": "Compra deletada com sucesso"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao deletar compra: {str(e)}")

@app.get("/api/dashboard-data", response_model=DashboardData)
async def get_dashboard_data():
    """Get comprehensive dashboard data"""
    try:
        # Get current Bitcoin price
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
            )
            bitcoin_data = response.json()
            bitcoin_price = bitcoin_data["bitcoin"]["usd"]
        
        # Get all purchases
        purchases = await db.bitcoin_purchases.find().to_list(length=None)
        purchase_objects = [BitcoinPurchase(**purchase) for purchase in purchases]
        
        # Calculate totals
        total_purchases = len(purchases)
        total_invested_usd = sum(p.valor_usd for p in purchase_objects)
        total_satoshi = sum(p.quantidade_satoshi for p in purchase_objects)
        
        # Calculate current value (satoshi to BTC to USD)
        total_btc = total_satoshi / 100000000  # Convert satoshi to BTC
        current_value_usd = total_btc * bitcoin_price
        
        # Calculate profit/loss
        profit_loss_usd = current_value_usd - total_invested_usd
        profit_loss_percentage = (profit_loss_usd / total_invested_usd * 100) if total_invested_usd > 0 else 0
        
        return DashboardData(
            bitcoin_price=bitcoin_price,
            total_purchases=total_purchases,
            total_invested_usd=total_invested_usd,
            total_satoshi=total_satoshi,
            current_value_usd=current_value_usd,
            profit_loss_usd=profit_loss_usd,
            profit_loss_percentage=profit_loss_percentage,
            purchases=purchase_objects
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao buscar dados do dashboard: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)