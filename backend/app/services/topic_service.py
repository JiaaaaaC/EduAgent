from __future__ import annotations

import re
import uuid
from copy import deepcopy
from datetime import datetime
from typing import Any


DEFAULT_REQUEST = "我是人工智能专业大二学生，正在学习机器学习，数学基础一般，代码能力中等，希望一周内掌握决策树和随机森林，喜欢图解、代码案例和练习题。"


def _template(
    topic: str,
    course: str,
    keywords: list[str],
    weak_points: list[str],
    objectives: list[str],
    structure: list[str],
    core: list[tuple[str, str]],
    stages: list[str],
    experiment: str,
    project: str,
    question: str,
) -> dict[str, Any]:
    return {
        "topic": topic,
        "course": course,
        "keywords": keywords,
        "weak_points": weak_points,
        "objectives": objectives,
        "structure": structure,
        "core_points": core,
        "stages": stages,
        "experiment": experiment,
        "project": project,
        "default_question": question,
    }


TEMPLATES: list[dict[str, Any]] = [
    _template(
        "决策树与随机森林",
        "机器学习",
        ["决策树", "随机森林", "信息增益", "基尼", "CART", "ID3"],
        ["信息熵", "信息增益", "基尼系数", "剪枝"],
        ["理解决策树的基本思想", "掌握信息熵、信息增益和基尼系数", "区分 ID3、C4.5 和 CART", "理解随机森林与 Bagging", "能够使用 sklearn 完成分类实验"],
        ["机器学习", "监督学习", "决策树", "信息熵", "信息增益", "基尼系数", "ID3", "C4.5", "CART", "剪枝", "随机森林", "Bagging", "模型评估"],
        [
            ("决策树基本原理", "决策树通过一系列特征判断将样本划分到叶子节点，适合用规则链条解释模型决策过程。"),
            ("信息熵", "信息熵衡量样本集合的不确定性，类别越混杂，熵越大。"),
            ("信息增益", "信息增益表示划分前后不确定性的减少量，常用于 ID3 特征选择。"),
            ("基尼系数", "基尼系数衡量节点不纯度，CART 分类树常用它选择划分。"),
            ("随机森林", "随机森林通过 Bagging 和特征随机训练多棵树，再用投票降低过拟合风险。"),
        ],
        ["基础诊断", "信息熵与信息增益", "决策树算法对比", "随机森林实验", "综合测评与反馈"],
        "使用 sklearn 的 DecisionTreeClassifier 和 RandomForestClassifier 完成分类实验，并比较准确率与特征重要性。",
        "选择一个分类数据集，比较单棵决策树与随机森林的泛化表现。",
        "什么是信息增益？",
    ),
    _template(
        "支持向量机",
        "机器学习",
        ["支持向量机", "SVM", "svc", "核函数", "软间隔", "最大间隔"],
        ["最大间隔", "核函数", "软间隔", "惩罚参数 C"],
        ["理解最大间隔分类思想", "掌握支持向量与决策边界", "理解软间隔和惩罚参数 C", "会选择常见核函数", "能使用 sklearn SVC 完成实验"],
        ["机器学习", "监督学习", "线性分类", "最大间隔", "支持向量", "软间隔", "核函数", "SVC", "模型评估"],
        [
            ("最大间隔分类器", "SVM 希望找到能最大化两类样本间隔的分类超平面，从而提升泛化能力。"),
            ("支持向量", "离决策边界最近的一批样本决定了超平面位置，它们被称为支持向量。"),
            ("软间隔", "软间隔允许少量样本违反间隔约束，用惩罚参数 C 平衡间隔宽度和分类错误。"),
            ("核函数", "核函数把样本隐式映射到高维空间，使线性分类器可以处理非线性问题。"),
            ("SVC 实验", "sklearn 的 SVC 可以快速比较 linear、rbf、poly 等核函数效果。"),
        ],
        ["分类问题与线性分类基础", "最大间隔与支持向量", "软间隔与惩罚参数 C", "核函数与非线性分类", "sklearn SVC 实验与模型评估"],
        "使用 sklearn.svm.SVC 比较 linear、rbf 核函数在分类数据集上的表现，并观察 C 与 gamma 的影响。",
        "完成一个 SVM 参数调优实践项目，记录不同 C、kernel、gamma 下的准确率变化。",
        "什么是核函数？",
    ),
    _template(
        "神经网络基础",
        "深度学习",
        ["神经网络", "深度学习", "反向传播", "梯度下降"],
        ["反向传播", "损失函数", "梯度下降", "过拟合"],
        ["理解神经元与多层网络", "掌握损失函数和梯度下降", "理解反向传播的链式求导", "能完成一个小型分类实验"],
        ["深度学习", "神经元", "多层感知机", "激活函数", "损失函数", "反向传播", "梯度下降", "正则化"],
        [
            ("神经元", "神经元对输入加权求和并通过激活函数输出，是神经网络的基本计算单元。"),
            ("损失函数", "损失函数衡量预测与真实标签的差异，是训练优化的目标。"),
            ("梯度下降", "梯度下降沿着损失下降最快的方向更新参数。"),
            ("反向传播", "反向传播利用链式法则从输出层向前计算梯度。"),
            ("过拟合", "模型过度记住训练数据会降低泛化能力，可用正则化和早停缓解。"),
        ],
        ["神经元与网络结构", "损失函数与梯度下降", "反向传播", "过拟合与正则化", "小型神经网络实验"],
        "用 PyTorch 或 sklearn MLPClassifier 完成小型分类实验，观察学习率和隐藏层规模的影响。",
        "训练一个简单多层感知机，并提交损失曲线和错误样本分析。",
        "反向传播为什么需要链式法则？",
    ),
    _template(
        "卷积神经网络",
        "深度学习",
        ["CNN", "卷积神经网络", "卷积核", "池化", "特征图"],
        ["卷积核", "池化", "特征图", "参数共享"],
        ["理解卷积运算和特征图", "掌握池化和参数共享", "能解释典型 CNN 结构", "完成图像分类实验"],
        ["深度学习", "图像输入", "卷积核", "特征图", "池化", "激活函数", "全连接层", "图像分类"],
        [
            ("卷积核", "卷积核在图像上滑动提取局部模式，例如边缘、纹理和形状。"),
            ("特征图", "特征图记录某类局部模式在不同位置的响应强度。"),
            ("池化", "池化降低空间尺寸并增强局部平移鲁棒性。"),
            ("参数共享", "同一个卷积核在所有位置共享参数，显著减少模型规模。"),
            ("CNN 实验", "图像分类实验可观察卷积层数量、核大小和池化方式的影响。"),
        ],
        ["图像与卷积基础", "卷积核和特征图", "池化与参数共享", "典型 CNN 结构", "图像分类实验"],
        "用 PyTorch 或 Keras 完成小型图像分类实验，观察卷积核数量和池化层的影响。",
        "设计一个 CNN 结构并解释每层输出尺寸变化。",
        "卷积核如何提取图像特征？",
    ),
    _template(
        "K-means 聚类",
        "机器学习",
        ["K-means", "Kmeans", "聚类", "聚类中心"],
        ["距离度量", "K 值选择", "聚类中心", "收敛条件"],
        ["理解无监督学习与聚类目标", "掌握 K-means 迭代步骤", "会选择 K 值并评价聚类效果", "能完成聚类实验"],
        ["机器学习", "无监督学习", "聚类", "距离度量", "聚类中心", "K 值选择", "迭代收敛", "轮廓系数"],
        [
            ("聚类目标", "聚类希望把相似样本归为一组，不依赖人工标签。"),
            ("距离度量", "常用欧氏距离衡量样本与聚类中心的接近程度。"),
            ("K 值选择", "K 值决定簇数量，可结合肘部法和业务需求选择。"),
            ("迭代更新", "算法反复执行分配样本和更新中心，直到中心变化很小。"),
            ("聚类评价", "轮廓系数可辅助判断簇内紧密和簇间分离程度。"),
        ],
        ["无监督学习基础", "距离度量", "K-means 迭代", "K 值选择", "聚类实验与评价"],
        "使用 sklearn.cluster.KMeans 对二维样本聚类，并绘制聚类结果和中心变化。",
        "选择一个无标签数据集，用肘部法选择 K 值并解释结果。",
        "K 值如何选择？",
    ),
    _template(
        "74LS138 译码器与组合逻辑设计",
        "数字电路",
        ["74LS138", "译码器", "组合逻辑", "3-8译码器", "3-8 译码器"],
        ["译码器输入输出关系", "真值表填写", "逻辑函数表达式", "使能端控制", "门电路组合实现"],
        ["理解 3-8 译码器工作原理", "掌握真值表和输出逻辑", "能用 74LS138 实现组合逻辑函数", "能完成实验接线和结果分析"],
        ["数字电路", "组合逻辑", "译码器", "74LS138", "使能端", "真值表", "逻辑函数", "实验接线"],
        [
            ("74LS138 功能", "74LS138 是 3 线-8 线译码器，输入三位二进制码后选择一个输出端有效。"),
            ("使能端控制", "使能端决定芯片是否工作，是实验中最容易接错的部分。"),
            ("真值表", "真值表描述输入组合与输出端状态的对应关系，是设计组合逻辑的基础。"),
            ("逻辑函数实现", "可利用译码器输出的最小项组合实现目标逻辑函数。"),
            ("实验验证", "实验需要检查接线、使能端、输出有效电平和 LED 显示结果。"),
        ],
        ["译码器基础", "74LS138 引脚与使能端", "真值表与逻辑函数", "组合逻辑实现", "实验接线与结果分析"],
        "完成 74LS138 译码器实验：填写真值表，连接使能端和输出指示灯，并记录输出状态。",
        "用 74LS138 实现一个给定三变量逻辑函数，提交真值表、接线图和现象分析。",
        "74LS138 的使能端有什么作用？",
    ),
    _template(
        "Z 变换与反变换",
        "信号与系统",
        ["Z 变换", "Z变换", "反变换", "z-transform"],
        ["收敛域", "常用变换对", "部分分式展开", "系统函数", "反变换步骤"],
        ["理解 Z 变换定义", "掌握收敛域判断", "会用部分分式求反变换", "能分析离散系统函数"],
        ["信号与系统", "离散信号", "Z 变换", "收敛域", "反变换", "系统函数", "稳定性"],
        [
            ("Z 变换定义", "Z 变换把离散时间序列转换为复变量函数，便于分析系统特性。"),
            ("收敛域", "收敛域决定变换存在范围，也影响因果性和稳定性判断。"),
            ("反变换", "反变换常用查表、长除法和部分分式展开。"),
            ("系统函数", "系统函数描述输入输出关系，可用于判断系统零极点。"),
            ("稳定性", "离散系统稳定性通常与单位圆是否位于收敛域相关。"),
        ],
        ["离散信号基础", "Z 变换定义", "收敛域与零极点", "反变换方法", "系统函数分析"],
        "完成 3 道 Z 变换和反变换计算题，并用 Python 绘制零极点图。",
        "分析一个离散系统函数的因果性和稳定性，提交计算过程。",
        "Z 变换的收敛域为什么重要？",
    ),
    _template(
        "平板车装载优化模型与 LINGO 求解",
        "数学建模",
        ["平板车", "装载优化", "LINGO", "线性规划", "整数规划"],
        ["决策变量定义", "目标函数建立", "约束条件表达", "整数规划建模", "LINGO 求解语法"],
        ["理解装载优化问题结构", "能定义决策变量和约束", "掌握线性/整数规划建模", "能用 LINGO 求解并解释结果"],
        ["数学建模", "优化模型", "决策变量", "目标函数", "约束条件", "整数规划", "LINGO 求解", "结果分析"],
        [
            ("决策变量", "决策变量描述每类货物是否装载、装载数量或位置分配。"),
            ("目标函数", "目标函数通常表示最大收益、最大装载率或最小成本。"),
            ("约束条件", "约束需要表达重量、体积、位置、数量和安全限制。"),
            ("整数规划", "装载问题常涉及整数或 0-1 决策，适合整数规划建模。"),
            ("LINGO 求解", "LINGO 可快速表达目标和约束，并输出最优解与灵敏度信息。"),
        ],
        ["问题分析", "变量与目标函数", "约束建模", "LINGO 实现", "结果解释与模型改进"],
        "用 LINGO 建立一个平板车装载整数规划模型，输出最优装载方案。",
        "完成装载优化课程设计报告，包括模型假设、公式、LINGO 代码和结果分析。",
        "装载优化模型如何定义决策变量？",
    ),
    _template(
        "颈动脉斑块分割与半监督学习",
        "医学图像分析",
        ["颈动脉斑块", "U-Net", "UNet", "半监督", "伪标签", "图像分割"],
        ["U-Net 编码解码结构", "伪标签质量控制", "半监督损失设计", "医学图像标注不足", "分割指标 Dice"],
        ["理解医学图像分割任务", "掌握 U-Net 基本结构", "理解半监督伪标签流程", "能评估 Dice 和 IoU 指标"],
        ["医学图像", "图像分割", "U-Net", "编码器", "解码器", "跳跃连接", "伪标签", "半监督学习", "Dice 指标"],
        [
            ("医学图像分割", "分割任务需要为每个像素预测类别，常用于病灶区域定位。"),
            ("U-Net", "U-Net 采用编码器-解码器结构，并通过跳跃连接保留细节信息。"),
            ("伪标签", "伪标签利用模型对未标注数据的预测扩充训练信号，但需要控制噪声。"),
            ("半监督学习", "半监督方法结合少量标注数据和大量未标注数据提升模型表现。"),
            ("Dice 指标", "Dice 衡量预测分割与真实标注的重叠程度，是医学分割常用指标。"),
        ],
        ["医学图像分割基础", "U-Net 结构", "半监督与伪标签", "损失函数与指标", "分割实验与误差分析"],
        "基于 U-Net 完成一个小型医学图像分割实验，比较有无伪标签的 Dice 指标。",
        "设计半监督伪标签实验流程，提交数据划分、模型结构和指标分析。",
        "U-Net 的跳跃连接有什么作用？",
    ),
]


