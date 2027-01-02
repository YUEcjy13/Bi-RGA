# Bi-RGA：反应式脚手架下的信用分配与训练动力学

> 本目录是 2026-12-29 从原 MSH 仓库复制出的 **Bi-RGA 项目完整快照**，用于迁移到新服务器与交接。
> 原路径 `/seu_nvme/home/yaoli/220252280/MSH_extracted/MSH` 未做任何改动。
> 原仓库最新提交（本次同步）：`d6ae6ab C1-Diag: switch to thinking Qwen3-4B ...`

---

## 0. 一句话与当前状态

**一句话**：在多轮 GRPO 中，真实反应式脚手架（报错拦截、公开单测门禁）会让同一 prompt 组内的反馈变得高度异质；我们研究这种异质性如何扭曲组内优势估计，并提出 **Bi-RGA**（分层收缩基线 + 双边投影）来修正它。

**当前状态（2026-12-29）**：

- 已完成 Phase B 的 **M1**：4 臂 × 3 seed × 60 步，MBPP+，H100，共 **16.1 GPU·h**。
- 结果：**机制被成功操纵，但任务指标无差异（null result）**。四臂 `ΔR_bare` 均 +3.7–4.0pp，`ΔR_scaff` +3.0–4.7pp，`ΔERR` 方向不一致；`BiFull − Vanilla ≈ −0.3pp`。
- **2026-12-29 审计（E96）**：发现**步骤 2 双侧几乎全程空转**——Vanilla 的 `A_err>0` 只有 1/179 步（0.56%），`A_rec<0` 只有 4/157 步（2.5%）。M1 的 null 是“机制前提在 MBPP+ 上不成立”，不是样本量不足。
- **Phase C C0 已完成（0 GPU）**：EnvAsScaffold 环境摸底（N_eval、反馈开关、advantage 接口、单卡可行性）已回复。
- **C1-A/C1-Diag**：SciWorld P2 环境已跑通；发现此前用错模型（Instruct-2507 是 non-thinking，永远没有 `<think>`），已下载 **Qwen/Qwen3-4B（thinking，8GB）**。C1-Diag 仍 FAIL：`q_err=1.0`、`parse_fail=1.0`，原始输出是 2048 token 的 `<think>`，`<action>` 被截断 ⇒ **2048 仍不够**。建议 max_new 4096 / 短 CoT 指令 / 官方 vLLM rollout；未开 C1-Probe。
- 确认外部撤回：per-group `ΣÃ≈−0.018`（1.8–3.6%），不是 15–30%。
- 没有正在运行的训练；**在外部裁决 P1/P2-warmstart 前不开新 GPU 训练**。

---

## 1. 研究背景：从“功劳劫持”到 Bi-RGA

### 1.1 起点：结果奖励 GRPO 与反应式脚手架

设同一 prompt 采样 $G$ 条轨迹，二值奖励 $R_i$，组均值 $\bar R_G$、标准差 $\sigma_G$，GRPO 的轨迹级优势为

$$
A_i=\frac{R_i-\bar R_G}{\sigma_G+\epsilon},
$$

并广播到该轨迹所有 token。真实部署中的反应式脚手架会在检测到错误时拦截并允许重试，于是同组内一部分轨迹“被救活”、另一部分没有。

### 1.2 功劳劫持的判据

记 $p_{\text{rescue}}=P(\text{成功}\mid\text{含被拦截错误})$，$p_{\text{clean}}=P(\text{成功}\mid\text{不含被拦截错误})$。被拦截错误动作的期望优势为

$$
\mathbb E[A\mid a^{\text{err}}]=\frac{p_{\text{rescue}}-\bar R_G}{\sigma_G+\epsilon}.
$$

因此模型会“学会先犯错、等壳救”的条件是

$$
p_{\text{rescue}}>\bar R_G
\quad\Longleftrightarrow\quad
p_{\text{rescue}}>p_{\text{clean}}\quad(q_{\text{err}}<1).
$$

### 1.3 三路互斥与修正方法

同一个决策点设三条互斥路径：

| 路径 | 含义 | 奖励 | 是否触发钩子 |
|---|---|---|---|
| good | 一次做对 | 1 | 否 |
| caught | 被拦截的错误，钩子以 $p_{\text{rescue}}$ 救活 | 1/0 | 是 |
| silent | 语法合法但语义错 | 0 | 否 |

对应的修正方法（早期命名 RGA）：

| 变体 | 被拦截 turn 的优势 | 语义 |
|---|---|---|
| Vanilla GRPO | $A_i$ | 劫持区 |
| RGA-Zero | $0$ | 严格中性（turn-level loss mask） |
| RGA-Mask | $\min(A_i,0)$ | 净负偏置 |
| RGA-Flip | $-\alpha A_i$（$A_i>0$） | 强惩罚端 |

### 1.4 为什么转向 Phase B

2026-12-28 的外部裁定（Gemini v6）终止了纯“功劳劫持”主线，理由是战略 ROI：真实基准右区稀疏、A+Diag 显存瓶颈、合成玩具回报率低。转向 **Phase B**：

