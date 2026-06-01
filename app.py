import cv2
import numpy as np
import os
import pandas as pd
import json

print("Working directory:", os.getcwd())

df = pd.read_csv("student_data.csv")
df.columns = df.columns.str.strip()
print("Students found in CSV:")
print(df)

label_map = {}
faces = []
labels = []

for idx, row in df.iterrows():
    student_id = str(row["ID"]).strip()
    name = str(row["Name"]).strip()
    folder_name = f"{name}_{student_id}"
    folder_path = os.path.join("dataset", folder_name)

    print(f"\n── {name} ({student_id}) ──")
    print(f"   Folder: {folder_path}")
    print(f"   Exists: {os.path.exists(folder_path)}")

    if not os.path.exists(folder_path):
        print(f"   ⚠ Folder not found! Skipping.")
        continue

    image_files = [f for f in os.listdir(folder_path)
                   if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    print(f"   Images found: {len(image_files)}")

    if len(image_files) == 0:
        print(f"   ⚠ No images! Run app.py again for this student.")
        continue

    label_map[str(idx)] = f"{name} ({student_id})"
    loaded = 0

    for img_file in image_files:
        img_path = os.path.join(folder_path, img_file)
        img = cv2.imread(img_path)

        if img is None:
            print(f"   ✗ Cannot read: {img_file}")
            continue

        # Handle both color and grayscale images
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img

        gray_resized = cv2.resize(gray, (200, 200))
        faces.append(gray_resized)
        labels.append(idx)
        loaded += 1

    print(f"   ✓ Loaded {loaded} images")

print(f"\nTotal faces: {len(faces)} | Students: {len(label_map)}")

if len(faces) == 0:
    print("❌ No faces loaded. Check folders above.")
    exit()

# Train
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.train(faces, np.array(labels))

os.makedirs("trainer", exist_ok=True)
recognizer.save("trainer/model.yml")

with open("trainer/label_map.json", "w") as f:
    json.dump(label_map, f)

print("\n✅ Training complete!")
print(f"   Students trained: {list(label_map.values())}")
print(f"   Model saved → trainer/model.yml")