"""llama.cpp CUDA benchmark on Modal A100-40GB.

同一モデル・同一 llama-bench 条件で VM CPU と比較するためのスクリプト。
実行: ~/.local/bin/modal run code/modal_bench.py
"""
import subprocess
import time

import modal

app = modal.App("llm-cpu-vs-gpu-bench")

image = (
    modal.Image.from_registry(
        "nvidia/cuda:12.4.1-devel-ubuntu22.04", add_python="3.12"
    )
    .apt_install("git", "cmake", "build-essential", "curl", "ca-certificates")
    .run_commands(
        "ln -sf /usr/local/cuda/lib64/stubs/libcuda.so /usr/local/cuda/lib64/stubs/libcuda.so.1",
        "git clone --depth 1 https://github.com/ggml-org/llama.cpp.git /opt/llama.cpp",
        "cmake -S /opt/llama.cpp -B /opt/llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON -DLLAMA_CURL=OFF -DCMAKE_EXE_LINKER_FLAGS=-L/usr/local/cuda/lib64/stubs -DCMAKE_SHARED_LINKER_FLAGS='-L/usr/local/cuda/lib64/stubs -Wl,--no-as-needed -lcuda' -DCMAKE_EXE_LINKER_FLAGS_INIT=-Wl,-rpath-link,/usr/local/cuda/lib64/stubs",
        "cmake --build /opt/llama.cpp/build -j8 --target llama-bench llama-cli",
    )
)

MODELS = {
    "qwen3-1.7b": "https://huggingface.co/unsloth/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q4_K_M.gguf",
    "qwen3-8b": "https://huggingface.co/unsloth/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf",
}


def sh(cmd: str) -> str:
    print(f"$ {cmd}", flush=True)
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    text = out.stdout + out.stderr
    print(text, flush=True)
    return text


@app.function(image=image, gpu="A100-40GB", cpu=8, memory=16384, timeout=1800, scaledown_window=30)
def bench():
    t0 = time.time()
    print(f"FUNCTION_START epoch={t0}", flush=True)
    sh("nvidia-smi")
    results = {}
    for name, url in MODELS.items():
        path = f"/tmp/{name}.gguf"
        dl0 = time.time()
        sh(f"curl -L -o {path} {url} && ls -lh {path}")
        dl = time.time() - dl0
        out = sh(
            f"/usr/bin/time -v /opt/llama.cpp/build/bin/llama-bench "
            f"-m {path} -p 512 -n 128 -ngl 99 -r 3 2>&1"
        )
        results[name] = {"download_sec": dl, "bench_output": out}
    print(f"FUNCTION_TOTAL_SEC {time.time() - t0:.1f}", flush=True)
    return results


@app.local_entrypoint()
def main():
    start = time.time()
    print(f"LOCAL_START epoch={start}")
    bench.remote()
    print(f"LOCAL_TOTAL_SEC {time.time() - start:.1f}")
