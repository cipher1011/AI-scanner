import os
import uuid
from datetime import datetime, timedelta
import jwt
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# CORS Configuration
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
client = MongoClient(MONGO_URL)
db = client.ecommerce_db

# JWT Configuration
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Pydantic models
class User(BaseModel):
    id: str
    email: EmailStr
    name: str
    role: str = "user"

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Product(BaseModel):
    id: str
    name: str
    description: str
    price: float
    category: str  # "male" or "female"
    image_url: str
    sizes: List[str]
    colors: List[str]
    stock: int = 100

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    category: str
    image_url: str
    sizes: List[str]
    colors: List[str]
    stock: int = 100

class CartItem(BaseModel):
    id: str
    user_id: str
    product_id: str
    quantity: int
    size: str
    color: str

class CartItemCreate(BaseModel):
    product_id: str
    quantity: int
    size: str
    color: str

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    
    user = db.users.find_one({"email": email})
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return User(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        role=user.get("role", "user")
    )

def get_admin_user(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

# Initialize sample data
def init_sample_data():
    # Check if products already exist
    if db.products.count_documents({}) > 0:
        return
    
    sample_products = [
        {
            "id": str(uuid.uuid4()),
            "name": "Classic Navy Shirt",
            "description": "Premium quality navy blue dress shirt perfect for formal occasions",
            "price": 79.99,
            "category": "male",
            "image_url": "https://images.unsplash.com/photo-1602810320073-1230c46d89d4?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHwxfHxzaGlydHN8ZW58MHx8fHwxNzU1MjQ0NzkxfDA&ixlib=rb-4.1.0&q=85",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["Navy", "White", "Light Blue"],
            "stock": 50
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Checkered Dress Shirt",
            "description": "Stylish blue checkered dress shirt for business casual wear",
            "price": 69.99,
            "category": "male",
            "image_url": "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHwyfHxzaGlydHN8ZW58MHx8fHwxNzU1MjQ0NzkxfDA&ixlib=rb-4.1.0&q=85",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["Blue", "Green", "Red"],
            "stock": 40
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Essential White T-Shirt",
            "description": "Comfortable cotton white t-shirt for everyday wear",
            "price": 29.99,
            "category": "male",
            "image_url": "https://images.unsplash.com/photo-1581655353564-df123a1eb820?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHwzfHxzaGlydHN8ZW58MHx8fHwxNzU1MjQ0NzkxfDA&ixlib=rb-4.1.0&q=85",
            "sizes": ["XS", "S", "M", "L", "XL", "XXL"],
            "colors": ["White", "Black", "Gray"],
            "stock": 100
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Colorful Button-Up Collection",
            "description": "Vibrant collection of button-up shirts in various colors",
            "price": 89.99,
            "category": "male",
            "image_url": "https://images.unsplash.com/photo-1603252110481-7ba873bf42ab?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHw0fHxzaGlydHN8ZW58MHx8fHwxNzU1MjQ0NzkxfDA&ixlib=rb-4.1.0&q=85",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["Red", "Blue", "Green", "Yellow"],
            "stock": 30
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Elegant White Dress",
            "description": "Sophisticated white dress perfect for special occasions",
            "price": 129.99,
            "category": "female",
            "image_url": "https://images.unsplash.com/photo-1617019114583-affb34d1b3cd?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHw0fHxmYXNoaW9uJTIwY2xvdGhpbmd8ZW58MHx8fHwxNzU1MjQ0Nzg1fDA&ixlib=rb-4.1.0&q=85",
            "sizes": ["XS", "S", "M", "L", "XL"],
            "colors": ["White", "Cream", "Light Pink"],
            "stock": 25
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Fashion Collection",
            "description": "Trendy women's clothing collection with vibrant colors",
            "price": 99.99,
            "category": "female",
            "image_url": "https://images.unsplash.com/photo-1532453288672-3a27e9be9efd?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwxfHxmYXNoaW9uJTIwY2xvdGhpbmd8ZW58MHx8fHwxNzU1MjQ0Nzg1fDA&ixlib=rb-4.1.0&q=85",
            "sizes": ["XS", "S", "M", "L"],
            "colors": ["Multi", "Red", "Blue"],
            "stock": 35
        }
    ]
    
    db.products.insert_many(sample_products)
    
    # Create admin user
    admin_user = {
        "id": str(uuid.uuid4()),
        "email": "admin@example.com",
        "name": "Admin User",
        "password": hash_password("admin123"),
        "role": "admin"
    }
    
    if not db.users.find_one({"email": "admin@example.com"}):
        db.users.insert_one(admin_user)

# API Routes

@app.on_event("startup")
async def startup_event():
    init_sample_data()

@app.get("/")
async def root():
    return {"message": "E-commerce API is running"}

# Auth routes
@app.post("/api/auth/register")
async def register(user: UserCreate):
    # Check if user exists
    if db.users.find_one({"email": user.email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    user_data = {
        "id": str(uuid.uuid4()),
        "email": user.email,
        "name": user.name,
        "password": hash_password(user.password),
        "role": "user"
    }
    
    db.users.insert_one(user_data)
    
    # Create access token
    access_token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user_data["id"],
            "email": user_data["email"],
            "name": user_data["name"],
            "role": user_data["role"]
        }
    }

@app.post("/api/auth/login")
async def login(user: UserLogin):
    # Find user
    db_user = db.users.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": db_user["id"],
            "email": db_user["email"],
            "name": db_user["name"],
            "role": db_user["role"]
        }
    }