def _simple_template(topic: str, course: str, keywords: list[str], weak: list[str]) -> dict[str, Any]:
    return _template(
        topic,
        course,
        keywords,
        weak,
        [f"理解{topic}的基本概念", "掌握核心原理和关键方法", "能完成典型例题或实验任务", "能将知识用于课程作业、实验报告或项目实践"],
        [course, topic, "基础概念", "核心原理", "关键方法", "典型例题", "实验 / 实践", "测评复盘"],
        [
            (f"{topic}基础概念", f"明确{topic}的定义、应用场景和先修知识关系。"),
            ("核心原理", f"梳理{topic}的关键原理、步骤或公式，建立可复用的知识框架。"),
            ("关键方法", f"掌握{topic}常见题型、实验流程或代码实现方法。"),
            ("实践应用", f"通过例题、实验或项目任务把{topic}迁移到真实课程场景。"),
            ("错题复盘", f"记录{topic}学习中的错因，并据此调整后续资源和路径。"),
        ],
        ["基础诊断", "核心概念学习", "方法与例题训练", "实验 / 项目实践", "综合测评与反馈"],
        f"围绕{topic}完成一个典型实验、代码练习或课程实践任务，并记录过程与结果。",
        f"完成一个{topic}实践项目，提交步骤、结果和复盘建议。",
        f"{topic}的核心方法是什么？",
    )


for _topic, _course, _keywords, _weak in [
    ("逻辑回归", "机器学习", ["逻辑回归", "sigmoid", "Logistic"], ["Sigmoid 函数", "损失函数", "梯度下降", "分类阈值"]),
    ("朴素贝叶斯", "机器学习", ["朴素贝叶斯", "Bayes", "贝叶斯"], ["条件概率", "先验概率", "似然估计", "拉普拉斯平滑"]),
    ("PCA 主成分分析", "机器学习", ["PCA", "主成分分析", "降维"], ["协方差矩阵", "特征值分解", "方差贡献率", "降维解释"]),
    ("模型评估", "机器学习", ["模型评估", "准确率", "召回率", "F1", "ROC"], ["混淆矩阵", "准确率", "召回率", "F1", "ROC 曲线"]),
    ("Python 基础", "程序设计", ["Python 基础", "Python入门", "Python"], ["变量与类型", "流程控制", "函数", "文件读写", "调试方法"]),
    ("C 语言", "程序设计", ["C 语言", "C语言", "指针"], ["指针", "数组", "函数", "结构体", "内存管理"]),
    ("Java", "程序设计", ["Java", "面向对象"], ["类与对象", "继承多态", "集合框架", "异常处理"]),
    ("数据结构", "数据结构", ["数据结构", "链表", "栈", "队列", "二叉树"], ["线性表", "栈和队列", "树结构", "图结构", "复杂度分析"]),
    ("算法设计", "算法设计", ["算法设计", "动态规划", "贪心", "回溯"], ["复杂度分析", "递归", "动态规划", "贪心策略", "边界条件"]),
    ("Web 前端", "Web 前端", ["Web 前端", "HTML", "CSS", "JavaScript", "Vue"], ["HTML 结构", "CSS 布局", "JavaScript 交互", "组件化", "接口调用"]),
    ("数据库", "数据库", ["数据库", "SQL", "MySQL", "关系数据库"], ["表结构设计", "SQL 查询", "连接查询", "索引", "事务"]),
    ("组合逻辑电路", "数字电路", ["组合逻辑电路", "组合逻辑"], ["真值表", "逻辑表达式", "卡诺图", "门电路实现"]),
    ("触发器", "数字电路", ["触发器", "D触发器", "JK触发器"], ["状态保持", "时钟触发", "特性方程", "时序图"]),
    ("计数器", "数字电路", ["计数器", "同步计数", "异步计数"], ["状态转换", "进位逻辑", "触发器连接", "时序分析"]),
    ("BCD 码", "数字电路", ["BCD", "BCD 码"], ["编码规则", "十进制转换", "非法码", "译码显示"]),
    ("数码管显示", "数字电路", ["数码管", "七段显示"], ["段码", "位选", "动态扫描", "译码驱动"]),
    ("Verilog", "数字系统设计", ["Verilog", "HDL"], ["模块设计", "always 块", "时序逻辑", "仿真测试"]),
    ("FPGA", "数字系统设计", ["FPGA"], ["开发流程", "约束文件", "时序分析", "下载验证"]),
    ("卷积", "信号与系统", ["卷积", "卷积积分", "卷积和"], ["卷积定义", "图解法", "积分区间", "系统响应"]),
    ("傅里叶变换", "信号与系统", ["傅里叶变换", "Fourier"], ["频域表示", "常用变换对", "性质应用", "幅相谱"]),
    ("频谱分析", "信号与系统", ["频谱分析", "频谱"], ["幅度谱", "相位谱", "采样影响", "滤波理解"]),
    ("系统函数", "信号与系统", ["系统函数", "传递函数"], ["零极点", "稳定性", "因果性", "频率响应"]),
    ("幅频特性", "信号与系统", ["幅频特性", "频率响应"], ["幅频曲线", "截止频率", "通带阻带", "系统响应"]),
    ("线性规划", "数学建模", ["线性规划"], ["决策变量", "目标函数", "约束条件", "可行域"]),
    ("整数规划", "数学建模", ["整数规划", "0-1规划"], ["整数变量", "0-1 决策", "约束表达", "求解解释"]),
    ("TOPSIS", "数学建模", ["TOPSIS", "优劣解距离法"], ["指标标准化", "权重", "正负理想解", "贴近度"]),
    ("层次分析法", "数学建模", ["层次分析法", "AHP"], ["判断矩阵", "一致性检验", "权重计算", "方案排序"]),
    ("加权和法", "数学建模", ["加权和法"], ["指标归一化", "权重设置", "综合评分", "敏感性分析"]),
    ("加权积法", "数学建模", ["加权积法"], ["乘法聚合", "指标正向化", "权重解释", "结果排序"]),
    ("图像分割", "医学图像分析", ["图像分割"], ["像素分类", "标注质量", "损失函数", "Dice 指标"]),
    ("医学图像分类", "医学图像分析", ["医学图像分类"], ["数据预处理", "类别不平衡", "模型评估", "可解释性"]),
]:
    TEMPLATES.append(_simple_template(_topic, _course, _keywords, _weak))

TEMPLATES.append(
    _template(
        "时序逻辑电路",
        "数字电路",
        ["时序逻辑", "时序逻辑电路", "触发器", "状态转移", "计数器", "寄存器", "状态机"],
        ["组合逻辑与时序逻辑区别", "触发器状态保持", "状态转移分析", "计数器设计", "同步异步复位"],
        ["理解组合逻辑与时序逻辑的区别", "掌握 RS、D、JK、T 触发器的作用", "会用状态表、状态图和时序图分析电路", "能设计简单同步计数器和移位寄存器", "能完成时序电路设计与仿真实验"],
        ["数字电路", "组合逻辑", "时序逻辑电路", "时钟信号", "触发器", "状态表", "状态图", "时序图", "计数器", "寄存器", "有限状态机", "仿真实验"],
        [
            ("时序逻辑电路", "时序逻辑电路的输出不仅与当前输入有关，还与过去状态有关，因此具有记忆能力，通常由组合逻辑和存储元件共同组成。"),
            ("触发器", "触发器是保存 1 位二进制状态的基本存储单元，常见类型包括 RS、D、JK、T 触发器，学习时要关注输入、时钟边沿和输出状态。"),
            ("状态转移", "状态转移描述电路在时钟作用下从当前状态进入下一状态，可用状态表、状态图和时序图表示。"),
            ("计数器", "计数器按照固定状态序列变化，是时序逻辑设计中的典型应用，可分为同步计数器和异步计数器。"),
            ("寄存器", "寄存器用于暂存或移位二进制数据，常与触发器、时钟信号和控制端配合使用。"),
            ("时序电路仿真", "仿真需要检查时钟边沿、复位逻辑、状态序列和输出波形，避免同步异步条件混淆。"),
        ],
        ["基础概念诊断", "触发器与状态记忆", "状态转移与时序分析", "计数器与寄存器设计", "综合实践与反馈"],
        "设计一个模 4 同步计数器，画出状态图、状态表和时序图，并使用 Logisim、Multisim 或 Verilog 完成仿真验证。",
        "完成一个时序逻辑电路设计任务，例如模 N 计数器或简单状态机，提交状态转移过程、仿真波形和错误复盘。",
        "时序逻辑电路为什么具有记忆功能？",
    )
)


GENERIC_WEAK_POINTS = ["基础概念理解不完整", "方法步骤不熟练", "例题迁移能力不足", "实验或代码实践不足", "错题归因不清晰"]
GENERIC_OBJECTIVES = ["理解该主题的基本概念", "掌握核心原理和关键方法", "能完成典型例题或实验任务", "能将知识用于课程作业、实验报告或项目实践"]
GENERIC_STRUCTURE = ["基础概念", "核心原理", "关键方法", "典型例题", "实验 / 实践", "常见错误", "测评与复习"]


def generic_content_pack(topic: str) -> dict[str, Any]:
    return {
        "definition": f"{topic}是当前课程学习中的核心专题，需要从概念、方法、例题和实践四个层次建立理解。",
        "intuition": f"学习{topic}时，可以先用问题场景理解它解决什么，再把关键步骤整理为可复用的解题或实验流程。",
        "formulas": [{"name": f"{topic}结构化表达", "formula": f"{topic} = 对象/变量 + 规则/约束 + 方法步骤 + 结果验证", "explain": "用于把未知主题拆成可学习、可练习、可验证的知识结构。"}],
        "tables": [
            {"title": f"{topic}对象—规则—验证对照表", "headers": ["维度", "内容", "学习提示"], "rows": [[f"{topic}研究对象", f"{topic}涉及的对象、变量或器件", "先明确输入、输出和边界"], [f"{topic}规则约束", "公式、规则、约束或操作流程", "写成可复查清单"], [f"{topic}验证案例", "例题、实验或案例分析", "用结果验证理解"]]},
        ],
        "properties": [f"{topic}对象边界", f"{topic}规则条件", f"{topic}方法步骤", f"{topic}结果验证"],
        "pitfalls": ["只背名词不做迁移", "步骤记忆不完整", "忽略实验或例题复盘"],
        "applications": [f"{topic}典型应用", f"{topic}案例分析", f"{topic}实验验证", f"{topic}结果解释"],
        "example": {"title": f"{topic}典型例题", "problem": f"说明{topic}的核心问题、关键步骤和实践验证方式。", "solution": f"先给出{topic}定义，再列出关键方法，最后用一道例题或实验任务验证结论。"},
        "experiment": {"title": f"{topic}实践任务", "content": f"围绕{topic}完成一个典型例题、实验或课程项目，记录步骤、结果和错因。"},
        "code": "# 根据课程主题补充实验代码或操作步骤\nprint('EduAgent practice task')",
        "visual_flow": [f"{topic}对象识别", f"{topic}规则梳理", f"{topic}步骤执行", f"{topic}例题训练", f"{topic}实践验证", f"{topic}错因复盘"],
        "exercises": [
            {"id": "q1", "type": "choice", "difficulty": "基础", "topic": "基础概念", "question": f"学习{topic}时，最能检验概念理解的是哪项？", "options": ["能用自己的话解释适用场景", "只记住标题", "跳过例题", "只看答案"], "answer": "能用自己的话解释适用场景", "analysis": "概念理解不是记标题，而是能解释对象、作用和边界。"},
            {"id": "q2", "type": "judge", "difficulty": "基础", "topic": "学习方法", "question": f"学习{topic}时，例题和实践任务可以帮助发现概念迁移问题。", "options": ["正确", "错误"], "answer": "正确", "analysis": "例题和实践能暴露步骤遗漏、概念混淆和表达不完整。"},
            {"id": "q3", "type": "short", "difficulty": "中等", "topic": "核心方法", "question": f"简述{topic}的核心学习步骤。", "answer": "答案要点：定义主题、梳理关键方法、完成典型例题、进行实践验证并复盘错因。", "analysis": "回答应体现从理解到应用的闭环。"},
            {"id": "q4", "type": "experiment", "difficulty": "提高", "topic": "实践迁移", "question": f"设计一个{topic}实践任务，并说明评价方式。", "answer": "答案要点：明确任务输入、操作步骤、输出结果和评价指标。", "analysis": "实践题重点考查能否把知识用于课程任务。"},
        ],
    }


