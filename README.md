# 知识竞赛抽题系统

基于 `Vue3 + Vite + FastAPI + JSON 文件` 的本地抽题系统。

## 功能

- 题库页面
  - 题目增删改查
  - JSON 文本导入 / JSON 文件导入
- 抽题配置页面
  - 选择参与抽题的题目
  - 修改单题权重
  - 选项随机开关
  - 背景（纯色 / 渐变 / 图片 URL）
  - Logo URL
- 抽题页面
  - 题号平铺
  - 点击抽题后 3D 动效（球体粒子）
  - 锁定题号后等待 1 秒再展开题目
  - 已抽题置灰 + 标记，且不再参与抽取

## 目录

- `backend/`：FastAPI 服务与 JSON 持久化
- `frontend/`：Vue3 前端

## 一键启动（Windows）

双击项目根目录的 `start.bat` 即可。

也可以在终端执行：

```bash
start.bat
```

仅做环境检查：

```bash
start.bat --check
```

## 后端启动

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 39123
```

## 前端启动

```bash
cd frontend
npm install
npm run dev
```

默认访问：`http://127.0.0.1:5173`

## JSON 数据文件

- `backend/data/questions.json`：题库
- `backend/data/config.json`：抽题配置
- `backend/data/session.json`：当前场次状态

## 题目 JSON 示例

```json
[
  {
    "id": "Q001",
    "type": "single",
    "stem": "太阳系中最大的行星是？",
    "options": ["地球", "木星", "火星", "金星"],
    "answer": "木星",
    "enabled": true,
    "weight": 1.5
  }
]
```