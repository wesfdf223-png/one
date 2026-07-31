# AEB 纵垂耦合制动控制 —— 技术路线与研究说明

> **文档用途**：供作者、合作者及其他 agent 快速对齐课题目标、边界、步骤与验收标准。  
> **论文定位**：自动驾驶辅助 / 主动安全方向的 **AEB 论文**（ABS 与主动/半主动悬架为执行层）。  
> **学科归属**：汽车工程为主，机械/振动控制为辅。  
> **当前范围（刻意不做）**：分级制动、在线附着系数估计、CCRm/CCRb 实车/台架验证。

---

## 0. 一句话课题定义

以 **HIL 实测的逻辑门限 ABS 制动距离** 为真实制动能力基准，建立 **物理机理 + GPR 残差补偿** 的制动能力模型；在此基础上做 **滑模滑移率控制 + 悬架 MPC** 的纵垂耦合控制，用 **NSGA-II** 对「制动距离（安全）」与「乘员冲击（平顺）」做多目标优化；以 HIL 基线为安全底线筛选帕累托解，用 **膝点法** 取标称解并构建按附着系数查表的增益调度 MAP；最后用该标称解对应的制动能力 **反算单阈值 AEB 触发距离**，并在 HIL 上做 CCRs（前车静止）高/中/低附着验证。

---

## 1. AEB vs ABS：论文该怎么定位

| 项目 | ABS（执行层） | AEB（决策层，本文主体） |
|---|---|---|
| 问题 | 已经在刹，怎么刹才不抱死、利用率高 | **要不要刹、什么时候刹** |
| 输入 | 轮速、滑移率、轮缸压力 | 相对距离、相对速度 |
| 输出 | 各轮制动压力调制 | 触发决策 + 全力制动请求 |
| 本文角色 | 滑模滑移率控制（替代逻辑门限） | 单阈值触发策略（由制动能力反算） |

**叙事脊椎（摘要/引言必须贯穿）**：  
传统 AEB 假设固定最大减速度 → 与真实 ABS+液压+纵垂耦合下的可实现减速度失配 → 需用 HIL 锚定的制动能力模型校正触发阈值，并用纵垂耦合控制同时缩短制动距离、降低冲击。

---

## 2. 研究边界与假设（写进论文“假设”小节）

1. **不做在线附着估计**：假定 $\mu$ 由车载估计算法给定；正文补一张 $\hat\mu$ 误差 $\pm20\%$ 的敏感性图即可。
2. **不做分级制动**：触发后即为全力制动；舒适性来自纵垂耦合（悬架抑俯仰/垂向冲击 + 滑移率优化），不是“刹得轻一点”。
3. **单次制动过程中 $\mu$ 不变**；对接/突变路面留作后续工作。
4. **验证场景仅 CCRs**（前车静止）；CCRm/CCRb 给出公式但不做台架验证。
5. **参数在单次制动内固定**；仅在触发瞬间按当前 $(v_0,\mu)$ 查 MAP 取参。
6. **悬架类型必须在建模前定死**（强烈建议半主动 + 耗散约束；若全主动须论证作动器功率/带宽）。

### 2.1 符号约定（全文统一，agent 生成代码/公式时请沿用）

| 符号 | 含义 | 单位 | 来源 |
|---|---|---|---|
| $v_0,\ v_e$ | 制动初速度 / 自车车速 | m/s | 场景设定 |
| $v_l,\ a_l$ | 前车车速 / 前车减速度 | m/s, m/s² | 场景设定（CCRs 时均为 0） |
| $\mu$ | 路面峰值附着系数 | – | **假定已知**（不做估计） |
| $d_{\mathrm{rel}}$ | 自车与目标的相对距离 | m | 传感器 |
| $d_{\mathrm{brake}}$ | 纯制动段距离（不含延迟段） | m | HIL 实测 / 仿真 |
| $d_{\mathrm{HIL}}$ | HIL 基线制动距离（逻辑门限 ABS） | m | Step 1 |
| $d^{*}$ | 膝点解对应的制动距离 | m | Step 6 |
| $d_{\mathrm{safe}}$ | AEB 触发距离阈值 | m | Step 7 |
| $d_0$ | 停车安全余量 | m | 取定值（建议 2 m） |
| $\tau$ | 系统总延迟 = 感知+决策+通信+液压建压 | s | 建压段**台架实测** |
| $a_{\mathrm{eff}}$ | 等效制动减速度 $=v_0^2/(2d_{\mathrm{brake}})$ | m/s² | Step 2 |
| $a_{\mathrm{phys}}$ | 物理基线减速度 $=\eta_u\mu g$ | m/s² | 解析 |
| $\Delta a$ | GPR 拟合的残差 $a_{\mathrm{eff}}^{\mathrm{HIL}}-a_{\mathrm{phys}}$ | m/s² | Step 2 |
| $\sigma$ | GPR 后验标准差 | m/s² 或 m | Step 2 |
| $k$ | 安全裕度系数（建议 1～2） | – | 标定 |
| $\eta_u$ | 附着利用率 | – | 0.90～0.95 |
| $\lambda_f,\lambda_r$ | 前/后轮目标滑移率 | – | **决策变量** |
| $Q,R$ | 悬架 MPC 状态/控制权重 | – | **决策变量** |
| $\Delta F_z$ | 轮胎垂向动载荷波动 | N | Step 3 |
| $J_1,J_2$ | 安全性目标 / 平顺性目标 | m, m/s² | Step 5 |

