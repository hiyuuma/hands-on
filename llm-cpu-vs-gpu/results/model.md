# モデル選定記録

## 主モデル（CPU/GPU共通）

- リポジトリ: `unsloth/Qwen3-1.7B-GGUF`（Hugging Face、実在確認 2026-11-12）
- ファイル: `Qwen3-1.7B-Q4_K_M.gguf`
- サイズ: 1,107,409,472 bytes（約1.03 GiB）
- SHA256: `b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897`
- パラメータ数: 1.72B（llama-bench表示）、量子化: Q4_K_M
- ライセンス: Apache-2.0（ベースモデル Qwen/Qwen3-1.7B）

### 選定経緯

- 当初想定は公式 `Qwen/Qwen3-1.7B-GGUF` の Q4_K_M だったが、Hugging Face APIでファイル一覧を確認したところ、公式リポジトリには `Qwen3-1.7B-Q8_0.gguf` しか置かれていなかった（2026-11-12確認）。
- Q4_K_M で同一条件をそろえるため、同じベースモデルを Q4_K_M で配布している `unsloth/Qwen3-1.7B-GGUF` に切り替えた。Llama-3.2-3B への切替は不要だった。
- 取得は Hugging Face の resolve URL から curl で実施（VMのプロキシ経由で約2.4〜30MB/sと速度が大きく変動した）。

## 追加モデル（GPUのみ）

- リポジトリ: `unsloth/Qwen3-8B-GGUF`（実在確認 2026-11-12、ファイル一覧に `Qwen3-8B-Q4_K_M.gguf` を確認）
- ファイル: `Qwen3-8B-Q4_K_M.gguf`（約4.79GB。VMへはダウンロードせず、Modalコンテナ内から直接取得する方式にした。VMのプロキシ経由DLが約2.4MB/sまで低下し、約35分見込みだったため）

## 推論エンジン

- llama.cpp（git clone、commit は logs/llama_cpp_commit.txt に記録）
- CPU版: このVMで cmake Release ビルド（所要約30分。共有CPUのため遅い）
- GPU版: Modalコンテナ（nvidia/cuda:12.4.1-devel-ubuntu22.04）で GGML_CUDA=ON ビルド
