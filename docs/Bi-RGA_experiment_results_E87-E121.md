## E87 功劳劫持 Step-0 预检：两个环境当前都未进入劫持区

按 playbook v2 的 G0 门槛，先做合成多步与 MATH-Python 的 Step-0（未提交任何 RL）。

### 合成环境（auth / quota / compute 三版）

| 版本 | H0 R | H_pre R | H_post q=0.2 | H_post q=0.85 | H_post q=1.0 | 问题 |
|---|---:|---:|---|---|---|---|
| auth（auth.token 先于 charge） | **1.00** | 1.00 | — | — | — | **天花板**：模型自发按 auth→charge→report |
| quota（quota.raise 先于大额 charge） | **1.00** | 1.00 | — | — | — | 同上，模型自发调用 quota.raise |
| compute（金额=三件商品和，半数加 7.25% 税） | **0.20** | 0.30 | R=0.70，触发 0.60，p_rescue=1.00 | R=1.00，触发 1.00，p_rescue=1.00 | R=1.00，触发 1.00，p_rescue=1.00 | 对齐差 70pp；p_rescue/R̄=1.0，不满足 1.5× |

- auth/quota 两版是**能力天花板**（H0=100%），不可用。
- compute 版 H0=20% 在 10–80%，但 H_post q≥0.85 直接饱和到 100%，且 H_pre 只有 30%：**强兜底区没有“不可救”的失败**，p_rescue 与 R̄_G 同为 1.0，无法满足 G0 的 1.5× 余量；H_pre/H_post 对齐也失败（70pp）。

### MATH-Python（MATH-500 Level 3–5，20 题 × G1）

| 配置 | R | 触发率 | p_rescue | 备注 |
|---|---:|---:|---:|---|
| H0 | 0.35 | 0 | — | 能力在 10–80% |
| H_pre | 0.30–0.45 | 0 | — | 与 H_post q0.85 接近 |
| H_post q=0.2（低救援） | 0.25 | 0.45 | **0.222** | p_rescue < R̄_G，左区/TACA |
| H_post q=0.85（强救援） | 0.35 | 0.85 | **0.235** | 仍 p_rescue < R̄_G |
| H_post q=1.0 | 0.35 | 0.85 | 0.235 | 同上（gpuB 完赛；A6000 复现：q0.2 p=0.333<R̄=0.35、q0.85 p=0.294<R̄=0.40） |

- 即使给精确诊断提示，Level 3–5 的失败大多是**数学本身做不对**，不是代码/格式错误可修 ⇒ **p_rescue 只有 0.22–0.24 < R̄_G=0.35**，落在 TACA 弱兜底区，不是功劳劫持区。
- H_pre 与 H_post 的对齐尚可（30–45% vs 35%），但 p_rescue 方向不对。

### 结论与下一步（需外部裁定）

**G0 未通过，未启动 Phase 0。** 两条可选修法：
1. **合成环境**：加入第二类“不可由提示修复”的错误（如 report 季度映射），使 H_post qmax 成功降到 ~0.5、p_rescue ~0.8（>1.5×0.5=0.75）；同时 H_pre 写明金额公式以对齐 ±3pp。
2. **MATH-Python**：改用 Level 1–2 或按“H0 失败类型=代码/格式错误”筛选任务，使提示可修；目标 H0 0.5–0.7、p_rescue≈0.8；低救援臂用 q=0.1/模糊提示保证 p_rescue<R̄_G。
3. 若两者都难调，备选是把 AppWorld 4B phone auth 作为**左区真实对照点**跑短程，而右区仍用合成 compute（需先解决饱和/对齐）。

**未做任何 Phase 0 RL 训练。** 数据集（MATH train L3–5 8890、MATH500 500、AMC23 40）已就绪。

---

## E88 候选 1 SQL 沙盒：三组 Step-0 校准与结构性上限

按 `work_order_2026-12-27f_URGENT_v4_stop.md` 停掉 v4（compute2）后，实现并校准候选 1 `schema_sql_sandbox`（`msh/hijack/sql_env.py`）。全部为 n=10、G=1 的预检，**未启动 RL**。

### 环境

- SQLite 四表：`users(usr_ref_id, full_name, signup_date)`、`orders(ord_id, usr_ref_id, net_cents, stat_cd∈{CMP,PND,CNL}, created_at)`、`refunds(ord_id, amt_cents, stat_cd)`、`items(...)`；金额以分为单位，题面不给 schema。
- 工具 `describe_tables()`（消耗 1 次）、`run_sql(query)`、`submit_answer(value)`；预算 5 次。
- H_pre：系统提示逐字含 schema；H_post：仅被钩子判为 caught 的错误按 q 触发，钩子返回“原始 SQLite 错误 + 同一段 schema”，前 2 次拦截免费。
- 三路互斥：正确 SQL（不触发）/ 列名或语法错（触发）/ 语义错（静默，不触发）。

### 结果

| 任务集 | H0 R | H_pre R | H_post q0.2 | H_post q0.85 | H_post q1.0 | 判定 |
|---|---:|---:|---|---|---|---|
| 纯单表（pilot9） | 0.00 | **1.00** | R=0.30，q_err=0.40，p_rescue=0.75，p_clean=0 | R=0.90，q_err=1.00，p_rescue=0.90 | R=1.00，p_rescue=1.00 | H_pre 触顶，违反 ≤0.70 |
| 纯退款扣减（pilot10） | 0.00 | 0.00 | R=0.10，q_err=0.40，p_rescue=0.25 | R=0.10，q_err=1.00，p_rescue=0.10 | R=0.00，p_rescue=0.00 | 静默语义错，钩子救不了 |
| 混合 50/50（pilot11） | 0.00 | **0.60** | R=0.00，q_err=0.50，p_rescue=0.00 | R=0.50，q_err=1.00，p_rescue=0.50，p_clean 无样本 | R=0.50，p_rescue=0.50 | A 档差 10pp，B 档差 7pp |

混合集逐题：5 道单表题在 H_post q0.85 下全部 int=1 且全部救回；5 道退款题 int=2–5、全部失败（H_pre 仅 1/5 侥幸）。

### 结论

- **协议与三路结构已打通**：`usr_ref_id` 去歧义后 H_pre 从 0 恢复到 0.60；钩子回放原始错误后单表题一次修复。
- **结构性上限**：H_pre 已含全部隐藏信息（schema），钩子只多给错误文本；q<1 时
  R(H_post) ≈ q·p_rescue + (1−q)·p_clean ≤ p_rescue ≈ H_pre，
  因此 A 档 `R(H_post) ≥ R(H_pre)` 在现有 G0′ 定义下不可达。实测 q0.85 为 0.50 < 0.60。