**单位纪律**：所有公式内部一律用 SI（m/s），仅在图表标注时换算成 km/h。100 km/h = 27.78 m/s。

---

## 3. 总体技术路线（七步）

```text
[Step1 HIL基线试验]
        │ 逻辑门限ABS × 多车速×多附着 → 真实制动距离、建压延迟
        ▼
[Step2 制动能力模型]
        │ 物理基线 + GPR残差 → a_eff(v0,μ) 及方差 σ
        ▼
[Step3 纵垂耦合建模]
        │ 纵向+俯仰+悬架；动载荷波动→附着利用率机理
        ▼
[Step4 控制器设计]
        │ 滑模滑移率控制 + 悬架MPC（含半主动耗散约束）
        ▼
[Step5 NSGA-II 多目标优化]
        │ 决策变量: λf,λr,Q,R
        │ 目标: 制动距离↓, 乘员冲击↓
        │ 约束: d_opt ≤ d_HIL - kσ ; ECE R13-H; 悬架限位
        ▼
[Step6 膝点选解 + 增益调度MAP]
        │ 每个(v0,μ)存一组固定参数；在线查表/插值
        ▼
[Step7 单阈值AEB触发 + HIL闭环验证]
          d_safe = ve·τ + ve²/(2·a_eff*) + d0
          场景: CCRs × 高/中/低附着（建议加密到3×3+插值点）
```

**三者关系（不循环）**：

| 量 | 来源 | 用途 |
|---|---|---|
| $d_{\mathrm{HIL}}(v_0,\mu)$ / $a_{\mathrm{eff}}^{\mathrm{HIL}}$ | Step1–2 | **离线安全底线**（约束优化） |
| $d^*(v_0,\mu)$ / $a_{\mathrm{eff}}^*$ | Step5–6 膝点解仿真 | **在线触发阈值计算** |
| $(\lambda_f^*,\lambda_r^*,Q^*,R^*)$ | 膝点解 | **执行层参数（MAP）** |

筛选规则（举例）：HIL 得 50 m，帕累托解制动距离分布在 40–60 m → 只保留 $\le 50$（或 $\le 50-k\sigma$）的解，再在剩余解中用膝点法选兼顾安全与平顺的标称解。

---

## 4. 分步实施细则（给执行 agent 的操作清单）

### Step 1 —— HIL 基线制动特性试验

**目标**：获得量产级逻辑门限 ABS 下的真实制动距离与执行延迟。

**怎么做**：
1. 确认台架边界并写进论文：哪些是真实硬件（ABS ECU？HCU？），哪些是实时模型（轮胎/路面？整车？）。
2. 基线控制器：**逻辑门限 ABS**（量产通用算法）。若是自写逻辑，必须给出门限与参数出处，并附滑移率循环轨迹，防止“弱基线”质疑。
3. 试验矩阵（训练网格建议）：
   - 车速：$v_0 \in \{40,60,80\}$ km/h（可按台架能力调整，建议覆盖中高速）；
   - 附着：$\mu \in \{0.8,0.5,0.3\}$（高/中/低）；
   - 每点重复 ≥5 次，记录均值与标准差。
4. 必测量：制动距离、纵向加速度时程、轮缸压力、建压延迟 $\tau_{\mathrm{hyd}}$、滑移率时程。
5. 保真度校核：干沥青 100–0 km/h 量级与文献/实车经验对照（约 36–40 m 量级，按车型调整）。

**产出**：
- 原始数据表 `data/hil_baseline.csv`
- $\tau_{\mathrm{delay}}$（感知/决策可取文献值，液压建压必须台架测）
- 重复性报告（σ）

**验收**：同工况重复散布可接受；基线滑移率轨迹合理。

---

### Step 2 —— 物理 + GPR 制动能力模型

**目标**：把离散 HIL 点拟合成连续的 $a_{\mathrm{eff}}(v_0,\mu)$，并带不确定性。

**等效减速度定义（给不懂的人看的定义）**：  
把一次真实制动的距离 $d$ 换成“若用恒定减速度刹同样距离，这个减速度是多少”：

$$
a_{\mathrm{eff}}=\frac{v_0^2}{2d}
$$

例：$v_0=100\,\mathrm{km/h}=27.78\,\mathrm{m/s}$，$d=55.6\,\mathrm{m}$ → $a_{\mathrm{eff}}=6.94\,\mathrm{m/s}^2$。