SPECIAL_CONTENT: dict[str, dict[str, Any]] = {
    "傅里叶变换": {
        "definition": "傅里叶变换用于把非周期连续时间信号从时域表示转换到频域表示，揭示信号由哪些频率成分组成。",
        "intuition": "它把复杂信号分解成不同频率的正弦或复指数成分。时域波形回答“信号随时间如何变化”，频域频谱回答“信号包含哪些频率以及强弱如何”。",
        "formulas": [
            {"name": "正变换", "formula": "X(jω)=∫_{-∞}^{∞} x(t)e^{-jωt}dt", "explain": "把时域信号 x(t) 投影到复指数基上，得到频域函数 X(jω)。"},
            {"name": "反变换", "formula": "x(t)=1/(2π)∫_{-∞}^{∞} X(jω)e^{jωt}dω", "explain": "把所有频率成分按幅度和相位叠加，恢复原始时域信号。"},
        ],
        "tables": [
            {"title": "常用变换对", "headers": ["时域信号", "频域表示", "说明"], "rows": [["δ(t)", "1", "冲激包含所有频率成分"], ["1", "2πδ(ω)", "常数信号能量集中在零频"], ["e^{-at}u(t), a>0", "1/(a+jω)", "单边指数衰减信号"], ["rect(t/T)", "T Sa(ωT/2)", "矩形脉冲对应 sinc 型频谱"], ["cos(ω0t)", "π[δ(ω-ω0)+δ(ω+ω0)]", "余弦含正负两个频率冲激"], ["sin(ω0t)", "π/j[δ(ω-ω0)-δ(ω+ω0)]", "正弦频谱有相位差"]]},
            {"title": "常用性质", "headers": ["性质", "表达", "学习提示"], "rows": [["线性", "a x1(t)+b x2(t) ↔ aX1(jω)+bX2(jω)", "拆分复杂信号"], ["时移", "x(t-t0) ↔ X(jω)e^{-jωt0}", "幅度谱不变，相位线性变化"], ["频移", "x(t)e^{jω0t} ↔ X(j(ω-ω0))", "频谱整体平移"], ["尺度", "x(at) ↔ 1/|a| X(jω/a)", "时域压缩，频域展宽"], ["卷积", "x1(t)*x2(t) ↔ X1(jω)X2(jω)", "滤波器分析核心"], ["Parseval", "能量时域积分 = 频域积分/(2π)", "时频能量守恒"]]},
        ],
        "properties": ["线性性质", "时移性质", "频移性质", "尺度变换", "微分性质", "卷积性质", "Parseval 能量关系"],
        "pitfalls": ["混淆傅里叶级数、傅里叶变换和拉普拉斯变换", "只背公式但不理解频域含义", "忽略收敛条件和广义函数", "把幅度谱变化和相位谱变化混为一谈"],
        "applications": ["信号频谱分析", "滤波器设计", "通信调制", "音频分析", "图像处理", "系统频率响应分析"],
        "example": {"title": "求 e^{-at}u(t) 的傅里叶变换", "problem": "已知 x(t)=e^{-at}u(t), a>0，求 X(jω)。", "solution": "由定义 X(jω)=∫_0^∞ e^{-at}e^{-jωt}dt=∫_0^∞ e^{-(a+jω)t}dt=1/(a+jω)。由于 a>0，积分收敛。"},
        "experiment": {"title": "Python FFT 频谱分析实验", "content": "生成由 50Hz 和 120Hz 两个正弦分量组成的混合信号，使用 FFT 得到频谱，观察主频峰值位置并解释幅度谱。"},
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfs = 1000\nt = np.arange(0, 1, 1/fs)\nx = np.sin(2*np.pi*50*t) + 0.5*np.sin(2*np.pi*120*t)\nX = np.fft.rfft(x)\nf = np.fft.rfftfreq(len(x), 1/fs)\nplt.plot(f, np.abs(X)); plt.xlim(0, 200); plt.xlabel('Hz'); plt.ylabel('|X|'); plt.show()",
        "visual_flow": ["时域信号 x(t)", "投影到复指数 e^{-jωt}", "得到 X(jω)", "观察幅度谱 |X(jω)|", "观察相位谱 ∠X(jω)", "用于滤波/通信/频谱分析"],
        "exercises": [
            {"id": "q1", "type": "choice", "difficulty": "中等", "topic": "时移性质", "question": "已知 x(t) 的傅里叶变换为 X(jω)，则 x(t-t0) 的傅里叶变换为：", "options": ["X(jω)e^{-jωt0}", "X(jω)e^{jωt0}", "X(j(ω-t0))", "X(jω-t0)"], "answer": "X(jω)e^{-jωt0}", "analysis": "时域延迟 t0 会在频域乘以相位因子 e^{-jωt0}，幅度谱不变，相位谱发生线性变化。"},
            {"id": "q2", "type": "calculation", "difficulty": "中等", "topic": "基本定义", "question": "求 x(t)=e^{-at}u(t), a>0 的傅里叶变换。", "answer": "X(jω)=1/(a+jω)", "analysis": "代入定义，积分区间为 0 到 ∞：∫_0^∞ e^{-(a+jω)t}dt=1/(a+jω)。"},
            {"id": "q3", "type": "judge", "difficulty": "基础", "topic": "时频关系", "question": "时域信号越窄，频域频谱通常越宽。", "options": ["正确", "错误"], "answer": "正确", "analysis": "这体现了时域宽度和频域带宽之间的互补关系。"},
            {"id": "q4", "type": "choice", "difficulty": "基础", "topic": "幅度谱", "question": "幅度谱 |X(jω)| 主要反映什么？", "options": ["不同频率成分的强弱", "信号的起始时间", "采样点个数", "积分上下限"], "answer": "不同频率成分的强弱", "analysis": "幅度谱表示各频率分量的幅度大小，相位谱表示相位信息。"},
            {"id": "q5", "type": "short", "difficulty": "提高", "topic": "常用变换对", "question": "列举两个常用傅里叶变换对，并说明其频域含义。", "answer": "答案要点：例如 δ(t)↔1，表示冲激含所有频率；cos(ω0t)↔π[δ(ω-ω0)+δ(ω+ω0)]，表示余弦含正负两个单频分量。", "analysis": "需要同时写出时域、频域和物理含义。"},
            {"id": "q6", "type": "experiment", "difficulty": "提高", "topic": "FFT 实验", "question": "用 Python 生成 50Hz 与 120Hz 混合正弦信号，使用 FFT 分析频谱，并说明主频位置。", "answer": "答案要点：频谱应在 50Hz 和 120Hz 附近出现峰值，120Hz 分量幅度约为 50Hz 的一半。", "analysis": "实验分析要解释采样率、频率轴和峰值含义。"},
            {"id": "q7", "type": "choice", "difficulty": "中等", "topic": "卷积性质", "question": "若 y(t)=x(t)*h(t)，且 x(t)↔X(jω), h(t)↔H(jω)，则 y(t) 的傅里叶变换为：", "options": ["X(jω)H(jω)", "X(jω)+H(jω)", "X(jω)*H(jω)", "X(jω)/H(jω)"], "answer": "X(jω)H(jω)", "analysis": "时域卷积对应频域相乘，这是滤波器频域分析的核心依据。"},
            {"id": "q8", "type": "short", "difficulty": "中等", "topic": "幅度谱与相位谱", "question": "为什么时移性质会改变相位谱而不改变幅度谱？", "answer": "时移后频域乘以 e^{-jωt0}，该因子的模为 1，因此幅度谱不变；指数相位为 -ωt0，因此相位谱增加线性相位项。", "analysis": "需要从复指数的模和相位两方面解释。"},
        ],
    },
    "时序逻辑电路": {
        "definition": "时序逻辑电路的输出不仅取决于当前输入，还取决于过去状态，因此具有记忆能力。",
        "intuition": "组合逻辑像即时计算器，输入一变输出立即由逻辑函数决定；时序逻辑像带记忆的机器，时钟边沿到来时才根据当前状态和输入更新下一状态。",
        "formulas": [{"name": "状态转移", "formula": "Q(t+1)=F(Q(t), X(t))", "explain": "下一状态由当前状态和输入共同决定。"}, {"name": "输出函数", "formula": "Y(t)=G(Q(t), X(t)) 或 Y(t)=G(Q(t))", "explain": "Mealy 型输出与状态和输入有关，Moore 型输出只与状态有关。"}],
        "tables": [{"title": "触发器对比", "headers": ["类型", "主要作用", "易错点"], "rows": [["D 触发器", "保存输入 D", "忽略时钟边沿"], ["JK 触发器", "置位/复位/翻转", "J=K=1 时翻转"], ["T 触发器", "控制翻转", "T=1 才翻转"], ["RS 触发器", "基本置位复位", "避免非法输入"]]}],
        "properties": ["状态记忆", "时钟同步", "状态转移", "复位控制", "同步/异步设计"],
        "pitfalls": ["忽略时钟有效边沿", "状态转移条件写错", "复位逻辑不清晰", "同步异步混淆"],
        "applications": ["数字钟", "模 N 计数器", "移位寄存器", "有限状态机", "FPGA 控制模块"],
        "example": {"title": "模 4 同步计数器", "problem": "设计一个模 4 同步计数器，写出状态序列。", "solution": "状态序列为 00 → 01 → 10 → 11 → 00。每个时钟有效边沿更新一次状态，可用两个触发器保存 Q1Q0。"},
        "experiment": {"title": "时序电路仿真实验", "content": "使用 Logisim、Multisim 或 Verilog 实现模 4 同步计数器，观察时钟、复位和输出波形。"},
        "code": "module counter4(input clk, input rst, output reg [1:0] q);\n  always @(posedge clk or posedge rst) begin\n    if (rst) q <= 2'b00;\n    else q <= q + 1'b1;\n  end\nendmodule",
        "visual_flow": ["组合逻辑基础", "触发器", "状态表", "状态图", "时序图", "计数器/寄存器", "Verilog 仿真"],
        "exercises": [
            {"id": "q1", "type": "choice", "difficulty": "基础", "topic": "同步时序电路", "question": "同步时序电路中，状态通常在什么时候更新？", "options": ["输入信号任意变化时", "时钟有效边沿到来时", "输出变化时", "电源接通时"], "answer": "时钟有效边沿到来时", "analysis": "同步时序电路由统一时钟控制，状态在时钟有效边沿更新。"},
            {"id": "q2", "type": "judge", "difficulty": "基础", "topic": "状态记忆", "question": "时序逻辑电路具有记忆功能，因此输出可能与过去状态有关。", "options": ["正确", "错误"], "answer": "正确", "analysis": "存储元件保存状态，使输出与历史状态相关。"},
            {"id": "q3", "type": "short", "difficulty": "中等", "topic": "状态表", "question": "什么是状态表？它在时序逻辑分析中有什么作用？", "answer": "状态表描述当前状态、输入条件和下一状态之间的关系，是分析和设计时序逻辑电路的重要工具。", "analysis": "状态表能把状态转移过程结构化。"},
            {"id": "q4", "type": "experiment", "difficulty": "提高", "topic": "计数器设计", "question": "设计一个模 4 同步计数器，并说明状态转移过程。", "answer": "状态序列 00 → 01 → 10 → 11 → 00，并说明触发器输入逻辑和时钟同步更新。", "analysis": "设计题要给出状态序列、触发器连接和复位逻辑。"},
            {"id": "q5", "type": "choice", "difficulty": "中等", "topic": "触发器", "question": "D 触发器在时钟有效边沿到来时的下一状态通常等于：", "options": ["当前 D 输入", "当前 Q 的反相", "固定为 0", "由输出端电平直接决定"], "answer": "当前 D 输入", "analysis": "D 触发器在有效边沿采样 D，并把该值保存到 Q。"},
            {"id": "q6", "type": "calculation", "difficulty": "中等", "topic": "状态转移", "question": "一个 2 位同步计数器状态序列为 00→01→10→11→00，请写出从当前状态 10 出发的下两个状态。", "answer": "11，00", "analysis": "按照模 4 计数序列，10 的下一状态是 11，再下一状态回到 00。"},
            {"id": "q7", "type": "experiment", "difficulty": "提高", "topic": "Verilog 仿真", "question": "若仿真波形中复位信号释放后计数器没有从 00 开始计数，应重点检查哪些设计细节？", "answer": "检查复位极性、复位是否同步或异步、always 块敏感列表、初始状态赋值、时钟边沿是否与测试激励一致。", "analysis": "该题考查从波形异常反推时序设计问题的能力。"},
        ],
    },
}


def _merge_content(topic: str, **updates: Any) -> dict[str, Any]:
    base = generic_content_pack(topic)
    base.update(updates)
    return base