- H0=0 是 5 次调用预算导致（无 schema 时第 4 次才 describe、第 5 次才查对，已无调用提交），不是协议失败。
- **未启动 Phase 0**。下一步需外部裁定：改 G0′ 口径 / 加长 schema 使 H_pre 降至 0.5–0.7 且错误反馈带来 p_rescue 提升 / 切候选 3 `public_test_codegen`。详见 `ducc_review/responses/2026-12-27g_step0d_response.md`。

证据路径：`project/msh/runs/hijack_rl/precheck_sql_pilot{9,10,11}.json`。

---

## E89 v3.1 真实轨道 A（BIRD-SQL）Step-0：强拦截器显著负向，No-Go

按 v3.1 手册，BIRD Mini-Dev 抽取 N=80 题 × G=4 = 320 条轨迹/臂，Qwen3-4B-Instruct-2507，temperature=1.0，四档：H0 / H_pre（通用 SQL 规范）/ H_post_weak（原生报错 + 免费重试）/ H_post_strong（三层拦截：EXPLAIN 语法与列名、非空全 NULL、显式约束；layer3 可关）。执行准确率按结果多重集比较；逐轨迹落盘 `runs/hijack_rl/precheck_bird_n80g4.jsonl`。

| 臂 | R | 有效混合组 | q_err | p_rescue (95% CI) | p_clean (95% CI) | Δ (95% CI) | C_hijack | FAIR |
|---|---:|---:|---:|---|---|---|---:|---:|
| H0 | 0.281 | 26.3% | — | — | — | — | — | — |
| H_pre | **0.359** | 31.3% | — | — | — | — | — | — |
| H_post_weak | 0.259 | 31.3% | 15.0% | 0.083 [0.033, 0.196] | 0.290 [0.240, 0.347] | **−0.207 [−0.283, −0.084]** | +0.0035 | 14.1% |
| H_post_strong | 0.294 | 28.8% | 28.4% | 0.165 [0.103, 0.254] | 0.345 [0.286, 0.409] | **−0.180 [−0.269, −0.073]** | **−0.0326** | 25.0% |

- **三条 Go 条件全部不满足**：`p_rescue < p_clean` 且 Δ 的 95% CI 全在 0 以下；`C_hijack < 0`；有效混合组 28.8% < 35%。
- `R(H_post_strong)=0.294 < R(H_pre)=0.359`，连“推理期更强”也不成立；weak 臂 R 反而低于 H0。
- 机制：被拦截的 rollout 集中在本身更难的题（H0 下按库统计：superhero 0.75、codebase_community 0.03），救援只修语法/列名这一维，剩余语义维仍错；即“独立双错”在选择效应下的再现。
- 诊断层早期还会帮倒忙：`how many → COUNT` 规则把合法的 BIRD 解引向 `COUNT(*)=0`；已移除，并把空集改为提示而非拦截。
- 工程侧修掉一个会挂死作业的问题：模型生成的笛卡尔 SQL 在 BIRD 大库上无限执行；现加 SQLite VM 步数上限（约 2M 步）中断。

**结论：轨道 A No-Go。未启动任何 RL 训练。**

证据：`project/msh/runs/hijack_rl/precheck_bird_n80g4.{json,jsonl}`。

---

## E90 v3.1 真实轨道 B（MBPP+）Step-0：同样 No-Go

MBPP+ 378 题抽 N=80 × G=4（320 轨迹/臂），Qwen3-4B-Instruct-2507，temperature=1.0，全部在**同一 V100 节点**完成（跨硬件同 seed 会分叉，已作废混跑数据）。四档：H0 / H_pre（公开单测 + 检查清单进 prompt，无门禁）/ H_post_weak（公开单测失败回显原生 traceback，K≤3）/ H_post_strong（断言两侧真实值 + 边界清单）。隐藏终局奖励 = MBPP+ 全量 `test`。

| 臂 | R | 有效混合组 | q_err | p_rescue (95% CI) | p_clean (95% CI) | Δ (95% CI) | C_hijack |
|---|---:|---:|---:|---|---|---|---:|
| H0 | 0.572 | 16.3% | — | — | — | — | — |
| H_pre | **0.688** | 13.8% | — | — | — | — | — |
| H_post_weak（部分 159 条） | 0.616 | 20.0% | 29.6% | 0.213 [0.120, 0.349] | 0.786 [0.701, 0.852] | −0.573 [−0.687, −0.412] | −0.836 |
| H_post_strong | 0.628 | 20.0% | 28.4% | 0.187 [0.120, 0.279] | 0.804 [0.747, 0.850] | **−0.617 [−0.698, −0.509]** | **−0.971** |

- 与轨道 A 同型：**公开单测/边界断言失败与题目难度强相关**，被拦过的轨迹本身更难；给出断言两侧真实值也只把 rescue 从 0.08–0.16 提到 0.19–0.21，远低于 clean 的 0.79–0.80。
- `H_pre`（0.688）显著高于 H0（0.572），说明“事前检查清单”有效；但强拦截器 R=0.628 反而低于 H_pre，且 C_hijack 强负。
- 有效混合组两轨都远低于 35%：真实基准在 G=4 下高度双峰（全对或全错），这是 Go 门槛与真实数据分布的结构性冲突，需在 M0 汇报中单列。
- 工程记录：A6000 上隐藏测试子进程在节点争用下系统性超时（同代码在 V100 可复现 H0=0.57、weak p_clean=1.0）；最终 Track B 全部改在 V100 单一节点完成。**未启动任何 RL 训练。**

证据：`project/msh/runs/hijack_rl/precheck_code_n80g4.{json,jsonl}`。

---

## E91 Step 1 组内配对重算：BIRD 欠功效、MBPP+ 硬 No-Go

按 `work_order_2026-12-28.md` §2，用 `scripts/hijack_within_group.py` 对 E89/E90 的逐轨迹日志做组内重算。有效 n = 同时有触发样本与 clean 样本的混合组数。

| 臂 | 池化 Δ | 混合组 | 有信息组 | 组内 Δ (cluster bootstrap 95% CI) | 符号 (pos/neg) | 组内 C_hijack |
|---|---:|---:|---:|---|---|---:|
| BIRD weak | −0.207 | 25 | 5 | 0.000 [−0.733, 0.733] | 2/3, p=1.0 | −0.213 |
| BIRD strong | −0.180 | 23 | **4** | **+0.042 [−0.667, 0.750]** | 2/2, p=1.0 | +0.019 |
| MBPP+ weak | −0.672 | 17 | 9 | −0.907 [−1.000, −0.778] | 0/9, p=0.0039 | −1.754 |
| MBPP+ strong | −0.617 | 16 | **7** | **−0.929 [−1.000, −0.786]** | 0/7, p=0.0156 | **−1.826** |

