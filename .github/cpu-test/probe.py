# Exercises the numpy / OpenCV code paths the app hits at start and while enhancing a page.
import sys
import numpy as np
print("numpy", np.__version__, getattr(np.core._multiarray_umath, "__cpu_baseline__", "?"),
      getattr(np.core._multiarray_umath, "__cpu_dispatch__", "?"), flush=True)
np.finfo(np.float16); np.finfo(np.float32); np.finfo(np.float64)
a = np.random.rand(300, 400).astype(np.float32)
float(np.log10(a + 1).sum()); float(np.sqrt(a).mean()); np.sort(a.ravel()); np.percentile(a, 90)
print("numpy ok", flush=True)
import cv2
print("cv2", cv2.__version__, flush=True)
img = (np.random.rand(600, 800, 3) * 255).astype(np.uint8)
g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
g = cv2.GaussianBlur(g, (5, 5), 0)
e = cv2.Canny(g, 50, 150)
cs, _ = cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10)
m = cv2.getPerspectiveTransform(np.float32([[0, 0], [799, 0], [799, 599], [0, 599]]),
                                np.float32([[10, 5], [780, 20], [790, 590], [5, 580]]))
cv2.warpPerspective(img, m, (800, 600)); cv2.resize(img, (400, 300), interpolation=cv2.INTER_AREA)
cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); cv2.medianBlur(g, 5)
cv2.imencode(".jpg", img); cv2.imencode(".png", img)
print("cv2 ok", flush=True)
print("PROBE PASSED", flush=True)