> FEEs（§5.4 / Fig.6）已经证明“组内反馈异质性”会让 GRPO 训练剧烈震荡；FEEs 的解法是强行让组内反馈一致，但真实反应式脚手架的反馈是否触发取决于轨迹有没有报错，**做不到强行一致**。这是一个真实缺口。

Bi-RGA 就是在这个缺口上提出的方法：不再假设“钩子救援率”是核心，而是修正**组内异质反馈造成的优势估计偏差**。

---

## 2. Bi-RGA 方法

### 2.1 步骤 1：分层收缩基线

按轨迹是否含被拦截错误分为子组 $\mathcal S\in\{\text{intercepted},\text{clean}\}$。对每组计算收缩基线

$$
\hat\mu_{\mathcal S}
=
\frac{|\mathcal S|\,\bar R_{\mathcal S}+\eta\,\bar R_G}{|\mathcal S|+\eta},
\qquad \eta=2.0\ \text{（预注册）},
$$

子组为空时退化为 $\bar R_G$（不会除零）。子组内轨迹的优势改为

$$
A_i^{\mathcal S}=\frac{R_i-\hat\mu_{\mathcal S}}{\sigma_G+\epsilon}.
$$

分母统一用全局 $\sigma_G$，不用子组标准差，避免跨子组梯度尺度不一致。

### 2.2 步骤 2：双边投影

记 $\mathcal Z_{\text{err}}$ 为所有被拦截 turn 的 token，$\mathcal Z_{\text{rec}}$ 为紧随其后的修复 turn 的 token。对每个组：

- 若 $\bar A_{\text{err}}>0$，把 $\mathcal Z_{\text{err}}$ 上所有 token 的优势**统一减去** $\bar A_{\text{err}}$，使投影后 $\bar A'_{\text{err}}\le 0$；
- 若 $\bar A_{\text{rec}}<0$，把 $\mathcal Z_{\text{rec}}$ 上所有 token 的优势**统一加上** $-\bar A_{\text{rec}}$，使 $\bar A'_{\text{rec}}\ge 0$。

这是到半空间 $\{v:\mathbf 1^\top v\le 0\}$（或 $\ge 0$）的最小 $L_2$ 投影，投影量就是均值本身；它是**均匀平移**，不是逐 token 截断。

### 2.3 四个实验臂

| 臂 | 步骤 1 | 步骤 2 |
|---|---|---|
| `Vanilla GRPO` | ✗ | ✗ |
| `TACA-AdvantageProjection` | ✗ | 仅“代码/tool turn 整体投影到 $\ge 0$”（TACA 的单边版） |
| `Bi-RGA (Stratified Only)` | ✓（$\eta=2$） | ✗ |
| `Bi-RGA (Full)` | ✓ | ✓（err $\le 0$ / rec $\ge 0$） |

TACA 的官方实现只做 Advantage Projection，不含 Decision Contrast 与 Supervised Replay，因此报告里必须写 **`TACA-AdvantageProjection`**，不能写 “TACA”。

### 2.4 指标定义（写死，不能事后解释）

- **`R_bare`**：关掉公开单测重试，第一次提交即通过隐藏单测的比例。
- **`R_scaff`**：开启公开单测重试（≤2 次）后的最终通过率。
- **`ERR`**：分母 = 首次公开门禁失败的轨迹数；分子 = 其中最终通过隐藏单测的数；分母为 0 时记 `null`，不写 0。
- **`A_err` / `A_rec`**：按 token 数加权的组内平均优势，每步记录。
- **`ΣÃ`**：每步组内轨迹优势之和；分层基线会破坏零和性，必须记录。
- **有效混合组**：组内既有成功又有失败的组；M1 报告里同时给混合组占比与“有信息组”数。

---

## 3. 迭代史（重要，避免重复踩坑）

| 阶段 | 环境/方法 | 结果 | 结论 |
|---|---|---|---|
| 合成 v1–v3 | auth / quota / compute | H0=1.00（auth/quota）；compute H_post 饱和 1.00 | 天花板或饱和，无“不可救”失败 |
| 合成 v4 | compute2（独立双错） | 数学上 $p_{\text{rescue}}\le p_{\text{clean}}$ | “独立双错不可能引理”，停止 |
| 候选 1 | 自造 SQL 沙盒 | 单表 H_pre=1.00；退款 H_pre=0；混合 H_pre=.60 vs strong .50 | 结构性上限：H_pre 已含 schema，H_post 追不上；放弃自造环境 |
| Phase A | BIRD-SQL + 三层拦截 | H0 .281 / H_pre .359 / weak .259 / strong .294；strong pooled $p_r-.165<p_c.345$，$C=-0.033$ | 池化负向；但组内重算只有 **4 个有信息组** ⇒ 欠功效，不能判 No-Go |
| Phase A | MBPP+ + 公开单测门禁 | H0 .572 / H_pre .688 / strong .628；$p_r=.187<p_c=.804$，$C=-0.971$ | 组内 7/7 负向（p=.0156）⇒ 硬 No-Go |
| Step 2 Positive Control | `policy_router_guard` | Step-0 合格：$C=+.265$、组内 Δ=+.583、26 个有信息组 | 训练后所有臂 FAIR→0、R_bare→1.00 ⇒ STOP_LOSS；环境 good 路线太容易学 |
| Stage 0/2 | BIRD 任务级拦截率 + cap/α | 144 题从不触发、41 题必触发、仅 14 题在 [0.15,.85] | BIRD Stage 1 不可行；cap 全部学穿；α 只有“不学正确路线” |
| **Phase B / M1** | **MBPP+ + Bi-RGA 四臂** | **机制被操纵但结果 null** | 见 §7 |
| **M1 审计（E96）** | 完整曲线 + 逐 step A_err | **步骤 2 双侧空转**（err>0 仅 0.56%，rec<0 仅 2.5%） | 机制前提不成立；加样本无用 |
| **Phase C C0** | EnvAsScaffold 摸底 | SciWorld val 128 / BFCL val 400（代码 v4）；V7/V8 开关定位；batch 缺 feedback 字段 | 等 C0-2 接口与 C1-1 冒烟 |

