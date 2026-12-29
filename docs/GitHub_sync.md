# GitHub 同步与交接指南

> 适用：把本目录迁到新服务器后，继续与“外置大脑”（外部模型）通过 GitHub 协作。
> 当前快照对应 MSH 仓库提交 `770c26b`（2026-12-29）。

## 1. 仓库与角色

| 项 | 值 |
|---|---|
| 远程仓库 | `git@github.com:YUEcjy13/MSH.git` |
| 主分支 | `main` |
| 原服务器工作副本 | `/seu_nvme/home/yaoli/220252280/MSH_extracted/MSH` |
| Bi-RGA 独立仓库 | `git@github.com:YUEcjy13/Bi-RGA.git`（`https://github.com/YUEcjy13/Bi-RGA`），存本目录的 `code/docs/papers/results` |
| 专用 SSH key（原服务器） | `envs/ssh/id_ed25519_github`（**不在 git 里**，不要上传） |

协作方式：

1. **外置大脑**（外部模型）把工作单、论文、修正意见推到 `main`：`ducc_review/work_order_*.md`、`ducc_review/papers/`、`ducc_review/new_direction_*.md`。
2. **集群侧**（我们）在每次开工前 `git pull --rebase`，按工作单执行；完成后把回复写到 `ducc_review/responses/`，把结果/脚本/文档 commit 并 push。
3. 用户在新服务器上 `git clone`/`git pull` 即可拿到所有小文件；大文件（模型、数据集、third_party）不走 GitHub。

## 2. 什么走 GitHub、什么不走

**走 GitHub（必须提交）**

- `project/msh/msh/**/*.py`、`project/msh/scripts/*.py`、`project/msh/tests/*.py`
- `project/msh/splits/*.json`（如 `mbpp_split.json`）
- `ducc_review/*.md`（工作单、回复、playbook、方向文档）
- `ducc_review/papers/*.pdf`（19MB，允许）
- `document/progress.md`、`document/experiment_results.md` 等文本记录

**不走 GitHub（.gitignore 已排除）**

- `model/`、`dataset/`、`third_party/`、`envs/`
- `project/msh/runs/`、`project/msh/data/`
- `*.safetensors`、`*.bin`、`*.pt`、`*.pth`、`*.ckpt`
- 私有 SSH key（`envs/ssh/`、`.ssh/`）

提交前永远先看 `git status`；**不要** `git add -f` 大文件。

## 3. 新服务器初始化

### 3.1 生成并添加 SSH key

```bash
ssh-keygen -t ed25519 -C "birega@new-server" -f ~/.ssh/id_ed25519_github
cat ~/.ssh/id_ed25519_github.pub
```

把公钥加到 GitHub：**Settings → SSH and GPG keys → New SSH key**（或仓库 **Settings → Deploy keys**，勾选 “Allow write access”）。

```bash
git config --global user.name  "YUEcjy13"
git config --global user.email "YUEcjy13@users.noreply.github.com"
git config --global core.sshCommand "ssh -i ~/.ssh/id_ed25519_github -o IdentitiesOnly=yes"
ssh -T git@github.com     # 应显示 Hi YUEcjy13!
```

如果 GitHub 的 22 端口被墙，用 443：

```bash
ssh -T -p 443 git@ssh.github.com
# ~/.ssh/config:
# Host github.com
#   HostName ssh.github.com
#   Port 443
#   User git
#   IdentityFile ~/.ssh/id_ed25519_github
```

### 3.2 克隆或接管现有目录

```bash
git clone git@github.com:YUEcjy13/MSH.git
cd MSH
git log --oneline -5        # 应看到 3f76907 或更新
```

如果新服务器已有旧的 MSH 目录：

```bash
cd /path/to/MSH
git remote set-url origin git@github.com:YUEcjy13/MSH.git
git fetch origin
git status                  # 有本地改动先 commit 或 stash
git pull --rebase origin main
```

## 4. 日常同步流程（每次开工/收工）

```bash
cd MSH

# 1) 开工前：拉取外置大脑的最新工作单
git status                  # 必须干净，或先 stash
git fetch origin
git pull --rebase origin main
git log --oneline origin/main -5
ls -lt ducc_review/work_order_*.md | head

# 2) 执行实验/写代码（只改允许提交的文件）

# 3) 收工：提交并推送
git add project/msh/... ducc_review/responses/... document/...
git status                  # 确认没有 model/dataset/runs 被加入
git commit -m "清晰说明做了什么、关键数字、产物路径"
git push origin main
```

### 4.1 有冲突时

```bash
git pull --rebase origin main
# 解决冲突文件
git add <resolved files>
git rebase --continue
git push origin main
```

**禁止** `git push --force` 到 `main`；**禁止**改写外置大脑已推送的工作单历史。