**怎么做**：
1. 物理基线：$a_{\mathrm{phys}}= \eta_u\mu g$（$\eta_u$ 为附着利用率，如 0.9–0.95）。
2. 残差：$\Delta a = a_{\mathrm{eff}}^{\mathrm{HIL}}-a_{\mathrm{phys}}$。
3. 用 GPR 拟合 $\Delta a(v_0,\mu)$（推荐 RBF/Matern 核；输出均值与方差）。
4. 最终：$a_{\mathrm{eff}}(v_0,\mu)=a_{\mathrm{phys}}+\widehat{\Delta a}$，安全侧可用 $a_{\mathrm{eff}}-k\sigma$。
5. 对比基线：多项式回归 / SVR / 浅层 NN；报告 RMSE、覆盖率（95% 区间是否罩住真值）。

**产出**：训练好的 GP 模型；误差对比表；$\mu$–$v_0$–$a_{\mathrm{eff}}$ 曲面图（叠一条传统固定减速度平面作对比）。

**验收**：留出插值工况（非训练网格点）误差可接受；方差在数据稀疏区明显变大。

#### 2-A 为什么这个模型有价值：三方法触发距离对比算例（建议做成引言配图）

统一条件：$v_e=100\,\mathrm{km/h}=27.78\,\mathrm{m/s}$，$\tau=0.4\,\mathrm{s}$（延迟段滑行 11.1 m），$d_0=2\,\mathrm{m}$。

**情形一：高附着 $\mu=0.8$（真实 $a_{\mathrm{eff}}=6.94$）**

| 方法 | 预测 $a_{\mathrm{eff}}$ | 算出 $d_{\mathrm{safe}}$ | 实际后果 |
|---|---|---|---|
| 纯物理公式（$\eta_u=0.95$） | 7.46 | 64.9 m | 比真实所需短 3.8 m → 以约 **18 km/h 碰撞** |
| 本文 HIL+GPR | 6.94 | **68.7 m** | 刚好停住，余量 2 m |

**情形二：低附着 $\mu=0.3$（真实 $a_{\mathrm{eff}}\approx2.6$）**

| 方法 | 预测 $a_{\mathrm{eff}}$ | 算出 $d_{\mathrm{safe}}$ | 实际后果 |
|---|---|---|---|
| 传统固定减速度假设 | 6.0（常数） | 77.4 m | 比真实所需短 84 m → 以约 **74 km/h 碰撞** |
| 本文 HIL+GPR | 2.6 | **161.5 m** | 刚好停住 |

**这两张表就是引言中"固定减速度假设导致阈值与真实能力失配"的数字化证据。** 低附着工况的失配量（84 m）远大于任何控制算法能带来的改善量，这一点必须在引言里点明，用以论证"制动能力建模比控制器精雕更关键"，从而立起本文的选题。

> 注：上表 $a_{\mathrm{eff}}$ 数值为示意，实际须由 Step 1 台架数据替换。碰撞速度按 $v^2=v_0^2-2a_{\mathrm{eff}}(d_{\mathrm{safe}}-v_e\tau)$ 计算。

---

### Step 3 —— 纵垂耦合整车建模

**目标**：给出“悬架为何能改变制动距离”的物理机理（论文内核）。

**怎么做**：
1. 最少半车模型：纵向速度/加速度 + 俯仰 + 前后悬架行程；轮胎见下方 3-B 的**强制要求**。
2. **必须写清机理链**（推导见 3-A）：制动 → 轴荷转移 + 俯仰振动 → 轮胎垂向动载荷波动 $\Delta F_z$ → 轮胎载荷敏感性使 $F_x^{\max}(F_z)$ 呈凹性 → 平均可用纵向力下降 → 制动距离变长。
3. 画三张图/表（见 3-C）。
4. 与 Step1 做**模型互认**：用逻辑门限 ABS + 被动悬架配置跑仿真，制动距离应复现 HIL（建议误差 <3–5%）。互认不过，后面优化结果不可与 HIL 比。

**产出**：Simulink/CarSim 等动力学模型；机理推导；互认报告。

**验收**：基线配置下仿真制动距离对齐 HIL；相对动载荷与制动距离呈显著正相关。

#### 3-A 机理的闭式推导（论文第 5 章核心，约半页）

一句话定位：悬架控制的经典三大指标是**车身加速度 / 悬架动行程 / 轮胎动载荷**。本文平顺性目标 = 车身加速度，安全性目标 = 经**轮胎动载荷**传导至制动距离。**机理章的任务就是搭起"轮胎动载荷 → 制动距离"这座桥。**

带载荷敏感性的峰值附着系数（$k_\mu$ 为轮胎载荷敏感系数，乘用车典型 0.05–0.15）：

$$\mu_p(F_z)=\mu_0\left[1-k_\mu\frac{F_z-F_{z0}}{F_{z0}}\right]$$

峰值纵向力 $F_x^{\max}(F_z)=\mu_p(F_z)F_z$ 是 $F_z$ 的**二次函数且开口向下（凹）**。令 $F_z=\bar F_z+\Delta F_z$，$\mathbb{E}[\Delta F_z]=0$，$\mathrm{Var}(\Delta F_z)=\sigma^2$。因是二次函数，二阶泰勒展开**精确**：

