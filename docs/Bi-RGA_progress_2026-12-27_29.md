### 2027-01-09（R-Blueprint 网格：50% prompt +10.9pp；观测注入无效；70% 反噬）

- prompt 30/50/70%：ΔR +1.6 / **+10.9** / −6.2pp；MGM 6.2–8.6%；tool 50% −1.6pp。
- 门控仍未达（ΔR<15、MGM<15）⇒ 模块 1 不启用。
- P0-1 dump 证实注入实现正确；P0-2 三档 0/400 泄露；P0-3 ERR 落盘；R-3 biStrat/biFull + 3 单测。

### 2027-01-07（MGM 核实 / 基座对照 / R-Prefix 门控 / 分叉探路）

- P4-a：biTraj MGM 4.86%（Gemini 数字有出处）；R_train 无趋势。
- P4-b：基座 MATH-500 0.410，60 步各臂 0.356–0.400（**训练净负**）；OlympiadBench 基座 = vanilla@60。
- R-3：R-Prefix 27% 前缀 `R_hint−R_no_hint = −1.6pp`、MGM 8.6% ⇒ 两项门控不过。
- P2 分叉（seed 0）：80→180 六点差 +1.8/+1.4/+5.2/+1.0/−2.0/+1.6pp ⇒ 无分叉。

### 2027-01-05（P1 OlympiadBench：biTraj 反而 −0.64pp；P3 E1：泄露边界、诊断 +7.1pp 不显著）

- P1（674 题 × 9 ckpt）：vanilla 0.2181 / biTraj 0.2117 / scaleMatched 0.2161；配对 −0.64pp（t≈−2.6）。
- 修两坑：numpy 数组 gold、prompt 超 16k。
- P3：E1 泄露 +5.0pp（边界）、E1-lite +6.7pp（LEAK）；E1 诊断 R 0.477（+7.1pp，z≈1.15）。
- P2 续训 seed 0 进行中（60→200）。

### 2027-01-03/04（五臂三 seed 终局：biTraj +1.67pp，t=1.11，null）

- 三 seed：vanilla 0.3573 / biTraj 0.3740 / scaleMatched 0.3580。
- biTraj−vanilla +1.67pp（t=1.11）、biTraj−scaleMatched +1.60pp（t=0.83）⇒ 不显著。
- seed 0 的 +4.4pp 未复现；两处中途 checkpoint 事故已重评。
- 强档 1 seed 与弱档一致（0.354/0.396）。

### 2027-01-03（训练器 + 五臂 60 步：biTraj 0.400 vs scaleMatched 0.354）

- 训练器（vLLM LoRA rollout + HF 反向）写好并 smoke 通过；修 4 个实现问题。
- tacaAP 改为全部工具 token（span 级），23 单测通过。
- 五臂 seed=0 60 步：训练 R 全 0.250；MATH-500：vanilla .356 / tacaAP .364 / biGroup .368 / **biTraj .400** / scaleMatched .354。
- ⇒ 增益来自角色定向而非降学习率；单 seed 不显著，已补 seed 1/2。

### 2027-01-02（轨迹级门控：weak 8.6%、strong 11.7%；五臂模块就绪）

- 离线补算：轨迹级 err/rec 触发 weak 8.6%/7.8%、strong 11.7%/10.2%；幅度 0.78–1.12（≫0.2）。
- 组级盲区复现：组级 A_err 均值为负，11/15 条轨迹却 A_err>0。
- removed_grad_mass 8.6%/11.2% → γ 0.914/0.888（Scale-Matched 校准）。
- Q1/Q2：任务序列同、98/128 R 相同、feedback token 口径为诊断文本估算。
- 五臂模块 + 9 单测完成；训练器待配置确认。

### 2027-01-01（泄露测试 PASS；P2 两臂：机制过线、强反馈无增益）

