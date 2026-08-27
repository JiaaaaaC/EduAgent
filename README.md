# EduAgent 智能学习平台

EduAgent 面向高校《机器学习》课程学习场景，围绕学生学习资源分散、内容难度不匹配、理论与实践脱节、缺少及时反馈等问题，构建“画像—资源生成—路径规划—智能辅导—测评反馈—资源优化”的个性化学习闭环。

系统默认使用 Mock 模式，无需 API Key 即可完整演示；也可按需接入讯飞星火 Spark、DeepSeek 和通义千问 Qwen 等模型服务。密钥仅用于本机运行配置，页面不会展示完整内容。

## 功能亮点

- 学习画像：从自然语言中提取专业、年级、课程、学习目标、基础水平、薄弱点、偏好和掌握度。
- 多智能体协同：ProfileAgent、RetrieverAgent、PlannerAgent、ContentAgent、MindMapAgent、ExerciseAgent、ExperimentAgent、ReviewAgent 协同生成资源包。
- 多模态资源包：生成个性化讲义、PPT、题库、思维导图、微课脚本、动画演示建议、实验案例、实践项目材料、学习报告和学习建议。
- 知识图谱：根据当前学习主题生成中心主题、前置知识、核心知识、应用场景、易错点、练习任务、实验实践和测评反馈关系图，支持节点交互和导出。
- RAG 与防幻觉：知识库检索、来源引用、相似度展示、可信度评分、ReviewAgent 审核和低置信度提示。
- 知识库管理：支持 txt、md、pdf、docx 上传解析，支持图片 OCR 与音频转写 Mock 演示，上传资料可删除并同步清理检索索引。
- 学习效果评估：在线测评自动判分，报告输出薄弱点、错题分布、学习行为分析和路径调整建议。
- 文件导出：Markdown、PPTX、PDF 导出基于同一份完整学习资源包，覆盖知识图谱摘要、核心知识点讲解、概念对比、典型例题、小练习、实验任务、效果评估和参考来源。
- 讲解稿导出：学习报告页可导出当前主题的语音讲解稿 Markdown 文件，后续可接入讯飞 TTS 生成真实音频。
- 学习会话状态：前端 store + localStorage + 后端 `runtime_learning_session.json` 共同保存当前画像、主题、资源包、路径、测评结果和报告。
- 动态主题生成：Mock 模式会先匹配常见课程模板，未命中时从用户原文中抽取主题并进入通用生成模式，不会强行回到默认主题。
- 性能优化：路由组件懒加载，ECharts 与 Mermaid 按页面动态导入，图表卸载时释放实例，避免首屏加载阻塞。

## 快速启动

双击根目录：

```text
start_all.bat
```

或分别启动：

```bat
start_backend.bat
start_frontend.bat
```

后端文档地址：

```text
http://127.0.0.1:8000/docs
```

前端访问地址：

```text
http://localhost:5173
```

## 重新安装依赖

```bat
cd backend
.venv\Scripts\activate
python -m pip install -r requirements.txt

cd ..\frontend
pnpm install
```

如果没有 pnpm，前端脚本会自动回退到 `npm install` 和 `npm run dev`。

## 模型配置

复制 `.env.example` 为 `.env`，默认保持：

```text
LLM_PROVIDER=mock
```

讯飞星火 Spark：

```text
LLM_PROVIDER=spark
XFYUN_APPID=你的讯飞APPID
XFYUN_API_KEY=你的讯飞APIKey
XFYUN_API_SECRET=你的讯飞APISecret
XFYUN_SPARK_URL=wss://spark-api.xf-yun.com/v4.0/chat
XFYUN_SPARK_DOMAIN=4.0Ultra
LLM_MODEL=spark-ultra
```

DeepSeek：

