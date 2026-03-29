# SAHAI Video Phase: Facial Emotion Recognition (FER) Model Selection

To accurately map a user's micro-expressions (sadness, fear, neutral, joy) from a webcam feed, we must select an optimal Computer Vision architecture. Because this is for a real-time web application MVP, we are balancing **Accuracy vs Computational Load**.

## 1. DeepFace (All-in-One Framework) - *Recommended*
- **Architecture**: A lightweight wrapping framework around state-of-the-art vision models (VGG-Face, Facenet, RetinaFace). For emotion, it uses a deep CNN trained heavily on facial micro-expressions.
- **Pros**: It perfectly handles Face Detection, Face Alignment, and Emotion Classification in a single line of code (`DeepFace.analyze`). It is battle-tested in clinical research and highly robust against poor webcam lighting.
- **Cons**: Requires installing TensorFlow/Keras and OpenCV, which are heavy dependencies.

## 2. Hugging Face Vision Transformers (ViT)
- **Architecture**: Adapts the Transformer architecture (typically used for text) to grid-based image patches. 
- **Pros**: Achieves the absolute highest accuracy on complex emotional datasets (like AffectNet).
- **Cons**: They are massive and extremely slow. Running a 3-second video block (extracting 5 frames) through a ViT on a local machine without a dedicated GPU will stall the web application for 15+ seconds, ruining the user experience.

## 3. FER (Facial Expression Recognition Library)
- **Architecture**: A localized Python library that uses MTCNN or Haar Cascades for face detection, followed by a very simple Keras sequential CNN.
- **Pros**: Extremely fast and lightweight.
- **Cons**: Extremely unstable. It struggles to detect faces if the user is slightly turned away from the camera, and its emotional accuracy tops out at around ~65% on real-world datasets.

## 4. MediaPipe + Custom Classifier
- **Architecture**: Google's MediaPipe extracts 468 3D facial landmarks highly efficiently, and we train a Custom SVM/RandomForest on those geometric distances to classify emotion.
- **Pros**: The fastest possible architecture (runs effortlessly on edge devices/browsers).
- **Cons**: Requires us to manually build, train, and maintain our own custom geometric classification model, extending Phase 3 development unnecessarily when `DeepFace` exists natively.

---

## 🏆 The Verdict for SAHAI: DeepFace
To ensure SAHAI captures high-definition facial distress markers while maintaining a reasonable processing time, we will use **DeepFace**. 
When the user uses the Video Space, SAHAI will extract 5 frames from the video snippet, pass them through DeepFace, and average the expressions to generate the **Facial Distress Score**.