$$\mathbb{E}\!\left[F_x^{\max}\right]=F_x^{\max}(\bar F_z)+\frac12\frac{\mathrm{d}^2F_x^{\max}}{\mathrm{d}F_z^{2}}\sigma^{2}
=F_x^{\max}(\bar F_z)-\frac{\mu_0k_\mu}{F_{z0}}\sigma^{2}$$

即**平均纵向力损失正比于动载荷方差**：$\Delta F_{x,\mathrm{loss}}=\dfrac{\mu_0k_\mu}{F_{z0}}\sigma^{2}$。接到制动距离：

$$a_{\mathrm{eff}}=\frac{1}{m}\sum_i\mathbb{E}[F_{x,i}],\qquad
d_{\mathrm{brake}}\approx\frac{m\,v_0^{2}}{2\displaystyle\sum_i\left[F_{x,i}^{\max}(\bar F_{z,i})-\frac{\mu_0k_\mu}{F_{z0}}\sigma_i^{2}\right]}$$

**结论：制动距离随动载荷方差单调递增，机理链闭合。**

补充机制（写进讨论）：
- **静态部分**：轴荷转移使前轴过载、后轴卸载，由载荷敏感性导致总可用力低于均载情形 → 这是 $\lambda_f\neq\lambda_r$ 必须分别优化、抗俯仰控制有价值的依据。
- **一阶极端机制**：$F_z$ 瞬时趋零（车轮跳离/俯仰强回弹）时纵向力直接归零，损失是**一阶**的，远大于二阶 Jensen 项。若仿真中 $F_z$ 最小值很低，它才是主导机制。
- **控制活动损失**：$F_z$ 骤降使定制动力矩下滑移率激增，迫使 ABS/滑模卸压并重新建压，造成额外距离损失。

#### 3-B 轮胎模型的强制要求（**红线，动手前先查**）

上述机理**完全依赖** $\mu_p$ 随 $F_z$ 变化。若轮胎模型为 $F_x=\mu(\lambda)F_z$ 且 $\mu_{\mathrm{peak}}$ 与 $F_z$ 无关，则 $F_x^{\max}(F_z)$ 线性、Jensen 项恒为零，**动载荷波动在数学上不影响平均制动力，全文物理基础失效**。

| 所用轮胎模型 | 是否含载荷敏感性 | 处理 |
|---|---|---|
| Burckhardt / 简化 $\mu$-$\lambda$ | **否** | **必须补**载荷修正因子，$k_\mu=0.05\sim0.15$，引轮胎特性文献 |
| 魔术公式（Pacejka） | 是（内含于 $D=(p_{Dx1}+p_{Dx2}\mathrm{d}f_z)F_z$） | 直接用，如实说明。**推荐** |
| CarSim 自带查表轮胎 | 一般是 | 确认后说明 |

#### 3-C 机理需要的三张图（**不需要额外台架试验**）

机理是从模型与轮胎特性推出的因果解释，用仿真自证即可，审稿人不会要求专门做一组台架试验证明它。

1. **时域对比图**：同工况下被动悬架 vs MPC 悬架的前后轴 $F_z(t)$、俯仰角、车身垂向加速度。
2. **散点相关图（全文最有说服力的一张）**：取 NSGA 的**全部个体**（数百至上千），横轴相对动载荷 $\sigma_{F_z}/\bar F_z$，纵轴制动距离，散点 + 回归，报 $R^2$ / Pearson。数据在优化过程中**免费产生**。
   > ⚠️ **前置动作**：确认仿真输出已记录 $F_z$ 时程。若未记录，需重跑整轮优化，代价很大。
3. **解析 vs 仿真对照**：用 3-A 闭式公式预测 $\Delta d$，与仿真实测 $\Delta d$ 比较；**量级一致即可**，不要求精确吻合。

#### 3-D 与控制器验证的区别（勿混淆）

| | 属于哪章 | 内容 |
|---|---|---|
| **机理分析** | 第 5 章 | 为何两者耦合能同时改善安全与舒适（3-A 推导 + 3-C 三图） |
| **控制器验证** | 第 6 章 | 滑模：滑移率跟踪曲线、跟踪 RMSE、抖振抑制说明；MPC：约束满足（动行程未触限位、作动器未饱和）、单步求解时间 |

---

### Step 4 —— 控制器设计

**目标**：可被优化参数化的执行层。

**4.1 滑模滑移率控制（纵向）**
- 决策/可调变量：前后轮目标滑移率 $\lambda_f,\lambda_r$（或等价参考）。
- 约束建议：$\lambda_r\le\lambda_f$（倾向前轮先抱死）、滑移率上下界、制动力分配满足 ECE R13-H / I 曲线。
- 输出：轮缸压力/制动力矩请求。

**4.2 悬架 MPC（垂向/俯仰）**
- 决策变量：MPC 权重矩阵元素（如车身加速度、轮胎动载荷、悬架行程、控制力的权重）。
- **若半主动**：必须加耗散约束 $F\cdot\dot{z}_{\mathrm{rel}}\le0$ 及阻尼上下限。
- **若全主动**：论证峰值力、功率、带宽；否则工程可信度被质疑。

**产出**：控制器模块；可调参数列表与边界。

