"""
Goku vs Moro – Dragon Ball Super fight video generator
Generates a sequence of anime-style frames with Stable Diffusion
then compiles them into an MP4 with FFmpeg.
"""
import os, json, time, subprocess, shutil, random
import torch
from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
from PIL import Image, ImageDraw, ImageFont

# ── CONFIG ──────────────────────────────────────────────────────────────────
MODEL_ID   = os.environ.get("MODEL", "Linaqruf/anything-v3.0")
WIDTH      = int(os.environ.get("WIDTH", "512"))
HEIGHT     = int(os.environ.get("HEIGHT", "512"))
STEPS      = int(os.environ.get("STEPS", "20"))
GUIDANCE   = float(os.environ.get("GUIDANCE", "8.5"))
FPS        = int(os.environ.get("FPS", "12"))
SEED       = int(os.environ.get("SEED", "-1"))
if SEED < 0:
    SEED = random.randint(0, 2**31 - 1)

QUALITY = ("masterpiece, best quality, ultra detailed, epic anime art, "
           "dramatic cinematic lighting, vibrant colors, sharp focus, "
           "Dragon Ball Super style, official anime art")
NEG     = ("lowres, bad anatomy, bad hands, text, watermark, blurry, "
           "worst quality, low quality, cropped, deformed, nsfw, extra limbs")

# ── FIGHT SCENES (prompt, caption, hold_frames) ──────────────────────────
SCENES = [
    ("Goku in Super Saiyan Blue transformation, power aura, dramatic energy explosion, "
     "standing on ruined Planet Earth, intense glowing eyes",
     "Goku powers up to SSB...", 2),

    ("Moro ancient evil sorcerer villain Dragon Ball Super, "
     "long white hair, sinister smirk, dark magic energy swirling, "
     "planet-eating aura, menacing",
     "Moro awaits his prey...", 2),

    ("Goku Super Saiyan Blue charging at Moro at extreme speed, "
     "speed lines, motion blur, shockwave, destroyed ground",
     "Goku charges in!", 2),

    ("Goku vs Moro intense fist clash, shockwave explosion, "
     "energy beams, glowing impact, Dragon Ball Super battle",
     "CLASH!", 3),

    ("Moro absorbing Goku's energy, dark tendrils, "
     "Goku screaming in pain, life force drain, ominous purple aura",
     "Moro drains Goku's power...", 2),

    ("Goku mastering Ultra Instinct Sign against Moro, "
     "silver hair, calm eyes, aura of silver-white energy, "
     "serene yet deadly, Dragon Ball Super style",
     "Goku: Ultra Instinct!", 3),

    ("Goku Ultra Instinct delivering final blow to Moro, "
     "massive energy shockwave, Moro defeated, planet cracking, "
     "blinding white light, epic climax",
     "Goku's finishing strike!", 3),

    ("Moro exploding in defeat, giant energy burst, "
     "dust and debris, Goku standing victorious, sunset sky",
     "VICTORY!", 4),
]

# ── LOAD MODEL ───────────────────────────────────────────────────────────
fallbacks = [MODEL_ID,
             "Linaqruf/anything-v3.0",
             "hakurei/waifu-diffusion",
             "runwayml/stable-diffusion-v1-5"]
pipe = None
used_model = None
for m in dict.fromkeys(fallbacks):
    try:
        print(f"⏳ Loading model: {m}", flush=True)
        pipe = StableDiffusionPipeline.from_pretrained(
            m, torch_dtype=torch.float32, safety_checker=None)
        used_model = m
        break
    except Exception as e:
        print(f"  ✗ {m}: {e}", flush=True)
if pipe is None:
    raise SystemExit("No model could be loaded.")

pipe.scheduler = DPMSolverMultistepScheduler.from_config(
    pipe.scheduler.config, use_karras_sigmas=True)
pipe.enable_attention_slicing()
pipe.to("cpu")
print(f"✔ Model loaded: {used_model}", flush=True)

# ── CAPTION HELPER ───────────────────────────────────────────────────────
def add_caption(img: Image.Image, text: str) -> Image.Image:
    img = img.copy()
    draw = ImageDraw.Draw(img)
    # simple outline text – no external font needed
    x, y = 12, img.height - 48
    for dx, dy in [(-2,0),(2,0),(0,-2),(0,2)]:
        draw.text((x+dx, y+dy), text, fill="black")
    draw.text((x, y), text, fill="white")
    return img

# ── GENERATE FRAMES ───────────────────────────────────────────────────────
os.makedirs("frames", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
frame_idx = 0

gen = torch.Generator("cpu").manual_seed(SEED)
for scene_i, (prompt, caption, hold) in enumerate(SCENES):
    full_prompt = f"{prompt}, {QUALITY}"
    print(f"\n🎨 Scene {scene_i+1}/{len(SCENES)}: {caption}", flush=True)
    t0 = time.time()
    img = pipe(full_prompt, negative_prompt=NEG,
               num_inference_steps=STEPS,
               width=WIDTH, height=HEIGHT,
               guidance_scale=GUIDANCE,
               generator=gen).images[0]
    print(f"   rendered in {time.time()-t0:.0f}s", flush=True)

    img_cap = add_caption(img, caption)

    # save base frame
    base_path = f"frames/frame_{frame_idx:04d}.png"
    img_cap.save(base_path)
    frame_idx += 1

    # duplicate for hold duration (each held frame = 1/FPS s)
    for _ in range(hold - 1):
        shutil.copy(base_path, f"frames/frame_{frame_idx:04d}.png")
        frame_idx += 1

    # optional fast transition: slightly brightened copy
    bright = Image.blend(img_cap, Image.new("RGB", img_cap.size, (255,255,255)), 0.25)
    bright.save(f"frames/frame_{frame_idx:04d}.png")
    frame_idx += 1

print(f"\n✔ {frame_idx} frames generated", flush=True)

# ── COMPILE VIDEO ─────────────────────────────────────────────────────────
out_path = "outputs/goku_vs_moro.mp4"
cmd = [
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", "frames/frame_%04d.png",
    "-vf", f"scale={WIDTH}:{HEIGHT}:flags=lanczos,format=yuv420p",
    "-c:v", "libx264",
    "-crf", "20",
    "-preset", "fast",
    "-movflags", "+faststart",
    out_path
]
print("🎬 Compiling video with FFmpeg...", flush=True)
subprocess.run(cmd, check=True)
print(f"✔ Video saved: {out_path}", flush=True)

# ── METADATA ─────────────────────────────────────────────────────────────
meta = {
    "model": used_model, "steps": STEPS, "guidance": GUIDANCE,
    "width": WIDTH, "height": HEIGHT, "fps": FPS, "seed": SEED,
    "frames": frame_idx, "scenes": len(SCENES)
}
with open("outputs/metadata.json", "w") as f:
    json.dump(meta, f, indent=2)
print("Done!", flush=True)