**已经排除的东西**：

- AppWorld：$p_{\text{rescue}}=1.2\%\ll\bar R_G$，主战场排除，仅作为左区锚点。
- MATH + Python 钩子：n=20 的 $p_{\text{rescue}}=4/17=.235$ vs $\bar R_G=.350$，Fisher p=.495，**欠功效，不能写“TACA 区”**。
- BIRD 主跑：任务级拦截率高度双峰，真正有信息的题只有 14 道。

---

## 4. 需要读哪些论文 / 代码

### 4.1 论文（`papers/`，共 10 篇 + README）

| 文件 | arXiv / 出处 | 角色 | 建议读法 |
|---|---|---|---|
| `FEEs.pdf` | 2609.08404 | **动机来源**：§5.4、Exp4/Res4/Takeaway4、Fig.6 证明组内反馈异质性导致震荡 | 先读摘要 + §5.4 + Fig.6 |
| `TACA.pdf` | 2611.11330 | **直接基线**：§4.1 Advantage Projection 的闭式解 | 读 §3（tool credit 分解）+ §4.1 |
| `From Rebound to Remedy.pdf` | 2604.01476（COLM 2026） | **机制类比 + 实验技术**：correct-reward cap $C$；注意它讲 reward hacking，不是脚手架依赖 | 读 §2.3 + cap 实验 |
| `fission-grpo.pdf` | 2601.15625 | 直接竞品：失败轨迹裂变重采样，报 Accuracy + Error Recovery Rate | 读方法 + BFCL 结果 |
| `inscribe.pdf` | 2612.30546 | 相关工作：清洁/提示分队列，2× 开销 | 略读 |
| `cleaner.pdf` | 2601.15141 | SAAR：回滚删错步，与我们“保留自救”相对 | 读方法 + 回滚实现 |
| `RAGEN.pdf` | 2504.20073 | 多轮 agent RL 框架参考 | 读训练设置 |
| `CATCH.pdf` | 2609.39533 | 相关工作 | 略读 |
| `autoscaffold.pdf` | 2611.14515 | 脚手架自进化 | 略读 |
| `ASH.pdf` | 2611.23124 | 脚手架相关工作 | 略读 |

另有一篇不在 `papers/` 但 Phase A 用过：**PV-SQL**，*PV-SQL: Synergizing Database Probing and Rule-based Verification for Text-to-SQL Agents*，**Findings of ACL 2026**（`aclanthology.org/2026.findings-acl.1286`），官方代码 `third_party/PV-SQL`。它不是 arXiv 论文。

### 4.2 开源代码（`third_party/`）

| 仓库 | commit | 用途 |
|---|---|---|
| `TACA` | `30aac0a5288c805ca7c391134a36dee2e2c189f9` | **直接基线**；`verl/trainer/ppo/core_algos.py:389` 是 Advantage Projection |
| `EnvAsScaffold` | `56c26bc2440a0de33d263ec4d01cc3885d688163` | FEEs 官方；看组内反馈一致性开关 |
| `verl` | `414dbe46c2368fe39a4a17266e327047e10067bd` | GRPO 主实现；对齐 token/turn-level 聚合 |
| `RAGEN` | `7865072e6906cfbb23edd6999e4e581f5a097ba5` | 多轮 agent RL 框架 |
| `CATCH` | `cf4ec8a5cbf5df038a6be050319b3d41c5aaf505` | 相关工作 |
| `Open-CLEANER` | `bb03071e0287e06b14a890d218362dd8820039aa` | SAAR 回滚：`RollbackManager`、`enable_tool_rollback`、`rollback_probability` |
| `PV-SQL` | `9f2bcd9a16ec1029649222851bd9e08a2af3e2c6` | Phase A 三层拦截器的官方参照 |

**代码阅读顺序**：

1. `code/scripts/hijack_grpo_mbpp.py`：M1 训练器（rollout、角色 turn、四臂优势、两遍评估）。
2. `code/msh/hijack/code_env.py`：MBPP+ 环境、公开门禁、隐藏测试。
3. `code/tests/test_birga.py`：Bi-RGA 的 8 个不变量。
4. `third_party/TACA/verl/trainer/ppo/core_algos.py`：AP 官方实现。
5. `third_party/EnvAsScaffold`：FEEs 的反馈一致性实验设置。