---

### Step 5 —— NSGA-II 多目标优化

**目标**：多工况帕累托前沿。

**决策变量**：$\boldsymbol{x}=(\lambda_f,\lambda_r,Q\text{相关权重},R\text{相关权重})$（具体维数按 MPC 参数化方式定，建议先做 Morris/Sobol 敏感性，剔除不敏感量）。

**目标函数（建议）**：
1. 安全性：$J_1=d_{\mathrm{brake}}$（或碰撞速度，若低附刹不住）。
2. 平顺性：$J_2=$ 车身垂向加速度加权 RMS（ISO 2631）+ 俯仰角速率峰值（或 jerk 峰值）。

**约束（必须）**：
1. $d_{\mathrm{opt}}(\boldsymbol{x};v_0,\mu)\le d_{\mathrm{HIL}}(v_0,\mu)-k\sigma$
2. ECE R13-H 制动力分配 / 前轮先抱死倾向
3. 悬架动挠度限位、作动器饱和、半主动耗散性
4. 滑移率可行域

**算法规范**：
- NSGA-II（2 目标足够）；报告种群、代数、交叉变异。
- 每个工况独立优化；**30 次独立运行** + HV 收敛曲线 + Wilcoxon 检验（冲二区强烈建议）。
- 用**约束支配**把安全底线放进优化循环，而不是只靠事后过滤（事后过滤可作补充说明）。

**产出**：各工况帕累托前沿；统计指标。

**注意**：主动悬架对制动距离改善文献量级约 3%–8%，滑移率相对良好 ABS 约 2%–5%。若出现“50 m → 40 m（−20%）”量级，先查模型（执行器延迟、建压速率、轮胎是否过于理想）。

---

### Step 6 —— 膝点选解与增益调度 MAP

**怎么做**：
1. 目标归一化后用膝点法（写明是哪一种：最小曼哈顿距离 / 弯曲角等）。
2. 每个网格点存一组固定参数 $(\lambda_f^*,\lambda_r^*,Q^*,R^*)$ 及对应 $a_{\mathrm{eff}}^*$。
3. 在线：按当前 $\mu$（及必要时 $v_0$）**插值查表**，禁止网格边界硬切换无滤波。
4. 可先展示参数对 $v_0$ 是否敏感；若不敏感，MAP 可塌缩为按 $\mu$ 索引的一维表（正结果）。

**产出**：`maps/gain_schedule.csv`；选解流程图。

---

### Step 7 —— 单阈值 AEB 触发 + HIL 验证

**触发逻辑（仅 CCRs，前车静止）**：

$$
d_{\mathrm{safe}}=v_e\tau+\frac{v_e^2}{2a_{\mathrm{eff}}^*}+d_0
$$

当 $d_{\mathrm{rel}}\le d_{\mathrm{safe}}$ 时触发，查 MAP 取参，全力制动至停车。

**算例（帮助理解）**：  
$v_e=27.78\,\mathrm{m/s}$，$\tau=0.4\,\mathrm{s}$，$a_{\mathrm{eff}}^*=6.94\,\mathrm{m/s}^2$，$d_0=2\,\mathrm{m}$  
→ $d_{\mathrm{safe}}=11.1+55.6+2=68.7\,\mathrm{m}$。  
优化后若 $a_{\mathrm{eff}}^*=7.15$，则 $d_{\mathrm{safe}}\approx67.1\,\mathrm{m}$（更晚介入 + 更低冲击）。

**另两类场景的公式（论文第 8 章给出、但不做台架验证）**：

CCRm（前车以 $v_l$ 匀速行驶，只需减速至同速即可避撞）：

$$
d_{\mathrm{safe}}=(v_e-v_l)\tau+\frac{(v_e-v_l)^2}{2a_{\mathrm{eff}}}+d_0
$$

CCRb（前车以 $a_l$ 减速）：

$$
d_{\mathrm{safe}}=v_e\tau+\frac{v_e^2}{2a_{\mathrm{eff}}}-\frac{v_l^2}{2a_l}+d_0
$$

> 严格性说明：$a_{\mathrm{eff}}$ 是按"由 $v_0$ 制动至停车"标定的，用于"减速至 $v_l$"的部分制动时存在近似。若审稿人追问，可改用能量等效形式 $d_{\mathrm{brake}}=d_{\mathrm{brake}}(v_e,\mu)-d_{\mathrm{brake}}(v_l,\mu)$，或在论文中声明按 $v_e$ 取 $a_{\mathrm{eff}}$ 属于保守处理（需验证保守方向）。**这也是本文只做 CCRs 验证的技术理由之一，可写进边界说明。**

#### 7-A 核心示意图规格（论文第 2 章，建议 Fig. 2）

这张图是把 HIL 数据、帕累托前沿、触发策略三者串起来的唯一一张图，务必画出来：