### 4.2 并行/高风险改动

```bash
git switch -c feat/birega-m1b
# 开发、提交
git push -u origin feat/birega-m1b
# 需要时在 GitHub 开 PR，合并回 main
```

## 5. 与外置大脑的通信约定

- **工作单是权威**：`ducc_review/work_order_*.md` 由外置大脑推送；执行前先 pull，按文件里的步骤和判据做。
- **回复文件名**：`ducc_review/responses/YYYY-MM-DD[_后缀]_response.md`；写完立即 commit + push。
- **论文目录只读**：`ducc_review/papers/` 由外置大脑维护，不要改动；新增论文另开目录。
- **不要静默改结论**：如果发现工作单里的数字/公式有问题，在回复里单列“修正”，不要直接改工作单。
- **每次回复附产物路径**：`runs/hijack_rl/*.json` 等大文件不进 git，但要在回复里写清路径，便于新服务器从共享盘取。

## 6. Bi-RGA 快照如何通过 GitHub 同步

当前 `Bi-RGA/` 是**独立快照目录**，不是 MSH 仓库的一部分（它在 MSH 仓库之外）。两种做法：

### 方案 A（推荐）：给 Bi-RGA 单独建一个 GitHub 仓库

在 GitHub 新建空仓库 `YUEcjy13/Bi-RGA`，然后：

```bash
cd Bi-RGA
git init -b main
# .gitignore 已排除 models/ datasets/ third_party/ results/logs/
git add README.md .gitignore code docs papers results/hijack_rl manifest.sha256 sizes.txt
git commit -m "Bi-RGA snapshot: code, docs, papers, small results"
git remote add origin git@github.com:YUEcjy13/Bi-RGA.git
git push -u origin main
```

新服务器：

```bash
git clone git@github.com:YUEcjy13/Bi-RGA.git
# 然后按第 7 节单独传大文件
```

### 方案 B：并入 MSH 仓库

把 `Bi-RGA` 下的小文件复制到 MSH 仓库一个**未被 .gitignore 匹配**的目录（例如 `birega_snapshot/`；注意 `code/`、`paper/` 这类通配会匹配任意层级，需改名），再 commit/push。不推荐，容易与主仓库历史混淆。

> 注意：`Bi-RGA/code` 这个目录名会被 MSH 根 `.gitignore` 里的 `code/` 规则匹配；若要并入 MSH，必须换名（如 `birega_src/`）。

## 7. 大文件（模型/数据集/third_party）怎么传

GitHub 不适合传 37G 模型和 4G 数据集。用 rsync/scp 或共享存储：

```bash
# 从旧服务器推到新服务器（示例）
rsync -avP --partial \
  /seu_nvme/home/yaoli/220252280/MSH_extracted/Bi-RGA/models \
  user@new-server:/path/to/Bi-RGA/

rsync -avP --partial \
  /seu_nvme/home/yaoli/220252280/MSH_extracted/Bi-RGA/datasets \
  user@new-server:/path/to/Bi-RGA/

rsync -avP --partial \
  /seu_nvme/home/yaoli/220252280/MSH_extracted/Bi-RGA/third_party \
  user@new-server:/path/to/Bi-RGA/
```

传完校验：

```bash
# 文件数与字节数应分别与 sizes.txt 一致
find models datasets third_party -type f | wc -l
du -sb models datasets third_party
sha256sum -c manifest.sha256     # 小文件
```

`results/logs`（Slurm/vLLM 日志）默认被 `.gitignore` 排除；如要保留，单独 rsync。

## 8. 常见问题

| 现象 | 原因/处理 |
|---|---|
| `Permission denied (publickey)` | 新 key 未加到 GitHub，或 `core.sshCommand` 未指向正确 key |
| `Repository not found` | 无权限/仓库名错；确认账号 `YUEcjy13` 与仓库存在 |
| `git push` 被拒（non-fast-forward） | 先 `git pull --rebase origin main`，不要 force push |
| GitHub 22 端口超时 | 用 `ssh.github.com:443`；或按 `docs/proxy/` 配 SSH RemoteForward 代理 |
| `git status` 里出现 model/dataset | 立刻 `git restore --staged`，不要提交 |
| 误提交大文件 | 不要 force push；用 `git rm --cached` 后新提交，并通知外置大脑 |

## 9. 交接检查

- [ ] `ssh -T git@github.com` 返回 `Hi YUEcjy13!`
- [ ] `git log --oneline -1` 能看到 `3f76907` 或更新
- [ ] `git status` 干净
- [ ] `git pull --rebase origin main` 成功
- [ ] 能 push 一个空提交/小改动到测试分支（验证写权限）
- [ ] 大文件已用 rsync 传完，`sizes.txt` 对得上
- [ ] `python tests/test_birga.py` 8/8
