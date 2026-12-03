import os
import time
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ecommerce-api")

app = FastAPI(title="Mini Cloud Store API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_URL = os.getenv("DATABASE_URL", "postgresql://storeuser:storepass@db:5432/storedb")

def get_db():
    return psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)

@app.on_event("startup")
def init_db():
    for _ in range(10):
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    price INT NOT NULL,
                    stock INT NOT NULL,
                    category VARCHAR(50)
                );
                CREATE TABLE IF NOT EXISTS orders (
                    id SERIAL PRIMARY KEY,
                    product_name VARCHAR(100) NOT NULL,
                    quantity INT NOT NULL,
                    total_price INT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("SELECT COUNT(*) FROM products;")
            if cur.fetchone()["count"] == 0:
                cur.execute("""
                    INSERT INTO products (name, price, stock, category) VALUES
                    ('Mechanical Keyboard TKL', 850000, 15, 'Peripherals'),
                    ('NVMe SSD 1TB Gen4', 1250000, 10, 'Storage'),
                    ('Mini Homelab Server N100', 2400000, 5, 'Hardware'),
                    ('USB-C Gigabit Ethernet', 180000, 25, 'Networking');
                """)
            conn.commit()
            cur.close()
            conn.close()
            logger.info("Database initialized successfully.")
            break
        except Exception as e:
            logger.warning(f"Waiting for database... ({e})")
            time.sleep(2)

class OrderRequest(BaseModel):
    product_id: int
    quantity: int = 1

class ProductPayload(BaseModel):
    name: str
    price: int
    stock: int
    category: str

@app.get("/api/health")
def health_check():
    return {"status": "healthy"}

# --- READ Products ---
@app.get("/api/products")
def list_products():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products ORDER BY id ASC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

# --- CREATE Product ---
@app.post("/api/products")
def create_product(item: ProductPayload):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO products (name, price, stock, category) VALUES (%s, %s, %s, %s) RETURNING *;",
        (item.name, item.price, item.stock, item.category),
    )
    new_prod = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    logger.info(f"Admin created product: {item.name}")
    return new_prod

# --- UPDATE Product ---
@app.put("/api/products/{product_id}")
def update_product(product_id: int, item: ProductPayload):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "UPDATE products SET name=%s, price=%s, stock=%s, category=%s WHERE id=%s RETURNING *;",
        (item.name, item.price, item.stock, item.category, product_id),
    )
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not updated:
        raise HTTPException(status_code=404, detail="Produk tidak ditemukan")
    logger.info(f"Admin updated product ID {product_id}: {item.name}")
    return updated

# --- DELETE Product ---
@app.delete("/api/products/{product_id}")
def delete_product(product_id: int):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM products WHERE id = %s RETURNING id;", (product_id,))
    deleted = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not deleted:
        raise HTTPException(status_code=404, detail="Produk tidak ditemukan")
    logger.info(f"Admin deleted product ID {product_id}")
    return {"message": "Produk berhasil dihapus"}

# --- READ Orders ---
@app.get("/api/orders")
def list_orders():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 20;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

# --- CHECKOUT ---
@app.post("/api/checkout")
def checkout(order: OrderRequest):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products WHERE id = %s;", (order.product_id,))
    product = cur.fetchone()

    if not product:
        raise HTTPException(status_code=404, detail="Produk tidak ditemukan")
    if product["stock"] < order.quantity:
        logger.warning(f"Out of stock attempt for {product['name']}")
        raise HTTPException(status_code=400, detail="Stok tidak mencukupi")

    total = product["price"] * order.quantity
    cur.execute("UPDATE products SET stock = stock - %s WHERE id = %s;", (order.quantity, order.product_id))
    cur.execute(
        "INSERT INTO orders (product_name, quantity, total_price) VALUES (%s, %s, %s);",
        (product["name"], order.quantity, total),
    )
    conn.commit()
    cur.close()
    conn.close()
    logger.info(f"Order success: {order.quantity}x {product['name']} (Rp {total})")
    return {"message": "Checkout berhasil!", "total": total}

@app.get("/api/simulate-error")
def simulate_error():
    logger.error("CRITICAL ERROR: Simulasi kegagalan payment gateway untuk tes Grafana Loki!")
    raise HTTPException(status_code=500, detail="Simulated 500 Internal Server Error")