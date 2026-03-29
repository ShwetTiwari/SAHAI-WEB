import os
import io
import tempfile
import numpy as np
import librosa
import soundfile as sf
import gc
import warnings
warnings.filterwarnings("ignore")
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from transformers import pipeline
from deep_translator import GoogleTranslator
from fpdf import FPDF

try:
    import cv2
    from deepface import DeepFace
    import tensorflow as tf
    VIDEO_ENABLED = True
except ImportError:
    print("[Backend] OpenCV or DeepFace not found. Running in LITE mode (Text+Audio only).")
    VIDEO_ENABLED = False

app = FastAPI(title="SAHAI Multimodal Ensemble MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("[Backend] Initializing Text Pipeline (DistilBERT)...")
text_classifier = pipeline("text-classification", model="bhadresh-savani/distilbert-base-uncased-emotion", top_k=None)
translator = GoogleTranslator(source='auto', target='en')
try:
    print("[Backend] Initializing Whisper Pipeline... (Downloading if first time)")
    whisper_recognizer = pipeline("automatic-speech-recognition", model="openai/whisper-tiny.en", device="cpu")
except Exception as e:
    print(f"[Warning] Failed to load Whisper: {e}")
    whisper_recognizer = None

def evaluate_text_emotions(text: str):
    """Translates to English and evaluates emotion probabilities."""
    english_text = translator.translate(text)
    print(f"[Translate] Original: '{text}' -> Translated: '{english_text}'")
    results = text_classifier(english_text)
    output = results[0] if isinstance(results[0], list) else results
    emotions = {item['label']: float(item['score']) for item in output}
    
    # Weighted Emotion Vectors to improve Accuracy:
    # DistilBERT uses Softmax, so probabilities always sum to exactly 1.0.
    # We take absolute weighted values rather than dividing by arbitrary anchors.
    # Sadness is a strong indicator of depression (1.0x)
    # Anger is moderate (0.8x)
    # Fear (Nervousness) is normal in daily life, so we dampen it to (0.4x)
    
    sadness_val = float(emotions.get("sadness", 0.0))
    fear_val = float(emotions.get("fear", 0.0))
    anger_val = float(emotions.get("anger", 0.0))
    
    distress_absolute = (sadness_val * 1.0) + (anger_val * 0.8) + (fear_val * 0.4)
    
    # If a prompt is 99% Fear, absolute distress becomes ~39.6%, which safely maps to "Balancing" instead of clinical "Severe Distress".
    distress_pct = float(distress_absolute * 100)
    return distress_pct, english_text, emotions

class TextRequest(BaseModel):
    text: str

@app.post("/api/analyze")
def analyze_text(req: TextRequest):
    if not req.text.strip(): return {"error": "Empty text"}
    try:
        distress_pct, eng_text, emotions = evaluate_text_emotions(req.text)
        sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
        
        if distress_pct > 60:
             wellness, vibe, msg = "Seeking support", "Heavy", "SAHAI hears your distress. It's okay to feel this way. Please remember to be gentle with yourself."
        elif distress_pct > 40:
             wellness, vibe, msg = "Balancing", "Mixed", "You seem to be carrying a lot today. Take a calming breath."
        else:
             wellness, vibe, msg = "Thriving", "Light", "Your words feel light and positive. Keep nurturing this energy!"
             
        return {
            "distress_pct": float(round(distress_pct, 1)),
            "wellness_label": wellness,
            "vibe": vibe,
            "supportive_message": msg,
            "text_processed": eng_text,
            "top_emotions": [{"emotion": k.capitalize(), "score": float(round(v * 100, 1))} for k, v in sorted_emotions[:3]]
        }
    except Exception as e: 
        import traceback; traceback.print_exc()
        return {"error": str(e)}

@app.post("/api/analyze-audio")
async def analyze_audio(file: UploadFile = File(...)):
    """Refactored Audio Endpoint (SpeechRecognition + Acoustic Tone)"""
    try:
        contents = await file.read()
        audio_stream = io.BytesIO(contents)
        audio_array, sr_rate = librosa.load(audio_stream, sr=16000)
        
        # 1. Acoustic Tone Extraction
        intervals = librosa.effects.split(audio_array, top_db=20)
        speech_length = sum([end - start for start, end in intervals]) / sr_rate
        total_length = len(audio_array) / sr_rate
        pause_ratio = 1.0 - (speech_length / total_length) if total_length > 0 else 0
        acoustic_distress = float(min(pause_ratio * 100 * 2, 100.0)) # High pausing = lethargy/hesitation
        
        # 2. Transcription via Whisper
        transcribed_text = ""
        emotions = {"sadness": acoustic_distress/100, "fear": 0.0}
        eng_txt = "(Audio unclear, evaluated pure acoustics)"
        combined_distress = acoustic_distress
        
        if whisper_recognizer:
            try:
                res = whisper_recognizer({"array": audio_array, "sampling_rate": sr_rate})
                transcribed_text = res.get("text", "").strip()
                print(f"[Whisper Audio] Transcription Success: '{transcribed_text}'")
            except Exception as e:
                print(f"[Audio] Whisper could not process audio: {e}")
                
        if transcribed_text and len(transcribed_text) > 3:
            text_distress, eng_txt, emotions = evaluate_text_emotions(transcribed_text)
            combined_distress = float((text_distress * 0.7) + (acoustic_distress * 0.3))
            
        sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
        
        if combined_distress > 60:
             wellness, vibe, msg = "Seeking support (Voice)", "Heavy", "Acoustic hesitation detected alongside heavy text. Take a deep breath."
        elif combined_distress > 40:
             wellness, vibe, msg = "Balancing (Voice)", "Mixed", "Your voice carries a balancing tone."
        else:
             wellness, vibe, msg = "Thriving (Voice)", "Light", "Your voice rings clearly and positively."
             
        return {
            "distress_pct": float(round(combined_distress, 1)),
            "wellness_label": wellness,
            "vibe": vibe,
            "supportive_message": msg,
            "text_processed": eng_txt,
            "acoustic_distress_pct": float(round(acoustic_distress, 1)),
            "top_emotions": [{"emotion": k.capitalize(), "score": float(round(v * 100, 1))} for k, v in sorted_emotions[:3]]
        }
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"error": str(e)}

