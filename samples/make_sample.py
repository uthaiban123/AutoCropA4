"""Generate a synthetic 'document on a table' photo for testing."""

import os
import cv2
import numpy as np

os.makedirs(os.path.join(os.path.dirname(__file__)), exist_ok=True)

# Textured brown "table" background.
bg = np.full((900, 1200, 3), (60, 90, 130), dtype=np.uint8)
noise = np.random.randint(0, 25, bg.shape, dtype=np.uint8)
bg = cv2.add(bg, noise)

# A white page, drawn as a skewed quadrilateral (simulates perspective).
page = np.array([[300, 150], [950, 220], [880, 760], [240, 690]], dtype=np.int32)
cv2.fillConvexPoly(bg, page, (245, 245, 245))

# Fake text lines on the page.
for i in range(8):
    y = 230 + i * 55
    cv2.line(bg, (360, y), (820, y + 6), (40, 40, 40), 6)

out = os.path.join(os.path.dirname(__file__), "doc_on_table.jpg")
cv2.imwrite(out, bg)
print("wrote", out)
