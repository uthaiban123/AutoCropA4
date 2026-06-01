# AutoCrop

Automatically crop a document (paper) out of a photo and straighten it
(perspective correction / deskew). Right-click any `.jpg`, `.jpeg`, or `.png`
in Windows Explorer and choose **Auto Crop** — the detected page is saved next
to the original with a `_cropped` suffix.

> ตัดกระดาษ/เอกสารออกจากพื้นหลัง (เช่นโต๊ะ) อัตโนมัติ แล้วดึงภาพให้ตรง
> แค่คลิกขวาที่รูปแล้วเลือก **Auto Crop**

---

## For end users (no Python required)

1. Download `AutoCrop.exe` and `install.bat` from the
   [Releases](../../releases) page (keep them in the same folder).
2. Double-click **`install.bat`**.
3. Right-click a JPG/PNG and choose **Auto Crop** (just crop) or
   **Auto Crop + Scan** (crop + scanner-style clean-up).
   On Windows 11 it may be under **"Show more options"** (or press `Shift+F10`).

The result is saved beside the original: `photo.jpg` -> `photo_cropped.jpg`
(or `photo_scan.jpg` for the scan version). A small message box confirms.

To remove it later, run **`uninstall.bat`**.

### สำหรับผู้ใช้ทั่วไป (ไม่ต้องมี Python)

1. ดาวน์โหลด `AutoCrop.exe` และ `install.bat` จากหน้า Releases (วางไว้โฟลเดอร์เดียวกัน)
2. ดับเบิลคลิก `install.bat`
3. คลิกขวาที่รูป JPG/PNG แล้วเลือก **Auto Crop** (crop เฉย ๆ) หรือ
   **Auto Crop + Scan** (crop + ปรับสีให้เหมือนสแกน พื้นหลังขาวสะอาด)
   (Windows 11 อาจอยู่ใต้ **"Show more options"** หรือกด `Shift+F10`)

ไฟล์ผลลัพธ์จะถูกบันทึกข้างไฟล์เดิม เช่น `photo.jpg` -> `photo_cropped.jpg`
(หรือ `photo_scan.jpg` สำหรับเวอร์ชันสแกน) ถ้าต้องการถอนออก ให้รัน `uninstall.bat`

---

## How it works

```
load image (unicode-safe) -> downscale -> grayscale + blur + Canny
   -> find largest 4-point contour
      -> found: perspective transform (deskew) the full-res image
      -> not found: fall back to a bounding-box crop
   -> (optional) scan enhancement
   -> save <name>_cropped.<ext>  /  <name>_scan.<ext>
```

See [`autocrop/core.py`](autocrop/core.py) for the detection pipeline and the
tunable constants (`_WORKING_HEIGHT`, `_MIN_AREA_RATIO`, Canny thresholds).

### Scan enhancement (look like a real scanner)

[`autocrop/enhance.py`](autocrop/enhance.py) flattens uneven lighting/shadows,
pushes the paper to clean white, and sharpens text. Three looks:

| Mode | Result |
| --- | --- |
| `color` | clean white background, colors (stamps/ink) preserved — default |
| `gray` | neutral grayscale, shadows removed |
| `bw` | high-contrast black & white (binarized), crispest & smallest |

```bash
python -m autocrop.cli photo.jpg --scan        # color (default)
python -m autocrop.cli photo.jpg --scan gray
python -m autocrop.cli photo.jpg --scan bw
```

---

## For developers (run from source)

Requires Python 3.10+.

```bash
pip install -r requirements-dev.txt

# crop one image from the CLI
python -m autocrop.cli path\to\photo.jpg -q

# install / remove the right-click menu in dev mode (points to pythonw)
python -m autocrop.install install
python -m autocrop.install uninstall
```

### Build the standalone .exe

```bash
build.bat
```

This produces `dist\AutoCrop.exe`. Releases are also built automatically by
GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml))
whenever you push a tag like `v1.0.0`.

---

## Project layout

| Path | Purpose |
| --- | --- |
| `autocrop/core.py` | Detection + perspective crop logic |
| `autocrop/enhance.py` | Scanner-style color enhancement (color/gray/bw) |
| `autocrop/cli.py` | Entry point (`AutoCrop.exe`), CLI + register flags |
| `autocrop/install.py` | Add/remove the right-click menu (HKCU registry) |
| `autocrop/notify.py` | MessageBox notifications |
| `autocrop.spec` / `build.bat` | PyInstaller build |
| `install.bat` / `uninstall.bat` | One-click setup for end users |

---

## Notes & troubleshooting

- **Nothing happens / no menu:** make sure you ran `install.bat`, and look under
  "Show more options" on Windows 11.
- **"No document detected":** the photo needs a reasonably clear edge/contrast
  between the paper and the background. Try better lighting or a plainer surface.
- **Wrong area cropped:** tune `_MIN_AREA_RATIO` / Canny thresholds in
  `autocrop/core.py`.
- Place a custom `assets/icon.ico` before building to brand the exe and menu.

## License

[MIT](LICENSE)