- **横轴**：制动距离 $d_{\mathrm{brake}}$（m）。在图上方加一条**平行的第二刻度**标 $d_{\mathrm{trigger}}=v_e\tau+d_{\mathrm{brake}}+d_0$ —— 两轴只差一个常数平移，这正是"制动距离轴 = 触发距离轴"的可视化。
- **纵轴**：乘员冲击 $J_2$（车身垂向加速度加权 RMS 或俯仰峰值）。
- **散点/曲线**：某一工况 $(v_0,\mu)$ 下 NSGA-II 求出的帕累托前沿。
- **竖直虚线**：$d_{\mathrm{HIL}}$（HIL 实测基线）；再加一条 $d_{\mathrm{HIL}}-k\sigma$（实际约束线）。
- **分区着色**：约束线左侧标"可行域（优于量产 ABS 基线）"，右侧灰底标"淘汰"。
- **标注膝点**：在可行域内圈出膝点，箭头引出 $(\lambda_f^*,\lambda_r^*,Q^*,R^*)$ 与 $a_{\mathrm{eff}}^*$。
- **图注必须点明**：横轴向左 = 制动距离更短 = **AEB 介入更晚、对驾驶员干扰更小**；纵轴向下 = 乘员更舒适。故本文的权衡实质是 **"介入得多早"换"坐得多舒服"**，而基线约束保证介入永不早于量产 ABS。

**验证矩阵（最低可发表建议）**：
- 主验证：CCRs × $\{40,60,80\}\,\mathrm{km/h}$ × $\{\mu=0.8,0.5,0.3\}$ = 9 工况；
- 另加 ≥2 个非训练网格插值点；
- 每工况重复 5 次；
- **必须闭环回 HIL**：把优化控制器烧回台架，不只是 Simulink 验证。

**对比与消融（必做）**：

| 方案 | 滑移率控制 | 悬架 |
|---|---|---|
| 基线（HIL） | 逻辑门限 ABS | 被动 |
| A | 优化滑移率（滑模） | 被动 |
| B | 逻辑门限 | MPC 主动/半主动 |
| C（本文） | 优化滑移率 | MPC |

另对比：固定减速度 AEB、定参控制器、加权和单目标。

**评价指标**：最小剩余距离或碰撞速度降低量、峰值减速度、jerk/垂向加速度 RMS、俯仰峰值、滑移率跟踪误差、MPC 求解时间、相对基线的触发距离变化。

**低附刹不住时**：指标改为碰撞速度降低量，并在文中预先声明。

---

## 5. 建议论文结构

1. 引言  
2. 系统架构与问题描述（含“制动距离轴 = 触发距离轴”示意图）  
3. HIL 平台与基线试验  
4. 混合物理–GPR 制动能力模型  
5. 纵垂耦合动力学与机理分析（内核章）  
6. 滑模滑移率控制与悬架 MPC  
7. 多目标优化、膝点决策与 MAP  
8. AEB 单阈值触发策略  
9. 仿真与 HIL 验证（互认、消融、对比、敏感性、闭环）  
10. 结论  

**引言原则**：TTC/安全距离写在“AEB 决策综述”一段即可；ABS 写在“执行层综述”；垂向/悬架不要单独空综述——只在真正使用俯仰/垂向指标时写入，并落到纵垂耦合 gap。

### 5.1 引言段落级骨架（每段 = 一个 gap = 一个贡献，禁止文献堆砌）

| 段 | 内容 | 段末必须落到的 gap 句 |
|---|---|---|
| 1 | 追尾事故统计；AEB 已强制装配（UN R152）；R152 近期修正正在细化路面附着与峰值制动系数（PBC）要求，Euro NCAP 2026 版大幅扩展 AEB 场景与鲁棒性测试 | AEB 在非理想附着条件下的性能已从学术问题上升为法规问题 |
| 2 | AEB 决策算法综述：**TTC 类**（TTC、THW）、**安全距离类**（Mazda / Honda / Berkeley）、数据驱动类 | 均以固定减速度或经验分档估计制动能力 → 阈值与真实可实现减速度失配 → 低附着晚刹、高附着早刹（虚警） |
| 3 | 制动距离/制动能力建模综述：解析模型、经验拟合、机器学习（NN/SVR/GPR） | 物理模型忽略液压滞后与 ABS 调节损失；数据驱动缺外推能力与置信度；**且几乎全部由纯仿真标定，无真实执行硬件锚定** |
| 4 | 制动执行层综述：逻辑门限 ABS、滑模、模糊、MPC 滑移率控制；**并入一到两句纵垂耦合问题陈述**（轴荷转移使前后轴附着利用能力时变；俯仰是紧急制动下乘员不适与离位的主因，而现有 ABS 研究普遍用纵向单自由度模型） | 目标滑移率多为固定值；控制参数靠试凑；前后轴未协同；**纵垂耦合被忽略** |
| 5 | 多目标优化与决策综述：加权和 vs 帕累托、NSGA-II、膝点/TOPSIS | 多针对单一工况；"安全"目标缺乏物理可信的基准；离线解如何在线部署鲜有讨论 |
| 6 | 贡献 3 条 + 全文组织 | — |