- 泄露天花板 n=60：对照 6.8% vs 诊断 0.0%（−6.8pp），长度匹配，leak 0 ⇒ PASS。
- err/rec 规则写死（格式漏写不算 err），10 个单测；MATH-500 500 行就位。
- P2：mixed 0.81/0.75、pathology 0.63/0.75、tool_call 0.95/0.98、strict 0.206/0.232、loose 0.008/0.005、**R 均 0.406**、60 步 ≈6.3 GPU·h。
- 强反馈无恢复（recovery 0.27→0.23），诊断信息量不足（D2_wrong 31/59）。

### 2026-12-31 晚（P0-1/P0-2/P1：MBPP+ 无 rec 结构；强反馈规格落地；stop 序列有效但残留协议漏写）

- P0-1：MBPP+ 64 条里失败 47、**含 rec 轮的失败轨迹 0**、rec 轮 token 0.0%、组级触发 0/8 ⇒ 结构性不适用（解释 M1 null）。
- P0-2：`docs/specs/strong_feedback_v1.md` + `scripts/feedback.py`（7 个 CPU 单测）；weak/strong 两档已接进 math_probe。
- P1：stop 序列把 `tool_call_traj_frac` 0→1.0；vLLM 剥离 stop token（31%），修复后 `parse_fail` 仍 0.148（4/27），定位为"想完只写正文"。
- 回复 `responses/2026-12-31f_response.md`。

### 2026-12-31（组级盲区证实；Plan C1 冒烟失败）

- P0-A：组级 err 触发 0/16；轨迹级 5/16 组、20 个错误轮归零；移除梯度 1.36% vs 12.54%。
- Plan C1 冒烟：tool_call 0.25、parse_fail 0.67–0.83；dump 显示协议不遵守。
- 换 Qwen2.5-7B-Instruct 复测：`tool_call=0`、`parse_fail=1.0`——一条消息写完整个轨迹（含伪造 tool_response），违反单步协议 ⇒ Plan C1 暂不可用。

### 2026-12-31（BFCL 复核：变体早已对齐；劫持只覆盖 8.5% 错误轮）

- 工作单 2026-12-31：B′ 与 P1 都用 Thinking-2507，P1 指标逐位复现 ⇒ 变体问题不成立。
- Table 1 是训练后峰值（误读已纠正）。
- P0-1：A_err|R=1=+1.486、A_rec|R=1=+1.504；边际负值全来自失败轨迹；成功轨迹内仅 20/236 错误轮。
- 建议 P1' 测 miss_func/miss_param，或转 Plan C1。
- 回复 `responses/2026-12-31_response.md`。

### 2026-12-30（BFCL balanced 注入：A′ 全过；B′ BORDERLINE）

- 工作单 2026-12-30c：落地 `force_diverse` + `diverse_mode="balanced"`（组内 4/4），补丁导出。
- A′（CPU）：同组同题、异质、4/4、0.50 全过；踩坑两处（`categories` 覆盖、过滤顺序）。
- B′（128 eps，1.29 GPU·h）：parse 0.094、rejected 0.113、R 0.086、hint 差 −0.016、A_err −0.166、mixed 0.3125 ⇒ BORDERLINE；BFCL 无救回机制，A_err 天然为负。
- 60 步 C1-Probe ≈77 GPU·h。回复 `responses/2026-12-30c_response.md`。

### 2026-12-30（BFCL 对齐核查：五项过；hint 组级化 ⇒ 组内异质恒为 0）

- 拉取 `e03b834` + 工作单 `2026-12-30`；新增 `bfcl_probe.py` 与 `_gymshim/`。
- 移植修复 4 处（gym/tree_sitter/tenacity、全长动作列表、max_model_len≥40960、解码前 clean_model_output）。
- `parse_fail` 2048=0.147、4096=0.025 ⇒ 用 4096；`env_rejected`≈0.10。
- 同组同 seed ⇒ `is_diverse` 组内恒等（CPU+GPU 双证）⇒ 分层基线无对象；未跑 256 eps，等裁决。
- 回复 `responses/2026-12-30_response.md`。