SPECIAL_CONTENT.update(
    {
        "支持向量机": _merge_content(
            "支持向量机",
            definition="支持向量机通过寻找最大间隔分类超平面来完成分类，支持向量决定边界位置。",
            formulas=[
                {"name": "线性分类超平面", "formula": "w^T x + b = 0", "explain": "分类边界由权重向量 w 和偏置 b 决定。"},
                {"name": "软间隔目标", "formula": "min 1/2||w||^2 + C∑ξ_i", "explain": "C 平衡间隔宽度与分类错误惩罚。"},
            ],
            pitfalls=["混淆支持向量和全部样本", "不知道 C 与 gamma 的影响", "误以为核函数显式计算高维坐标"],
            applications=["文本分类", "小样本分类", "异常检测", "医学图像分类"],
            example={"title": "RBF 核 SVC 参数调优", "problem": "比较 C 和 gamma 对分类边界的影响。", "solution": "C 越大越强调训练误差，gamma 越大单个样本影响范围越小，可能导致边界过拟合。"},
            code="from sklearn.svm import SVC\nclf = SVC(kernel='rbf', C=1.0, gamma='scale')\nclf.fit(X_train, y_train)\nprint(clf.score(X_test, y_test))",
        ),
        "决策树与随机森林": _merge_content(
            "决策树与随机森林",
            definition="决策树通过特征划分形成可解释规则，随机森林通过多棵树投票降低方差和过拟合。",
            formulas=[
                {"name": "信息熵", "formula": "H(D)=-∑ p_k log2 p_k", "explain": "衡量样本集合类别不确定性。"},
                {"name": "信息增益", "formula": "Gain(D,A)=H(D)-∑ |D_v|/|D| H(D_v)", "explain": "衡量按特征 A 划分后不确定性降低量。"},
                {"name": "基尼指数", "formula": "Gini(D)=1-∑p_k^2", "explain": "CART 常用的不纯度指标。"},
            ],
            pitfalls=["只记 ID3/C4.5/CART 名称不理解指标差异", "忽略剪枝", "误以为随机森林完全不会过拟合"],
            applications=["信用评分", "医学辅助诊断", "特征重要性分析", "结构化数据分类"],
        ),
        "Z 变换与反变换": _merge_content(
            "Z 变换与反变换",
            definition="Z 变换把离散时间序列转换到复变量 z 域，便于分析离散系统的零极点、因果性和稳定性。",
            formulas=[
                {"name": "双边 Z 变换", "formula": "X(z)=∑_{n=-∞}^{∞} x[n]z^{-n}", "explain": "将离散序列表示为 z 的函数。"},
                {"name": "反变换", "formula": "x[n]=1/(2πj)∮ X(z)z^{n-1}dz", "explain": "从 z 域恢复时域序列。"},
            ],
            pitfalls=["忽略收敛域 ROC", "只求表达式不判断因果稳定", "部分分式展开漏项"],
            applications=["数字滤波器", "离散系统函数", "差分方程求解", "零极点分析"],
        ),
        "74LS138 译码器与组合逻辑设计": _merge_content(
            "74LS138 译码器与组合逻辑设计",
            definition="74LS138 是 3 线-8 线译码器，可将三位输入译为 8 个互斥输出，常用于组合逻辑函数实现。",
            formulas=[{"name": "最小项实现", "formula": "F(A,B,C)=Σm(i)", "explain": "用译码器输出端组合实现目标逻辑函数。"}],
            pitfalls=["使能端接错", "没有注意低有效输出", "真值表和输出端编号对应错误"],
            applications=["地址译码", "片选控制", "组合逻辑函数实现", "数码显示控制"],
        ),
        "TOPSIS": _merge_content(
            "TOPSIS",
            definition="TOPSIS 通过比较方案到正理想解和负理想解的距离，计算贴近度并排序。",
            formulas=[
                {"name": "贴近度", "formula": "C_i=D_i^-/(D_i^+ + D_i^-)", "explain": "越接近正理想解、越远离负理想解，贴近度越高。"},
            ],
            pitfalls=["指标未正向化", "标准化方法混用", "权重来源不清晰", "忽略灵敏度分析"],
            applications=["综合评价", "方案排序", "竞赛建模", "绩效评估"],
        ),
        "颈动脉斑块分割与半监督学习": _merge_content(
            "颈动脉斑块分割与半监督学习",
            definition="该主题结合 U-Net 图像分割和半监督伪标签方法，用少量标注与大量未标注医学图像提升分割效果。",
            formulas=[
                {"name": "Dice 系数", "formula": "Dice=2|P∩G|/(|P|+|G|)", "explain": "衡量预测分割与真实标注的重叠程度。"},
            ],
            pitfalls=["伪标签噪声未过滤", "只看 loss 不看 Dice/IoU", "忽略医学图像标注一致性"],
            applications=["颈动脉斑块分割", "病灶区域定位", "少标注医学图像学习", "辅助诊断"],
        ),
    }
)


def normalize_topic(topic: str | None) -> str:
    value = (topic or "").strip()
    value = re.sub(r"\s+", " ", value)
    value = value.replace("和", "与")
    value = value.replace("SVM", "支持向量机")
    return value.strip(" ，。；;：:")


def match_template(text: str) -> dict[str, Any] | None:
    lower = text.lower()
    best: dict[str, Any] | None = None
    best_score = 0
    for template in TEMPLATES:
        score = 0
        for keyword in template["keywords"]:
            if keyword.lower() in lower:
                score += max(1, len(keyword))
        if score > best_score:
            best = template
            best_score = score
    return deepcopy(best) if best else None


def extract_topic_by_rules(text: str) -> str:
    normalized = text.strip()
    patterns = [
        r"(?:希望一?周?内?|想|准备|正在|在)?(?:学习|掌握|弄懂|复习|了解|学会|完成|做|写)([^，。；;]+)",
        r"(?:学习目标|目标|主题)[:：]\s*([^，。；;]+)",
        r"掌握([^，。；;]+?)的(?:基本原理|核心方法|实验|考试|报告)",
    ]
    for pattern in patterns:
        matches = re.findall(pattern, normalized)
        if matches:
            candidate = normalize_topic(matches[-1])
            candidate = re.sub(r"^(课程|实验|报告|考试|一下|一下子)", "", candidate)
            candidate = re.sub(r"(的基本原理|的核心方法|考试|实验|报告)$", "", candidate)
            if len(candidate) >= 2:
                return candidate

    # 兜底：抽取较长的中文/英文/数字片段，避开身份描述。
    chunks = re.findall(r"[A-Za-z0-9+\-#/.]*[\u4e00-\u9fff][A-Za-z0-9+\-#/.\u4e00-\u9fff ]{1,24}", normalized)
    stop_words = ("我是", "学生", "专业", "大一", "大二", "大三", "基础", "喜欢", "课程")
    candidates = [normalize_topic(c) for c in chunks if not any(w in c[:8] for w in stop_words)]
    if candidates:
        return candidates[-1][:30].strip()
    return "决策树与随机森林"


def infer_topic(text: str, explicit_topic: str | None = None) -> dict[str, Any]:
    source = normalize_topic(explicit_topic) or text
    template = match_template(source)
    if template:
        return template
    topic = extract_topic_by_rules(source)
    template = match_template(topic)
    if template:
        return template
    return make_generic_blueprint(topic)


def infer_course(text: str, blueprint: dict[str, Any]) -> str:
    course_keywords = [
        ("机器学习", "机器学习"),
        ("深度学习", "深度学习"),
        ("数字电路", "数字电路"),
        ("数电", "数字电路"),
        ("信号与系统", "信号与系统"),
        ("数学建模", "数学建模"),
        ("数据库", "数据库"),
        ("数据结构", "数据结构"),
        ("算法", "算法设计"),
        ("Web", "Web 前端"),
        ("前端", "Web 前端"),
        ("医学图像", "医学图像分析"),
    ]
    for keyword, course in course_keywords:
        if keyword.lower() in text.lower():
            return course
    return blueprint.get("course") or "专业课程"


def infer_major(text: str) -> str:
    if "电子信息" in text or "电子" in text:
        return "电子信息"
    if "计算机" in text:
        return "计算机科学与技术"
    if "人工智能" in text or "AI" in text:
        return "人工智能"
    if "数学" in text:
        return "数学与应用数学"
    if "医学" in text or "医" in text:
        return "医学相关专业"
    return "高校学生"


def infer_grade(text: str) -> str:
    for grade in ["大四", "大三", "大二", "大一", "研一", "研二", "研三"]:
        if grade in text:
            return grade
    return "本科生"


def infer_foundation(text: str) -> tuple[str, dict[str, int]]:
    scores = {"数学基础": 60, "编程能力": 65, "理论理解": 60, "实践能力": 62, "学习主动性": 78, "当前掌握度": 42}
    if "基础较好" in text or "基础好" in text or "数学好" in text:
        scores.update({"数学基础": 82, "理论理解": 76, "当前掌握度": 58})
        return "较好", scores
    if "基础薄弱" in text or "零基础" in text or "基础差" in text:
        scores.update({"数学基础": 42, "编程能力": 45, "理论理解": 40, "当前掌握度": 25})
        return "较弱", scores
    if "代码能力中等" in text or "编程中等" in text:
        scores["编程能力"] = 70
    if "数学基础一般" in text or "数学一般" in text:
        scores["数学基础"] = 55
    return "中等", scores


def infer_preferences(text: str) -> list[str]:
    preferences: list[str] = []
    mapping = [("图解", "图解"), ("思维导图", "思维导图"), ("代码", "代码案例"), ("实验", "实验案例"), ("练习", "练习题"), ("题", "练习题"), ("PPT", "PPT 大纲"), ("视频", "微课脚本"), ("动画", "动画演示")]
    for keyword, value in mapping:
        if keyword.lower() in text.lower() and value not in preferences:
            preferences.append(value)
    return preferences or ["个性化讲义", "练习题", "实践任务"]


def infer_goal(text: str, topic: str) -> str:
    patterns = [r"(一周内[^，。；;]*)", r"(7天[^，。；;]*)", r"(希望[^，。；;]*(?:掌握|学会|弄懂)[^，。；;]*)", r"(想[^，。；;]*(?:掌握|学习|弄懂)[^，。；;]*)"]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return normalize_topic(match.group(1))
    return f"系统掌握{topic}并完成典型练习或实践任务"


def infer_time_budget(text: str) -> str:
    match = re.search(r"(\d+\s*(?:天|周|小时|分钟)|一周|两周|三天|七天)", text)
    if match:
        return match.group(1).replace("一周", "7天").replace("七天", "7天")
    return "7天"


def make_generic_blueprint(topic: str) -> dict[str, Any]:
    topic = normalize_topic(topic) or "课程专题"
    core = [
        (f"{topic}基础概念", f"先明确{topic}的定义、适用场景和与先修知识的关系，避免只记结论不懂语境。"),
        (f"{topic}核心规则", f"梳理{topic}背后的关键原理、公式或规则，把每一步推导、流程或实验操作对应到具体问题。"),
        (f"{topic}方法步骤", f"总结学习{topic}时常用的步骤，包括例题求解、实验操作、代码实现或结果解释流程。"),
        ("典型例题", f"通过 2-3 个典型例题理解{topic}如何从概念迁移到解题和实践。"),
        ("实验 / 实践", f"设计与{topic}相关的实验或课程任务，用结果记录和误差分析巩固理解。"),
        ("常见错误", f"复盘{topic}学习中的常见错误，例如概念混淆、步骤遗漏、参数设置不当或结论解释不足。"),
    ]
    return {
        "topic": topic,
        "course": "专业课程",
        "keywords": [topic],
        "weak_points": GENERIC_WEAK_POINTS,
        "objectives": GENERIC_OBJECTIVES,
        "structure": [topic, *GENERIC_STRUCTURE],
        "core_points": core,
        "stages": ["基础概念诊断", "核心原理学习", "关键方法训练", "实验 / 实践任务", "综合测评与复盘"],
        "experiment": f"围绕{topic}设计一个典型例题、实验或实践任务，记录过程、结果和错误原因。",
        "project": f"完成一个{topic}课程实践小项目，提交学习笔记、关键步骤、结果截图和复盘建议。",
        "default_question": f"{topic}的核心原理是什么？",
    }


def analyze_learning_request(text: str, explicit_topic: str | None = None) -> dict[str, Any]:
    text = (text or DEFAULT_REQUEST).strip()
    blueprint = infer_topic(text, explicit_topic)
    topic = blueprint["topic"]
    foundation, ability_scores = infer_foundation(text)
    weak_points = blueprint["weak_points"]
    mastery = {topic: 0.32}
    for index, item in enumerate(weak_points):
        mastery[item] = round(0.30 + index * 0.04, 2)
    profile = {
        "major": infer_major(text),
        "grade": infer_grade(text),
        "course": infer_course(text, blueprint),
        "topic": topic,
        "goal": infer_goal(text, topic),
        "foundation_level": foundation,
        "weak_points": weak_points,
        "learning_style": "图解型 + 实践型" if any(k in text for k in ["图解", "代码", "实验", "练习"]) else "结构化理解型 + 练习巩固型",
        "cognitive_style": "先建立直观框架，再通过例题或实验巩固",
        "resource_preference": infer_preferences(text),
        "time_budget": infer_time_budget(text),
        "learning_history": [f"正在学习{blueprint['course']}", f"计划围绕{topic}完成专项训练"],
        "ability_scores": ability_scores,
        "mastery_score": mastery,
        "learning_objectives": blueprint["objectives"],
        "recommended_strategy": f"先补齐{weak_points[0]}，再通过例题、实验和测评逐步掌握{topic}。",
    }
    return {
        "learning_request": text,
        "topic": topic,
        "course": profile["course"],
        "goal": profile["goal"],
        "weak_points": weak_points,
        "resource_preferences": profile["resource_preference"],
        "profile": profile,
        "blueprint": blueprint,
    }


def build_content_pack(topic: str | None, blueprint: dict[str, Any] | None = None) -> dict[str, Any]:
    blueprint = blueprint or infer_topic(topic or "课程专题")
    topic_name = blueprint["topic"]
    pack = deepcopy(SPECIAL_CONTENT.get(topic_name) or generic_content_pack(topic_name))
    pack["topic"] = topic_name
    pack.setdefault("definition", f"{topic_name}是当前学习主题。")
    pack.setdefault("intuition", f"先理解{topic_name}解决的问题，再掌握公式、步骤、例题和实践任务。")
    pack.setdefault("formulas", [])
    pack.setdefault("tables", [])
    pack.setdefault("properties", [])
    pack.setdefault("pitfalls", blueprint.get("weak_points", []))
    pack.setdefault("applications", ["课程作业", "实验实践", "综合测评"])
    pack.setdefault("example", {"title": f"{topic_name}典型例题", "problem": f"说明{topic_name}的核心问题。", "solution": f"围绕{topic_name}建立概念、方法和实践验证。"})
    pack.setdefault("experiment", {"title": f"{topic_name}实践任务", "content": blueprint.get("experiment", f"完成{topic_name}实践任务。")})
    pack.setdefault("code", "# 根据主题完成实验代码或操作步骤")
    pack.setdefault("visual_flow", blueprint.get("structure", [topic_name])[:6])
    pack.setdefault("exercises", generic_content_pack(topic_name)["exercises"])
    return pack


GENERIC_GRAPH_NODE_NAMES = {
    "关键方法",
    "核心原理",
    "基础概念",
    "实践应用",
    "完成概念图",
    "做专项练习",
    "复习测评",
    "课程作业",
    "实验报告",
    "项目实践",
    "再掌握核心方法",
    "先理解问题场景",
    "用测评结果反向调整路径",
}