# Product routes
@app.get("/api/products")
async def get_products(category: Optional[str] = None):
    query = {}
    if category:
        query["category"] = category
    
    products = list(db.products.find(query, {"_id": 0}))
    return products

@app.get("/api/products/{product_id}")
async def get_product(product_id: str):
    product = db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    return product

@app.post("/api/products")
async def create_product(product: ProductCreate, admin: User = Depends(get_admin_user)):
    product_data = product.dict()
    product_data["id"] = str(uuid.uuid4())
    
    db.products.insert_one(product_data)
    
    # Return the product without MongoDB's _id field
    created_product = db.products.find_one({"id": product_data["id"]}, {"_id": 0})
    return created_product

@app.put("/api/products/{product_id}")
async def update_product(product_id: str, product: ProductCreate, admin: User = Depends(get_admin_user)):
    product_data = product.dict()
    
    result = db.products.update_one(
        {"id": product_id},
        {"$set": product_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return {"message": "Product updated successfully"}

@app.delete("/api/products/{product_id}")
async def delete_product(product_id: str, admin: User = Depends(get_admin_user)):
    result = db.products.delete_one({"id": product_id})
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return {"message": "Product deleted successfully"}

# Cart routes
@app.get("/api/cart")
async def get_cart(current_user: User = Depends(get_current_user)):
    cart_items = list(db.cart.find({"user_id": current_user.id}, {"_id": 0}))
    
    # Populate product details
    for item in cart_items:
        product = db.products.find_one({"id": item["product_id"]}, {"_id": 0})
        if product:
            item["product"] = product
    
    return cart_items

@app.post("/api/cart")
async def add_to_cart(cart_item: CartItemCreate, current_user: User = Depends(get_current_user)):
    # Check if product exists
    product = db.products.find_one({"id": cart_item.product_id})
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Check if item already in cart
    existing_item = db.cart.find_one({
        "user_id": current_user.id,
        "product_id": cart_item.product_id,
        "size": cart_item.size,
        "color": cart_item.color
    })
    
    if existing_item:
        # Update quantity
        db.cart.update_one(
            {"id": existing_item["id"]},
            {"$set": {"quantity": existing_item["quantity"] + cart_item.quantity}}
        )
        return {"message": "Cart updated successfully"}
    else:
        # Add new item
        cart_data = {
            "id": str(uuid.uuid4()),
            "user_id": current_user.id,
            **cart_item.dict()
        }
        
        db.cart.insert_one(cart_data)
        return {"message": "Item added to cart successfully"}

@app.put("/api/cart/{item_id}")
async def update_cart_item(item_id: str, quantity: int, current_user: User = Depends(get_current_user)):
    if quantity <= 0:
        # Remove item if quantity is 0 or negative
        result = db.cart.delete_one({"id": item_id, "user_id": current_user.id})
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart item not found"
            )
    else:
        # Update quantity
        result = db.cart.update_one(
            {"id": item_id, "user_id": current_user.id},
            {"$set": {"quantity": quantity}}
        )
        if result.matched_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart item not found"
            )
    
    return {"message": "Cart updated successfully"}

@app.delete("/api/cart/{item_id}")
async def remove_from_cart(item_id: str, current_user: User = Depends(get_current_user)):
    result = db.cart.delete_one({"id": item_id, "user_id": current_user.id})
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found"
        )
    
    return {"message": "Item removed from cart successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)