### 2026-12-29（C1 Step 3：KL 冒烟无效→直接检查通过；16 prompts FAIL；动作语法问题）

- 拉取 `82a0354` + 工作单 `2026-12-29h`（Gemini v7.3 五项）；单测 28 passed。
- KL：训练冒烟因优势全 0 而梯度为 0，KL 必为 0；改 `kl_check.py` 直接构造 policy≠ref：初始 0、扰动 3.064、系数正确、梯度有限。
- B（16×G8）：mixed 0.1875、hint vs no-hint 0.141/0.125、before_think 0.668、reading_differs 0.319、env_rejected 0.533 ⇒ FAIL。
- 新发现：真动作 `go hallway` 不合 ScienceWorld 语法（应 `go to hallway`）⇒ 半数以上轮次被判 err。
- 成本 4096 每步 2036 s ⇒ 60 步 ≈37 GPU·h。回复 `responses/2026-12-29h_response.md`。

### 2026-12-29（C1 Step 2：vLLM rollout-only 双诊断；4096 格式门控过、退化组 1.0）

- 拉取 `d53bd89`（外部模型撤回 2048/贪心/思考预算三处）与工作单 `2026-12-29f`：先做 vLLM rollout-only 诊断。
- 新增 `sci_vllm_diag.py`（cot/diag，两模式不训练）；补 `low_var_kl`（k3×0.01，参考=关 LoRA adapter），2 单测，tests 180 passed。
- 2a：`</think>` 闭合 @1024/2048/4096 = 22.5%/60.0%/92.5%，`<action>` 40%/77.5%/100% ⇒ 1024、2048 都不够。
- 2b：vLLM 1453 tok/s vs HF 210 tok/s（≈7×）。
- 2c：4096 下 parse 0.061 / rejected 0.221 / hint 0.230 通过，但退化组 1.0 ⇒ FAIL；成功集中在单个 prompt，组内零方差。
- **3 条完整样本（作业 2123745）暴露最严重问题**：模型 3/3 引用 prompt 的 `example: <action>focus on door</action>`，上游取第一个 `<action>` ⇒ 真实动作被顶掉、环境拒绝 ⇒ 退化组必然 1.0。
- 裁决请求：**解析口径（倾向取 `</think>` 后第一个 `<action>`）**、预算 4096、16 prompts 还是先 1 步验证、eval-n 128、KL smoke。回复 `responses/2026-12-29f_step2_response.md`。

### 2026-12-29（C1-Diag2：换对 Thinking-2507 后 2048 仍截断；贪心解码确定性打转；HF 吞吐不可行）

- 拉取 `a72c35b`（三路合法性信号分离）；核对 `anchor` 与官方 prompt 模板，实现正确；集群单测 178 passed / 4 skipped。
- 下载 `Qwen/Qwen3-4B-Thinking-2507`（12 文件按远端 Content-Length 校验）；模板无 `enable_thinking` 开关，预填 `<think>`。
- C1-Diag2（1×H100，4×G8，2048，1 step）：前三轮 rollout 的 `parse_fail`/`env_rejected` 全为 1，完整输出无 `</think>`/`<action>`。判 FAIL。
- 吞吐实测 32×2048 ≈ 5.5–6.5 min/轮（≈210 tok/s）⇒ 单步 ≈150 min > 2.5 h 时限；C1-Probe 60 步 ≈100 GPU·h。HF generate 跑不完，vLLM rollout 是硬前提。
- 廉价探针：贪心 1024/2048/4096 均不闭合；采样 temp 1.0 在 4096 内闭合（`</think>` ~5979 字符）但继续生成到上限。⇒ `eval greedy=True` 把 parse_fail 钉死在 1.0。
- 上游另三处不一致：`max_response_length=1024`（非 2048）、`max_thinking_budget=800` 是注释掉的死开关、评估用 temp 0.4 采样。
- 已停机等外部裁定（eval 解码、预算或 stop、是否 vLLM rollout-only、训练温度）。回复 `responses/2026-12-29e_c1diag2_response.md`。