```text
LLM_PROVIDER=deepseek
LLM_API_KEY=你的DeepSeek密钥
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

通义千问 Qwen：

```text
LLM_PROVIDER=qwen
LLM_API_KEY=你的通义千问DashScope密钥
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus
```

也可以在前端右上角“模型设置 / API 配置”中保存运行时配置。真实调用失败时，后端会自动降级到 Mock，保证演示流程不断。

## 演示流程

1. 打开首页，展示学习痛点、系统解决方案、运行状态和演示场景。
2. 进入学习画像，点击“一键生成画像”，查看基础信息、薄弱点、资源偏好和能力图表。
3. 将学习需求改成“希望一周内掌握支持向量机”或“想掌握 74LS138 译码器和组合逻辑设计”，点击生成画像。
4. 进入资源生成，主题会自动跟随最新画像；点击生成后展示多 Agent 工作流和多模态资源卡片。
5. 进入知识图谱，生成当前主题图谱，点击节点查看详情，筛选不同类型节点。
6. 打开资源详情，导出 Markdown、PPTX 或 PDF，文件内容会围绕当前主题生成。
7. 进入学习路径，点击“重新生成路径”，确认路径阶段跟随当前主题和薄弱点变化。
8. 进入智能辅导、在线测评和学习报告，确认所有页面都围绕同一主题联动。
9. 在学习报告页点击“导出讲解稿”，下载当前主题的讲解稿文件。
10. 再回到学习画像，确认输入内容和画像不会因为页面切换丢失。
11. 进入知识库管理，默认检索词来自当前主题；上传资料后可删除并同步更新检索索引。
12. 进入讯飞能力接入页面，展示 Spark、语音识别、语音合成、OCR、向量化和智能 PPT 等扩展接口。

## 学习会话与动态主题

系统维护统一学习会话状态：

```text
profile / learningRequest / topic / course / goal / weakPoints
resourcePackage / learningPath / examResult / report
knowledgeGraph
```

前端保存在 `localStorage`，后端保存在：

```text
backend/data/runtime_learning_session.json
```

主题识别优先级：

1. 真实模型可用时，可通过 LLMClient 进行抽取扩展；
2. Mock 模式先匹配课程模板，如支持向量机、74LS138、Z 变换、平板车装载优化、U-Net 等；
3. 未命中模板时，从“想学习 / 希望掌握 / 正在复习 / 做实验 / 写报告”等表达中提取主题；
4. 仍无法判断时，使用核心名词短语进入通用主题生成模式。

通用主题同样会生成学习目标、知识结构、薄弱点、资源包、路径、测评和报告。

## 知识图谱与导出增强

知识图谱接口：

```text
POST /api/knowledge-graph/generate
GET  /api/knowledge-graph/current
```

导出接口：

```text
POST /api/export/markdown
POST /api/export/pptx
POST /api/export/pdf
POST /api/export/narration
```

PPTX、PDF、Markdown 会引用当前 `resourcePackage` 和 `knowledgeGraph`。资源包不仅列出知识点，还包含知识点讲解、关键概念对比、典型例题、小练习、答案解析、实验 / 实操任务、错题提醒和路径调整建议。讲解稿导出会生成可下载 Markdown 文件；未配置真实语音合成时，系统会自然提示当前生成的是讲解稿，配置 TTS 后可继续扩展为 MP3/WAV。

## 后续可继续优化

- 接入真实向量库或 embedding 服务，提高 RAG 检索质量；
- 将 PPTX 模板进一步美化为答辩专用版；
- 接入真实语音合成、OCR 图片上传和音频转写直连接口；
- 增加教师审核流和班级学习数据看板。

## 目录结构

```text
eduagent_vscode/
├── backend/        FastAPI、SQLite、RAG、多 Agent、Mock/真实模型配置、导出服务
├── frontend/       Vue3、Vite、ECharts、Mermaid、学习产品界面
├── docs/           作品说明、系统设计、使用说明、演示脚本、组件说明
├── .vscode/        VS Code 调试、任务和插件推荐
├── start_all.bat
├── start_backend.bat
└── start_frontend.bat
```

## 本轮深度优化说明

- 知识图谱已升级为带关系连线的交互式图谱。节点和连线均包含说明，点击节点可查看核心解释、学习重点、易错提醒、小练习以及与当前主题的关系。
- 学习路径“重新生成路径”会提交当前主题、课程、学习目标、画像、薄弱点、资源偏好和测评结果，并写回前端状态与后端会话。
- 在线测评题目改为主题强相关题库，支持单选、判断、简答、计算和实验分析题，选项增加干扰性，提交后展示解析和薄弱点。
- 导出资源包不再只输出计划罗列。PPTX、PDF、Markdown 均包含主题定义、公式或核心结构、常用表格、知识图谱摘要、典型例题、小练习、答案解析、实验任务和学习建议。
- 对“傅里叶变换”“时序逻辑电路”“支持向量机”“决策树与随机森林”“Z 变换”“74LS138”“TOPSIS”“U-Net 图像分割”等主题提供更具体的知识模板；未知主题仍会进入通用生成模式。
- `POST /api/export/audio` 已实现演示级降级逻辑。未配置真实 TTS 时会生成可下载的讲解稿，后续可在同一接口扩展真实 MP3/WAV 生成。

## 本轮参赛亮点增强补充

- 智能辅导从“给学习计划”改为“先回答用户问题”。离线 Mock 会识别“是什么、为什么、区别、公式、怎么求、实验、代码、错题”等问题类型，结合当前主题、画像和知识库片段生成结构化回答。
- 智能辅导新增多智能体教学矩阵：讲解导师、质疑考官、错题分析师、学习规划师、心理陪伴师。学生可以切换角色，也可以一键多角色会诊。
- 界面调整为低饱和度护眼配色，弱化高饱和蓝紫，强化浅底色、柔和卡片、清晰文字对比和统一按钮反馈。
- 首页、学习路径、测评和学习报告加入成长积分、成就徽章、解锁知识点和成长轨迹，帮助学生看到学习积累。
- 新增长效记忆页面，基于测评错题和掌握度估计遗忘风险，生成间隔重复卡片、复习任务和记忆方法建议。
- PPTX 导出新增流程图、公式框、知识表格、例题步骤和应用场景卡片。傅里叶变换等公式型主题会将正变换、反变换、变换对、性质表和例题推导分区展示，避免长公式直接混在普通段落中。
## 参赛提交级综合优化补充

- 生成知识图谱按钮已完成前后端链路修复：点击后显示生成状态，接口失败时自动使用本地 Mock 图谱，图谱至少包含节点、箭头连线、关系说明和右侧节点详情。
- 学习路径重新生成接入统一会话状态：请求体包含当前主题、课程、目标、画像、薄弱点、测评结果和资源偏好，返回后同步写入 Pinia/localStorage 与后端 `runtime_learning_session.json`。
- 成长积分新增去重机制：生成类行为按“事件类型 + 主题 + 日期”最多奖励一次，重复点击不会刷分；测评、阶段完成、导出讲解稿等学习完成类行为按实际完成情况奖励。
- 资源生成增加 ReviewAgent 质量审核结果，展示可信度、来源依据、审核状态和补充建议，用于支撑 RAG 与防幻觉机制。
- 首页新增“一键演示闭环”，可自动执行画像、知识图谱、资源包、学习路径、模拟测评和学习报告生成，适合现场快速演示。
- 新增“教师看板”页面，提供资源审核列表、题库审核列表、班级薄弱点热力图、常见问题排行、优秀资源沉淀和低置信度内容复核入口。
- 学习报告页的导出 MD / PPTX / PDF / 讲解稿按钮已统一样式；生成音频在未配置 TTS 时会自动降级生成可下载讲解稿。
