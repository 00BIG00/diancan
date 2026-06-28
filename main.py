"""
餐厅自助点餐系统 - MVP
FastAPI + SQLite + 单页前端
"""
import sqlite3
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="餐厅自助点餐系统")

DB = Path(__file__).parent / "diancan.db"
STATIC = Path(__file__).parent / "static"


# ---------------- 数据库初始化 ----------------
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS dishes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL DEFAULT '热菜',
            image TEXT DEFAULT '',
            is_available INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_no TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            dish_id INTEGER NOT NULL,
            dish_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (order_id) REFERENCES orders(id)
        );
        """)
        # 插入示例菜品（如果表为空）
        if not db.execute("SELECT COUNT(*) FROM dishes").fetchone()[0]:
            db.executemany(
                "INSERT INTO dishes (name, price, category) VALUES (?, ?, ?)",
                [
                    ("宫保鸡丁", 28.0, "热菜"),
                    ("鱼香肉丝", 26.0, "热菜"),
                    ("麻婆豆腐", 22.0, "热菜"),
                    ("糖醋里脊", 32.0, "热菜"),
                    ("清炒时蔬", 18.0, "热菜"),
                    ("蛋炒饭", 15.0, "主食"),
                    ("牛肉面", 20.0, "主食"),
                    ("白米饭", 3.0, "主食"),
                    ("可乐", 5.0, "饮品"),
                    ("雪碧", 5.0, "饮品"),
                    ("柠檬茶", 8.0, "饮品"),
                    ("番茄蛋汤", 12.0, "汤品"),
                ],
            )


@app.on_event("startup")
def startup():
    init_db()


# ---------------- 菜品接口 ----------------
@app.get("/api/dishes")
def list_dishes(category: str = "", admin: bool = False):
    """
    接口1：获取菜品列表 [GET /api/dishes]
    功能：返回菜品列表，支持三种查询模式。
    """
    with get_db() as db:
        if admin:
            rows = db.execute("SELECT * FROM dishes ORDER BY id").fetchall()
        elif category:
            rows = db.execute(
                "SELECT * FROM dishes WHERE is_available=1 AND category=? ORDER BY id", [category]
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM dishes WHERE is_available=1 ORDER BY id"
            ).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/categories")
def list_categories():
    """
    接口2：获取菜品分类列表 [GET /api/categories]
    """
    with get_db() as db:
        rows = db.execute(
            "SELECT DISTINCT category FROM dishes WHERE is_available=1 ORDER BY category"
        ).fetchall()
    return [r["category"] for r in rows]


@app.post("/api/dishes")
def add_dish(data: dict):
    """
    接口3：添加新菜品 [POST /api/dishes]
    功能：管理员添加新菜品到菜单中。
    """
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO dishes (name, price, category, image) VALUES (?, ?, ?, ?)",
            (data["name"], data["price"], data.get("category", "热菜"), data.get("image", "")),
        )
        db.commit()
        return {"id": cur.lastrowid}


@app.put("/api/dishes/{dish_id}")
def update_dish(dish_id: int, data: dict):
    """
    接口4：修改菜品信息 [PUT /api/dishes/{dish_id}]
    功能：管理员修改指定菜品的名称、价格、分类、上架状态。
    """
    with get_db() as db:
        db.execute(
            "UPDATE dishes SET name=?, price=?, category=?, is_available=? WHERE id=?",
            (data["name"], data["price"], data.get("category", "热菜"), data.get("is_available", 1), dish_id),
        )
        db.commit()
    return {"ok": True}


@app.delete("/api/dishes/{dish_id}")
def delete_dish(dish_id: int):
    """
    接口5：下架菜品 [DELETE /api/dishes/{dish_id}]
 功能：将指定菜品从菜单中下架，顾客端不再显示。
    """
    with get_db() as db:
        db.execute("UPDATE dishes SET is_available=0 WHERE id=?", [dish_id])
        db.commit()
    return {"ok": True}


# ---------------- 订单接口 ----------------
@app.post("/api/orders")
def create_order(data: dict):
    """
    接口6：创建订单 [POST /api/orders]
    功能：顾客提交下单，创建新订单。
    """
    items = data["items"]
    if not items:
        raise HTTPException(400, "订单不能为空")
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO orders (table_no, status, created_at) VALUES (?, 'pending', ?)",
            (data["table_no"], datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        order_id = cur.lastrowid
        for item in items:
            db.execute(
                "INSERT INTO order_items (order_id, dish_id, dish_name, price, quantity) VALUES (?, ?, ?, ?, ?)",
                (order_id, item["dish_id"], item["dish_name"], item["price"], item.get("quantity", 1)),
            )
        db.commit()
    return {"order_id": order_id}


@app.get("/api/orders")
def list_orders(status: str = "", limit: int = 50):
    """
    接口7：获取订单列表 [GET /api/orders]
  功能：获取所有订单及其菜品明细（后厨端核心接口）。
先查 orders 表获取订单基本信息（按创建时间倒序，最新在前）

    """
    with get_db() as db:
        if status:
            rows = db.execute(
                "SELECT * FROM orders WHERE status=? ORDER BY created_at DESC LIMIT ?",
                [status, limit],
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", [limit]
            ).fetchall()
    orders = []
    for r in rows:
        order = dict(r)
        with get_db() as db:
            items = db.execute(
                "SELECT * FROM order_items WHERE order_id=?", [order["id"]]
            ).fetchall()
        order["items"] = [dict(i) for i in items]
        orders.append(order)
    return orders


@app.put("/api/orders/{order_id}/status")
def update_order_status(order_id: int, data: dict):
    """
    接口8：更新订单状态 [PUT /api/orders/{order_id}/status]
      - 只允许 pending / cooking / done 三个值

    """
    valid = {"pending", "cooking", "done"}
    new_status = data["status"]
    if new_status not in valid:
        raise HTTPException(400, f"无效状态，可选: {valid}")
    with get_db() as db:
        db.execute("UPDATE orders SET status=? WHERE id=?", (new_status, order_id))
        db.commit()
    return {"ok": True}


# ---------------- 统计接口 ----------------
@app.get("/api/stats")
def stats():
    with get_db() as db:
        pending = db.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]




































































        cooking = db.execute("SELECT COUNT(*) FROM orders WHERE status='cooking'").fetchone()[0]
        today = datetime.now().strftime("%Y-%m-%d")
        today_orders = db.execute(
            "SELECT COUNT(*) FROM orders WHERE created_at LIKE ?", [today + "%"]
        ).fetchone()[0]
    return {"pending": pending, "cooking": cooking, "today_orders": today_orders}


# ---------------- 静态文件 ----------------
app.mount("/", StaticFiles(directory=str(STATIC), html=True), name="static")

