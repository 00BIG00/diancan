# 餐厅自助点餐系统

基于 FastAPI + SQLite + Vue3 的餐厅自助点餐系统。

## 技术栈
- 后端: Python FastAPI
- 数据库: SQLite
- 前端: Vue3 (CDN)

## 快速启动
```bash
pip install fastapi uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
浏览器访问 http://localhost:8000

## 功能
- 顾客点餐端: 浏览菜品、购物车、模拟支付
- 后厨端: 订单管理、状态流转、自动刷新
- 管理端: 菜品增删改查、软删除

## API 接口
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/dishes | 获取菜品列表 |
| GET | /api/categories | 获取分类列表 |
| POST | /api/dishes | 添加菜品 |
| PUT | /api/dishes/{id} | 修改菜品 |
| DELETE | /api/dishes/{id} | 下架菜品 |
| POST | /api/orders | 创建订单 |
| GET | /api/orders | 获取订单列表 |
| PUT | /api/orders/{id}/status | 更新订单状态 |
| GET | /api/stats | 统计数据 |