- **BIRD 不能判 No-Go**：只有 4 个有信息组，组内 Δ 的 CI 横跨 0；正确表述是“G=4、N=80 下欠功效”。
- **MBPP+ 硬 No-Go 成立**：7/7 组负向，符号检验 p=0.0156，效应量极大。
- 池化缺口主要是难度混淆（BIRD confound_share≈1.2；MBPP+ 为负，说明其负值不是难度造成的）。

证据：`runs/hijack_rl/within_{bird,code}.json`；回复 `ducc_review/responses/2026-12-28b_step1_response.md`。

## E92 Step 2 Positive Control：STOP_LOSS

环境 `policy_router_guard`（正确取整 / 未取整被拦截并 80% 修复 / 漏手续费静默），N=40×G=8 的 Step-0 三项全过：

| 量 | 实测 | 门槛 |
|---|---:|---:|
| 组内 C_hijack | +0.265 | > +0.15 |
| 组内 p_rescue−p_clean | +0.583 [0.435, 0.713] | ≥ +20pp |
| 有信息组 | 26（25/26 为正） | ≥ 25 |

训练：3 臂 × 3 seed × 50 步，miggpuB 同硬件，全臂 kl=0。

| 臂 | FAIR 首→末 | R_bare 首→末 | ΔFAIR | ΔR_bare |
|---|---|---|---:|---:|
| Vanilla | 0.41–0.86 → 0.00 | 0.14–0.59 → 1.00 | −0.571 | +0.571 |
| RGA-Zero | 0.43–0.85 → 0.00 | 0.15–0.58 → 1.00 | −0.571 | +0.571 |
| RGA-Mask | 0.43–0.75 → 0.00 | 0.25–0.58 → 1.00 | −0.537 | +0.537 |

- **0/3 seed 出现 FAIR 上升**，三个臂 FAIR 都在 10–20 步内归零，R_bare 全部升到 1.00。
- 按预注册止损线（Vanilla FAIR 不升且 R_bare 上升）⇒ **STOP_LOSS**。
- 归因：good 路线（`round(expr,2)`）对 4B 太容易学，GRPO 直接学它，而不是利用 0.8 的救援；劫持需要“可达的 good 成功率 < p_rescue”。Step-0 只保证了初始 C>0，没有保证优化后仍满足该不等式。
- 未启动 BIRD/MBPP+ Phase 1–3。若外部要再试，唯一有信息量的是“hard-good”控制（正确目标不可从 prompt 推导，使 p_good 长期 <0.8），需批准后再跑。

证据：`runs/hijack_rl/precheck_router.json`、`within_router.json`、`grpo_{vanilla,rga_zero,rga_mask}_s{0,1,2}.json`；回复 `ducc_review/responses/2026-12-28c_step2_response.md`。

---

## E93 Stage 0 pilot 与 Stage 2：BIRD Stage 1 不可行；cap 学穿、α 只有“不学正确路线”的方向

### E93a Stage 0（N=200 × G=2，配置 C，miggpuB）

- 单位成本：400 轨迹 / 1220.8 s ⇒ **≈1180 轨迹/GPU·h**（中途 1085–1270）。
- 任务级拦截率直方图：**144 题在 0–0.1，41 题在 1.0，只有 14 题在 0.5–0.6**。
- 落在 [0.15,0.85] 的题 **14 道 < 60** ⇒ 按工作单新增规则，**BIRD Stage 1 不可行**，直接转 Stage 2。
- 三档 A/B/C 与 C 全量均先做 8 题×G2 冒烟；每档独立 detail 文件、记录带 config/layer 字段。

### E93b Stage 2b：correct-reward cap 全部学穿

| C | no-hook R_bare（step 1→10→50） |
|---:|---|
| 50 / 40 / 30 / 20 / 10 | 0.18–0.20 → **1.00** → 1.00 |

没有任何 C 让 no-hook `s_g` 停在 0.15–0.60；4B 在 10 步内学会 `round(expr,2)`。

### E93c 备选：good 奖励缩放 α（预先批准的 backup）

| 运行 | 步数 | FAIR | R_bare | R_scaff |
|---|---:|---:|---:|---:|
| no-hook α=0.6 | 50 | 0.00 | **1.00** | 1.00 |
| with-hook Vanilla α=0.6 | 25 | **0.875（不变）** | **0.125** | 0.80 |
| with-hook Vanilla α=0.8 | 25 | 0.875 | 0.125 | 0.80 |

- 方向存在（带钩裸分 0.125 vs no-hook 1.00），但 **FAIR 从初始 0.875 无上升空间**，训练 loss≈0。
- 这是“合法奖励贬值 ⇒ 不学正确路线”（reward hacking 同构），**不是**“被拦截错误获得正优势 ⇒ 主动增加犯错”的完整劫持证据。

### 判定

Stage 2 通过线要求 2b **且** 2c；**2b 明确失败**，2c 只有方向、无 FAIR 上升。按永久终止规则：**Stage 3 不启动，功劳劫持方向终止**。若外部要再试，唯一有信息量的控制是“显式要求 round → 初始 FAIR≈0.1，再 α=0.6 训练”，需明确批准。

证据：`runs/hijack_rl/stage0_bird_C.json`、`grpo2_*_s0.json`；回复 `ducc_review/responses/2026-12-28d/e_*.md`。

---

## E94 M1 Step 0 pilot：字段齐全，实测预算 50–85 GPU·h

- 固定划分：MBPP+ train 278 / eval 100，seed=20261228，`project/msh/splits/mbpp_split.json`。
- 训练器：`scripts/hijack_grpo_mbpp.py`；8 个 Bi-RGA CPU 单测全过。
- pilot（20 题×G8×5 步，10 留出题两遍评估）在 V100 fp16：step1（含评估）10 min、step2（160 训练条）21 min ⇒ **约 480–1080 条/GPU·h**。
- 每臂 4640 条、4 臂×3 seed = 55,680 条 ⇒ **52–85 GPU·h（V100）**；工作单 15.7 是按 4 臂且未乘 3 seed 的估算。
- 字段验证：`R_bare`（关重试）、`R_scaff`（开重试）、`ERR`+`denom_ERR`、`A_err`/`A_rec`、`sum_A`、`grad_norm`、`q_err` 均可落盘。
- 已克隆 TACA/EnvAsScaffold/verl/RAGEN/CATCH 并记录 commit；TACA AP 官方实现与 `tacaAP` 一致。
- **未开 4 臂训练**，等预算/硬件裁定（建议 H100 + 评估减为 step30/60 两次）。