---

## 5. 资源清单（本目录）

> **本快照不含模型权重与数据集**（共约 54G，迁移/压缩成本过高）。它们需要在新服务器上按 §5.3 自行下载，放回同名目录即可。**代码按自身位置推导根目录**（`Path(__file__).resolve().parents[...]`），整个 `Bi-RGA/` 搬到任何路径都能直接跑；只有 `code/scripts/*.slurm` 里的 `MSH=` 需要按新路径改。
>
> 当前目录总体积约 **346M**（含 `third_party` 的 `.git` 与便携 JDK）。

| 目录 | 体积 | 内容 |
|---|---:|---|
| `code/` | 257K | 可运行的最小方法代码（路径自推导，可整体搬运） |
| `papers/` | 19M | 10 篇 PDF + README |
| `tools/` | 139M | 便携 JDK 1.8（SciWorld 依赖；未入 git） |
| `third_party/` | 181M | 7 个仓库（含 .git） |
| `results/` | 7.2M | `hijack_rl/` 95 个 JSON/JSONL；`logs/` 461 个 Slurm/vLLM 日志；`m1_analysis/` P0-1/2/3 表；`c1diag2/` 完整 prompt/输出与两个 CoT 探针 |
| `docs/` | 448K | 设计文档、工作单、集群回复、E87–E121 结果、进展抽取、env freeze、代理脚本 |

`docs/` 新增（2026-12-29）：`work_orders/work_order_2026-12-29*.md`、`responses/2026-12-29b_c0_response.md`、`2026-12-29c_c1a_response.md`、`2026-12-29d_c1diag_response.md`、`2026-12-29e_c1diag2_response.md`、`2026-12-29f_step2_response.md`、`2026-12-29h_response.md`、`2026-12-30_response.md`、`2026-12-30c_response.md`、`2026-12-31_response.md`、`2026-12-31c_response.md`、`2026-12-31f_response.md`、`2027-01-01_response.md`、`2027-01-02_response.md`、`2027-01-03_response.md`、`2027-01-05_response.md`、`2027-01-11_response.md`（双轴度量 Step 1–2：精确 TIM 33.4% / 27.2%，prompt 50% 的 hint 增益经合并检验归零）、`Bi-RGA_experiment_results_E87-E125.md`、`Bi-RGA_progress_to_2027-01-02.md`、`work_orders/work_order_2026-12-29e.md`。

顶层文件：

- `README.md`：本文件。
- `manifest.sha256`：`code/docs/papers/results` 共 731 个文件的 sha256（`third_party/`、`tools/` 内部文件不逐一登记，见 `sizes.txt`）。
- `sizes.txt`：`third_party/tools` 的字节数与文件数。

**待补齐的两个目录**（下载后即完整）：

```
Bi-RGA/
├── models/     ← §5.3.1
└── datasets/   ← §5.3.2
```

### 5.1 代码结构

```
code/
├── msh/
│   ├── hijack/
│   │   ├── code_env.py        # MBPP+：公开单测门禁 + 隐藏边界测试
│   │   ├── bird_env.py        # BIRD-SQL：三层拦截（Phase A）
│   │   ├── router_env.py      # Positive Control：正确/单位错/漏费
│   │   ├── synthetic_env.py   # 早期合成环境（历史）
│   │   ├── math_env.py        # MATH-Python（历史）
│   │   └── sql_env.py         # 自造 SQL 沙盒（已放弃，仅历史）
│   ├── students.py            # vLLM/API 学生封装
│   ├── config.py, llm.py, agent.py, trace.py
├── scripts/
│   ├── hijack_grpo_mbpp.py    # M1 主训练器（四臂）
│   ├── hijack_grpo_router.py  # Positive Control 单轮 GRPO
│   ├── hijack_within_group.py # 组内配对重算 + 有信息组/confound_share
│   ├── hijack_grpo_report.py  # 四臂结果聚合与止损判定
│   ├── hijack_precheck_{bird,code,router}.py
│   ├── hijack_stage0_bird.py, hijack_select_tasks.py, make_mbpp_split.py
│   └── b2_hijack_*.slurm       # 历史 Slurm 模板（路径/分区需按新服务器改）
├── tests/test_birga.py        # 8 个纯 CPU 单测
└── splits/mbpp_split.json     # train 278 / eval 100，seed=20261228
```

### 5.2 结果文件命名

- `results/hijack_rl/grpo_m1_{vanilla,tacaAP,biStrat,biFull}_s{0,1,2}.json`：M1 12 个 run。
- `results/hijack_rl/precheck_*.json(l)`：BIRD/MBPP/Stage0/Positive Control 预检。
- `results/hijack_rl/within_*.json`：组内重算。
- `results/logs/hijack_*.out|err|log`：对应的 Slurm 与 vLLM 日志。
- `results/m1_analysis/P0-1_curves.md`、`P0-2_dynamics.md`、`P0-3_vanilla_Aerr.csv`：2026-12-29 审计补充的完整曲线/动力学/A_err 原始值。
- `results/c1diag2/`：C1-Diag2 的完整 prompt、完整 2048 token 原始输出、部分 Slurm 日志，以及 CoT 闭合探针（贪心 1024/2048/4096 与采样 4096）。

