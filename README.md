<<<<<<< HEAD
# 🎨 Hand Painter — Dessin avec la main

Projet Python qui utilise ta **caméra** + **MediaPipe** pour détecter ta main et te laisser **dessiner dans les airs** !

---

## 📦 Installation

### 1. Ouvre VS Code dans ce dossier

```bash
cd hand_painter
code .
```

### 2. Crée un environnement virtuel (recommandé)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Installe les bibliothèques

```bash
pip install -r requirements.txt
```

---

## ▶️ Lancer le projet

```bash
python hand_painter.py
```

---

## 🖐️ Gestes de la main

| Geste | Action |
|-------|--------|
| ☝️ **1 doigt (index)** | Dessiner |
| ✌️ **2 doigts (index + majeur)** | Pause / lever le stylo |
| ✊ **Poing fermé** | Effacer tout le dessin |
| 👍 **Pouce seul** | Changer la taille du pinceau |

---

## 🖱️ Interface (barre gauche)

- **Clique** sur une couleur pour la sélectionner
- **Clique** sur "Gomme" pour effacer
- **Clique** sur les cercles pour changer la taille

---

## ⌨️ Raccourcis clavier

| Touche | Action |
|--------|--------|
| `Q` ou `Échap` | Quitter |
| `C` | Effacer le dessin |
| `S` | Sauvegarder le dessin (PNG) |

---

## 🎨 Couleurs disponibles

Rouge, Vert, Bleu, Jaune, Violet, Orange, Blanc, Cyan

---

## 🛠️ Structure du projet

```
hand_painter/
├── hand_painter.py    # Code principal
├── requirements.txt   # Bibliothèques nécessaires
└── README.md          # Ce fichier
```

---

## 💡 Conseils

- Assure-toi d'avoir **un bon éclairage** pour que MediaPipe détecte ta main correctement
- Garde ta main à **30-60 cm** de la caméra
- Dessine **lentement** pour avoir des traits plus précis
- Le **lissage** est intégré pour éviter les tremblements

---

## 🔧 Personnalisation (dans `hand_painter.py`)

```python
SMOOTHING = 0.4      # 0 = aucun lissage, 0.9 = très lissé
BRUSH_SIZES = [3, 6, 10, 16, 25]  # Tailles disponibles
```
=======
# hand-painter-ultimate
🎨 Draw in the air with your hand! Real-time AI painting app using MediaPipe hand tracking, OpenCV &amp; Python — neon UI, 6 smart gestures, undo, eraser, color palette &amp; more.
>>>>>>> e156e2ff2dc9fb5af11473094243f976492d1ad6
