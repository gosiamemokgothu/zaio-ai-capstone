from pathlib import Path
import httpx

URL = ('https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/'
       'resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf')
MODEL = Path('data/qwen.gguf')

if __name__ == '__main__':
    MODEL.parent.mkdir(exist_ok=True)
    temp = MODEL.with_suffix('.part')
    with httpx.stream('GET', URL, follow_redirects=True, timeout=120) as res:
        res.raise_for_status()
        with temp.open('wb') as out:
            for block in res.iter_bytes():
                out.write(block)
    with temp.open('rb') as f:
        if f.read(4) != b'GGUF' or temp.stat().st_size < 250_000_000:
            raise ValueError("Download incomplete")
    temp.replace(MODEL)