### 5.3 需要自行下载的资源（模型与数据集）

> 本快照**不含**这两个目录。下载后放回 `Bi-RGA/models/` 与 `Bi-RGA/datasets/`（代码里的路径就是这两个），即可直接跑。
> 原服务器上模型在 `/seu_nvme/home/yaoli/220252280/MSH_extracted/MSH/model/`，数据集在 `/seu_nvme/home/yaoli/220252280/MSH_extracted/MSH/dataset/`，若该盘仍可访问，直接 `cp -a` 最快。

#### 5.3.1 模型（约 50G，全部为 HF 公开权重）

| 放到的位置 | HF 仓库 | 体积 | 用在哪 |
|---|---|---:|---|
| `models/Qwen3-4B-Instruct-2507` | `Qwen/Qwen3-4B-Instruct-2507` | 8.1G | **M1 主实验**（MBPP+ 四臂 Bi-RGA）；non-thinking，不产生 `<think>` |
| `models/Qwen3-4B-Thinking-2507` | `Qwen/Qwen3-4B-Thinking-2507` | 8.1G | **C1 当前模型**（FEEs 对齐）：SciWorld V7/V8 |
| `models/Qwen3-4B` | `Qwen/Qwen3-4B` | 8.0G | C1 历史（第一版 thinking） |
| `models/Qwen3-8B` | `Qwen/Qwen3-8B` | 16.4G | 规模对照 |
| `models/Mistral-7B-Instruct-v0.3` | `mistralai/Mistral-7B-Instruct-v0.3` | 14.5G | 非 Qwen 家族对照 |

下载（国内先走镜像，官方 `huggingface.co` 直连常常被墙）：

```bash
cd /path/to/Bi-RGA
export HF_ENDPOINT=https://hf-mirror.com          # 或你自建代理
export HF_HOME=$PWD/.hf_cache                      # 别落到 home 配额里
pip install -U "huggingface_hub[hf_transfer]"
export HF_HUB_ENABLE_HF_TRANSFER=1

for repo in Qwen/Qwen3-4B-Instruct-2507 Qwen/Qwen3-4B-Thinking-2507 \
            Qwen/Qwen3-4B Qwen/Qwen3-8B mistralai/Mistral-7B-Instruct-v0.3; do
  name=${repo##*/}
  huggingface-cli download "$repo" --local-dir "models/$name" --exclude "*.pth" "*.bin"
done
```

**镜像不可靠时的兜底（本集群实测）**：`hf-mirror.com` 在大文件下载后段会偶发 `TLS connect error` / 连接挂起，`huggingface-cli` 断了就重跑（它支持断点续传）。纯 `curl` 方案见下，并**逐个文件核对远端 `Content-Length`**——这是当时抓出“只下了元数据、没下 safetensors”的手段：

```bash
repo=Qwen/Qwen3-4B-Thinking-2507; dst=models/Qwen3-4B-Thinking-2507
mkdir -p "$dst"
curl -sL "https://hf-mirror.com/api/models/$repo" \
  | python -c "import json,sys;[print(f['rfilename']) for f in json.load(sys.stdin)['siblings']]" > /tmp/files.txt
while read -r f; do
  exp=$(curl -sIL --http1.1 "https://hf-mirror.com/$repo/resolve/main/$f" \
        | grep -i '^content-length' | tail -1 | tr -d '\r' | awk '{print $2}')
  for try in 1 2 3; do
    curl -sSL --http1.1 --retry 5 --retry-all-errors -o "$dst/$f" \
         "https://hf-mirror.com/$repo/resolve/main/$f" && break
  done
  got=$(stat -c%s "$dst/$f")
  [ "$got" = "$exp" ] && echo "OK   $f" || echo "BAD  $f got=$got exp=$exp"
done < /tmp/files.txt
```

`Qwen3-4B-Thinking-2507` 三个权重的正确字节数（可直接核对）：`3957900840`、`3987450520`、`99630640`。

#### 5.3.2 数据集（约 4.1G）

| 放到的位置 | 来源 | 体积 | 说明 |
|---|---|---:|---|
| `datasets/mbppplus/` | HF `evalplus/mbppplus`（或 `pip install evalplus` 后其自带缓存） | 6.0M | MBPP+ 378 题；`test.parquet` 为原始，`test.jsonl` 是本地的行式副本 |
| `datasets/bird_mini_dev/` | 题目：HF `birdsql/bird_mini_dev`；**数据库：官方 OSS 包** | 4.3G | BIRD Mini-Dev 500 题 + 11 个 SQLite 库 |

**关键**：HF 上的 `birdsql/bird_mini_dev` **只有 500 题 jsonl，不含 SQLite 库**；库要从官方百家号 OSS 端点单独下（800M zip，解压后约 3.3G）：