### 2026-12-27（v3.1 转向真实开源基准：BIRD-SQL + MBPP+ 基础设施就绪）

- 拉取远端 `6040aaa`（v3.1 交接 + 手册 + `.gitignore`）：正式放弃自造合成环境与候选 1 SQL 沙盒，转向真实开源基准 + 真实反应式脚手架。新增 `ducc_review/new_direction_v31_real_benchmarks.md`、`credit_hijacking_playbook_v31.md`。
- **P0-4（PV-SQL 引用）**：已核实为真实工作——*PV-SQL: Synergizing Database Probing and Rule-based Verification for Text-to-SQL Agents*，Findings of ACL 2026（`aclanthology.org/2026.findings-acl.1286`），非 arXiv。
- **P0-1（H100）**：`gpuB` 5 个节点（h002/h003/h004/h008 全 8 卡 + h005 drain）当前全部 `ALLOCATED`，队列无空闲；Step-0 按手册用 A6000/L20。
- **P0-2（参考库）**：`github.com` 直连已恢复；`third_party/` 已 clone **Open-CLEANER**（SAAR: `enable_tool_rollback=True`, `rollback_probability=0.7`）、**TACA**（turn-level `cell/pp|pm|mp|mm` 统计）与 **PV-SQL**（ACL 2026 Findings 官方实现）。arXiv/Google 仍被墙。
- **P0-3（数据）**：BIRD Mini-Dev 500 题 + 11 个 SQLite 库已下载并验证（官方 OSS 北京端点 `minidev.zip` 800MB，gold SQL 可执行）；MBPP+ 378 题（含 2 条公开 + 扩展隐藏单测）已下载。
- **实现**：`msh/hijack/bird_env.py`（H0/H_pre/H_post_weak/H_post_strong 四档、三层拦截、可关 layer3、执行准确率判分、逐轨迹落盘）；`msh/hijack/code_env.py`（公开单测门禁 + 隐藏边界单测、三路互斥）；`scripts/hijack_precheck_{bird,code}.py` 输出 7 指标 + Wilson/Newcombe CI + `C_hijack`。
- Smoke 修复：SQL 字符串转义（`ast.literal_eval`）、schema 中含空格标识符加引号并在 syntax check 给出“需要双引号”的定向诊断、layer2/3 每层只拦一次、code gate 打印断言两侧真实值、函数名对所有臂可见。
- 全量 Step-0（N=80 × G=4，A6000/L20）已提交（2110669 / 2110668），排队中。

### 2026-12-29（C1-Fix/C1-Diag：换 thinking Qwen3-4B，2048 token 仍被 CoT 耗尽）

- 拉取 C1-Fix `3878910`：官方 `is_action_valid/action_available`、`A_hint/A_no_hint`、退化组计数、token-mean 分母等；18 个单测全过。
- 发现模型选错：Instruct-2507 是非 thinking，永远没有 `<think>`；已下载 `Qwen/Qwen3-4B`（thinking，8GB），脚本加 `--model`。
- C1-Diag：`q_err=1.0`、`parse_fail_rate=1.0`；原始输出是 2048 token 的 `<think>`，`<action>` 被截断；单步未在时限内完成。
- 建议 max_new 4096 / 短 CoT 指令 / 官方 vLLM rollout；parse_fail<0.15 前不进 C1-Probe。

### 2026-12-29（C1-0/C1-A：SciWorld P2 移植跑通环境，但动作生成不可用）

- 确认 `max_steps` 是 episode 交互上限（SciWorld 15/BFCL 50），200 才是训练步数。
- P2 实现 `hijack_grpo_sciworld.py`：V7/V8 接入单卡 GRPO；解决计算节点无 Java（便携 JDK）、JVM 堆、128 评估 env OOM（分块）。
- 试跑 5–6 步：V8 step2 出现一次 `A_rec=−.279`，但 1/5<30%；step4–6 模型退化为非法动作，R→0、q_err→1、优势全 0。
- 判定 C1-A 在 P2 下不可解释（动作非法，不是无病灶）；建议 P1 官方 verl+8 GPU 或先做动作 warm-start。**未开 C1-B。**
- 确认 per-group `ΣÃ≈−0.018`（1.8–3.6%），外部“15–30%”已撤回。

