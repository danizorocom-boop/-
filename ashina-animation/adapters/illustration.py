"""Иллюстрации пролога локальной открытой моделью Z-Image-Turbo (Tongyi-MAI, Apache-2.0). Работает и без видеокарты: на 4 ядрах с AMX картина 1920×1080 пишется минут за десять.
pip install torch diffusers transformers accelerate
python -m adapters.illustration --id P4 --seed 2                  # эскиз 1024×576 и чистовик 1920×1080
python -m adapters.illustration --id P4 --base my.png --strength .5   # прописать поверх своего эскиза
Тексты берутся из versions/v1_prologue/prompts/prompts.json. Любой другой генератор тоже годится: положите картинку в versions/v1_prologue/images/<id>.png."""
import argparse, gc, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REPO = 'Tongyi-MAI/Z-Image-Turbo'
def embed(text, dtype):
    """Текстовый кодировщик грузится отдельно и сразу выгружается: вместе с художником он не помещается в 16 ГБ."""
    import torch
    from transformers import AutoTokenizer, AutoModel
    tk = AutoTokenizer.from_pretrained(REPO, subfolder='tokenizer'); m = AutoModel.from_pretrained(REPO, subfolder='text_encoder', dtype=dtype, low_cpu_mem_usage=True).eval(); b = tk(tk.apply_chat_template([{'role': 'user', 'content': text}], tokenize=False, add_generation_prompt=True, enable_thinking=True), return_tensors='pt'); z = m(**b, output_hidden_states=True, use_cache=False).hidden_states[-2][0].clone(); del m; gc.collect(); return z
def main():
    a = argparse.ArgumentParser(); a.add_argument('--id', required=True); a.add_argument('--seed', type=int, default=2); a.add_argument('--steps', type=int, default=8); a.add_argument('--draft', default='1024x576'); a.add_argument('--final', default='1920x1088'); a.add_argument('--strength', type=float, default=.5); a.add_argument('--base'); a.add_argument('--out'); A = a.parse_args()
    import torch
    from PIL import Image
    from diffusers import ZImagePipeline, ZImageImg2ImgPipeline
    torch.set_grad_enabled(False); dt = torch.bfloat16; P = json.load(open(f'{ROOT}/versions/v1_prologue/prompts/prompts.json'))[A.id]; e = [embed(P['prompt'], dt)]; p = ZImagePipeline.from_pretrained(REPO, text_encoder=None, tokenizer=None, torch_dtype=dt); g = lambda: torch.Generator().manual_seed(A.seed); wh = lambda s: map(int, s.split('x'))
    if A.base: im = Image.open(A.base).convert('RGB')
    else: w, h = wh(A.draft); im = p(prompt_embeds=e, width=w, height=h, num_inference_steps=A.steps, guidance_scale=0., generator=g()).images[0]
    w, h = wh(A.final); p.vae.enable_tiling(); im = ZImageImg2ImgPipeline(**p.components)(prompt_embeds=e, image=im.resize((w, h), Image.LANCZOS), strength=A.strength, width=w, height=h, num_inference_steps=A.steps, guidance_scale=0., generator=g()).images[0]
    out = A.out or f'{ROOT}/versions/v1_prologue/images/{A.id}.png'; im.crop((0, (h-1080)//2, 1920, (h-1080)//2+1080)).save(out) if (w, h) == (1920, 1088) else im.save(out); print(out)
if __name__ == '__main__': main()