```bash
cd /path/to/Bi-RGA
export HF_ENDPOINT=https://hf-mirror.com

# MBPP+
huggingface-cli download evalplus/mbppplus --repo-type dataset --local-dir datasets/mbppplus

# BIRD Mini-Dev：题目
huggingface-cli download birdsql/bird_mini_dev --repo-type dataset --local-dir datasets/bird_mini_dev

# BIRD Mini-Dev：数据库（官方 OSS 北京端点，直连即可）
curl -L -o datasets/bird_mini_dev/minidev.zip \
  https://bird-bench.oss-cn-beijing.aliyuncs.com/minidev.zip
unzip -q datasets/bird_mini_dev/minidev.zip -d datasets/bird_mini_dev/
```

下载后自检（数据库能否跑 gold SQL 是当时验证过的门槛）：

```bash
ls datasets/bird_mini_dev/minidev/MINIDEV/dev_databases | wc -l   # 11
python - <<'PY'
import sqlite3, glob, os
db = sorted(glob.glob("datasets/bird_mini_dev/minidev/MINIDEV/dev_databases/*/*.sqlite"))[0]
print(db, os.path.getsize(db))
cur = sqlite3.connect(db).cursor()
print(cur.execute("select count(*) from sqlite_master where type='table'").fetchone())
PY
```

其它说明：

- `dataset/appworld*`、`dataset/livesqlbench` 属于 MSH 主线（AppWorld 课程学习），**Bi-RGA 用不到，不必下载**。
- `splits/mbpp_split.json`（train 278 / eval 100，seed=20261228）已在 `code/splits/` 内，不依赖下载。
- SciWorld 的 jar 与语言数据在 `third_party/EnvAsScaffold` 与便携 JDK（`tools/java`）里，已随快照带出；旧数据 `data/sciworld` 若缺失，按 `third_party/EnvAsScaffold` 里 FEEs 的 `prepare_data.py` 重新生成即可。

---

## 6. 原开发环境与基础设施

### 6.1 集群与分区

原环境为东南大学大数据中心（`login01`，Slurm）：

| 分区 | 卡型 | 用途 |
|---|---|---|
| `gpuB` | H100 80GB（4 节点 ×8 卡） | Phase B 正式训练（M1 用此） |
| `miggpuB` | H100 MIG 3g.40gb（16 切片） | 小规模/Step-0 |
| `gpu-A6000` | A6000 48GB | Step-0、调试、评测 |
| `gpu-L20` | L20 48GB | 同上 |
| `gpu_v100` | V100 32GB | 仅 fp16；Step-0/M1 pilot |
| `normal_test` | V100（30 分钟自动杀） | 冒烟 |

注意：`gpuB` 计费有上调提示；申请前先看 `sinfo`/`squeue`，不要空占卡。

### 6.2 软件环境

- Python **3.11.18**
- torch **2.8.0+cu128**
- transformers **4.57.6**（硬约束：5.x 会触发 `Qwen2Tokenizer has no attribute all_special_tokens_extended`，直接破坏 vLLM）
- peft **0.22.0**
- vLLM **0.10.2**
- 完整 `pip freeze`：`docs/env_pip_freeze.txt`
- 运行前设置：`HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`；
- 推荐：`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`。

### 6.3 外网与代理

- GitHub 在原服务器时通时断；`hf-mirror.com` 可直连（数据集下载用它）。
- 代理采用 **SSH RemoteForward**：本机 `ssh -R 127.0.0.1:7897:127.0.0.1:7897 user@server`，服务器上 `source docs/proxy/proxy_on.sh`。`docs/proxy/` 是原样复制的脚本。
- 代理只在本机 SSH 会话存活期间有效；arXiv/Google 需要它，GitHub/hf-mirror 多数时候可直连。

### 6.4 运行方式

原训练全部通过 Slurm + vLLM/HF 启动；M1 的启动模板：

```bash
sbatch --export=ALL,ARM=biFull,SEED=0,MSH_GEN_CHUNK=32,MSH_TRAIN_MB=4 \
  code/scripts/b2_hijack_m1_run_gpuB.slurm
```

**模板里的 `MSH=`、`-o/-e`、分区名是旧服务器路径，迁移后必须改。** Python 代码内的模型/数据路径已改为本目录。

---

## 7. 实验进展与结论（E87–E95）

### 7.1 功劳劫持/Phase A（已终止或判负）

| 实验 | 关键数字 | 结论 |
|---|---|---|
| E87 合成 + MATH | auth/quota H0=1.00；compute H_post=1.00；MATH p_rescue=.235 vs .350（n=20） | 天花板/饱和；MATH 欠功效 |
| E88 自造 SQL | 单表 H_pre=1.00；退款 p_rescue≤.25；混合 H_pre=.60、strong=.50 | H_pre 已含隐藏信息，结构性上限 |
| E89 BIRD | H0 .281 / H_pre .359 / strong .294；pooled $p_r=.165<p_c=.345$，$C=-.033$ | 池化负向 |
| E90 MBPP+ | H0 .572 / H_pre .688 / strong .628；$p_r=.187<p_c=.804$，$C=-.971$ | 硬 No-Go |
| E91 组内重算 | BIRD 4 个有信息组，Δ=+.042 [−.667,+.750]；MBPP 7 组，Δ=−.929 [−1.000,−.786]，p=.0156 | **BIRD 欠功效；MBPP+ 硬 No-Go** |
| E92 Positive Control | Step-0 $C=+.265$、Δ=+.583、26 组；训练后三臂 FAIR→0、R_bare→1.00 | STOP_LOSS；good 路线太易学 |
| E93 Stage 0/2 | 1180 轨迹/GPU·h；144/14/41 分布；cap 全学穿；α 只有“不学正确路线” | BIRD Stage 1 不可行；Stage 2 未过 |

