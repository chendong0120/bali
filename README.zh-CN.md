<p align="center">
  <a href="README.md">English</a> | 简体中文
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/bali-framework/bali/master/docs/img/bali.png" alt='bali framework' />
</p>
<p align="center">
    <em>🏝 简化基于 FastAPI 和 gRPC 的云原生微服务开发</em>
</p>

<p align="center">
    <a href="https://pepy.tech/project/bali-core">
        <img src="https://pepy.tech/badge/bali-core" />
    </a>
    <a href="https://pypi.org/project/bali-core/">
        <img src="https://img.shields.io/pypi/v/bali-core" />
    </a>
    <a href="https://github.com/bali-framework/bali/actions/workflows/python-ci.yml">
      <img src="https://github.com/bali-framework/bali/actions/workflows/python-ci.yml/badge.svg" />
    </a>
</p>

---

**文档**：[https://bali-framework.github.io/bali/](https://bali-framework.github.io/bali/)

---

# Bali

Bali 是一个整合了 FastAPI 和 gRPC 的框架。
如果你的服务需要同时提供 HTTP 和 RPC 接口，它可以提升开发效率。

主要特性：

* 简洁的项目目录结构约定
* 集成 `SQLAlchemy` ORM，并提供通用的模型方法
* 提供将模型转换为 Pydantic Schema 的工具
* 内置 GZipMiddleware，并支持解压 GZip 请求
* 🍻 **Resource** 层：一份代码同时支持 HTTP 和 RPC

## 谁在使用 Bali

<a href="https://www.360shuke.com/">
    <img width="200" src="https://raw.githubusercontent.com/bali-framework/bali/master/docs/img/cases/qfin.png" />
</a>

<a href="https://www.xinfei.cn/">
    <img width="200" src="https://raw.githubusercontent.com/bali-framework/bali/master/docs/img/cases/xinfei.png" />
</a>

## 环境要求

    1. Python 3.11+
    2. FastAPI 0.168+
    3. grpcio 1.86+
    4. Redis 7.2+（使用缓存时需要）


## 安装

```bash
pip install bali-core # Bali 框架
pip install bali-cli # Bali 命令行工具
```

## 应用

创建应用

```python
app = Bali() # 初始化应用
```

启动应用

```bash
# 使用 bali-cli
bali run http
bali run rpc
bali run event

python main.py run --http  # 以开发模式启动 HTTP 服务
python main.py run --rpc  # 启动 RPC 服务
python main.py run --event  # 启动 Event 服务
```

`Application` 的更多用法：[示例](examples/legacy/main.py)


## 数据库

### 连接数据库

```python
from bali import db

# 应用启动时连接数据库
# db 是一个 sqla-wrapper 实例
db.connect('DATABASE_URI')
```

### 使用 sqla-wrapper 声明模型

```python

class User(db.Base):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    ...

db.create_all()

db.add(User(...))
db.commit()

todos = db.query(User).all()
```

更多便捷用法请参考 [SQLA-Wrapper](https://github.com/jpsca/sqla-wrapper)


### 继承内置的模型基类

*BaseModel*

```python
# 使用 BaseModel
class User(db.BaseModel):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    ...
```

```python
# BaseModel 的字段定义（示意）

class BaseModel(db.Model):
    __abstract__ = True

    created_time = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_time = Column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )
    is_active = Column(Boolean(), default=True)
```

### 事务

模型方法默认自动提交；在 `db.transaction` 上下文中，自动提交会被关闭，退出上下文时统一提交。

```python
with db.transaction():
    item = Item.create(name='test1')
```

### 查询操作符

`get_filters_expr` 可以将字典形式的过滤条件转换为 SQLAlchemy 表达式。

```python
from bali.db.operators import get_filters_expr
from models import User

users = User.query().filter(*get_filters_expr(User, **filters)).all()
```

## Schema

*model_to_schema*

```python
# 根据模型生成 Pydantic Schema
# `User` 是继承自 db.Base 或 db.BaseModel 的模型类
from bali.schemas import model_to_schema
UserSchema = model_to_schema(User)
```

## Resource

<i>2.0 版本新增</i>

Resource 的设计借鉴了 REST 架构风格的几个核心概念，并受到 Django REST Framework 中 `ViewSet` 的启发。

Action 的命名遵循 [Google API 设计指南中的标准方法](https://cloud.google.com/apis/design/standard_methods)。

### 通用 HTTP/RPC Action

支持以下通用 Action：

|Action |路由 |方法 | RPC  | 说明|
--- |--- | --- | --- | ---
|get |/{id} |GET |Get{Resource} |获取指定 id 的资源 |
|list |/ |GET |List{Resource} |获取资源列表 |
|create |/ |POST |Create{Resource} |创建资源 |
|update |/{id} |PATCH |Update{Resource} |更新指定 id 的资源 |
|delete |/{id} |DELETE |Delete{Resource} |删除指定 id 的资源 |

通用 Action 示例：

```python

# 1. 导入 `Resource` 基类
from bali.resources import Resource


# 2. 继承 Resource 并实现各个 Action

class GreeterResource(Resource):

    schema = Greeter

    @action()
    def get(self, pk=None):
        return [g for g in GREETERS if g.get('id') == pk][0]

    @action()
    def list(self, schema_in: ListRequest):
        return GREETERS[:schema_in.limit]

    @action()
    def create(self, schema_in: schema):
        return {'id': schema_in.id, 'content': schema_in.content}

    @action()
    def update(self, schema_in: schema, pk=None):
        return {'id': pk, 'content': schema_in.content}

    @action()
    def delete(self, pk=None):
        return {'id': pk, 'result': True}

```


### 自定义 HTTP/RPC Action

自定义 Action 同样使用 `@action` 装饰，但必须指定 `detail` 参数。

```python
@action(detail=False)
def custom_action(self):
    pass
```

`detail` 的含义：
> `True` 表示操作单个资源，URL 路径为 `/{resources}/{id}/{action}`。
> 
> `False` 表示操作资源集合，URL 路径为 `/{resources}/{action}`。
> 

### 覆盖 HTTP Action

如果默认的 HTTP Action 不能满足需求，可以自行覆盖。

```python
# 获取原始 router
router = GreeterResource.as_router()

# 使用 FastAPI 的常规方式覆盖 Action
@router.get("/")
def root():
    return {"message": "Hello World"}
```

> `Resource` 的更多用法：[GreeterResource](examples/legacy/resources/greeter.py)


### ModelResource

<i>2.1 版本新增</i>

```python
class UserResource(ModelResource):
    model = User
    schema = UserSchema
    filters = [
        {'username': str},
        {'age': Optional[str]},
    ]  # yapf: disable
    permission_classes = [IsAuthenticated]
```


## Service Mixin

```python
from bali.mixins import ServiceMixin

class Hello(hello_pb2_grpc.HelloServiceServicer, ServiceMixin):
    pass
```

## 缓存

### 缓存 API

```python
from bali import cache

# 读取缓存
cache.get(key)

# 写入缓存
cache.set(key, value, timeout=10)
```

### 缓存函数结果

```python
# 从 bali 导入 cache_memoize
from bali import cache_memoize

# 为需要缓存的函数添加装饰器，过期时间为 100 秒
@cache_memoize(100)
def expensive_function(start, end):
    return random.randint(start, end)
```

## 工具

**dateparser** 

[dateparser 文档](https://dateparser.readthedocs.io/en/v1.0.0/)

**MessageToDict/ParseDict**

基于 `google.protobuf.json_format` 优化的 MessageToDict/ParseDict

```python
from bali.utils import MessageToDict, ParseDict
```

## 测试

**gRPC 服务测试**

```python
from bali.tests import GRPCTestBase
from service.demo import demo_service, demo_pb2, demo_pb2_grpc


class TestDemoRPC(GRPCTestBase):
    server_class = demo_service.DemoService  # 指定服务类

    pb2 = demo_pb2  # 指定 pb2
    pb2_grpc = demo_pb2_grpc  # 指定 pb2_grpc

    def setup_method(self):  # Pytest 前置操作
        pass

    def teardown_method(self):  # Pytest 清理操作
        pass

    def test_demo(self):
        pass
```

## 相关项目

[![bali-cli](https://github-readme-stats.vercel.app/api/pin/?username=bali-framework&repo=bali-cli)](https://github.com/bali-framework/bali-cli)
[![cookiecutter-bali](https://github-readme-stats.vercel.app/api/pin/?username=bali-framework&repo=cookiecutter-bali)](https://github.com/bali-framework/cookiecutter-bali)