### 2026-12-29（M1 审计 + Phase C C0：步骤 2 双侧空转，EnvAsScaffold 接口摸清）

- 外部逐行审计 M1：实现无错；但 **Vanilla 的 A_err>0 仅 1/179 步（0.56%）、A_rec<0 仅 4/157 步（2.5%）** ⇒ Bi-RGA 双边投影两侧几乎全程空转，M1 的 null 是“机制前提不成立”而非样本量。
- 补齐 P0-1～P0-4：12 run 完整曲线（step 15 起四臂纠缠）、每 5 步动力学（q_err 四臂相同、ΣÃ 摆动）、Vanilla A_err 原始值；确认 R_bare 是采样解码（非贪心），与 R_scaff 共享首轮 seed。
- Phase C C0 摸底 EnvAsScaffold `56c26bc2`：SciWorld val 128/pool 1661，BFCL val 400（代码是 BFCL v4）；V7/V8 反馈开关在 `env_manager.py:365/570`，BFCL 在 `bfcl/envs.py:200-205`；advantage 入口 `ray_trainer.py:244`；batch 缺 feedback/tool_error 字段，C0-2 需补。
- Java 1.8、SciWorld jar、BFCL v4 数据均就绪；单卡不可照搬 8 卡全参数配置。
- 按工作单**未开任何 GPU 训练**，等外部裁决/C0-2 接口。

### 2026-12-29（M1 四臂 ×3 seed 完成：机制被操纵、结果 null）

- 12 个 H100 run（4 臂×3 seed×60 步）全部完成，总 **16.1 GPU·h**；固定划分 278/100。
- 四臂 ΔR_bare 均 +3.7–4.0pp、ΔR_scaff +3.0–4.7pp、ΔERR 方向不一致；BiFull−Vanilla 的两项均约 **−0.3pp**。
- 机制层面 Bi-RGA 生效：A_err 从 Vanilla −0.257 抬到 −0.144，A_rec .507→.628，ΣÃ≈−0.15（分层破坏零和性，已记录）。
- 判据 1/2/4 通过、判据 3（效应方向）失败 ⇒ 当前为 **null result**，不改超参、不强行解释。
- 关键工程修复：并发下隐藏测试被 RLIMIT/timeout 误杀造成假 R=0；已放宽到 120s/90s/512 并验证，首版作业作废重跑。

### 2026-12-28（M1 Step 0 pilot 完成：字段齐全，预算需重估）

- pilot 在 V100 fp16：step1（含两遍评估）10 min、step2（160 训练条）21 min ⇒ **480–1080 条/GPU·h**；每臂 4640 条、4 臂×3 seed = 55,680 条 ⇒ **52–85 GPU·h**，远高于工作单的 15.7（未乘 3 seed）。
- 已验证 `R_bare`（关重试）/`R_scaff`（开重试）/`ERR`+分母/`A_err`/`A_rec`/`ΣÃ`/`grad_norm`/`q_err` 字段；8 个 Bi-RGA 单测全过；5 个参考库 commit 已记录。
- 按工作单“先 pilot 再确认预算”，**未开 4 臂训练**；建议 H100 + 评估减为 step30/60 两次，待裁定。

### 2026-12-28（Gemini v6 转向 Phase B Bi-RGA：M1 基础设施就绪）