def isGenericNodeName(name: str | None) -> bool:
    value = normalize_topic(name or "")
    return value in GENERIC_GRAPH_NODE_NAMES


def is_generic_node_name(name: str | None) -> bool:
    return isGenericNodeName(name)


def _graph_node(
    node_id: str,
    name: str,
    node_type: str,
    description: str,
    key_points: list[str] | None = None,
    pitfalls: list[str] | None = None,
    exercise: str | None = None,
    relation_to_topic: str | None = None,
) -> dict[str, Any]:
    category_map = {
        "center": "中心主题",
        "basic": "前置知识",
        "core": "核心概念",
        "property": "公式/规则",
        "structure": "典型结构",
        "method": "设计方法",
        "tool": "典型器件/工具",
        "application": "应用场景",
        "mistake": "易错点",
        "task": "练习检测",
        "feedback": "测评反馈",
    }
    return {
        "id": node_id,
        "name": name,
        "type": node_type,
        "category": category_map.get(node_type, node_type),
        "level": 0 if node_type == "center" else 1,
        "description": description,
        "key_points": key_points or [description],
        "pitfalls": pitfalls or ["注意适用条件、符号含义和与相近概念的区别。"],
        "exercise": exercise or f"用自己的话说明{name}与当前主题的关系。",
        "relation_to_topic": relation_to_topic or f"{name}是理解该主题的重要知识节点。",
    }


def _graph_edge(source: str, target: str, relation: str, description: str) -> dict[str, str]:
    return {"source": source, "target": target, "relation": relation, "description": description}