@app.post("/api/analyze-video")
async def analyze_video(file: UploadFile = File(...)):
    """New DeepFace Video Extraction Endpoint"""
    if not VIDEO_ENABLED:
        return {"error": "Video processing is disabled in the Live Deployment Lite Tier (Text/Voice only)."}
        
    try:
        contents = await file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
            tmp.write(contents)
            tmp_path = tmp.name
            
        print(f"[Video] Saved temp video stream to {tmp_path}, extracting frames...")
        cap = cv2.VideoCapture(tmp_path)
        frames = []
        count = 0
        while cap.isOpened() and len(frames) < 3:
            ret, frame = cap.read()
            if not ret: break
            if count % 10 == 0:  # Take every 10th frame
                frames.append(frame)
            count += 1
        cap.release()
        os.remove(tmp_path)
        
        # Free memory forcibly before processing array
        gc.collect()
        if 'tf' in globals():
            tf.keras.backend.clear_session()
        
        if not frames:
            return {"error": "Failed to extract video frames for DeepFace."}
            
        emotion_scores = {'sad': 0.0, 'fear': 0.0, 'angry': 0.0, 'happy': 0.0, 'neutral': 0.0}
        valid_frames = 0
        for f in frames:
            try:
                rgb_f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
                res = DeepFace.analyze(rgb_f, actions=['emotion'], enforce_detection=False)
                if isinstance(res, list): res = res[0]
                em = res['emotion']
                for k in emotion_scores.keys():
                    if k in em: emotion_scores[k] += float(em[k])
                valid_frames += 1
            except Exception as e:
                pass
                
        if valid_frames == 0:
            return {"error": "No faces successfully recognized by DeepFace."}
            
        for k in emotion_scores: emotion_scores[k] = float(emotion_scores[k] / valid_frames)
        
        distress = float(emotion_scores['sad'] + emotion_scores['fear'] + emotion_scores['angry'])
        
        if distress > 60:
             wellness, vibe, msg = "Seeking support (Facial)", "Heavy", "DeepFace detects micro-expressions of sadness or fear. We see you."
        elif distress > 40:
             wellness, vibe, msg = "Balancing (Facial)", "Mixed", "Your expression holds a mix of tension."
        else:
             wellness, vibe, msg = "Thriving (Facial)", "Light", "Your expression maps to positive emotions!"
             
        return {
            "distress_pct": float(round(distress, 1)),
            "wellness_label": wellness,
            "vibe": vibe,
            "supportive_message": msg,
            "top_emotions": [
                {"emotion": "Sad", "score": float(round(emotion_scores['sad'], 1))},
                {"emotion": "Happy", "score": float(round(emotion_scores['happy'], 1))},
                {"emotion": "Neutral", "score": float(round(emotion_scores['neutral'], 1))}
            ]
        }
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"error": str(e)}