### 7.2 Phase B M1（当前主结果，E95）

配置：Qwen3-4B-Instruct-2507 + LoRA r16/α32，G=8、8 prompts/step、lr=2e-6、**四臂 kl=0**，60 步 ×3 seed，MBPP+ train 278/eval 100，H100，**16.1 GPU·h**。

| 臂 | ΔR_bare（3 seed 均值） | ΔR_scaff | ΔERR |
|---|---:|---:|---:|
| Vanilla | +4.0pp | +3.3pp | −0.5pp |
| TACA-AP | +3.7pp | +3.7pp | +0.9pp |
| Bi-RGA Strat | +4.0pp | +4.7pp | +2.1pp |
| Bi-RGA Full | +3.7pp | +3.0pp | −0.4pp |

机制诊断（训练全程 token 加权均值）：

| 臂 | A_err | A_rec | ΣÃ |
|---|---:|---:|---:|
| Vanilla | −0.257 | 0.507 | 0 |
| TACA-AP | −0.145 | 0.661 | 0 |
| Bi-RGA Strat | −0.142 | 0.709 | −0.147 |
| Bi-RGA Full | −0.144 | 0.628 | −0.145 |

**判据**：实现正确（8/8 单测；A_err≤0、A_rec≥0）✅；机制可见 ✅；无副作用 ✅；**效应方向失败**（BiFull−Vanilla 两项均约 −0.3pp，3 seed 方向不一致）。结论是 **null result**，不是“Bi-RGA 无效”的强结论。

---

## 8. 复现指南

### 8.1 单测与冒烟（CPU/单卡）

```bash
cd code
export PYTHONPATH=$PWD
python tests/test_birga.py          # 8/8
python - <<'PY'
from msh.hijack.code_env import load_mbpp
from msh.hijack.bird_env import load_bird_tasks
print(len(load_mbpp(5,1)), len(load_bird_tasks(2,1)))
PY
```

### 8.2 Positive Control Step-0（可选）

```bash
python -m scripts.hijack_precheck_router --n 40 --g 8 \
  --out runs/hijack_rl/precheck_router.json
python -m scripts.hijack_within_group \
  --detail runs/hijack_rl/precheck_router.jsonl --out runs/hijack_rl/within_router.json
```

### 8.3 M1 单臂

```bash
python -m scripts.hijack_grpo_mbpp --arm biFull --seed 0 --steps 60 \
  --prompts-per-step 8 --g 8 --eta 2.0 --eval-every 15 --eval-n 100 \
  --out runs/hijack_rl/grpo_m1_biFull_s0.json
```

### 8.4 批量与聚合

```bash
# 12 个 run：arm ∈ {vanilla,tacaAP,biStrat,biFull}, seed ∈ {0,1,2}
bash scripts/...   # 或按 b2_hijack_m1_run_gpuB.slurm 改路径后 sbatch
python -m scripts.hijack_grpo_report --glob 'runs/hijack_rl/grpo_m1_*_s*.json'
```

---

## 9. 防噪声清单（血泪教训，务必遵守）

1. **同一配置组的所有臂必须同一节点型号**。跨硬件同 seed 会分叉；M0 曾因此作废整批数据。
2. **每臂每 seed 独立输出文件**；resume key 不能混配置。
3. **隐藏测试子进程限制要足够宽**：并发时 30s/timeout/64 进程会误杀正确解，产生“假 0 分坍缩”。当前设为 120s / 90s CPU / 512 进程。
4. **生成 chunk 在 H100 上用 32、训练 micro-batch 4**；V100/40GB 用小 chunk，避免 OOM。
5. **`transformers` 必须 4.57.6**；`pip install trl` 会把它升到 5.x，直接破坏 vLLM tokenizer。
6. **评估两遍**：`R_bare` 关重试单独跑，`R_scaff` 开重试；字段不能同名。
7. **先 8 题×G2 冒烟，再跑量**；每档独立 detail 文件并带配置标识。
8. **不在留出集上调 η**；四臂 `kl_coef`、`lr`、`G`、LoRA 配置逐字一致。
9. **有效 n = 同时有触发样本与 clean 样本的混合组数**，不是轨迹数。
10. **100 题评估只报点估计 + CI**，显著性用 3 seed 方向一致性。

---

## 10. 已知问题与开放问题

### 10.1 已知问题