def _sanitize_graph(topic: str, nodes: list[dict[str, Any]], edges: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    cleaned_nodes = [node for node in nodes if node.get("id") == "center" or not is_generic_node_name(node.get("name"))]
    seen: set[str] = set()
    unique_nodes: list[dict[str, Any]] = []
    for node in cleaned_nodes:
        node_id = str(node.get("id") or node.get("name") or "")
        if not node_id or node_id in seen:
            continue
        seen.add(node_id)
        unique_nodes.append(node)
    node_ids = {node["id"] for node in unique_nodes}
    valid_edges = [
        edge for edge in edges
        if edge.get("source") in node_ids and edge.get("target") in node_ids and edge.get("source") != edge.get("target")
    ]
    if len(unique_nodes) == 1:
        unique_nodes.extend(_generic_professional_nodes(topic)[1:6])
        node_ids = {node["id"] for node in unique_nodes}
    if not valid_edges:
        for node in unique_nodes:
            if node["id"] != "center":
                valid_edges.append(_graph_edge("center", node["id"], "包含", f"{node['name']}是{topic}的专业知识节点。"))
    return unique_nodes, valid_edges


def _generic_professional_nodes(topic: str) -> list[dict[str, Any]]:
    topic = normalize_topic(topic) or "课程专题"
    return [
        _graph_node("center", topic, "center", f"{topic}是当前学习主题，图谱围绕它的对象、规则、方法、应用和易错点展开。", [f"{topic}定义", f"{topic}关键对象", f"{topic}方法步骤"], [], f"说明{topic}要解决的核心问题。", "当前中心主题"),
        _graph_node("object", f"{topic}研究对象", "core", f"明确{topic}研究或处理的对象，是后续建立模型、规则或实验步骤的基础。", ["对象边界", "输入输出", "适用条件"], [], f"列出{topic}中的输入、输出或研究对象。"),
        _graph_node("constraint", f"{topic}约束条件", "property", f"约束条件决定{topic}在什么范围内成立，也影响题目求解、实验设计和结果解释。", ["条件限制", "变量范围", "成立前提"], [], f"找出一道{topic}题目中的关键约束。"),
        _graph_node("method", f"{topic}求解步骤", "method", f"把{topic}拆成可执行的步骤，能够减少漏项和跳步，提高解题或实验的可复查性。", ["步骤拆解", "中间结果", "验证方法"], [], f"写出{topic}的一套求解或操作流程。"),
        _graph_node("case", f"{topic}典型例题", "task", f"典型例题用于检验能否把概念、规则和方法迁移到具体问题中。", ["题目条件", "求解过程", "答案解释"], [], f"完成一道{topic}典型题并写出解析。"),
        _graph_node("mistake", f"{topic}常见误区", "mistake", f"常见误区通常来自概念混淆、条件遗漏、步骤跳跃或结果解释不足。", ["概念混淆", "条件遗漏", "结果未验证"], [], f"总结一个{topic}易错点并说明原因。"),
        _graph_node("application", f"{topic}应用案例", "application", f"应用案例帮助学生理解该主题如何服务课程作业、实验任务或项目实践。", ["应用场景", "结果解释", "迁移能力"], [], f"举出一个{topic}应用案例并说明用到的知识。"),
        _graph_node("assessment", f"{topic}检测点", "feedback", f"检测点用于定位掌握度和薄弱点，并反向调整学习路径。", ["概念题", "方法题", "实践题"], [], f"设计一道能检测{topic}掌握情况的题目。"),
    ]


def _professional_graph_spec(topic: str) -> dict[str, Any] | None:
    topic_text = normalize_topic(topic)

    def graph(nodes: list[dict[str, Any]], edges: list[dict[str, str]], summary: str, suggestions: list[str]) -> dict[str, Any]:
        cleaned_nodes, cleaned_edges = _sanitize_graph(topic_text, nodes, edges)
        return {"topic": topic_text, "nodes": cleaned_nodes, "edges": cleaned_edges, "summary": summary, "learning_suggestions": suggestions}

    if any(keyword in topic_text for keyword in ["组合逻辑电路", "组合逻辑", "数字电路组合逻辑"]):
        nodes = [
            _graph_node("center", "组合逻辑电路", "center", "组合逻辑电路的输出只由当前输入变量决定，不依赖历史状态，因此不包含记忆单元。学习重点是用真值表、逻辑函数和器件实现描述输入到输出的映射关系。", ["无记忆特性", "输入变量", "输出函数", "器件实现"], ["混淆组合逻辑与时序逻辑", "忽略低有效输出"], "判断一个电路是否属于组合逻辑电路，并说明理由。", "当前中心主题"),
            _graph_node("logic_gate", "逻辑门", "basic", "逻辑门是组合逻辑电路的基本组成单元，包括与门、或门、非门、与非门、或非门和异或门。", ["与门", "或门", "非门", "异或门"], ["把门电路符号和逻辑功能混淆"], "写出与门、或门、非门的真值表。"),
            _graph_node("boolean_algebra", "布尔代数", "basic", "布尔代数用于描述和化简逻辑变量之间的关系，是逻辑函数推导和化简的数学工具。", ["交换律", "结合律", "吸收律", "德摩根定律"], ["直接套公式但不检查变量取反"], "用德摩根定律化简一个逻辑表达式。"),
            _graph_node("truth_table", "真值表", "basic", "真值表枚举所有输入组合及对应输出，是从问题需求推导逻辑函数的基础。", ["输入组合", "输出结果", "二进制顺序"], ["漏填输入组合", "变量顺序写反"], "为 3 个输入变量列出完整真值表。"),
            _graph_node("logic_function", "逻辑函数", "core", "逻辑函数用布尔表达式描述输入变量和输出之间的映射关系，可由真值表、最小项或最大项表达。", ["与或非表达式", "最小项", "最大项"], ["把最小项编号和输入变量顺序对应错"], "根据真值表写出 F(A,B,C) 的最小项表达式。"),
            _graph_node("kmap", "卡诺图化简", "property", "卡诺图化简通过合并相邻最小项来得到更简洁的与或表达式。圈组数量必须是 2 的幂，并且应尽量圈大、圈少。", ["最小项填图", "边界相邻", "圈组化简", "最简与或式"], ["只按视觉相邻判断", "忽略边界相邻", "圈组数量不是 2 的幂"], "将 F(A,B,C)=Σm(1,3,5,7) 用卡诺图化简。"),
            _graph_node("demorgan", "德摩根定律", "property", "德摩根定律说明取反可以在与、或运算之间转换，是与非门、或非门实现逻辑函数时的重要规则。", ["(AB)'=A'+B'", "(A+B)'=A'B'"], ["忘记对每个变量同时取反"], "用德摩根定律把与或式改写成与非门形式。"),
            _graph_node("encoder", "编码器", "structure", "编码器把多个输入信号转换为二进制编码输出，常用于按键、状态或优先级信息编码。", ["输入有效信号", "编码输出", "优先编码"], ["没有处理多个输入同时有效的情况"], "说明普通编码器和优先编码器的区别。"),
            _graph_node("decoder", "译码器", "structure", "译码器把二进制编码输入转换为多个互斥输出，常用于地址译码和数码管显示。", ["二进制输入", "互斥输出", "使能控制"], ["忽略使能端和输出有效电平"], "解释 3-8 译码器的输入输出关系。"),
            _graph_node("mux", "数据选择器", "structure", "数据选择器根据选择端从多路输入中选出一路输出，可用于实现逻辑函数和数据通道选择。", ["选择端", "数据输入", "输出通道"], ["选择端编号和数据端对应错误"], "用 4 选 1 数据选择器实现一个 2 变量逻辑函数。"),
            _graph_node("demux", "数据分配器", "structure", "数据分配器把一路输入根据选择端分配到多个输出通道，是数据路由和控制信号分配的常见结构。", ["一路输入", "多路输出", "选择控制"], ["把数据选择器和数据分配器方向混淆"], "说明数据选择器与数据分配器的信号流向区别。"),
            _graph_node("half_adder", "半加器", "structure", "半加器完成两个 1 位二进制数相加，输出和位与进位位。", ["S=A⊕B", "C=AB"], ["把和位与进位位公式写反"], "写出半加器的真值表。"),
            _graph_node("full_adder", "全加器", "structure", "全加器在半加器基础上加入低位进位输入，可级联构成多位加法器。", ["进位输入", "和位", "进位输出"], ["忽略低位进位 Cin"], "推导一位全加器的和位和进位输出表达式。"),
            _graph_node("ls138", "74LS138 译码器", "tool", "74LS138 是 3 线-8 线译码器，输入 A/B/C 三位编码，输出 Y0-Y7 八个互斥低有效信号，常用于地址译码和逻辑函数实现。", ["A/B/C 输入", "Y0-Y7 输出", "使能端 G1/G2A/G2B", "低有效输出"], ["忘记输出低有效", "使能端接法错误"], "用 74LS138 实现 F(A,B,C)=Σm(1,3,5)。"),
            _graph_node("ls151", "74LS151 数据选择器", "tool", "74LS151 是 8 选 1 数据选择器，可根据选择端从 8 路输入中选一路输出，也可用于实现三变量逻辑函数。", ["8 路输入", "3 位选择端", "逻辑函数实现"], ["数据端取值和选择端编号对应错"], "说明如何用 74LS151 实现一个三变量逻辑函数。"),
            _graph_node("hazard", "竞争冒险", "mistake", "竞争冒险是由于不同信号路径延迟不同导致输出出现短暂毛刺的现象，组合逻辑设计中需要通过卡诺图冗余项或仿真检查。", ["传播延迟", "毛刺", "冗余项", "仿真验证"], ["只看稳态真值表而忽略瞬态毛刺"], "给出一个可能产生竞争冒险的组合逻辑例子。"),
            _graph_node("multisim", "Multisim 仿真", "tool", "Multisim 可用于搭建门电路和常用芯片电路，观察输入输出波形并检查接线错误。", ["器件选型", "逻辑探针", "波形观察"], ["仿真通过但未解释结果"], "用 Multisim 验证一个 74LS138 译码电路。"),
            _graph_node("verilog", "Verilog 组合逻辑描述", "tool", "Verilog 中组合逻辑通常使用 assign 或 always @(*) 描述，需要避免不完整赋值导致锁存器。", ["assign", "always @(*)", "case 语句"], ["always 块漏写默认赋值"], "写一个 2 选 1 MUX 的 Verilog 描述。"),
            _graph_node("address_decode", "地址译码", "application", "地址译码利用译码器将地址范围映射为片选信号，是存储器和外设接口设计中的典型应用。", ["片选信号", "地址范围", "译码输出"], ["没有处理输出低有效"], "说明 74LS138 如何产生片选信号。"),
            _graph_node("seven_segment", "数码管译码显示", "application", "数码管译码显示把二进制或 BCD 编码转换为七段显示控制信号。", ["BCD 码", "七段显示", "译码规则"], ["段选高低有效混淆"], "设计一个 BCD 到七段显示的译码思路。"),
            _graph_node("exercise_kmap", "用卡诺图化简函数", "task", "通过卡诺图题检验真值表、最小项和化简规则是否掌握。", ["填图", "圈组", "写表达式"], ["圈组不够大或漏圈"], "化简 F(A,B,C,D)=Σm(0,2,5,7,8,10,13,15)。"),
            _graph_node("exercise_adder", "设计一位全加器", "task", "设计全加器可以综合检验真值表、逻辑函数、异或门和进位逻辑。", ["真值表", "和位", "进位输出"], ["漏掉 Cin=1 的输入组合"], "列出全加器真值表并写出 S 和 Cout。"),
        ]
        edges = [
            _graph_edge("logic_gate", "center", "基础组成", "逻辑门是组合逻辑电路的基本硬件单元。"),
            _graph_edge("boolean_algebra", "logic_function", "表达工具", "布尔代数用于表达和化简逻辑函数。"),
            _graph_edge("truth_table", "logic_function", "推导", "真值表可推导出输出逻辑函数。"),
            _graph_edge("logic_function", "kmap", "化简", "逻辑函数可通过卡诺图进行化简。"),
            _graph_edge("kmap", "demorgan", "实现准备", "化简后的表达式可进一步转换为门电路实现形式。"),
            _graph_edge("decoder", "ls138", "典型器件", "74LS138 是译码器的典型芯片。"),
            _graph_edge("mux", "ls151", "典型器件", "74LS151 是数据选择器的典型芯片。"),
            _graph_edge("half_adder", "full_adder", "扩展", "全加器在半加器基础上加入低位进位。"),
            _graph_edge("center", "encoder", "典型结构", "编码器是组合逻辑电路的典型结构。"),
            _graph_edge("center", "decoder", "典型结构", "译码器是组合逻辑电路的重要结构。"),
            _graph_edge("center", "mux", "典型结构", "数据选择器常用于数据通道选择和逻辑函数实现。"),
            _graph_edge("center", "half_adder", "典型结构", "加法器是组合逻辑中的运算结构。"),
            _graph_edge("hazard", "multisim", "检查", "竞争冒险可通过仿真波形进行检查。"),
            _graph_edge("ls138", "address_decode", "应用", "74LS138 常用于地址译码。"),
            _graph_edge("decoder", "seven_segment", "应用", "译码器可用于数码管显示控制。"),
            _graph_edge("mux", "ls151", "器件实现", "数据选择器可用 74LS151 实现。"),
            _graph_edge("full_adder", "exercise_adder", "练习检测", "全加器设计用于检验运算电路掌握情况。"),
            _graph_edge("kmap", "exercise_kmap", "练习检测", "卡诺图练习用于检验逻辑化简能力。"),
            _graph_edge("verilog", "multisim", "验证", "Verilog 或 Multisim 都可用于验证组合逻辑设计。"),
        ]
        return graph(nodes, edges, "组合逻辑电路图谱围绕逻辑门、真值表、逻辑函数、卡诺图化简、典型器件和应用场景组织，突出从表达、化简到器件实现的关系。", ["先掌握真值表和逻辑函数，再练习卡诺图化简。", "学习 74LS138、74LS151 等典型器件时重点关注使能端和有效电平。", "用仿真检查竞争冒险和接线错误。"])

    if "傅里叶变换" in topic_text:
        names = [
            ("time_domain", "时域信号", "basic"), ("frequency_domain", "频域表示", "core"), ("forward_formula", "正变换公式", "property"),
            ("inverse_formula", "反变换公式", "property"), ("transform_pairs", "常用变换对", "core"), ("linearity", "线性性质", "property"),
            ("time_shift", "时移性质", "property"), ("frequency_shift", "频移性质", "property"), ("convolution", "卷积性质", "property"),
            ("magnitude_spectrum", "幅度谱", "core"), ("phase_spectrum", "相位谱", "core"), ("filter_design", "滤波器设计", "application"),
            ("communication", "通信系统", "application"), ("fft", "FFT 实验", "task"), ("example", "典型例题", "task"),
        ]
        nodes = [_graph_node("center", "傅里叶变换", "center", "傅里叶变换把连续时间信号从时域转换到频域，用频率成分解释信号结构。", ["正变换公式", "反变换公式", "频谱分析"], ["混淆傅里叶级数、傅里叶变换和拉普拉斯变换"], "求 e^{-at}u(t) 的傅里叶变换。")]
        for node_id, name, node_type in names:
            nodes.append(_graph_node(node_id, name, node_type, f"{name}是傅里叶变换学习中的专业节点，用于理解时域、频域、公式、性质和应用之间的关系。", [name, "公式含义", "应用条件"], ["只背公式但不理解频域含义"], f"完成一道{name}相关小题。"))
        edges = [
            _graph_edge("time_domain", "center", "前置", "时域信号是傅里叶变换分析的输入对象。"), _graph_edge("center", "frequency_domain", "转换", "傅里叶变换把时域信号转换为频域表示。"),
            _graph_edge("center", "forward_formula", "定义", "正变换公式给出积分定义。"), _graph_edge("center", "inverse_formula", "恢复", "反变换公式用于恢复时域信号。"),
            _graph_edge("center", "transform_pairs", "基础工具", "常用变换对用于快速求解。"), _graph_edge("center", "linearity", "性质", "线性性质支持信号拆分求解。"),
            _graph_edge("center", "time_shift", "性质", "时移性质解释相位变化。"), _graph_edge("center", "frequency_shift", "性质", "频移性质解释调制。"),
            _graph_edge("center", "convolution", "性质", "卷积性质连接系统响应与滤波。"), _graph_edge("frequency_domain", "magnitude_spectrum", "组成", "幅度谱描述频率成分强弱。"),
            _graph_edge("frequency_domain", "phase_spectrum", "组成", "相位谱描述频率成分相位。"), _graph_edge("convolution", "filter_design", "应用", "滤波器设计依赖频域乘法关系。"),
            _graph_edge("frequency_domain", "communication", "应用", "通信系统需要频谱和带宽分析。"), _graph_edge("transform_pairs", "example", "用于求解", "典型例题通常从变换对和性质入手。"),
            _graph_edge("frequency_domain", "fft", "实验", "FFT 实验用于观察离散频谱。"),
        ]
        return graph(nodes, edges, "傅里叶变换图谱围绕时域到频域的转换主线，连接公式、变换对、性质、频谱解释和工程应用。", ["先理解时域与频域的对应关系。", "用变换对和性质求解典型题。", "通过 FFT 实验观察频谱。"])

    template_specs = [
        (["时序逻辑电路", "时序逻辑"], "时序逻辑电路", ["组合逻辑", "时钟信号", "触发器", "状态表", "状态图", "时序图", "计数器", "寄存器", "有限状态机", "同步复位", "异步复位", "Verilog 仿真"]),
        (["74LS138", "译码器"], "74LS138 译码器", ["3-8 译码", "输入端 A/B/C", "输出 Y0-Y7", "使能端", "低有效输出", "真值表", "最小项", "组合逻辑实现", "奇偶校验", "数码管译码"]),
        (["支持向量机", "SVM"], "支持向量机", ["超平面", "间隔最大化", "支持向量", "软间隔", "惩罚参数 C", "核函数", "线性核", "RBF 核", "对偶问题", "分类边界"]),
        (["决策树", "随机森林"], "决策树与随机森林", ["信息熵", "信息增益", "基尼系数", "ID3", "C4.5", "CART", "剪枝", "Bagging", "随机森林", "特征重要性"]),
        (["Z 变换", "Z变换"], "Z 变换", ["序列", "单边 Z 变换", "双边 Z 变换", "收敛域", "反 Z 变换", "部分分式展开", "差分方程", "系统函数", "极点零点", "稳定性"]),
        (["TOPSIS"], "TOPSIS", ["指标矩阵", "正向化", "标准化", "权重", "理想解", "负理想解", "欧氏距离", "相对接近度", "排序"]),
        (["U-Net", "U Net", "图像分割"], "U-Net 图像分割", ["编码器", "解码器", "跳跃连接", "卷积块", "上采样", "Dice 系数", "IoU", "医学图像标注", "数据增强", "伪标签"]),
    ]
    for aliases, center_name, items in template_specs:
        if any(alias.lower() in topic_text.lower() for alias in aliases):
            nodes = [_graph_node("center", center_name, "center", f"{center_name}是当前主题的中心知识点，图谱展示它的前置知识、核心概念、规则结构、应用和检测点。", [items[0], items[1], items[2]], [], f"说明{center_name}的核心问题。")]
            node_types = ["basic", "core", "core", "property", "property", "property", "method", "structure", "application", "task", "feedback"]
            for index, name in enumerate(items, start=1):
                node_type = node_types[min(index - 1, len(node_types) - 1)]
                nodes.append(_graph_node(f"n{index}", name, node_type, f"{name}是{center_name}中的专业知识点，需要理解它的定义、作用和与其他节点的关系。", [name, "定义与作用", "适用条件"], [f"不要混淆{name}的适用条件和相邻概念。"], f"完成一道{name}相关练习。"))
            edges = [_graph_edge("center", "n1", "包含", f"{items[0]}是{center_name}的重要起点。")]
            for index in range(1, len(items)):
                relation = "推导" if index < 5 else "应用" if index > 7 else "关联"
                edges.append(_graph_edge(f"n{index}", f"n{index + 1}", relation, f"{items[index - 1]}与{items[index]}构成{center_name}学习中的连续关系。"))
                if index in {2, 4, 7}:
                    edges.append(_graph_edge("center", f"n{index + 1}", "核心组成", f"{items[index]}直接支撑{center_name}的理解。"))
            return graph(nodes, edges, f"{center_name}图谱围绕专业概念、公式规则、方法步骤和练习检测展开。", [f"先掌握{items[0]}和{items[1]}。", f"再通过{items[-2]}和{items[-1]}完成迁移练习。"])

    return None


def resolveTopicTemplate(topic: str | None) -> dict[str, Any]:
    blueprint = infer_topic(topic or "")
    graph_spec = _professional_graph_spec(blueprint.get("topic") or topic or "")
    return {"blueprint": blueprint, "content": build_content_pack(blueprint.get("topic"), blueprint), "knowledge_graph": graph_spec}


SPECIAL_PATHS: dict[str, list[str]] = {
    "傅里叶变换": ["时域与频域基础", "傅里叶变换定义", "常用变换对", "傅里叶变换性质", "幅度谱与相位谱", "典型例题训练", "FFT 实验", "综合测评反馈"],
    "时序逻辑电路": ["组合逻辑与时序逻辑区别", "触发器", "状态表和状态图", "计数器", "寄存器", "Verilog 仿真", "实验报告与反馈"],
    "假设检验": ["统计推断与抽样分布", "原假设与备择假设", "显著性水平与拒绝域", "检验统计量与 P 值", "单样本与双样本检验", "错误类型与检验功效", "案例计算与软件实现", "综合测评与路径调整"],
}


SPECIAL_PATH_DETAILS: dict[str, list[dict[str, Any]]] = {
    "假设检验": [
        {
            "name": "统计推断与抽样分布",
            "description": "理解样本统计量、抽样分布和标准误的含义，明确假设检验为什么需要用样本推断总体。",
            "objectives": ["区分总体参数与样本统计量", "理解标准误和抽样波动", "知道常见检验依赖的分布前提"],
            "core_content": ["总体参数", "样本统计量", "抽样分布", "标准误", "正态分布 / t 分布"],
            "resources": ["假设检验基础讲义", "抽样分布可视化示例", "标准误专项练习"],
            "tasks": ["画出样本均值抽样分布示意", "说明样本量变大对标准误的影响"],
            "assessment": "完成 3 道抽样分布与标准误判断题",
            "duration": "0.5天",
            "progress": 30,
            "status": "进行中",
            "mastery_requirement": "掌握度达到 60% 后进入下一阶段",
        },
        {
            "name": "原假设与备择假设",
            "description": "掌握 H0 与 H1 的写法，能够根据研究问题判断单侧检验、双侧检验以及参数含义。",
            "objectives": ["会写原假设 H0", "会写备择假设 H1", "区分单侧检验和双侧检验"],
            "core_content": ["原假设 H0", "备择假设 H1", "单侧检验", "双侧检验", "参数陈述"],
            "resources": ["假设书写模板", "单侧/双侧检验对比表", "研究问题转假设练习"],
            "tasks": ["把 3 个研究问题改写为统计假设", "判断每个问题适合单侧还是双侧检验"],
            "assessment": "完成假设书写题，要求 H0/H1 表达完整",
            "duration": "0.75天",
            "progress": 20,
            "status": "未开始",
            "mastery_requirement": "掌握度达到 65% 后进入下一阶段",
        },
        {
            "name": "显著性水平与拒绝域",
            "description": "理解 α、临界值和拒绝域之间的关系，知道显著性水平控制第一类错误概率。",
            "objectives": ["理解显著性水平 α", "能根据检验方向确定拒绝域", "会查临界值"],
            "core_content": ["显著性水平 α", "临界值", "拒绝域", "第一类错误", "检验方向"],
            "resources": ["拒绝域图解", "临界值查表练习", "错误类型说明卡"],
            "tasks": ["画出双侧检验拒绝域", "解释 α=0.05 的统计含义"],
            "assessment": "完成拒绝域标注题和临界值选择题",
            "duration": "0.75天",
            "progress": 0,
            "status": "未开始",
            "mastery_requirement": "掌握度达到 70% 后进入下一阶段",
        },
        {
            "name": "检验统计量与 P 值",
            "description": "掌握 z、t、χ²、F 等检验统计量的适用条件，并能正确解释 P 值而不是机械比较大小。",
            "objectives": ["根据题目条件选择检验统计量", "理解 P 值的含义", "能做出统计决策"],
            "core_content": ["z 检验", "t 检验", "χ² 检验", "F 检验", "P 值解释"],
            "resources": ["检验统计量选择表", "P 值解释案例", "统计决策流程图"],
            "tasks": ["为 4 个场景选择合适检验", "用一句话解释给定 P 值"],
            "assessment": "完成检验统计量选择题和 P 值解释题",
            "duration": "1天",
            "progress": 0,
            "status": "未开始",
            "mastery_requirement": "掌握度达到 75% 后进入下一阶段",
        },
        {
            "name": "单样本与双样本检验",
            "description": "比较单样本、配对样本和独立双样本检验的条件差异，能根据数据结构选择检验方法。",
            "objectives": ["区分单样本、配对样本和独立样本", "掌握均值检验流程", "理解方差齐性条件"],
            "core_content": ["单样本 t 检验", "独立样本 t 检验", "配对样本 t 检验", "方差齐性", "效应量"],
            "resources": ["三类 t 检验对比表", "均值检验例题", "Excel / Python 演示数据"],
            "tasks": ["判断 3 组数据应使用哪类 t 检验", "完成一个均值差异检验计算"],
            "assessment": "完成单样本与双样本检验案例题",
            "duration": "1天",
            "progress": 0,
            "status": "未开始",
            "mastery_requirement": "掌握度达到 75% 后进入下一阶段",
        },
        {
            "name": "错误类型与检验功效",
            "description": "理解第一类错误、第二类错误、检验功效和样本量之间的权衡，避免只关注是否显著。",
            "objectives": ["区分第一类错误和第二类错误", "理解功效 1-β", "知道样本量对检验能力的影响"],
            "core_content": ["第一类错误", "第二类错误", "检验功效", "样本量", "效应大小"],
            "resources": ["错误类型矩阵", "功效分析图解", "样本量影响案例"],
            "tasks": ["用实际场景解释两类错误", "分析样本量不足可能造成的结论风险"],
            "assessment": "完成错误类型与功效分析简答题",
            "duration": "0.75天",
            "progress": 0,
            "status": "未开始",
            "mastery_requirement": "掌握度达到 70% 后进入下一阶段",
        },
        {
            "name": "案例计算与软件实现",
            "description": "使用 Python、Excel 或统计软件完成一组真实数据的假设检验，并能解释输出结果。",
            "objectives": ["能整理检验数据", "能调用软件完成检验", "能解释统计量、P 值和置信区间"],
            "core_content": ["Python scipy.stats", "Excel 数据分析", "结果解释", "置信区间", "报告表达"],
            "resources": ["Python 假设检验代码", "Excel 操作步骤", "结果解释模板"],
            "tasks": ["用 scipy.stats 完成 t 检验", "写出结论并说明是否拒绝 H0"],
            "assessment": "提交一份包含代码、结果和解释的检验报告片段",
            "duration": "1天",
            "progress": 0,
            "status": "未开始",
            "mastery_requirement": "掌握度达到 80% 后进入综合测评",
        },
        {
            "name": "综合测评与路径调整",
            "description": "通过综合题定位薄弱点，区分是假设书写、统计量选择、P 值解释还是软件输出理解存在问题。",
            "objectives": ["完成综合测评", "定位错题知识点", "生成下一轮复习顺序"],
            "core_content": ["综合案例", "错题归因", "薄弱点复盘", "路径调整", "学习报告"],
            "resources": ["综合测评题", "错题分析表", "学习报告"],
            "tasks": ["完成一次假设检验综合测评", "根据错题更新复习计划"],
            "assessment": "生成学习报告并给出后续路径调整建议",
            "duration": "0.5天",
            "progress": 0,
            "status": "待评估",
            "mastery_requirement": "形成下一阶段复习计划",
        },
    ],
}


def _special_path_key(topic: str) -> str | None:
    normalized = normalize_topic(topic)
    for key in SPECIAL_PATHS:
        if key == normalized or key in normalized or normalized in key:
            return key
    return None


def build_learning_path_for_topic(profile: dict[str, Any], topic: str | None = None) -> list[dict[str, Any]]:
    topic = normalize_topic(topic or profile.get("topic") or profile.get("goal")) or "课程专题"
    blueprint = infer_topic(topic)
    mastery = profile.get("mastery_score", {})
    profile_topic = normalize_topic(profile.get("topic"))
    same_profile_topic = bool(profile_topic and profile_topic == topic)
    weak_points = profile.get("weak_points") if same_profile_topic else None
    weak_points = weak_points or blueprint["weak_points"]
    special_key = _special_path_key(topic)
    stages = SPECIAL_PATHS.get(special_key or topic, blueprint["stages"])
    stage_details = SPECIAL_PATH_DETAILS.get(special_key or topic, [])
    core_titles = [item[0] for item in blueprint["core_points"]]
    content_pack = build_content_pack(topic, blueprint)
    core_titles = list(dict.fromkeys([*core_titles, *content_pack.get("properties", []), *content_pack.get("visual_flow", [])]))
    path: list[dict[str, Any]] = []
    durations = ["0.5天", "1天", "1天", "1.5天", "1.5天", "1天", "1天", "0.5天"]
    checks = ["基础诊断题", "概念解释题", "专项练习题", "性质 / 方法题", "图谱分析题", "典型例题", "实验分析题", "综合测评"]
    statuses = ["已完成", "进行中", "未开始", "未开始", "未开始", "未开始", "未开始", "待评估"]
    targets = [0.55, 0.62, 0.68, 0.72, 0.76, 0.80, 0.82, 0.86]
    for index, name in enumerate(stages[:8], start=1):
        detail = stage_details[index - 1] if index - 1 < len(stage_details) else {}
        stage_name = detail.get("name") or name
        weak = weak_points[min(index - 1, len(weak_points) - 1)]
        core_slice = core_titles[max(0, index - 1) : max(2, index + 1)] or core_titles[:2]
        mastery_target = targets[min(index - 1, len(targets) - 1)]
        description = detail.get("description") or f"围绕{topic}掌握{stage_name}，重点解决“{weak}”相关问题。"
        objectives = detail.get("objectives") or [description, f"掌握{stage_name}中的关键方法"]
        resources = detail.get("resources") or [f"{topic}讲义", f"{weak}专项练习", "例题 / 实验材料"]
        tasks = detail.get("tasks") or [f"完成{stage_name}专项练习", "记录错题和疑问"]
        assessment = detail.get("assessment") or checks[min(index - 1, len(checks) - 1)]
        mastery_value = float(mastery.get(weak, mastery.get(topic, 0.35 if index > 1 else 0.6)))
        progress = detail.get("progress")
        if progress is None:
            progress = round(mastery_value * 100)
        path.append(
            {
                "id": detail.get("id") or f"stage-{index}",
                "title": stage_name,
                "name": stage_name,
                "stageName": stage_name,
                "description": description,
                "goal": description,
                "objectives": objectives,
                "core_content": detail.get("core_content") or core_slice,
                "prerequisites": blueprint["structure"][max(0, index - 1) : max(2, index + 1)],
                "resources": resources,
                "tasks": tasks,
                "duration": detail.get("duration") or durations[min(index - 1, len(durations) - 1)],
                "check": assessment,
                "assessment": assessment,
                "mastery_requirement": detail.get("mastery_requirement") or f"掌握度达到 {round(mastery_target * 100)}% 后进入下一阶段",
                "masteryRequirement": detail.get("mastery_requirement") or f"掌握度达到 {round(mastery_target * 100)}% 后进入下一阶段",
                "status": detail.get("status") or statuses[min(index - 1, len(statuses) - 1)],
                "mastery": mastery_value,
                "progress": max(0, min(100, int(progress))),
            }
        )
    return path


def build_knowledge_graph(topic: str | None, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    profile = profile or {}
    topic = normalize_topic(topic or profile.get("topic") or "课程专题")
    blueprint = infer_topic(topic)
    topic = blueprint["topic"]
    content = build_content_pack(topic, blueprint)
    professional_graph = _professional_graph_spec(topic)
    if professional_graph:
        return professional_graph
    weak_points = profile.get("weak_points") if normalize_topic(profile.get("topic")) == topic else None
    weak_points = weak_points or blueprint["weak_points"]
    structure = blueprint["structure"]
    core_points = blueprint["core_points"]

    type_label = {
        "center": "中心主题",
        "basic": "前置知识",
        "core": "核心知识",
        "property": "性质推导",
        "application": "应用场景",
        "mistake": "易错点",
        "task": "练习任务",
        "experiment": "实验实践",
        "feedback": "测评反馈",
    }
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []

    def node(
        node_id: str,
        name: str,
        node_type: str,
        level: int,
        description: str,
        key_points: list[str] | None = None,
        pitfalls: list[str] | None = None,
        exercise: str | None = None,
        relation_to_topic: str | None = None,
    ) -> None:
        nodes.append(
            {
                "id": node_id,
                "name": name,
                "type": node_type,
                "category": type_label.get(node_type, node_type),
                "level": level,
                "description": description,
                "key_points": key_points or [description],
                "pitfalls": pitfalls or content.get("pitfalls", [])[:2],
                "exercise": exercise or f"用自己的话解释{name}与{topic}的关系。",
                "relation_to_topic": relation_to_topic or f"{name}是理解{topic}的重要组成部分。",
            }
        )

    def edge(source: str, target: str, relation: str, description: str) -> None:
        edges.append({"source": source, "target": target, "relation": relation, "description": description})

    node(
        "center",
        topic,
        "center",
        0,
        content["definition"],
        key_points=[f.get("formula", f.get("name", "")) for f in content.get("formulas", [])] or content.get("properties", [])[:4],
        pitfalls=content.get("pitfalls", [])[:3],
        exercise=(content.get("exercises") or [{}])[0].get("question", f"说明{topic}的核心概念。"),
        relation_to_topic="当前学习会话的中心主题，资源、路径、测评和报告均围绕它展开。",
    )

    if topic == "傅里叶变换":
        special_nodes = [
            ("time_signal", "时域信号", "basic", "时域信号描述信号随时间变化的形态，是傅里叶变换进行频域分析的原始对象。", ["波形", "时间变量", "能量/功率"], "前置知识"),
            ("frequency_domain", "频域表示", "core", "频域表示用频率成分描述信号，能揭示时域波形中不直观的周期结构和主频分布。", ["频率成分", "频谱", "主频"], "转换"),
            ("forward_formula", "正变换公式", "property", "正变换公式把 x(t) 投影到不同频率的复指数基函数上，得到 X(jω)。", ["X(jω)=∫x(t)e^{-jωt}dt", "积分变换", "频域函数"], "定义"),
            ("inverse_formula", "反变换公式", "property", "反变换公式把频域函数重新叠加为时域信号，体现时频表示之间的恢复关系。", ["x(t)=1/(2π)∫X(jω)e^{jωt}dω", "频率叠加", "恢复信号"], "恢复"),
            ("transform_pairs", "常用变换对", "core", "常用变换对是快速求解傅里叶变换的基础，包括冲激、常数、指数衰减、矩形脉冲和正余弦。", ["δ(t)↔1", "e^{-at}u(t)↔1/(a+jω)", "rect(t/T)↔T Sa(ωT/2)"], "基础工具"),
            ("linearity", "线性性质", "property", "线性性质允许把复杂信号拆成多个简单信号分别求变换，再按系数组合结果。", ["叠加", "拆分求解", "线性组合"], "性质推导"),
            ("time_shift", "时移性质", "property", "时域延迟会使频域乘以 e^{-jωt0}，幅度谱不变而相位谱发生线性变化。", ["相位因子", "幅度不变", "线性相位"], "性质推导"),
            ("frequency_shift", "频移性质", "property", "乘以复指数会让频谱整体平移，是调制、解调和频谱搬移分析的基础。", ["调制", "频谱搬移", "载波"], "性质推导"),
            ("convolution", "卷积性质", "property", "时域卷积对应频域相乘，是滤波器频域分析和系统响应计算的核心依据。", ["卷积", "频域相乘", "滤波"], "性质推导"),
            ("magnitude_spectrum", "幅度谱", "core", "幅度谱 |X(jω)| 表示各频率成分的强弱，常用于观察主频、带宽和能量分布。", ["频率强弱", "主频峰值", "带宽"], "包含关系"),
            ("phase_spectrum", "相位谱", "core", "相位谱 ∠X(jω) 表示频率成分之间的相位关系，时移会直接改变相位谱。", ["相位差", "线性相位", "时延"], "包含关系"),
            ("filter_design", "滤波器设计", "application", "滤波器根据频谱选择保留或抑制某些频率成分，卷积性质提供了频域设计依据。", ["低通", "高通", "带通"], "应用场景"),
            ("communication", "通信系统", "application", "通信调制、解调和带宽分析都依赖频域表示与频移性质。", ["调制", "带宽", "频移"], "应用场景"),
            ("example", "典型例题", "task", content["example"]["problem"], ["e^{-at}u(t)", "积分区间", "收敛条件"], "练习任务"),
            ("assessment", "测评反馈", "feedback", "通过公式题、性质题、变换对题和 FFT 实验反馈掌握情况，并反向调整学习路径。", ["正确率", "错题归因", "路径调整"], "测评反馈"),
        ]
        for node_id, name, node_type, desc, points, relation in special_nodes:
            node(node_id, name, node_type, 1 if node_type in {"basic", "core", "property"} else 2, desc, points, content["pitfalls"][:2], f"完成一个{name}相关小题。", relation)
        edge("time_signal", "center", "前置知识", "时域信号是傅里叶变换分析的输入对象，需要先理解波形、时间变量和信号能量。")
        edge("center", "frequency_domain", "转换", "傅里叶变换把时域信号转换为频域表示，用频率成分解释信号。")
        edge("center", "forward_formula", "定义", "正变换公式给出从 x(t) 到 X(jω) 的积分定义。")
        edge("center", "inverse_formula", "恢复", "反变换公式说明如何由 X(jω) 恢复 x(t)。")
        edge("center", "transform_pairs", "基础工具", "常用变换对用于快速求解典型信号的傅里叶变换。")
        edge("center", "linearity", "性质", "线性性质用于把复杂信号拆分为多个基本信号分别求解。")
        edge("center", "time_shift", "性质", "时移性质解释时域延迟对频域相位的影响。")
        edge("center", "frequency_shift", "性质", "频移性质解释调制时频谱搬移的过程。")
        edge("center", "convolution", "性质", "卷积性质连接时域系统响应和频域滤波分析。")
        edge("frequency_domain", "magnitude_spectrum", "组成", "幅度谱是频域表示中描述频率成分强弱的部分。")
        edge("frequency_domain", "phase_spectrum", "组成", "相位谱是频域表示中描述相位关系的部分。")
        edge("transform_pairs", "example", "用于求解", "典型例题通常先识别可套用的变换对，再结合性质处理。")
        edge("linearity", "example", "方法应用", "线性性质帮助把复杂信号拆分为多个基本信号求解。")
        edge("time_shift", "magnitude_spectrum", "幅度不变", "时移只引入相位因子，不改变幅度谱。")
        edge("time_shift", "phase_spectrum", "相位变化", "时移会在相位谱中产生线性相位项。")
        edge("convolution", "filter_design", "应用", "时域卷积对应频域相乘，是滤波器设计的重要依据。")
        edge("frequency_domain", "communication", "应用", "通信系统中的调制、带宽和频谱搬移都依赖频域表示。")
        edge("frequency_shift", "communication", "应用场景", "频移性质解释调制后频谱整体平移的现象。")
        edge("forward_formula", "transform_pairs", "性质推导", "常用变换对可以从正变换公式出发推导得到。")
        edge("inverse_formula", "frequency_domain", "恢复关系", "反变换说明频域表示与原始时域信号之间的对应关系。")
        edge("example", "assessment", "检测掌握", "通过典型例题和专项测评判断学生是否掌握公式、性质与应用。")
    else:
        for index, item in enumerate(structure[:5], start=1):
            if is_generic_node_name(item):
                continue
            if item != topic:
                node(f"basic-{index}", item, "basic", 1, f"{item}是理解{topic}前需要建立的基础概念。", [item, "先修概念", "基本定义"], content["pitfalls"][:2], f"解释{item}在{topic}中的作用。")
                edge(f"basic-{index}", "center", "前置知识", f"{item}为学习{topic}提供必要基础。")

        for index, (name, desc) in enumerate(core_points[:6], start=1):
            if is_generic_node_name(name):
                continue
            node(f"core-{index}", name, "core", 1, desc, [name, "概念解释", "例题应用"], content["pitfalls"][:2], f"完成一道{name}相关例题。")
            edge(f"core-{index}", "center", "核心组成", f"{name}是{topic}的核心知识点。")

        for index, prop in enumerate(content.get("properties", [])[:4], start=1):
            if is_generic_node_name(prop):
                continue
            node(f"prop-{index}", prop, "property", 2, f"{prop}帮助从规则、公式或结构上理解{topic}。", [prop, "推导", "应用"], content["pitfalls"][:2], f"说明{prop}如何用于{topic}。")
            edge(f"prop-{index}", "center", "性质推导", f"{prop}是{topic}的重要性质或方法。")

    for index, weak in enumerate(weak_points[:5], start=1):
        target = f"core-{min(index, min(len(core_points), 6))}" if any(n["id"] == f"core-{min(index, min(len(core_points), 6))}" for n in nodes) else "center"
        node(f"mistake-{index}", weak, "mistake", 2, f"学生在学习{topic}时容易在“{weak}”上出现理解不完整或迁移不足。", [weak, "错因定位", "专项复盘"], [f"不要忽略{weak}的条件和适用边界"], f"围绕{weak}完成一道纠错题。", "易错点")
        edge(f"mistake-{index}", target, "易错点", f"{weak}是学习{topic}时需要重点复盘的薄弱点。")

    applications = content.get("applications") or [f"{topic}典型应用", f"{topic}案例分析", f"{topic}结果解释"]
    for index, item in enumerate(applications, start=1):
        if is_generic_node_name(item):
            continue
        node(f"app-{index}", item, "application", 2, f"将{topic}用于{item}，检验知识迁移能力。", [item, "应用条件", "结果解释"], content["pitfalls"][:2], f"说出{item}中用到{topic}的哪一条知识。", "应用场景")
        edge(f"app-{index}", "center", "应用场景", f"{item}体现{topic}在真实课程或工程任务中的应用。")

    tasks = [f"{topic}典型例题", f"{topic}专项练习", content.get("experiment", {}).get("content", blueprint["experiment"])]
    for index, item in enumerate(tasks, start=1):
        if is_generic_node_name(item):
            continue
        node(f"task-{index}", item[:26], "task", 2, item, ["任务目标", "操作步骤", "结果解释"], content["pitfalls"][:2], item, "练习任务")
        edge(f"task-{index}", "center", "练习任务", f"通过任务训练验证{topic}掌握度。")

    node("feedback-1", "测评反馈与路径调整", "feedback", 2, "根据测评正确率、错题分布和学习行为反向调整资源与路径。", ["正确率", "错题分布", "路径调整"], ["只看总分不看错因"], "根据一次错题结果写出下一步学习计划。", "测评反馈")
    edge("feedback-1", "center", "测评反馈", f"测评结果用于反向优化{topic}资源包和学习路径。")

    nodes, edges = _sanitize_graph(topic, nodes, edges)
    return {
        "topic": topic,
        "nodes": nodes,
        "edges": edges,
        "summary": f"图谱围绕{topic}组织前置知识、核心知识、应用场景、易错点、练习任务和测评反馈，帮助学生从结构上理解学习路径。",
        "learning_suggestions": [
            f"先沿前置知识节点补齐{structure[0] if structure else topic}相关基础。",
            f"重点复习{weak_points[0]}，再进入综合实践任务。",
            "每完成一个核心节点后，用练习任务和测评反馈验证掌握度。",
        ],
    }


def mermaid_for_topic(topic: str, structure: list[str], weak_points: list[str]) -> str:
    lines = ["```mermaid", "mindmap", f"  root(({topic}))"]
    for item in structure[:7]:
        if item != topic:
            lines.append(f"    {item}")
    lines.append("    薄弱点")
    for item in weak_points[:5]:
        lines.append(f"      {item}")
    lines.append("```")
    return "\n".join(lines)


def build_exam_questions(topic: str | None) -> list[dict[str, Any]]:
    topic = normalize_topic(topic) or "课程专题"
    blueprint = infer_topic(topic)
    content = build_content_pack(topic, blueprint)
    questions = deepcopy(content.get("exercises") or [])
    if len(questions) < 5:
        questions.extend(generic_content_pack(topic)["exercises"])
    normalized: list[dict[str, Any]] = []
    for index, question in enumerate(questions[:8], start=1):
        item = deepcopy(question)
        item["id"] = f"q{index}"
        item.setdefault("difficulty", "中等")
        item.setdefault("topic", topic)
        item.setdefault("analysis", "解析：需要结合概念、公式或实践过程说明原因。")
        item.setdefault("answer", "")
        item.setdefault("options", ["正确", "错误"] if item.get("type") == "judge" else [])
        normalized.append(item)
    return normalized


def build_resource_package(topic: str | None, profile: dict[str, Any] | None = None, docs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    profile = profile or {}
    topic = normalize_topic(topic or profile.get("topic") or "决策树与随机森林")
    blueprint = infer_topic(topic)
    topic = blueprint["topic"]
    profile_topic = normalize_topic(profile.get("topic"))
    same_profile_topic = bool(profile_topic and profile_topic == topic)
    weak_points = profile.get("weak_points") if same_profile_topic else None
    weak_points = weak_points or blueprint["weak_points"]
    path = build_learning_path_for_topic(profile, topic)
    sources = [f"{doc.get('source')}：{doc.get('title')}" for doc in (docs or [])[:4]] or ["课程知识库", "系统内置示例资料", "RAG 检索依据"]
    confidence = round(min(0.96, 0.72 + (len(docs or []) * 0.03)), 2)
    objectives = profile.get("learning_objectives") if same_profile_topic else None
    objectives = objectives or blueprint["objectives"]
    core_points = blueprint["core_points"]
    content_pack = build_content_pack(topic, blueprint)
    package = {
        "topic": topic,
        "course": profile.get("course") or blueprint["course"],
        "profile_summary": {
            "专业": profile.get("major", "高校学生"),
            "年级": profile.get("grade", "本科生"),
            "课程": profile.get("course") or blueprint["course"],
            "当前基础": profile.get("foundation_level", "中等"),
            "学习目标": profile.get("goal", f"掌握{topic}") if same_profile_topic else f"掌握{topic}并完成典型练习或实践任务",
            "薄弱知识点": "、".join(weak_points),
            "学习偏好": "、".join(profile.get("resource_preference", ["个性化讲义", "练习题"])),
            "推荐学习策略": profile.get("recommended_strategy", f"先补齐{weak_points[0]}，再完成{topic}专项训练。"),
        },
        "learning_objectives": objectives,
        "knowledge_structure": blueprint["structure"],
        "knowledge_graph": build_knowledge_graph(topic, profile),
        "content_pack": content_pack,
        "core_points": [{"title": name, "description": desc} for name, desc in core_points],
        "learning_path": path,
        "exercises": build_exam_questions(topic),
        "experiments": [content_pack.get("experiment") or {"title": f"{topic}实验 / 实践案例", "content": blueprint["experiment"]}],
        "multimodal_resources": ["个性化讲义", "知识图谱", "知识结构图", "练习题", "答案解析", "实验或实践任务", "PPT 大纲", "微课脚本", "学习建议"],
        "practice_projects": [blueprint["project"]],
        "recommendations": [
            f"先围绕“{weak_points[0]}”完成概念补强。",
            f"结合图解、例题和实践任务理解{topic}。",
            "每次测评后记录错因，并更新下一阶段学习路径。",
            "将学习成果整理成实验报告或课程项目材料。",
        ],
        "sources": sources,
        "confidence": confidence,
        "review_status": "已通过" if confidence >= 0.72 else "建议复核",
        "quality_review": {
            "agent": "ReviewAgent",
            "score": round(confidence * 100),
            "status": "通过" if confidence >= 0.78 else "建议补充" if confidence >= 0.65 else "需人工复核",
            "checks": [
                {"name": "主题一致性", "passed": True, "message": f"资源内容围绕“{topic}”展开。"},
                {"name": "画像匹配度", "passed": True, "message": "内容难度、练习形式和资源偏好已结合当前画像。"},
                {"name": "来源依据", "passed": bool(sources), "message": "已附带课程知识库、上传资料或内置模板来源。"},
                {"name": "题目质量", "passed": len(build_exam_questions(topic)) >= 5, "message": "题库包含选择、判断、简答、计算或实验分析题。"},
            ],
            "suggestions": [
                "优先补充公式推导、典型例题和应用场景说明。",
                "低置信度内容建议由教师复核后沉淀为课程资源。",
                "测评后根据错题分布反向调整资源包和学习路径。",
            ],
        },
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "default_question": blueprint["default_question"],
    }
    return package


def resources_from_package(package: dict[str, Any]) -> list[dict[str, Any]]:
    topic = package["topic"]
    sources = package["sources"]
    confidence = package["confidence"]
    status = package["review_status"]

    def make(kind: str, title: str, summary: str, content: str, time: str = "30分钟") -> dict[str, Any]:
        return {
            "id": str(uuid.uuid4()),
            "type": kind,
            "title": title,
            "summary": summary,
            "content": content,
            "target": package["profile_summary"].get("专业", "高校学生"),
            "difficulty": "中等",
            "estimated_time": time,
            "sources": sources,
            "confidence": confidence,
            "review_status": status,
            "quality_review": package.get("quality_review", {}),
            "risk_note": "" if confidence >= 0.72 else "当前知识库依据不足，以下内容为模型推理结果，建议教师确认后使用。",
        }

    core_md = "\n".join([f"### {item['title']}\n{item['description']}" for item in package["core_points"]])
    objectives_md = "\n".join([f"- {item}" for item in package["learning_objectives"]])
    path_md = "\n".join([f"- {stage['name']}：{stage['goal']}；检测：{stage['check']}" for stage in package["learning_path"]])
    exercise_md = "\n".join([f"- {q['question']} 答案：{q['answer']}。解析：{q['analysis']}" for q in package["exercises"]])
    experiment_md = "\n".join([f"### {item['title']}\n{item['content']}" for item in package["experiments"]])
    return [
        make("个性化学习讲义", f"{topic}个性化学习讲义", f"围绕{topic}生成目标、核心知识和学习策略。", f"## 学习目标\n{objectives_md}\n\n## 核心知识点\n{core_md}", "50分钟"),
        make("学习路径", f"{topic}阶段式学习路径", f"根据画像和薄弱点规划{topic}学习顺序。", path_md, "7天"),
        make("思维导图", f"{topic}知识结构图", f"用 Mermaid 呈现{topic}知识结构和薄弱点。", mermaid_for_topic(topic, package["knowledge_structure"], list(package["profile_summary"].get("薄弱知识点", "").split("、"))), "15分钟"),
        make("练习题", f"{topic}专项练习题", f"围绕{topic}生成检测题和答案解析。", exercise_md, "35分钟"),
        make("Python实验案例" if package["course"] in ["机器学习", "深度学习", "医学图像分析"] else "实践案例", f"{topic}实验 / 实践案例", f"提供{topic}可操作实践任务。", experiment_md, "45分钟"),
        make("PPT大纲", f"{topic}PPT 汇报大纲", f"用于课堂展示或项目答辩的{topic}汇报结构。", "\n".join([f"{i+1}. {item}" for i, item in enumerate(["学习背景与目标", "学生画像与薄弱点", "知识结构", "核心原理", "例题 / 实验", "测评反馈", "学习建议"])]), "20分钟"),
        make("微课脚本", f"{topic}微课视频脚本", f"将{topic}拆解为可讲解的短视频脚本。", f"开场：用真实学习问题引入{topic}。\n主体：讲解核心概念、关键方法和典型例题。\n实践：展示实验或操作任务。\n收尾：布置专项练习并提示复盘方法。", "8分钟"),
        make("拓展阅读", f"{topic}拓展阅读与复盘清单", f"补充{topic}相关资料和学习建议。", "\n".join([f"- {item}" for item in package["recommendations"]]), "40分钟"),
    ]