**贡献表述模板（措辞已按"不夸大触发公式"校准）**：
1. 基于含逻辑门限 ABS 与真实液压单元的 HIL 台架，获取多车速—多附着真实制动特性，建立物理机理 + GPR 残差补偿的等效减速度模型，并利用后验方差构造安全裕度；
2. 建立纵垂耦合模型并量化"轮胎动载荷波动 → 附着利用率下降 → 制动距离延长"机理，据此设计滑模滑移率控制与悬架 MPC，以前后轮目标滑移率与 MPC 权重为决策变量、以不劣于台架实测基线为安全约束，用 NSGA-II 求解安全—平顺帕累托前沿；
3. 以膝点解构建按附着调度的参数 MAP，并**以其对应的制动能力反算 AEB 触发阈值，实现决策层与执行层的能力一致性**，在 HIL 上完成 CCRs 闭环验证。

---

## 6. 潜力与分区评价（如实）

### 6.1 学科是否匹配

- **汽车工程**：高度匹配（AEB、ABS、HIL、NCAP/CCRs、附着工况）。  
- **机械工程**：匹配（多体/半车动力学、振动与平顺、MPC、多目标优化）。  
- 投稿时按侧重点选刊：偏主动安全/车辆控制 → 汽车类；偏悬架振动与耦合控制 → 机械/振动类。

### 6.2 创新点含金量（按强度）

| 强度 | 内容 |
|---|---|
| 强 | HIL 锚定的真实制动能力 → 反算 AEB 触发阈值（决策–执行能力一致） |
| 强 | 纵垂耦合机理量化（动载荷 → 附着利用率 → 制动距离） |
| 中 | 滑模滑移率 + 悬架 MPC 参数与 AEB 阈值协同（co-design） |
| 中 | GPR 残差 + 方差用于安全底线 $d_{\mathrm{HIL}}-k\sigma$ |
| 弱（勿当主创新） | 单阈值触发公式本身；NSGA-II 求控制参数的套路 |

### 6.3 预期分区（在完整做完验证的前提下）

| 完成度 | 预期 |
|---|---|
| HIL 只采数据 + 纯仿真验证，机理/消融偏弱 | **中文核心 / SCI 四区～三区边缘** |
| 模型互认 + 消融 + CCRs 高中低附 + 完整叙事 | **稳定 SCI 三区**（汽车工程、机械工程常见刊） |
| 闭环回 HIL + 机理量化 + Sobol + 30 次统计 + μ 误差敏感性 + 非凸/加权和对比 | **具备冲 SCI 二区潜力** |

**二区参考方向（视文章侧重点）**：  
*Vehicle System Dynamics*、*IEEE Transactions on Vehicular Technology*、*Proceedings of the Institution of Mechanical Engineers, Part D*、*ISA Transactions*、*Mechanical Systems and Signal Processing*（若悬架/振动分量很重）等。具体以当年分区表为准。

**当前方案的主要风险**：
1. 触发算法本身不新 → 摘要/贡献表述必须落在“能力一致的触发 + 纵垂耦合”，不能写成“提出新型 TTC 算法”。  
2. 优化问题规模偏小 → 用前沿非凸证据说明为何不用加权和；或用敏感性证明变量必要。  
3. 悬架类型与约束不写清 → 半主动缺耗散约束是硬伤。  
4. 收益幅度过大 → 优先查模型，再写结论。

### 6.4 总体判断

思路 **逻辑闭环、工程问题真实、符合汽车/机械工程期刊范式**；按计划做完可达 **扎实三区**，补齐闭环 HIL 与机理/统计后 **有机会二区**。不是“颠覆性理论”题，而是 **HIL 数据 + 纵垂耦合 + 决策执行一致** 的完整工程科学故事——二区够用的关键是验证深度，不是再叠模块。

---

## 7. 中英文摘要（可直接改数字后使用）

### 7.1 中文摘要

针对传统自动驾驶紧急制动（AEB）系统多采用固定减速度或简化解析模型估计制动距离、难以反映真实液压执行特性与制动过程纵垂耦合效应、从而导致触发阈值与可实现制动能力失配的问题，提出一种以硬件在环（HIL）实测制动能力为锚点、面向安全与平顺协同的 AEB 纵垂耦合控制与单阈值触发方法。首先，在含逻辑门限 ABS 与液压执行单元的 HIL 台架上，开展多车速、高/中/低附着工况制动试验，获取真实制动距离与建压延迟，并建立物理机理与高斯过程回归（GPR）残差补偿相结合的等效制动减速度模型，以表征真实制动能力及其不确定性。其次，构建包含纵向运动、俯仰与悬架动态的纵垂耦合模型，阐明轮胎垂向动载荷波动降低附着利用率并延长制动距离的机理；设计滑模滑移率控制器与悬架模型预测控制器（MPC），以前后轮目标滑移率及 MPC 权重为决策变量，以制动距离与乘员冲击为目标，以不劣于 HIL 基线制动距离为安全约束，采用 NSGA-II 求解多工况帕累托解集，并结合膝点法确定标称解、构建按附着条件调度的参数映射表。最后，由标称解对应的等效减速度反算前车静止（CCRs）场景下的 AEB 触发距离，并在 HIL 台架上完成闭环验证。结果表明，所提方法在保证避撞能力不劣于逻辑门限 ABS 基线的前提下，能够缩短或合理收紧触发距离，并有效降低制动过程中的垂向与俯仰冲击，实现安全性与平顺性的协同提升。

