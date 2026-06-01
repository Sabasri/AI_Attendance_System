import cv2
import numpy as np
import pandas as pd
import json
import os
from datetime import datetime

# Load model and label map
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read("trainer/model.yml")

with open("trainer/label_map.json", "r") as f:
    label_map = {int(k): v for k, v in json.load(f).items()}

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# Attendance file for today
today = datetime.now().strftime("%Y-%m-%d")
attendance_file = f"attendance_{today}.csv"

if os.path.exists(attendance_file):
    att_df = pd.read_csv(attendance_file)
else:
    att_df = pd.DataFrame(columns=["Name", "ID", "Time"])

already_marked = set(att_df["Name"].tolist())

def mark_attendance(name, student_id):
    if name not in already_marked:
        now = datetime.now().strftime("%H:%M:%S")
        new_row = pd.DataFrame([{"Name": name, "ID": student_id, "Time": now}])
        new_row.to_csv(attendance_file, mode="a",
                       header=not os.path.exists(attendance_file), index=False)
        already_marked.add(name)
        print(f"✅ Marked present: {name} at {now}")
    else:
        print(f"⚠ Already marked: {name}")

# Start webcam
cam = cv2.VideoCapture(0)
CONFIDENCE_THRESHOLD = 70

print("🎥 Attendance system running... Press 'q' to quit.")

while True:
    ret, frame = cam.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_detector.detectMultiScale(gray, 1.3, 5)

    for (x, y, w, h) in faces:
        face_roi = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
        label_id, confidence = recognizer.predict(face_roi)

        if confidence < CONFIDENCE_THRESHOLD:
            label = label_map.get(label_id, "Unknown")
            # Extract name and ID from label like "saba (79)"
            name = label.split("(")[0].strip()
            sid  = label.split("(")[1].replace(")", "").strip()
            color = (0, 255, 0)   # green
            mark_attendance(name, sid)
            display = f"{name}  ({confidence:.0f})"
        else:
            name = "Unknown"
            color = (0, 0, 255)   # red
            display = "Unknown"

        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
        cv2.putText(frame, display,
                    (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, color, 2)

    cv2.imshow("AI Attendance System", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cam.release()
cv2.destroyAllWindows()
print(f"\n📋 Attendance saved to {attendance_file}")