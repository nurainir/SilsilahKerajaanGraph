"""llm.py -- Klien DeepSeek melalui OpenRouter (API kompatibel OpenAI)."""
import os
from openai import OpenAI

# >>> client_a
BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
MODEL = os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-chat")  # DeepSeek V3 di OpenRouter


def get_client() -> OpenAI:
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("Set dulu: export OPENROUTER_API_KEY=sk-or-v1-...")
    return OpenAI(
        base_url=BASE_URL,
        api_key=key,
        default_headers={            # opsional, untuk leaderboard OpenRouter
            "HTTP-Referer": "https://contoh.ac.id/kuliah-knowledge-graph",
            "X-Title": "Kuliah KG - Silsilah Kerajaan",
        },
    )


# <<< client_a
# >>> client_b
def chat(messages: list[dict], **kwargs) -> str:
    """Satu panggilan chat completion; kembalikan teks jawaban."""
    resp = get_client().chat.completions.create(
        model=MODEL, messages=messages, temperature=kwargs.pop("temperature", 0.1), **kwargs
    )
    return resp.choices[0].message.content or ""
# <<< client_b


if __name__ == "__main__":
    print(chat([{"role": "user", "content": "Sebutkan tiga kerajaan besar Nusantara klasik, satu kalimat tiap kerajaan."}]))