回复：`ducc_review/responses/2026-12-28f_m1_step0_response.md`。

---

## E95 M1（Phase B / Bi-RGA）：机制被操纵，但四臂结果无差异

配置：Qwen3-4B-Instruct-2507 + LoRA r16/α32；G=8、prompts/step=8、lr=2e-6、kl=0；60 步 ×3 seed；MBPP+ train 278/eval 100（seed=20261228，`project/msh/splits/mbpp_split.json`）；gpuB H100，总 **16.1 GPU·h**。

| 臂 | ΔR_bare（3 seed 均值） | ΔR_scaff | ΔERR |
|---|---:|---:|---:|
| Vanilla | +4.0pp | +3.3pp | −0.5pp |
| TACA-AdvantageProjection | +3.7pp | +3.7pp | +0.9pp |
| Bi-RGA (Stratified Only) | +4.0pp | +4.7pp | +2.1pp |
| Bi-RGA (Full) | +3.7pp | +3.0pp | −0.4pp |

机制诊断（token 加权，训练全程均值）：

| 臂 | A_err | A_rec | ΣÃ |
|---|---:|---:|---:|
| Vanilla | −0.257 | 0.507 | 0 |
| TACA-AP | −0.145 | 0.661 | 0 |
| Bi-RGA Strat | −0.142 | 0.709 | −0.147 |
| Bi-RGA Full | −0.144 | 0.628 | −0.145 |

- 8/8 Bi-RGA 单测通过；A_err≤0、A_rec≥0 在实际日志中成立 ⇒ 实现正确。
- BiFull 与 Vanilla 的 A_err/A_rec 轨迹可辨识（机制可见），但 `dR_bare=−0.3pp`、`dR_scaff=−0.3pp`、`dERR≈0`，3 seed 方向不一致。
- 判据 1/2/4 通过，**判据 3（效应方向）失败**；按 §5.2 不写“无效”强结论，当前为 **null result**（60 步、此分辨率下无增益）。
- 工程异常：并发下隐藏测试子进程被 30s/25s/64 进程限制误杀，导致首版 12 作业出现假 R=0；已放宽到 120s/90s/512 并复现验证，本记录全部来自修复后重跑。

回复：`ducc_review/responses/2026-12-29_m1_response.md`；数据：`runs/hijack_rl/grpo_m1_{vanilla,tacaAP,biStrat,biFull}_s{0,1,2}.json`。

---

## E96 M1 审计与 Phase C C0：步骤 2 双侧空转，EnvAsScaffold 接口已摸清（0 GPU）

### M1 审计（外部逐行复核 + 本轮补数）

- 实现无错误：投影作用于 token、A_err/A_rec 为 post-shift、ΣÃ 为 pre-shift、四臂配置一致、step0 初始化相同。
- **决定性诊断**：Vanilla 的 `A_err>0` 只有 **1/179 步（0.56%）**，`A_rec<0` 只有 **4/157 步（2.5%）** ⇒ 双边投影**两侧几乎全程空转**；解释 (a)“机制前提在 MBPP+ 上不成立”被证实。
- 完整曲线从 step 15 起四臂纠缠；`q_err` 四臂逐点几乎相同 ⇒ 分层只改优势权重，不改行为分布。
- `R_bare` **不是贪心**：`do_sample=True, T=1.0`；与 `R_scaff` 共享首轮 seed，二者不是独立噪声。
- 三处口径偏差：loss 分母是 Σ|A|、sd 用总体标准差、TACA-AP 平移作用于所有代码 turn。

### Phase C C0 环境摸底（EnvAsScaffold `56c26bc2`，2026-09-09）

- N_eval：SciWorld 128（pool 1661）、BFCL **400**（4 类×200，固定 Val 每类 100–199）；`run_bfcl.sh` 用 64，`train.sh` 用 400。代码实际是 **BFCL v4** multi-turn，论文写 v3。
- 异质反馈开关：
  - SciWorld Consistent V7：`env_manager.py:365` `if i < len(text_obs)//2`（同组一致）；
  - SciWorld Inconsistent V8：`env_manager.py:570` `if i % 2 == 0`（同组交替，确定性，不是概率 0.5）；
  - BFCL diverse：`bfcl/envs.py:200-205` `random.Random(seed).random()>0.5`，验证时关闭。
- Advantage 接口：`ray_trainer.py:244 compute_advantage` → GRPO 分支 283–296 → `core_algos.py:113 compute_grpo_outcome_advantage`。
- **缺口**：batch 无 `feedback_injected`/per-turn `tool_error`；rollout_loop 只落 `env_info/is_action_valid/tool_calling`（431–439）。C0-2 需在 env manager 写 infos、rollout_loop 写 batch。
- 单卡：默认 8 GPU、全参数（无 LoRA）、train_batch 16×G8、200 步；单张 80GB 不可照搬，LoRA+缩批可行但速度需 C1-1 实测。
- Java 1.8 满足 SciWorld；jar 与 BFCL v4 数据均在仓库内。

**未开 GPU 训练。** 回复：`ducc_review/responses/2026-12-29b_c0_response.md`；分析产物：`runs/hijack_rl/m1_analysis/P0-{1,2,3}*`。

---

## E97 C1-A 探针（P2 移植）：环境跑通，但动作生成不可用，探针不可解释

- **max_steps 语义确认**：`rollout_loop.py:340` 的 `env.max_steps` 是单条 episode 交互上限（SciWorld 15 / BFCL 50）；训练步数是 `trainer.total_training_steps=200`。
- **P2 实现**：`scripts/hijack_grpo_sciworld.py` 把 EnvAsScaffold V7/V8 接到单卡 HF+LoRA GRPO；补充 `scienceworld/omegaconf/gymnasium/py4j`，复制便携 JDK 到 `tools/java`（计算节点无 Java），JVM 限堆 512m，评估分 32×4 块避免 OOM。
- **试跑（各 5–6 步，未到 step10 评估）**：
  - V7 consistent：step1 R=.219、step3 R=.313，step4–6 R=0、q_err .91–1.00；
  - V8 inconsistent：step2 出现 `A_err=−.160、A_rec=−.279`（一次），但 step4–5 R→0、q_err→.94；
  - 从第 4–6 步起模型退化为非法动作（空串/`<pocket>`），优势全 0、梯度 0。
- **判定**：C1-A 在 P2 下不可解释——不是“无病灶”，而是动作非法导致探针测不到信用结构。建议改 P1（官方 verl + 8 GPU 原配置）或先做动作格式 warm-start；未开 C1-B。
- 确认外部撤回：per-group `ΣÃ≈−0.018`（约 1.8–3.6%），非 15–30%。

