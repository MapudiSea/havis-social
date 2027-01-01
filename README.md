# Havis social images

Public images used by Havis LinkedIn and Instagram posts, published through Buffer.

- `brand/` – the Havis logo
- `posts/` – one square (Instagram) and one landscape (LinkedIn) image per post
- `tools/render_3d.py` – realistic 3D posts (Blender/Cycles phone scene with the WhatsApp chat on screen, Havis colours): static images, or `--video` for a 19-second realistic video. Needs `pip install bpy --break-system-packages`. Uses `tools/scene3d/scene.py`.
- `tools/render.py` – renders a static post's images from a JSON spec (`python3 tools/render.py spec.json`)
- `tools/render_video.py` – renders a 16-second video post (square for LinkedIn, vertical for Instagram reels) from a JSON spec; `--check` draws key frames only
