#!/bin/bash
#SBATCH -J base-serial4
#SBATCH -p gpuB
#SBATCH -N 1 -n 1 -c 8
#SBATCH --gres=gpu:1
#SBATCH --time=04:00:00
#SBATCH -o /seu_nvme/home/yaoli/220252280/MSH_extracted/MSH/project/msh/runs/base_serial4_%A.out
#SBATCH -e /seu_nvme/home/yaoli/220252280/MSH_extracted/MSH/project/msh/runs/base_serial4_%A.err
# Work order 2027-01-27 P3: base, --samples 1, run four times *serially* on one GPU.
# If the mean lands near 0.410 the batch decoding of --samples 4 changes the sampling
# distribution; if it lands near 0.370 the two 500x1 runs are the anomaly.
# Only --samples differs from the historical 500x1 configuration.
set -uo pipefail
MSH=/seu_nvme/home/yaoli/220252280/MSH_extracted/MSH
export VLLM_ATTENTION_BACKEND=${VLLM_ATTENTION_BACKEND:-XFORMERS}
export HOME="$MSH/envs/home" TMPDIR="$MSH/tmp" HF_HOME="$MSH/envs/cache/hf"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH="$MSH/third_party/TACA:$MSH/third_party/TACA/agent_system:$MSH/project/msh"
cd "$MSH/project/msh"
for i in 1 2 3 4; do
  date +"rep $i %F %T"
  "$MSH/envs/vllm/bin/python" -m scripts.math_eval --samples 1 --max-model-len 24576 \
    --out "runs/hijack_rl/base_serial_n1_rep${i}.json" || echo "REP $i FAILED"
done
date +"done %F %T"