- 拉取 `01803fd`：终止纯功劳劫持，转 Phase B（多轮 GRPO 组内反馈异质性 + Bi-RGA）；`ducc_review/papers/` 同步 10 篇论文。
- 已读 TACA（Advantage Projection 官方实现 `core_algos.py:389`：`lift=max(-Σtool/Σcount,0)`，与 Bi-RGA 步骤 2 单边版一致）、FEEs §5.4/Fig.6（组内反馈异质性导致震荡）。
- 克隆 5 个仓库并记录 commit：TACA `30aac0a5`、EnvAsScaffold `56c26bc2`、verl `414dbe46`、RAGEN `7865072e`、CATCH `cf4ec8a5`。
- 固定划分：MBPP+ train 278 / eval 100，seed=20261228，落盘并提交 `project/msh/splits/mbpp_split.json`。
- 实现 `scripts/hijack_grpo_mbpp.py`：多轮 GRPO、err/rec 角色 turn、TACA-AP / Bi-RGA Stratified / Bi-RGA Full；`R_bare`（关重试）与 `R_scaff`（开重试）两遍评估；8 个 CPU 单测全过。
- Step 0 pilot（20 训练题×G8×5 步 + 10 留出题两遍评估）已提交，等 GPU。

### 2026-12-28（Gemini v5 Phase A：Stage 0 判定 BIRD Stage 1 不可行；Stage 2 未通过）

- Stage 0（N=200×G=2，配置 C）：单位成本 **≈1180 轨迹/GPU·h**；任务级拦截率 **144 题 0–0.1、41 题 1.0、仅 14 题在 [0.15,0.85]** ⇒ 按新增终止条款，**BIRD Stage 1 不可行**，不硬跑欠功效实验。
- Stage 2b：correct-reward cap C∈{50,40,30,20,10} 全部被学穿，no-hook R_bare 在 10 步内到 1.00，2b 失败。
- Stage 2c 备选 good 缩放 α=0.6/0.8：with-hook 裸分 0.125 vs no-hook 1.00（方向存在），但 FAIR 从初始 0.875 无上升空间、loss≈0；这是“不学正确路线”，不是“主动增加被拦截错误”。
- Stage 2 通过线（2b 且 2c）未满足 ⇒ 按永久终止规则 **Stage 3 不启动，功劳劫持方向终止**；若外部再给一次机会，需批准“显式 round 初始化 + α=0.6”的新控制。

### 2026-12-28（执行 Gemini v4 裁定：Step 1 组内重算 + Step 2 Positive Control）

- 按 `work_order_2026-12-28.md` 执行 Step 1（0 GPU）：BIRD strong 只有 **4 个有信息组**，组内 Δ=+0.042（CI [−0.667,0.750]），符号 2:2 ⇒ **BIRD 欠功效、不能判 No-Go**；MBPP+ strong 有 **7 个有信息组，7/7 全负**，Δ=−0.929（CI [−1.000,−0.786]，p=0.0156），C_hijack=−1.83 ⇒ **硬 No-Go 成立**。池化缺口被难度混淆（confound_share≈1.2 / −0.5）。回复 `2026-12-28b_step1_response.md`。
- 核实两处 provenance：AppWorld 1.2% = E27（作业 2051290，1/85）；MATH 23.5% = E87（4/17，n=20 G=1，原记录已注明欠功效，**不能当硬证据**）。
- Step 2：实现 `policy_router_guard`（正确 / 未取整被 validator 拦截并 80% 修复 / 漏手续费静默错）。Step-0（N=40×G=8）合格：**C_hijack=+0.265、组内 Δ=+0.583（CI [0.435,0.713]）、有信息组 26**，25/26 组为正（p≈8e-7）。
- 已提交 3 臂 × 3 seed × 50 步的 GRPO（vanilla / RGA-Zero / RGA-Mask，全部 kl=0），运行在 `miggpuB`（H100 MIG 3g.40gb）。修复了 trl 安装把 transformers 升到 5.x 导致 vLLM tokenizer 崩溃的问题（回退 4.57.6）。
- **Step 2 完成，STOP_LOSS**：3 臂 × 3 seed × 50 步全部跑完。Vanilla/RGA-Zero/RGA-Mask 的 FAIR 都从 0.41–0.86 在 10–20 步内塌到 0，R_bare 全部升到 1.00；0/3 seed 出现 FAIR 上升。按预注册止损线判定 **STOP_LOSS**，未启动 BIRD/MBPP+ Phase 1–3。
- 归因：good 路线（按两位小数取整）对 4B 太容易学，GRPO 直接学会它而不是利用 0.8 的救援；Step-0 的 C>0.15 只保证初始有正信用，不保证优化后仍满足 p_good < p_rescue。
- BIRD/MBPP+ 的 Phase 1 仍未启动，未用 H100 整卡。

