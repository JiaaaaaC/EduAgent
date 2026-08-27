# EduAgent VS Code 运行说明

## 1. 用 VS Code 打开项目

打开 VS Code，选择“文件 -> 打开文件夹”，打开：

```text
EduAgent 项目根目录
```

请打开 `eduagent_vscode` 根目录，不要只打开 `backend` 或 `frontend` 子目录。

## 2. 安装推荐插件

首次打开项目时，VS Code 会根据 `.vscode/extensions.json` 提示安装推荐插件。建议安装：

- Python
- Pylance
- Vue - Official / Volar
- ESLint
- Prettier
- Markdown All in One

也可以在扩展面板搜索这些插件手动安装。

## 3. 启动后端

方式一：双击根目录下的：

```text
start_backend.bat
```

脚本会自动进入 `backend`，创建 `.venv`，安装 `requirements.txt`，并启动：

```text
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

方式二：在 VS Code 终端运行：

```bat
start_backend.bat
```

后端测试地址：

```text
http://127.0.0.1:8000/docs
```

## 4. 启动前端

方式一：双击根目录下的：

```text
start_frontend.bat
```

脚本会自动进入 `frontend`，如果没有 `node_modules` 会安装依赖。优先使用 `pnpm dev`，如果没有 pnpm，则使用 `npm run dev`。

方式二：在 VS Code 终端运行：

```bat
start_frontend.bat
```

前端访问地址：

```text
http://localhost:5173
```

## 5. 一键启动前后端

双击根目录下的：

```text
start_all.bat
```

它会打开两个命令行窗口，一个启动后端，一个启动前端。等两个服务都显示启动成功后，打开：

```text
http://localhost:5173
```

## 6. 使用 VS Code 任务

按 `Ctrl + Shift + P`，输入 `Tasks: Run Task`，可选择：

- Start Backend
- Start Frontend
- Start Full Stack

也可以在“运行和调试”面板中选择 `FastAPI Backend (uvicorn)` 调试后端。

## 7. “一键生成画像”没有反应时如何检查

1. 检查后端是否启动：打开 `http://127.0.0.1:8000/docs`。
2. 检查接口地址是否正确：前端默认请求 `http://127.0.0.1:8000/api`。
3. 打开浏览器 F12 Console，看是否有红色报错。
4. 打开浏览器 F12 Network，点击“一键生成画像”，检查 `/api/profile/extract` 是否返回 200。
5. 如果提示后端未连接，先启动 `start_backend.bat`。
6. 如果依赖安装失败，确认 Python 3.10+ 和 Node.js 18+ 已安装并加入 PATH。

## 8. 路径包含中文的说明

本项目启动脚本使用 `%~dp0` 和带引号的 `pushd`，可以处理包含中文或空格的项目路径。请不要手动去掉脚本里的双引号。
