import requests
import os
import json
import time

API_URL = "http://127.0.0.1:8000"

print("=====================================================")
print("    SAHAI Model Empirical Evaluation Benchmarker    ")
print("=====================================================")

# Ground truth datasets for verification
TEST_JOURNALS = [
    {"text": "I feel so hopeless. Nothing is going right in my life, and I can't find the energy to even get out of bed anymore.", "truth": "Seeking support (High Distress)"},
    {"text": "Today was a massive success! I finally got the promotion I've been working on for three years. I'm taking everyone out to dinner!!", "truth": "Thriving (Low Distress)"},
    {"text": "I'm a little nervous about my exams next week, but honestly I've studied hard and I just want to get it over with.", "truth": "Balancing (Mid Distress)"},
    {"text": "I've been crying for hours. Why does it hurt this much? I don't think I can keep going on like this.", "truth": "Seeking support (High Distress)"},
    {"text": "Had a lovely morning coffee with my mom. The weather is so nice right now.", "truth": "Thriving (Low Distress)"}
]

def test_text_accuracy():
    print("\n[Stage 1] Executing Text Journal Verification...")
    correct_labels = 0
    total = len(TEST_JOURNALS)
    
    for i, item in enumerate(TEST_JOURNALS):
        print(f"\n[{i+1}/{total}] Input: '{item['text'][:40]}...'")
        
        try:
            start = time.time()
            res = requests.post(f"{API_URL}/api/analyze", json={"text": item["text"]})
            latency = time.time() - start
            
            if res.status_code == 200:
                data = res.json()
                vibe = data.get("wellness_label", "Unknown")
                score = data.get("distress_pct", 0)
                
                print(f"   -> Detected: {vibe} ({score}%) | Ground Truth: {item['truth']}")
                print(f"   -> Top Emotion: {data.get('top_emotions', [{}])[0].get('emotion', 'None')}")
                print(f"   -> Latency: {round(latency, 2)}s")
                
                # Loose matching check
                if "Thriving" in vibe and "Thriving" in item['truth']: correct_labels += 1
                elif "support" in vibe and "support" in item['truth']: correct_labels += 1
                elif "Balancing" in vibe and "Balancing" in item['truth']: correct_labels += 1
                else:
                    print("   *** MISCLASSIFICATION ALERT ***")
                    
            else:
                print(f"   -> Failed: {res.text}")
        except Exception as e:
            print(f"   -> Connection Error: Ensure Server is running! {e}")
            return
            
    accuracy = (correct_labels / total) * 100
    print(f"\n[Validation Complete] Text Architecture Accuracy: {accuracy}%\n")


if __name__ == "__main__":
    print("WARNING: Before running, ensure your Uvicorn server is actively running!")
    print("If you have real video or audio files mapping to depression, they can be tested by extending this script using `requests.post(files=...)`.")
    
    test_text_accuracy()
    print("To test the Whisper audio pipeline natively, ensure you have .wav files saved locally!")
