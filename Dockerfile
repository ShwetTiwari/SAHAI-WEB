# Use Python 3.11 as a stable base image
FROM python:3.11-slim

# Set working directory inside the container
WORKDIR /app

# Install system dependencies required by OpenCV (DeepFace) and Librosa/Whisper
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy backend requirements first to leverage Docker layer caching
COPY backend/requirements.txt ./requirements.txt

# Install python dependencies natively
RUN pip install --no-cache-dir -r requirements.txt

# Create cache directory for HuggingFace models so they don't block boot permissions
ENV TRANSFORMERS_CACHE=/app/.cache/huggingface
ENV DEEPFACE_HOME=/app/.cache
RUN mkdir -p /app/.cache/huggingface /app/.cache/deepface && chmod -R 777 /app/.cache

# Copy the actual project logic and HTML files
COPY backend/ backend/
COPY frontend/ frontend/

# Ensure all files are perfectly readable inside Hugging Face Sandbox
RUN chmod -R 755 /app

# Hugging Face enforces Port 7860 dynamically
EXPOSE 7860

# We invoke uvicorn and explicitly point the module path to "backend.main:app"
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7860"]