@app.post("/api/analyze-ensemble")
async def analyze_ensemble(
    text: str = Form(None),
    audio_file: UploadFile = File(None),
    video_file: UploadFile = File(None)
):
    """MASTER ENSEMBLE ENDPOINT (Text + Audio + Video)"""
    try:
        distress_scores = []
        emotions_pool = {}
        
        # --- 1. TEXT ---
        if text and text != "null":
            t_pct, eng_txt, t_emo = evaluate_text_emotions(text)
            distress_scores.append({'modality': 'Text', 'score': float(t_pct), 'weight': 0.4})
            for k, v in t_emo.items(): emotions_pool[k] = emotions_pool.get(k, 0.0) + float(v)
            
        # --- 2. AUDIO (Acoustic + Transcription) ---
        if audio_file:
            contents = await audio_file.read()
            audio_stream = io.BytesIO(contents)
            audio_array, sr_rate = librosa.load(audio_stream, sr=16000)
            
            # Acoustic Speed/Pauses
            intervals = librosa.effects.split(audio_array, top_db=20)
            speech_length = sum([end - start for start, end in intervals]) / sr_rate
            total_length = len(audio_array) / sr_rate
            pause_ratio = 1.0 - (speech_length / total_length) if total_length > 0 else 0
            a_pct = float(min(pause_ratio * 100 * 2, 100.0))
            
            # Transcription via Whisper
            if whisper_recognizer:
                try:
                    res = whisper_recognizer({"array": audio_array, "sampling_rate": sr_rate})
                    transcribed = res.get("text", "").strip()
                    if transcribed and len(transcribed) > 3:
                        at_pct, _, at_emo = evaluate_text_emotions(transcribed)
                        a_pct = float((a_pct + at_pct) / 2)
                        for k, v in at_emo.items(): emotions_pool[k] = emotions_pool.get(k, 0.0) + float(v)
                except Exception as e:
                    print(f"[Whisper Ens] Transcription failed: {e}")
            
            distress_scores.append({'modality': 'Audio', 'score': a_pct, 'weight': 0.3})
            
        # --- 3. VIDEO (DeepFace) ---
        if video_file and VIDEO_ENABLED:
            contents = await video_file.read()
            with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
                tmp.write(contents)
                tmp_path = tmp.name
                
            cap = cv2.VideoCapture(tmp_path)
            valid_frames = 0
            v_distress = 0.0
            while cap.isOpened() and valid_frames < 3:
                ret, frame = cap.read()
                if not ret: break
                if int(cap.get(cv2.CAP_PROP_POS_FRAMES)) % 10 == 0:
                    try:
                        rgb_f = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        res = DeepFace.analyze(rgb_f, actions=['emotion'], enforce_detection=False)
                        if isinstance(res, list): res = res[0]
                        v_distress += float(res['emotion'].get('sad', 0.0) + res['emotion'].get('fear', 0.0) + res['emotion'].get('angry', 0.0))
                        valid_frames += 1
                    except: pass
            cap.release()
            os.remove(tmp_path)
            
            # GC Flush
            gc.collect()
            if 'tf' in globals():
                tf.keras.backend.clear_session()
            
            if valid_frames > 0:
                v_distress = float(v_distress / valid_frames)
                distress_scores.append({'modality': 'Video', 'score': v_distress, 'weight': 0.3})
                emotions_pool['Facial Sad'] = v_distress/100
                
        # --- MATHEMATICAL AGGREGATION ---
        if not distress_scores:
            return {"error": "No sensory data received for ensemble."}
            
        total_weight = sum([d['weight'] for d in distress_scores])
        final_distress = float(sum([d['score'] * (d['weight'] / total_weight) for d in distress_scores]))
        
        # --- THERAPEUTICS & LOGIC ---
        therapeutics = None
        if final_distress > 60:
            wellness_label = "Seeking Support (Ensemble)"
            vibe = "Heavy"
            msg = "SAHAI has cross-referenced your textual meaning, vocal acoustics, and facial micro-expressions. We detect high distress."
            therapeutics = {
                "action": "pranayam",
                "message": "Let's reset your nervous system together. Follow the breathing circle on the screen. Inhale for 4 seconds, exhale for 4 seconds.",
                "joke": "Why don't scientists trust atoms? Because they make up everything!"
            }
        elif final_distress > 40:
            wellness_label = "Balancing (Ensemble)"
            vibe = "Mixed"
            msg = "Multimodal mapping shows that you are carrying mixed energy today. Be gentle with yourself."
            therapeutics = {
                "action": "affirmation",
                "message": "Affirmation: I am doing the best I can, and my best is perfectly enough for today."
            }
        else:
            wellness_label = "Thriving (Ensemble)"
            vibe = "Light"
            msg = "Across all vectors (Face, Voice, Text), SAHAI detects positive resonance!"
            
        sorted_emotions = sorted(emotions_pool.items(), key=lambda x: x[1], reverse=True)
            
        return {
            "distress_pct": float(round(final_distress, 1)),
            "wellness_label": wellness_label,
            "vibe": vibe,
            "supportive_message": msg,
            "therapeutics": therapeutics,
            "ensemble_breakdown": [{"modality": d['modality'], "score": float(round(d['score'], 1))} for d in distress_scores],
            "top_emotions": [{"emotion": k.capitalize(), "score": float(round(v * 100, 1))} for k, v in sorted_emotions[:3]]
        }
        
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"error": str(e)}