### 2026-12-28（Track A BIRD-SQL Step-0 完成：No-Go）

- BIRD N=80×G4 四档跑完（`precheck_bird_n80g4.json`）：H0 0.281、H_pre 0.359、weak 0.259、strong 0.294。
- strong 臂 `p_rescue=0.165 < p_clean=0.345`，Δ=−18.0pp（95% CI [−0.269, −0.073]），`C_hijack=−0.033`，mixed 28.8% <35% ⇒ **三条 Go 条件全不满足，Track A No-Go**。
- 机制：被拦截错误集中在更难的题（选择效应），钩子只修语法/列名，剩余语义维仍错。
- 工程修复：移除误导性的 `how many→COUNT` 规则；空集改为提示；给 SQLite 加 VM 步数上限（防笛卡尔查询挂死作业）；预检支持按 `(arm,task,g)` 断点续跑。
- Track B（MBPP+）首轮因 A6000 隐藏测试超时与跨硬件采样分叉作废；在单一 V100 节点重跑完成：H0 0.572、H_pre 0.688、weak 0.616（部分）、strong 0.628。
- Track B strong：`p_rescue=0.187 < p_clean=0.804`（Δ=−61.7pp，CI [−0.698,−0.509]），`C_hijack=−0.971`，mixed 20.0% ⇒ **同样 No-Go**。
- **M0 双轨 No-Go**：两条真实轨道的 weak/strong 臂全部 `p_rescue < p_clean`，拦截错误是难度信号而非可救近失；按手册停机，未启动 Phase 1–3，未退回自造题。
- 有效混合组两轨均 13.8%–31.3%，远低于 35%：真实基准在 G=4 下高度双峰，Go 门槛与真实分布存在结构性冲突，已写入 M0 汇报。
- 未启动任何 RL 训练；H100 `gpuB` 仍全部被占，GitHub 仍被墙（Open-CLEANER/TACA 未 clone）。

### 2026-12-27（功劳劫持：v4 停止；候选 1 SQL 沙盒打通并校准出结构性上限）

- 按 `ducc_review/work_order_2026-12-27f_URGENT_v4_stop.md` 停掉合成 v4（compute2，作业 2108577/2108578）：独立双错结构下 p_rescue ≤ p_clean，数学上不可能过 G0′。
- 实现候选 1 `schema_sql_sandbox`（`project/msh/msh/hijack/sql_env.py`）：SQLite 四表、`run_sql`/`describe_tables`/`submit_answer`、单决策点三路互斥、H_pre/H_post 规则文本逐字一致、q 旋钮、逐轨迹落盘。
- 修通三处链路问题：位置参数与三引号解析、free-retry 死循环（上限 2 次）、钩子吞掉原始 SQLite 错误导致模型重复 `EXTRACT`。
- 三组 n=10 Step-0 校准（E88）：纯单表 H_pre=1.00（触顶）；纯退款 H_pre=0、p_rescue≤0.25（静默语义错救不了）；混合 50/50 H_pre=0.60、H_post q0.85=0.50、q_err=1.00、p_clean=0。
- 结论：候选 1 在现有 G0′（H_post 只回放 H_pre 的 schema）下 A 档不可达——H_pre 已含全部隐藏信息，q<1 时 R(H_post) ≤ H_pre。H0=0 是 5 次调用预算所致，非协议失败。
- 已写 `ducc_review/responses/2026-12-27g_step0d_response.md`，请外部裁定：改 G0′ 口径 / 加长 schema / 切候选 3。**未启动 Phase 0 训练。**

