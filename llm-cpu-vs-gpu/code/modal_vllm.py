"""vLLM on Modal A100-40GB: 参考計測（llama.cpp CUDAビルドが失敗した場合の代替経路）。

同一モデル系統（Qwen3-1.7B / Qwen3-8B、ただしBF16・非量子化）で、
入力512トークン・出力128トークン固定の生成時間を測る。
実行: ~/.local/bin/modal run code/modal_vllm.py
"""
import time

import modal

app = modal.App("llm-vllm-bench")

image = modal.Image.debian_slim(python_version="3.12").pip_install("vllm==0.11.0", "transformers==4.55.4")

MODELS = ["Qwen/Qwen3-1.7B", "Qwen/Qwen3-8B"]


@app.function(image=image, gpu="A100-40GB", cpu=8, memory=32768, timeout=1800, scaledown_window=30)
def bench():
    import torch
    from vllm import LLM, SamplingParams

    print(f"GPU: {torch.cuda.get_device_name(0)}", flush=True)
    results = {}
    for model in MODELS:
        t0 = time.time()
        llm = LLM(model=model, max_model_len=4096, gpu_memory_utilization=0.90)
        load_sec = time.time() - t0
        tok = llm.get_tokenizer()
        seed = "人工知能は社会のさまざまな場面で使われています。"
        ids = tok(seed)["input_ids"]
        prompt_ids = (ids * (512 // len(ids) + 1))[:512]
        sp = SamplingParams(max_tokens=128, temperature=0.0, ignore_eos=True)
        # warmup
        llm.generate([{"prompt_token_ids": prompt_ids[:64]}], SamplingParams(max_tokens=8, temperature=0.0, ignore_eos=True))
        t1 = time.time()
        outs = llm.generate([{"prompt_token_ids": prompt_ids}], sp)
        gen_sec = time.time() - t1
        n_out = len(outs[0].outputs[0].token_ids)
        vram = torch.cuda.max_memory_allocated() / 2**30
        print(f"RESULT model={model} load_sec={load_sec:.1f} gen_wall_sec={gen_sec:.2f} "
              f"out_tokens={n_out} out_tok_s={n_out / gen_sec:.1f} peak_vram_gib={vram:.2f}", flush=True)
        results[model] = {"load_sec": load_sec, "gen_wall_sec": gen_sec, "out_tokens": n_out}
        del llm
        torch.cuda.empty_cache()
    return results


@app.local_entrypoint()
def main():
    start = time.time()
    print(f"LOCAL_START epoch={start}")
    bench.remote()
    print(f"LOCAL_TOTAL_SEC {time.time() - start:.1f}")