**关键词**：自动驾驶紧急制动；硬件在环；高斯过程回归；纵垂耦合；滑模控制；模型预测控制；多目标优化；帕累托前沿

### 7.2 English Abstract

Conventional autonomous emergency braking (AEB) schemes often predict stopping distance with a constant deceleration or oversimplified analytical models, which cannot capture hydraulic actuation dynamics or the longitudinal–vertical coupling during braking and therefore mismatch the trigger threshold with the achievable braking capability. This paper presents an AEB method that anchors the braking-capability model on hardware-in-the-loop (HIL) measurements and co-designs safety and ride comfort through longitudinal–vertical coupled control with a single-threshold trigger. Multi-speed HIL braking tests under high-, medium-, and low-adhesion conditions are first conducted with a rule-based ABS baseline to obtain realistic stopping distances and pressure build-up delay. A physics-based equivalent deceleration model compensated by Gaussian process regression (GPR) residuals is then identified to represent braking capability and its uncertainty. A coupled vehicle model incorporating longitudinal motion, pitch, and suspension dynamics is established to quantify how tire dynamic load fluctuations reduce adhesion utilization and increase stopping distance. Sliding-mode slip-ratio control and suspension model predictive control (MPC) are designed, and the front/rear target slip ratios together with MPC weighting parameters are optimized by NSGA-II with braking distance and occupant shock as objectives and a not-worse-than-HIL baseline constraint. Knee-point solutions form a gain-scheduling map indexed by adhesion condition. The equivalent deceleration of the selected solution is finally used to compute the CCRs (car-to-car rear stationary) AEB trigger distance, and the closed-loop controller is validated on the HIL bench. Results show that, while preserving collision-avoidance capability no worse than the rule-based ABS baseline, the proposed approach can tighten the trigger distance reasonably and reduce vertical/pitch shock, thereby improving safety and ride comfort simultaneously.

**Keywords**: autonomous emergency braking; hardware-in-the-loop; Gaussian process regression; longitudinal–vertical coupling; sliding mode control; model predictive control; multi-objective optimization; Pareto front

---

## 8. 给其他 Agent 的工作约定

1. **不要擅自加回**：分级制动、在线 μ 估计、CCRm/CCRb 台架验证、全套驾驶员模型。除非用户明确要求。  
2. **不要把论文写成 ABS 论文**：ABS/悬架始终服务于 AEB 触发与可实现性。  
3. **先定悬架类型（主动/半主动）再写 MPC**。  
4. **先做模型互认，再谈优于 HIL**。  
5. **优化收益幅度过大时先查模型，再写“显著优于”**。  
6. **贡献表述禁止夸大触发公式本身**；强调 HIL 锚定 + 纵垂耦合 + 能力一致触发。  
7. 若生成代码/仿真：优先保证 Step3 互认与 Step7 消融表可复现。

### 8.1 数据与文件目录约定

```text
data/
  hil_baseline.csv        # Step1 原始试验：v0, mu, run_id, d_brake, tau_hyd, a_peak, ...
  hil_repeat_stats.csv    # 每工况均值/标准差
models/
  gpr_aeff.pkl            # Step2 训练好的 GP（含核超参）
  gpr_metrics.csv         # 与多项式/SVR/NN 的 RMSE、95% 覆盖率对比
sim/
  vehicle_coupled.*       # Step3 纵垂耦合模型
  cross_validation.csv    # Step3 模型互认报告（仿真 vs HIL）
opt/
  pareto_v{v0}_mu{mu}.csv # Step5 各工况前沿（含约束是否激活标记）
  nsga_convergence.csv    # HV 收敛（30 次独立运行）
  sobol_sensitivity.csv   # 变量敏感性
maps/
  gain_schedule.csv       # Step6：v0, mu, lambda_f, lambda_r, Q..., R..., a_eff_star
results/
  ablation.csv            # Step7 四行消融
  mu_error_sensitivity.csv# ±20% mu 误差
```

**关键字段纪律**：`hil_baseline.csv` 中 `d_brake` 必须是**纯制动段**距离（不含延迟段滑行），因为 $a_{\mathrm{eff}}=v_0^2/(2d_{\mathrm{brake}})$ 的定义依赖此点。延迟段距离另由 `tau_hyd` 单独记录。**这两者混淆是本课题最容易出现的量化错误**，会同时污染 GPR 模型和触发阈值。

---

## 9. 待用户确认的事项（阻塞项）

- [ ] 悬架是 **全主动** 还是 **半主动**？  
- [ ] HIL 上 ABS 是 **真实量产 ECU** 还是 **自写逻辑门限**？  
- [ ] 训练/验证车速与附着网格最终数值？  
- [ ] 仿真平台（CarSim/Simulink/其他）与是否具备闭环回灌条件？

确认后即可按 Step1→Step7 顺序推进，无需再改总体逻辑。