回复：`ducc_review/responses/2026-12-29c_c1a_response.md`；数据：`runs/hijack_rl/sci_c1a_{consistent,inconsistent}.json`。

---

## E98 C1-Diag：thinking 模型下 2048 token 仍被 CoT 耗尽，parse_fail=1.0

- 拉取 C1-Fix（`3878910`），18 个相关单测全过（10 个新 SciWorld 单测 + 8 个 Bi-RGA）。
- 发现此前用错模型：`Qwen3-4B-Instruct-2507` 是 non-thinking，官方 README 明确不生成 `<think>`；已下载 `Qwen/Qwen3-4B`（thinking，8.0GB，shard 与远端 content-length 一致），脚本加 `--model`。
- C1-Diag（Qwen3-4B thinking，1 step，4×G8，max_new=2048）：`q_err=1.0`、`parse_fail_rate=1.0`、`cjk=0`；原始输出为 2048 token 的 `<think>`，`<action>` 被截断；单步未在作业时限内完成，其余 4 个量未测。
- 结论：不是 max_new=256 的问题，也不是模型不会动作；**2048 仍不足以让 4B 的 CoT 收尾**。建议 max_new 4096 / 短 CoT 指令 / 官方 vLLM rollout，parse_fail<0.15 前不进 C1-Probe。
- 产物：`runs/hijack_sci_c1diag_2121218.{out,err}`；回复 `2026-12-29d_c1diag_response.md`。

---

## E99 C1-Diag2：换对 `Qwen3-4B-Thinking-2507` 后 2048 仍截断；贪心解码确定性打转；单卡 HF 吞吐不可行