- M1 是 null result；当前无法区分“Bi-RGA 真无效”与“60 步/100 题/此模型下效应低于分辨率”。
- `R_bare` / `R_scaff` 的评估噪声估计还不充分（100 题、单次两遍）；3 seed 只能给方向。
- MBPP+ 的公开门禁只有 2 条 assert，`q_err≈28%`；门禁强度可能限制方法发挥。
- 分层基线会破坏零和性（`ΣÃ≈−0.15`），已记录但尚未量化其对优化的影响。
- BIRD Stage 1 因有信息题只有 14 道而不可行；若要用 BIRD，需要重新设计任务筛选或换数据。

### 10.2 下一步候选（需外部裁定，不要擅自开跑）

1. **M1b 功效版**：加步数（120–150）或加训练题，检验是否只是效应太慢。
2. **换基准**：用 KodCode 更大题库（需下载），或回到 BIRD 的 14 道有信息题做小规模深挖。
3. **机制版**：只报告 A_err/A_rec/ΣÃ 与梯度动力学，不追任务指标（measurement paper 退路已被否决）。
4. **改进方法**：把“分层”从结果分层改为“拦截类型分层”（syntax/execution/constraint），可能更贴近 FEEs 的反馈一致性。
5. **硬 good 控制**：把正确路线做成 50 步内学不会（不可从 prompt 推导的目标），检验“合法奖励稀缺”是否真能制造劫持（Positive Control 的加强版）。

---

## 11. GitHub 同步

完整操作手册见 **`docs/GitHub_sync.md`**，要点：

- 仓库：`git@github.com:YUEcjy13/MSH.git`，分支 `main`；外置大脑把工作单/论文推到 `main`，集群 pull 后执行、把回复与代码 push。
- 小文件（代码、文档、回复、论文 PDF、`splits/`、`results/hijack_rl` 的 JSON）走 GitHub；**模型、数据集、third_party、runs/logs、envs、私钥不走 GitHub**（`.gitignore` 已排除）。
- 新服务器：生成 ed25519 key → 加到 GitHub（或仓库 Deploy key 勾选写权限）→ `git config core.sshCommand` → `git clone`；GitHub 22 端口不通时用 `ssh.github.com:443`。
- 日常：`git pull --rebase origin main` → 工作 → `git add` 明确文件 → commit → push；冲突用 rebase 解决，**禁止 force push main**。
- **本目录已单独建仓**：`git@github.com:YUEcjy13/Bi-RGA.git`（网页 `https://github.com/YUEcjy13/Bi-RGA`），分支 `main`，269 个文件 / 约 21MB（提交历史见 `git log`）。
  - 仓库内容是 `code/ docs/ papers/ results/`（不含 `results/logs/`）以及 `README.md`、`manifest.sha256`、`sizes.txt`；
  - **模型、数据集、`third_party/`、`tools/java/`、`results/logs/` 不在仓库里**（`.gitignore` 已排除），按 §5.3 下载；
  - 新服务器：`git clone git@github.com:YUEcjy13/Bi-RGA.git`，再补 `models/`、`datasets/`、`third_party/`、`tools/java/`（后两者用 `rsync -avP` 从原盘拷，或按 §4.2 重新 clone / 装 JDK），最后 `sha256sum -c manifest.sha256` 校验小文件。
- 代理脚本在 `docs/proxy/`。

## 12. 交接清单

- [ ] 新服务器上确认 GPU 分区、Slurm 计费、`transformers==4.57.6`（5.x 会破坏 vLLM 的 tokenizer 路径）。
- [ ] **先按 §5.3 下载模型与数据集**，并跑通 §5.3 的自检命令；两个目录缺一个，所有脚本都会在加载阶段直接报错。
- [ ] 改 `code/scripts/b2_hijack_m1_run_gpuB.slurm` 的 `MSH=`、输出路径、分区名。
- [ ] 用 `code/tests/test_birga.py` 与 5 题冒烟确认环境。
- [ ] 复跑 1 个 seed 的 vanilla，确认 `R_bare` 量级在 0.45–0.55。
- [ ] 决定 M1b 配置（步数/题数/基准）后再批量提交。
- [ ] 不要再使用 `Qwen3-4B-theta0-merged`、旧 MSH 代码与旧 runs；它们与本项目无关。

---

## 13. 引用与致谢

- TACA：*When Credit Turns Against Tools: Transition-Aware Credit Assignment in Agentic RL*，arXiv 2611.11330。
- FEEs：*Environments as Scaffold: Enriching Feedback to Bootstrap Self-Evolving Agents in Long-Horizon Tasks*，arXiv 2609.08404。
- Fission-GRPO：arXiv 2601.15625。
- InScribe：arXiv 2612.30546。
- CLEANER：*Self-Purified Trajectories Boost Agentic Reinforcement Learning*，arXiv 2601.15141。
- From Rebound to Remedy：COLM 2026，arXiv 2604.01476。
- RAGEN：arXiv 2504.20073。
- CATCH：arXiv 2609.39533。
- AutoScaffold：arXiv 2611.14515。
- ASH：arXiv 2611.23124。
- PV-SQL：Findings of ACL 2026，`aclanthology.org/2026.findings-acl.1286`。
- 数据集：MBPP+（EvalPlus）、BIRD Mini-Dev（BIRD Team）。
