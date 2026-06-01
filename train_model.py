import cv2
import numpy as np
import os
import pandas as pd
import json

# ── Debug: show where Python is looking ──────────────────────────
print("Working directory:", os.getcwd())
print("Dataset folder exists:", os.path.exists("dataset"))
print("Contents of dataset/:", os.listdir("dataset") if os.path.exists("dataset") else "NOT FOUND")

# Load student data
df = pd.read_csv("student_data.csv")
print("Students in CSV:", df.to_dict("records"))

label_map = {}
faces = []
labels = []

for idx, row in df.iterrows():
    student_id = str(row["ID"]).strip()
    name = str(row["Name"]).strip()
    folder_name = f"{name}_{student_id}"
    folder_path = os.path.join("dataset", folder_name)

    print(f"\nLooking for folder: {folder_path}")
    print(f"Folder exists: {os.path.exists(folder_path)}")

    if not os.path.exists(folder_path):
        # Try to find a close match
        all_folders = os.listdir("dataset")
        print(f"Available folders: {all_folders}")
        continue

    image_files = os.listdir(folder_path)
    print(f"Images found: {len(image_files)} → {image_files}")

    label_map[idx] = f"{name} ({student_id})"

    for img_file in image_files:
        img_path = os.path.join(folder_path, img_file)
        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)

        if img is None:
            print(f"  Could not read: {img_path}")
            continue

        img_resized = cv2.resize(img, (200, 200))
        faces.append(img_resized)
        labels.append(idx)
        print(f"  ✓ Loaded: {img_file}")

print(f"\nTotal faces loaded: {len(faces)}")

if len(faces) == 0:
    print("\n❌ Still no faces found. Check the folder names above.")
    exit()

# Train
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.train(faces, np.array(labels))

os.makedirs("trainer", exist_ok=True)
recognizer.save("trainer/model.yml")

with open("trainer/label_map.json", "w") as f:
    json.dump(label_map, f)

print(f"\n✅ Training complete! {len(faces)} images, {len(label_map)} students.")