import numpy as np
import cv2
from PIL import Image
from scipy import ndimage

SRC = r"d:/Desktop/Protfolio/images/profile.jpg"
OUT = r"d:/Desktop/Protfolio/images/profile.png"

img = cv2.imread(SRC)  # BGR
h, w = img.shape[:2]

# Rectangle that tightly bounds the subject but keeps outer fabric as definite background
x0, y0 = int(0.12 * w), int(0.04 * h)
x1, y1 = int(0.88 * w), int(0.97 * h)
rect = (x0, y0, x1 - x0, y1 - y0)

mask = np.zeros((h, w), np.uint8)
bgd = np.zeros((1, 65), np.float64)
fgd = np.zeros((1, 65), np.float64)

cv2.grabCut(img, mask, rect, bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
cv2.grabCut(img, mask, rect, bgd, fgd, 5, cv2.GC_INIT_WITH_MASK)

subject = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)

# clean: remove specks, keep largest component, fill holes
subject = cv2.morphologyEx(subject, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
subject = cv2.morphologyEx(subject, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=2)
n, lbl = cv2.connectedComponents(subject)
if n > 1:
    counts = np.bincount(lbl.ravel())
    counts[0] = 0
    subject = (lbl == counts.argmax()).astype(np.uint8)

# feather alpha
alpha = cv2.GaussianBlur(subject.astype(np.float32), (0, 0), 2.5)
alpha = np.clip((alpha - 0.15) / 0.7, 0, 1)
alpha = cv2.GaussianBlur(alpha, (0, 0), 1.0)
alpha = np.clip((alpha - 0.05) / 0.9, 0, 1)

# Theme background: dark vertical gradient + subtle radial orange glow (#ea580c)
rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32)
top, bot = np.array([12, 12, 12], np.float32), np.array([4, 4, 4], np.float32)
ygrad = np.linspace(0, 1, h)[:, None]
bg_img = top[None, None, :] * (1 - ygrad[..., None]) + bot[None, None, :] * ygrad[..., None]
bg_img = np.broadcast_to(bg_img, (h, w, 3)).copy()

yy, xx = np.mgrid[0:h, 0:w]
cx, cy = w * 0.5, h * 0.40
r = np.sqrt(((xx - cx) / (w * 0.6)) ** 2 + ((yy - cy) / (h * 0.6)) ** 2)
glow = np.clip(1 - r, 0, 1) ** 2.2
glow_color = np.array([234, 88, 12], np.float32)
bg_img = np.clip(bg_img + glow_color[None, None, :] * glow[..., None] * 0.40, 0, 255)

a3 = alpha[..., None]
out = rgb * a3 + bg_img * (1 - a3)
out = np.clip(out, 0, 255).astype(np.uint8)
Image.fromarray(out).save(OUT, quality=95)
print("saved", OUT, "subject_frac=", round(subject.mean(), 3))
