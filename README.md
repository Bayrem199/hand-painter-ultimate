# 🎨 Hand Painter — ULTIMATE EDITION

> Draw in the air with your hand. No mouse, no tablet — just your webcam and your fingers.

Built with **MediaPipe**, **OpenCV** and **Python**, featuring a dark neon UI with smooth animations, 6 hand gestures, real-time neon brush strokes, undo stack, eraser, and a built-in tutorial guide.

---

## ✨ Features

- 🖐 **Real-time hand tracking** via MediaPipe (21 landmarks)
- 🌈 **9 neon colors** + eraser with animated glow strokes
- 🎮 **6 smart gestures** — no button clicks needed
- 🖥 **Modern dark glassmorphism UI** — animated panel, toasts, cursor glow
- ↩️ **Undo stack** (30 levels)
- 💾 **Save your drawing** as PNG
- 📖 **Built-in animated guide** (press SPACE)

---

## 🖐 Gestures

| Gesture | Action |
|---|---|
| ☝️ Index finger only | **Draw** |
| ✌️ Index + Middle (V) | **Pause** / lift pen |
| 🤟 Index + Middle + Ring | **Eraser mode** |
| 🖐 Full open hand (≥4 fingers) | **Next color** |
| 👍 Thumb only | **Next brush size** |
| ✊ Fist held 1.5s | **Clear canvas** |

---

## ⌨️ Keyboard Shortcuts

| Key | Action |
|---|---|
| `SPACE` | Show / hide guide |
| `E` | Toggle eraser ON/OFF |
| `Z` | Undo |
| `C` | Clear canvas |
| `S` | Save drawing as PNG |
| `Q` / `Esc` | Quit |

---

## 🚀 Installation
```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/hand-painter-ultimate.git
cd hand-painter-ultimate

# 2. (Recommended) Create a virtual environment
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run!
python hand_painter.py
```

---

## 📦 Requirements
```
mediapipe>=0.10.0
opencv-python>=4.8.0
numpy>=1.24.0
```

---

## 💡 Tips for best results

- Use **good front lighting** for accurate hand detection
- Keep your hand **40–70 cm** from the camera
- **Slow movements** = clean strokes / **Fast** = dynamic lines
- Click the **left panel** with your mouse to select colors & tools too

---

## 🛠 Tech Stack

| Library | Role |
|---|---|
| `mediapipe` | Hand landmark detection (21 points) |
| `opencv-python` | Camera capture, drawing, UI rendering |
| `numpy` | Canvas buffer, image processing |

---

## 📸 Demo

> *(Add a screenshot or GIF of your app running here)*

---

## 📄 License

MIT License — free to use, modify and share.
