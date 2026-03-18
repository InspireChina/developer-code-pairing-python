## 📋 需求文档

本项目实现了"要吃饱"订餐系统的订单管理功能。详细需求规格请参考：

📄 [需求文档](docs/Requirements.md)

---

## 🏗️ 架构设计

### 目录结构

```text
src/order_service/
  domain/                 # 领域层：聚合/值对象/不变量
    common/
    order/
  application/            # 应用层：用例 + 端口（ports）
    ports/
    use_cases/
  adapters/               # 适配器层：web/persistence 等
    web/
    persistence/
tests/
```

---

## 🧱 分层说明

| 层级 | 职责 | 关键文件/模块 |
|------|------|--------------|
| **adapters:web** | HTTP 接口、鉴权/输入输出模型、异常映射 | `order_service/adapters/web/app.py` |
| **application** | 用例编排、端口定义（依赖倒置） | `order_service/application/use_cases/create_order.py`、`order_service/application/ports/save_order_port.py` |
| **adapters:persistence** | 持久化实现（实现端口） | `order_service/adapters/persistence/in_memory_orders.py` |
| **domain** | 聚合根/值对象/领域不变量、定价规则 | `order_service/domain/order/*` |

---

## 🚀 快速开始

### 前置条件

| 组件 | 版本要求 |
|------|---------|
| **Python** | 3.9+ | 

### 安装依赖

在本目录执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m ensurepip --upgrade
pip install -U pip setuptools wheel
pip install -e ".[dev]"
```

### 启动服务

```bash
uvicorn order_service.adapters.web.app:app --reload --port 8000
```

启动后可访问：

- Swagger UI：`http://localhost:8000/docs`

---

## 🗄️ 数据库模式

当前服务支持两种持久化方式：

- **模式 1：In-Memory（默认）**
  - 不设置 `DATABASE_URL` 时使用
  - 数据存在内存里，进程重启即丢失

- **模式 2：SQLite / MySQL**
  - 设置 `DATABASE_URL` 时启用
  - 会自动建表：`orders`、`order_items`

### SQLite

```bash
export DATABASE_URL="sqlite:///./order_service.db"
uvicorn order_service.adapters.web.app:app --reload --port 8000
```

查看数据库：

```bash
sqlite3 order_service.db ".tables"
sqlite3 order_service.db "select id, order_number, status, final_amount, created_at from orders order by created_at desc limit 5;"
```

### MySQL

启动 MySQL：

```bash
docker compose up -d
```

设置连接串并启动服务：

```bash
export DATABASE_URL="mysql+pymysql://root:root@127.0.0.1:3306/orderdb"
uvicorn order_service.adapters.web.app:app --reload --port 8000
```

查看数据库：

```bash
mysql -h 127.0.0.1 -uroot -proot -e "show tables;" orderdb
mysql -h 127.0.0.1 -uroot -proot -e "select id, order_number, status, final_amount, created_at from orders order by created_at desc limit 5;" orderdb
```

---

## ✅确认项目成功运行

### 1) 单元/接口测试全绿

```bash
pytest -q
```

期望：全部通过（示例：`10 passed`）。

### 2) 用 curl 创建一笔订单

```bash
curl -i -X POST "http://localhost:8000/api/v1/orders" \
  -H "Content-Type: application/json" \
  -H "X-User-Id: user-1" \
  -d '{
    "merchant_id": "merchant-1",
    "items": [
      {"dish_id": "dish-1", "dish_name": "Rice", "quantity": 2, "price": "10.00"},
      {"dish_id": "dish-2", "dish_name": "Tea",  "quantity": 1, "price": "3.50"}
    ],
    "delivery_info": {
      "recipient_name": "Zhang San",
      "recipient_phone": "13800138000",
      "address": "Somewhere"
    },
    "remark": "no spicy"
  }'
```

期望特征：

- HTTP 状态码：`201 Created`
- 响应 JSON：
  - `code = 0`
  - `message = "订单创建成功"`
  - `data.status = "PENDING_PAYMENT"`
  - `data.pricing.items_total = 23.50`
  - `data.pricing.packaging_fee = 1.00`
  - `data.pricing.delivery_fee = 3.00`
  - `data.pricing.final_amount = 27.50`

### 3) 常见失败场景（用于反向验收）

- **缺少用户头**：不传 `X-User-Id`，期望 `401`
- **手机号不合法**：`recipient_phone` 不匹配正则，期望 `400` 且返回：
  - `code = 400`
  - `data = null`

