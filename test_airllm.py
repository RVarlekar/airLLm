import sys
import traceback

import torch
from airllm import AutoModel


MODEL_ID = "Qwen/Qwen3-0.6B"
MAX_INPUT_LENGTH = 128
MAX_NEW_TOKENS = 60


def main():
    print(f"Python: {sys.version.split()[0]}")
    print(f"PyTorch: {torch.__version__}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    print(f"Loading model: {MODEL_ID} on CPU")

    # Explicitly select CPU: this PC has Intel UHD Graphics 770,
    # not an NVIDIA CUDA GPU.
    model = AutoModel.from_pretrained(
        MODEL_ID,
        device="cpu",
        dtype=torch.float32,
    )

    prompt = (
        "Explain what an AI coding assistant does "
        "in three short sentences."
    )

    inputs = model.tokenizer(
        [prompt],
        return_tensors="pt",
        return_attention_mask=False,
        truncation=True,
        max_length=MAX_INPUT_LENGTH,
        padding=False,
    )

    # Keep input tensors on CPU.
    input_ids = inputs["input_ids"].to("cpu")

    print("\nGenerating response...")
    with torch.inference_mode():
        result = model.generate(
            input_ids,
            max_new_tokens=MAX_NEW_TOKENS,
            use_cache=True,
            return_dict_in_generate=True,
        )

    response = model.tokenizer.decode(
        result.sequences[0],
        skip_special_tokens=True,
    )

    print("\n--- Model output ---")
    print(response)
    print("\nAirLLM CPU test completed.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nTest interrupted by user.")
        sys.exit(130)
    except Exception:
        print("\nAirLLM test failed. Full traceback:")
        traceback.print_exc()
        sys.exit(1)
