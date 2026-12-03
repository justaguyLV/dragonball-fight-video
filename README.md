# Goku vs Moro – Dragon Ball Fight Video Generator

Auto-generates an epic Goku vs Moro fight animation using **Stable Diffusion** (anime model) + **FFmpeg**, entirely on GitHub Actions.

## Scenes
1. Goku powers up to Super Saiyan Blue
2. Moro appears – menacing planet-eating sorcerer
3. Goku charges at full speed
4. Fist clash / shockwave explosion
5. Moro drains Goku's energy
6. Goku awakens Ultra Instinct
7. Goku's decisive finishing blow
8. Moro defeated – Goku victorious

## Usage
1. **Actions** tab → **Generate Fight Video** → **Run workflow**
2. Leave defaults or tweak (steps, resolution, fps, seed)
3. Wait ~1-3 hours (CPU runner + 8 scenes)
4. Download the MP4 from the **goku-vs-moro-fight** artifact

## Notes
- Uses `Linaqruf/anything-v3.0` anime-style model (auto-fallback if unavailable)
- Each frame is generated independently; hold frames + flash transitions are added
- Output: MP4, H.264, downloadable artifact (kept 30 days)