# --- PDF GENERATOR ---
class PDFRequest(BaseModel):
    mode: str
    distress_pct: float
    wellness_label: str
    message: str
    ensemble_breakdown: Optional[List[Dict[str, Any]]] = []
    top_emotions: Optional[List[Dict[str, Any]]] = []

@app.post("/api/generate-pdf")
def generate_pdf(req: PDFRequest):
    pdf = FPDF()
    pdf.add_page()
    
    # Title
    pdf.set_font("helvetica", "B", 24)
    pdf.set_text_color(45, 106, 79) # Haven green --gd
    pdf.cell(0, 15, "SAHAI Wellness Reflection", ln=1, align="C")
    
    # Subtitle Modality
    pdf.set_font("helvetica", "I", 14)
    pdf.set_text_color(82, 121, 111)
    pdf.cell(0, 10, f"Mode: {req.mode.capitalize()} Analysis", ln=1, align="C")
    
    pdf.ln(10)
    
    # Vibe Score
    pdf.set_font("helvetica", "B", 18)
    pdf.set_text_color(27, 67, 50)
    pdf.cell(0, 10, f"Vibe Score: {req.wellness_label} ({round(req.distress_pct)}% Distress)", ln=1)
    
    # Message Body
    pdf.set_font("helvetica", "", 12)
    pdf.set_text_color(45, 106, 79)
    pdf.multi_cell(0, 8, req.message)
    
    pdf.ln(10)
    
    # Top Emotions
    if req.top_emotions:
        pdf.set_font("helvetica", "B", 14)
        pdf.set_text_color(27, 67, 50)
        pdf.cell(0, 10, "Top Detected Emotions:", ln=1)
        
        pdf.set_font("helvetica", "", 12)
        pdf.set_text_color(82, 121, 111)
        for e in req.top_emotions:
            score = e.get("score", "N/A")
            pdf.cell(0, 8, f"   - {e.get('emotion')}: {score}%", ln=1)
            
    pdf.ln(5)
    
    # Modality Breakdown
    if req.ensemble_breakdown:
        pdf.set_font("helvetica", "B", 14)
        pdf.set_text_color(27, 67, 50)
        pdf.cell(0, 10, "Modality Vector Breakdown:", ln=1)
        
        pdf.set_font("helvetica", "", 12)
        pdf.set_text_color(82, 121, 111)
        for b in req.ensemble_breakdown:
            pdf.cell(0, 8, f"   - {b.get('modality')}: {round(b.get('score', 0))}% Distress", ln=1)
            
    pdf.ln(20)
    
    # Disclaimer Footnote
    pdf.set_font("helvetica", "I", 10)
    pdf.set_text_color(132, 169, 140)
    msg = "Disclaimer: SAHAI is a supportive AI companion, not a clinical psychiatric service. If you are going through a difficult time, please speak with someone you trust or a professional clinician."
    pdf.multi_cell(0, 6, msg)
    
    pdf_bytes = pdf.output(dest="S")
    return Response(
        content=bytes(pdf_bytes), 
        media_type="application/pdf", 
        headers={"Content-Disposition": "attachment; filename=SAHAI_Report.pdf"}
    )

# Serve frontend statically
frontend_path = os.path.join(os.path.dirname(__file__), "../frontend")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