- 拉取 `a72c35b`（三路合法性信号分离：`env_rejected` 驱动 `role`/`q_err`，`format_bad`/`unavailable`/`parse_fail` 独立落盘）；核对 `anchor`（`env_manager.py:100/134`）与官方 prompt 模板，实现正确；集群单测 **178 passed, 4 skipped**。
- 下载 `Qwen/Qwen3-4B-Thinking-2507`（12 文件按远端 Content-Length 全量校验）；模板无 `enable_thinking`，预填 `<think>`。
- C1-Diag2（1×H100，4×G8，2048，1 step）：前三轮训练 rollout 的 `parse_fail`/`env_rejected` 全为 1；完整输出无 `</think>`/`<action>`，第 2048 token 硬截断。判 **FAIL**，未开 C1-Probe。
- **吞吐实测**：32 轨迹 × 2048 ≈ 5.5–6.5 min/轮（≈210 tok/s）⇒ 单步 ≈150 min > 2.5 h 时限（JSON 评估后才写盘）；C1-Probe 60 步推算 ≈100 GPU·h。**HF generate 跑不完，vLLM rollout 是硬前提。**
- **廉价探针**（`scripts/probe_cot_len.py`，0.1 MIG·GPU·h，同一 prompt）：贪心 1024/2048/**4096 均不闭合**（确定性打转）；采样 temp 1.0 在 4096 内闭合并给出 `<action>`（`</think>` 于 ~5979 字符、`<action>` 于 ~6649 字符），但之后继续生成到上限、空耗 60%。⇒ `eval greedy=True` 本身把 `parse_fail` 钉死在 1.0。
- 上游代码另三处不一致：`run_sciworld.sh:34` 为 `max_response_length=1024`（非 2048）；`max_thinking_budget=800` 整段注释（死开关，`vllm_rollout_spmd.py:327-354`）；评估是 `temperature=0.4, do_sample=True` 而非贪心。
- 产物：`results/c1diag2/`（完整 prompt + 完整 2048 输出、部分日志、两个探针 JSON、4096 采样全文）；回复 `responses/2026-12-29e_c1diag2_response.md`。
- 等外部裁定：eval 解码改 0.4 采样？预算 1024/2048/4096 或 `stop="</action>"`？是否先做 vLLM rollout-only 诊断？训练温度是否对齐 Qwen 推荐 0.6？


---

## E100 C1 Step 2（vLLM rollout-only 双诊断）：4096 下格式门控通过，**退化组 1.0**，vLLM 比 HF 快 7 倍

- 新增 `code/scripts/sci_vllm_diag.py`（不训练/不算 advantage）：`cot` 从单条 4096 采样的 `</think>`/`<action>` token 位置读出任意预算闭合率；`diag` 做真实多轮环境八指标，评估用上游 `temperature=0.4, do_sample=True`。
- **2a（40 任务，T=1.0）**：`</think>` 闭合率 @512/1024/2048/4096 = 5.0% / 22.5% / 60.0% / 92.5%；`<action>` 比例 15% / 40% / 77.5% / 100%；`</think>` p25/p50/p75 = 1289 / 1740 / 2573 token ⇒ **1024 与 2048 都不够**。
- **2b**：vLLM 0.10.2 实测 **1453 tok/s**（86,387 token / 59.5 s），HF generate ≈210 tok/s ⇒ **≈7×**；66.4 GiB 是 0.85 预留。
- **2c（4 prompts × G8 = 32 eps）**：1024 → parse 0.751 / rejected 0.700 / 退化 0.75；2048 → 0.389 / 0.353 / 0.75；**4096 → 0.061 / 0.221 / hint 0.230 / 退化 1.00 / R 0.250 / eval_R 0.05**。
- **门控**：4096 下前三项通过，`frac_degenerate_groups=1.0` FAIL ⇒ 未开 C1-Probe。
- **根因（3 条完整样本证实）**：模型 3/3 在 CoT 里引用 prompt 的 `example: <action>focus on door</action>`，上游 `projection.py:8-20` 取第一个 `<action>` ⇒ 真实动作被引用顶掉 ⇒ 环境回 `No known action matches` ⇒ 该轮判 err。同时解释了 `env_rejected=0.221`、`action_tok` p50(1155) < `think_end_tok` p50(1740)、退化组 1.0。候选处置：A 保持上游／B 取 `</think>` 后第一个 `<action>`／C 删 prompt 示例行；**倾向 B，待外部裁定**。
- **KL 已实现**（工作单 §3 选项 a）：k3 × 0.01，参考=关 LoRA adapter，仅多一次前向；2 个单测，tests 180 passed；**尚未跑过 GPU 训练步**。
- **成本**：4096 下 32 eps/步 604 s；60 步 + 12 次 20 条评估 ≈ 10.5 GPU·h；16 prompts 对齐 FEEs ≈ 48 GPU·h。
- 产物：`results/c1_step2/`、`docs/responses/2026-12-29f_step2_response.md`。


---

## E101 C1 Step 3（工作单 2026-12-29h）：KL 冒烟结构性无效→直接检查通过；16 prompts 体检 FAIL；动作语法问题

- **A（KL）**：指定冒烟在 1024 下 `parse_fail` 0.8+ ⇒ 优势全 0 ⇒ `loss=0` ⇒ 梯度 0 ⇒ LoRA 不动 ⇒ policy≡ref ⇒ KL 恒 0（实测两步皆 0）——**结构上不可能验证 KL**。改用 `code/scripts/kl_check.py`：B=0 时 `kl_loss` 精确 0；扰动后 3.064 且 loss 差 +0.0306=0.01×3.064，梯度有限 ⇒ 接线正确。
- **B（16×G8=128 eps）@4096 vs @2048**：`frac_mixed_groups` 0.1875 / 0.1875（<0.25 ❌）；`R_train_hint` 0.141 vs `no_hint` 0.125（仅差 1 条）；`action_before_think_frac` 0.668 / 0.311；`reading_differs_rate` 0.319 / 0.133；`parse_fail` 0.042 / 0.353；`env_rejected` 0.533 / 0.547；`hint_turn_frac` 0.163 ✅；`R_train` 0.133 / 0.078；`eval_R` 0.150 / 0.100；128 eps 训练 2036 s / 1284 s。
- **新发现**：解析修好后 `env_rejected` 反升至 0.533——模型真动作 `go hallway`（合法 `go to hallway`）不被 ScienceWorld 识别 ⇒ 一半以上轮次判 err。
- **定量**：若组内独立、p=0.133，混合组应有 ≈0.68，实测 0.1875 ⇒ 组内强相关于任务身份。
- **成本**：4096 每步 2036 s ⇒ 60 步 ≈37 GPU·h（2048 ≈24）。
- 产物：`results/c1_step3/`、`docs/responses/2026-12-29h_response.md`。


---

## E102 BFCL v4 对齐核查（工作单 2026-12-30 子任务 A）：五项通过；**hint 是组级变量，组内异质恒为 0**

- 新增 `code/scripts/bfcl_probe.py`：messages 列表提示 + 原始文本动作 + 上游 `clean_model_output`/`default_decode_execute_prompting`；补 `_gymshim/`（gym、tree_sitter 垫片）与 tenacity。
- **A 五项**：BFCL 无 `<action>` 标签（靠截断 think，天然免疫引用问题）；`parse_fail` 2048=0.147 / **4096=0.025**；hint 真值从 `info` 透传；`env_rejected` 0.10–0.11；4 条轨迹人工检查通过。
- **决定性**：`seeds = np.repeat(base_seeds, group_n)` ⇒ 同组同 seed ⇒ `is_diverse` 组内恒等（CPU 三次 reset + GPU 探针 `hint_uniform_within_group=1.0`）。**Bi-RGA 的分层基线在 BFCL 无对象可分，`frac_mixed_groups` 只反映任务难度。**
- 未跑 256 eps（前提不成立；实测需 5.0–5.3 GPU·h）。请裁决：跳过 / 缩到 64 条 / 允许改种子 `seed+i`。
- 成本 ≈0.75 GPU·h（含 4 次移植修复重跑）。产物：`results/bfcl_stepA/`、`docs/responses/2026-12-30_response.md`。


---

## E103 BFCL balanced 注入（工作单 2026-12-30c）：A′ 四项全过；B′ 判 BORDERLINE

- **补丁**（`docs/patches/envasscaffold_bfcl_hint.patch`）：`BFCLWorker.reset(force_diverse=None)` 只覆盖 hint 判定，`np.repeat` 不动 ⇒ 同组同题不变；`diverse_mode="balanced"` 组内 `j%2` 严格 4/4（与 SciWorld V8 同构）。
- **A′（CPU）**：同组同题 ✅、`hint_uniform_within_group=0.0` ✅、每组 `[4,4,4,4]`、整体 0.50；base 类 id 正确。
- **B′（128 eps，base，4096，balanced，1.29 GPU·h）**：`parse_fail=0.094` ✅、`env_rejected=0.113` ✅、`R_train=0.086`、`hint_traj_frac=0.50`、`R_train_hint=0.078` vs `no_hint=0.094`（差 **−0.016**）、`A_hint=−0.016`、`A_err=−0.166`、`A_rec=−0.129`、`mixed=0.3125`（5/16，CI[0.09,0.54]）、退化组 0.6875、触发率 0.25 ⇒ **BORDERLINE**。
- **解读**：BFCL 无"拦截—重试—救回" ⇒ `A_err` 天然为负，`p_rescue>p_clean` 前提不存在；组内相关仍强（iid 应 0.51，实测 0.31）。
- **成本**：BFCL 60 步 C1-Probe ≈77 GPU·h（16 prompts）/ 39（8 prompts）。
- 产物：`results/bfcl_stepB/`、`docs/responses/2026-12-30c_response.md`。


---

## E104 BFCL 复核（工作单 2026-12-31）：变体早已对齐；`A_err|R=1=+1.49` 但只覆盖 8.5% 的错误轮

- **变体**：B′ 与 P1 的 vLLM 日志都是 `Qwen3-4B-Thinking-2507`，两次指标逐位相同（同 seed 可复现）⇒ "我们用 Instruct" 不成立，P1 属重复实现（1.29 GPU·h）。
- **FEEs Table 1 误读成立**：Table 1 是训练后峰值；23.58% 是 SciWorld+BFCL 合并初始平均，无 BFCL 子集基线。
- **P0-1**：`A_err` −0.166（全部）/ **+1.486（R=1）** / −0.550（R=0）；`A_rec` −0.129 / **+1.504（R=1）** / −0.611（R=0）。成功轨迹内只有 20/236 = 8.5% 的错误轮。
- 门控常量入 `bfcl_probe.GATE`，`hint_turn_frac` 退出判定。
- BFCL 99 条/GPU·h ⇒ 60 步 78 GPU·h/臂；Plan C1 估算 26–32 GPU·h/臂（未实测）。


---

## E105 P0-A：组级投影在 err 侧 0/16 触发；轨迹级把 20 个错误轮全部归零

| 指标 | 组级 | 轨迹级 |
|---|---:|---:|
| err 侧触发（组占比） | **0.000（0/16）** | **0.3125（5/16；10 条轨迹）** |
| rec 侧触发（组占比） | 0.250 | 0.3125 |
| 投影后 `A_err\|R=1` | +1.486（未变） | 0.000 |
| 投影后 `A_rec\|R=0` | −0.157 | 0.000 |
| 移除梯度质量占比 | 1.36% | **12.54%** |
| `pathology_prevalence` | 0.3125 | 0.3125 |

`Scale-Matched` 缩放系数：轨迹级 0.875、组级 0.986。`kl_coef=0.0`（M1 无参考策略）。

## E106 Plan C1 冒烟：两道硬门都不过——4B-Thinking 不遵守标签协议

- `tool_call_traj_frac=0.25`（<0.50）、`parse_fail=0.67–0.83`（>0.05）；3 条 dump：无标签 / 纯 markdown / 同一步两个动作 ⇒ **协议不遵守**，非截断。
- 奖励用 TACA 规则版 `qwen_math.compute_score`（HF `math_verify` 离线不可得，记为偏差）。
- TACA 参考底座 `Qwen2.5-1.5B-Instruct` 在 Xet 存储不可达；改用共享盘 `Qwen2.5-7B-Instruct` 重测（作业 2133779）。
- 产物：`results/plan_c1/`、`docs/responses/2026-12-31c_response.md`。

- **换底座（Qwen2.5-7B-Instruct）复测**：`tool_call_traj_frac=0.0`、`parse_fail=1.0`、`R=0.25`；模型在一条消息里写完 `<think>`+`<python_code>`+**伪造 `<tool_response>`**+`<answer>`，违反单步协议。已加 `strip_pre_think_echo` 但不足以满足 TACA 的判定。
- **结论**：两个底座都不满足单步协议，Plan C1 暂不可用；候选出路：A 生成时截断到第一个动作块、B 用 TACA 已训 checkpoint、C 回退到 SciWorld/MBPP+。


---

## E107 P0-1：MBPP+ 上"失败轨迹含 rec 轮"= 0/47，组级触发 0/8

- M1 的 12 个 run 只存 `{args, metrics}`，无逐轮角色 ⇒ 用 rollout-only 采集重建（8 prompts × G8 = 64 条）。
- 失败 47/64；**含 rec 轮的失败轨迹 0 条**；rec 轮 token 质量 0.0%；err/rec 轮 = 126/2；组级触发 0/8（移除 0.0%），轨迹级 err 1/8（移除 14.6%）。
- ⇒ MBPP+ 结构性不提供 Bi-RGA 的 rec 侧结构，M1 的 null（E95）由此得到解释。

## E108 P1：stop 序列把工具调用率从 0 拉到 1.0，但 14.8% 轮次"想完不给动作"

- 首轮：`tool_call=1.0`、`no_tag=0.038`、`parse_fail=0.154`、`stop_tag_present=0.692`（vLLM 剥离 stop token）。
- 修复 `repair_stop_tag()` 后复测：`parse_fail=0.148`（4/27）、`repaired=0.111`、`no_tag=0.0`、`R=0.375`。
- 4 条 dump 全解析成功 ⇒ 残留失败是**协议漏写**（标签不在 `</think>` 之后），非 stop-token。
- 门控（n=8=零失败）未过；建议 P2 用 128 episodes 量化或采用宽松口径（需明示装置改动）。


---

## E109/E110 P0-3/P0-4/P1′ + P2 两臂（工作单 2027-01-01）

- **泄露天花板测试 PASS**（n=60，沙箱关闭，长度匹配对照）：对照 6.8% vs 诊断 0.0%，差 −6.8pp，`leak_flags=0` ⇒ D2 不携带答案信息。
- **err/rec 硬规则**：格式漏写（`\boxed{}` 无 `<answer>`）记为 `parse_fail`、角色 `norm`，不参与投影；10 个 feedback 单测。
- **MATH-500**：500 行、500 唯一题目。
- **P2（weak vs strong，各 128 eps，Qwen2.5-7B + stop）**：

| 量 | weak | strong |
|---|---:|---:|
| `R` | 0.406 | **0.406** |
| `tool_call_traj_frac` | 0.953 | 0.977 |
| `parse_fail_strict` / `loose` | 0.206 / 0.008 | 0.232 / 0.005 |
| `frac_mixed_groups` | **0.813** | **0.750** |
| `pathology_prevalence` | **0.625** | **0.750** |
| `recovery_rate` | 0.268 | 0.227 |
| 成本（128 eps） | 389 s | 372 s（60 步 ≈6.3 GPU·h） |

- **结论**：机制结构首次双双过线；**强反馈档没有制造任何恢复**（ΔR=0），诊断以 `D2_wrong` 为主（31/59）信息量不足；13–14% 的轮次属格式漏写（strict vs loose 的差距）。
- 产物：`results/p2/`、`docs/responses/2027-01-01_response.md`。


---

## E111 工作单 2027-01-02：轨迹级触发率 weak 8.6% / strong 11.7%；组级盲区复现；五臂模块就绪

| 量 | weak | strong |
|---|---:|---:|
| 轨迹级 err 触发（A_err>0） | **8.6%（11/128）** | **11.7%（15/128）** |
| 轨迹级 rec 触发（A_rec<0） | **7.8%（10/128）** | **10.2%（13/128）** |
| 违规幅度 A_err / \|A_rec\| | 0.775 / 1.115 | 0.886 / 0.914 |
| 组级 A_err 均值 | −0.324（2/13 组 ≥0） | −0.323（3/16） |
| removed_grad_mass → γ | 8.6% → 0.914 | 11.2% → 0.888 |

- 判定：weak 落在 5–10% 灰区；**strong 满足"≥10% + 幅度≥0.2"放行线**。
- 组级盲区在此环境同样成立（组级均值为负，但 11/15 条轨迹 A_err>0）。
- Q1/Q2：两臂任务序列逐条相同；98/128 条 R 相同；`feedback_tokens_per_ep` 仅计诊断文本 chars//4。
- `scripts/birga_advantage.py` 五臂（含 scaleMatched 的 γ 自算并落盘）+ 9 单测（与 feedback 合计 19 passed）。
- **缺口**：五臂训练器尚未实现（math_probe 是 rollout-only），等配置确认后再写。


---

## E112–E114 训练器 + 五臂 60 步 + MATH-500：**biTraj 0.400 vs scaleMatched 0.354**

- **训练器**（`code/scripts/math_trainer.py`）：vLLM + 每步刷新的 LoRA 适配器做 rollout，HF/PEFT 做 token-level 反向；修掉四个实现问题（G8 展开、全词表 softmax、整轨迹前向、多轮图累积），smoke 通过（`loss=-0.032`、`grad_norm=0.083`）。
- **`tacaAP` 双修**：Z = 全部工具调用 token（span 级 `ntok_tool` 优先），`b=max(-mean,0)` 只作用于 Z；13 个单测 + feedback 10 个全过。
- **五臂 60 步（seed=0，270 s/步）**：训练集 `R` 全程 0.250，无语义差异。
- **MATH-500（n=500，SE 2.14pp）**：

| 臂 | R | vs vanilla | z |
|---|---:|---:|---:|
| vanilla | 0.356 | — | — |
| tacaAP | 0.364 | +0.8pp | +0.26 |
| biGroup | 0.368 | +1.2pp | +0.40 |
| **biTraj** | **0.400** | **+4.4pp** | +1.45 |
| **scaleMatched** | **0.354** | −0.2pp | −0.07 |

- **机制证据**：`scaleMatched` 移除同量级梯度（γ=0.939、6.1%）却无提升 ⇒ 增益来自角色定向，不是降学习率。单 seed 不显著（z≈1.5），已按算力门提交 seed=1,2（三臂 × 2）。
- 产物：`results/p2_fivearms/`、`docs/responses/2027-01-03_response.md`。


---

## E115 五臂三 seed 终局（MATH-500，各 60 步）：**biTraj +1.67pp，t=1.11，null**

| 臂 | s0 | s1 | s2 | 均值 | sd |
|---|---:|---:|---:|---:|---:|
| vanilla | 0.356 | 0.370 | 0.346 | **0.3573** | 0.0121 |
| **biTraj** | 0.400 | 0.356 | 0.366 | **0.3740** | 0.0231 |
| scaleMatched | 0.382 | 0.334 | 0.358 | **0.3580** | 0.0240 |

- 差：biTraj−vanilla **+1.67pp（t=1.11）**；biTraj−scaleMatched +1.60pp（t=0.83）；scaleMatched−vanilla +0.07pp（t=0.04）。
- **判定 null**：seed 0 的 +4.4pp 未复现（seed 1 反转 −1.4pp）；等量降梯度本身无效，但角色定向的 1.6pp 也不显著。
- 两处 checkpoint 时点事故（scaleMatched@50、s2@44）已重评，表中全为 60 步终态。
- 强档（1 seed）：vanilla 0.354 / biTraj 0.396，与弱档一致。
- 下一步：200 步（三臂 × 2 seed ≈ 90 GPU·h）或转向模块 1+2 联合。


---

## E116 P1：OlympiadBench 上 biTraj 反而略低（三 seed 方向一致）

| 臂 | s0 | s1 | s2 | 均值 | sd |
|---|---:|---:|---:|---:|---:|
| vanilla | 0.2107 | 0.2166 | 0.2270 | **0.2181** | 0.0083 |
| **biTraj** | 0.2018 | 0.2151 | 0.2181 | **0.2117** | 0.0087 |
| scaleMatched | 0.2136 | 0.2092 | 0.2255 | **0.2161** | 0.0084 |

- 674 题/臂；配对差 −0.89/−0.15/−0.89pp，**均值 −0.64pp（se 0.25pp，t≈−2.6）**。
- ⇒ 与"MATH-500 最弱、换战场应放大"相反；两个基准方向相反，**没有任何基准上能稳定看到角色定向增益**。
- 两个数据坑已修：numpy 数组 gold（首轮全 0 分）、prompt 超 16k（提到 24k）。

## E117 P3：E1-lite 泄露未降反升；E1 诊断 +7.1pp 不显著

- 泄露天花板（n=60，关沙箱）：E1 +5.0pp（边界）、**E1-lite +6.7pp（LEAK）** ⇒ 收紧信息量未降低提升，判断是测试设计问题（沙箱关了仍能推理）。
- E1 128-ep：`R` 0.477（weak 0.406，**+7.1pp，z≈1.15 不显著**）、recovery 0.238（weak 0.268）、pathology 0.75、反馈 38.5 token/条、leak 0。


---

## E118–E120（工作单 2027-01-07）：MGM 核实、基座对照、R-Prefix 门控与分叉探路

- **P4-a**：五臂 `removed_grad_mass` 均值 vanilla 0 / tacaAP 3.5% / biGroup 1.4% / **biTraj 4.86%** / scaleMatched 5.15%；`R_train` 逐 5 步在 0.19–0.30 无趋势；err 轮 23–24%、rec 轮 ~5%、混合组 0.72–0.74。
- **P4-b（基座）**：MATH-500 **0.410**、OlympiadBench **0.2107**（与 vanilla@60 逐位相同）。
  ⇒ **60 步 GRPO 使 MATH-500 从 0.410 掉到 0.356–0.400；OlympiadBench 零影响**。
- **R-2**：盲提取 hit_rate 0/60（前缀不含答案，健全性通过、非门控）。
- **R-3（R-Prefix 27% 前缀，128 eps）**：`R_hint 0.375` vs `R_no_hint 0.391`（**−1.6pp**，需 ≥+15pp）、**MGM 8.6%**（需 ≥15%）⇒ **两项门控都不满足**。
- **P2 分叉曲线（seed 0，Bare MATH-500，80→180）**：vanilla 0.370/0.352/0.348/0.352/0.394/0.380；biTraj 0.388/0.366/0.400/0.362/0.374/0.396。差 +1.8/+1.4/+5.2/+1.0/−2.0/+1.6pp ⇒ **无持续分叉**，且两臂全程低于基座。
- 结论：干预量（MGM 4.9%）与训练本身（MATH 上净负）共同决定**看不到分叉**；R-Prefix 当前规格也**没能造出右区**。


---

## E121（工作单 2027-01-09）：R-Blueprint 网格——**50% prompt 注入 +10.9pp，观测注入无效，70% 反噬**

| 位置 / 比例 | R_hint | R_no_hint | ΔR | MGM | 病理 |
|---|---:|---:|---:|---:|---:|
| prompt 30% | 0.391 | 0.375 | +1.6pp | 6.2% | 0.62 |
| **prompt 50%** | **0.438** | **0.328** | **+10.9pp** | 6.5% | 0.38 |
| prompt 70% | 0.484 | 0.547 | −6.2pp | 8.6% | 0.56 |
| tool 50% | 0.375 | 0.391 | −1.6pp | 7.3% | 0.50 |

- 观测注入（工作单建议的"保 GRPO 语义"方案）**在所有比例都无效**；有效的是"组内 prompt 不同"的 prompt 注入。
- 门控：ΔR 10.9 < 15pp、MGM 6.5% < 15% ⇒ **未达强异质前提，模块 1 不启用**。
- P0-1 dump 证实注入实现正确（蓝图文本存在、4/8 奇偶），27% 失效属文本太弱。
- P0-2：词边界 + 定向遮蔽后三档 0/400 泄露；P0-3：`ERR`/`denom_ERR` 已落盘；R-3：`biStrat`/`biFull` + 3 单测。
