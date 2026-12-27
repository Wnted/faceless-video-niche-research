#!/bin/bash
# Starts an open model on this machine (GitHub: 4 cores, 15 GB). bash tools/llm_server.sh KEY  -> server on 127.0.0.1:8080, log in llm/server.log
# No account and no limit: llama.cpp and the model file are downloaded, then nothing leaves the machine.
set -eo pipefail
case "$1" in
  qwen9)    repo=unsloth/Qwen3.5-9B-GGUF;          want='Q4_K_M\.gguf$';;
  gptoss)   repo=ggml-org/gpt-oss-20b-GGUF;        want='^gpt-oss-20b.*\.gguf$';;
  gemma12)  repo=unsloth/gemma-4-12b-it-GGUF;      want='Q4_K_M\.gguf$';;
  granite)  repo=ibm-granite/granite-guardian-4.1-8b-GGUF; want='[qQ]4_[kK]_[mM]\.gguf$';;
  *) echo "unknown model $1"; exit 2;;
esac
mkdir -p llm/bin; cd llm
api=$(curl -sSf -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30")
bin=$(python3 -c 'import json,re,sys
for r in json.load(sys.stdin):
    for a in r["assets"]:
        if re.search(r"bin-ubuntu-x64\.(tar\.gz|zip)$", a["name"]): print(a["browser_download_url"]); sys.exit()
sys.exit("no llama.cpp file for ubuntu x64")' <<<"$api")
echo "llama.cpp: $bin"; curl -sSfL "$bin" -o "bin/${bin##*/}"
case "$bin" in *.zip) unzip -q "bin/${bin##*/}" -d bin;; *) tar xzf "bin/${bin##*/}" -C bin;; esac
file=$(curl -sSf "https://huggingface.co/api/models/$repo/tree/main" | WANT="$want" python3 -c 'import json,os,re,sys
f=[x for x in json.load(sys.stdin) if re.search(os.environ["WANT"],x["path"]) and "mmproj" not in x["path"]]
if not f: sys.exit("no model file")
f.sort(key=lambda x:x["size"]); print(f[0]["path"]); print(f[0]["path"],round(f[0]["size"]/1e9,1),"GB",file=sys.stderr)')
time curl -sSfL "https://huggingface.co/$repo/resolve/main/$file" -o model.gguf
srv=$(find bin -name llama-server -type f | head -1)
LD_LIBRARY_PATH=$(dirname "$srv") nohup "$srv" -m model.gguf --jinja -c 8192 -np 1 -t "$(nproc)" --host 127.0.0.1 --port 8080 > server.log 2>&1 &
for i in $(seq 100); do sleep 3; curl -sf http://127.0.0.1:8080/health >/dev/null && { echo "model ready after $((i*3)) s"; free -m | sed -n 2p; exit 0; }; done
tail -30 server.log; exit 1
