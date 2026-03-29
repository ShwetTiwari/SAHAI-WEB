// INTERSECTION OBSERVER FOR SCROLL ANIMATIONS
const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if(entry.isIntersecting) {
            entry.target.classList.add('vis');
        }
    });
}, { threshold: 0.1 });

// SECTION & ORB LOGIC
document.querySelectorAll('.sec').forEach(sec => observer.observe(sec));
window.addEventListener('scroll', () => {
    let current = '';
    const secs = document.querySelectorAll('.sec');
    const scrollY = window.pageYOffset;
    secs.forEach(sec => {
        const top = sec.offsetTop - 200;
        if(scrollY >= top) current = sec.getAttribute('id');
    });
    
    document.querySelectorAll('.ndot').forEach(b => {
        b.classList.remove('on');
        const sid = ['s-hero','s-well','s-analyze','s-res'];
        if(current && b === document.querySelectorAll('.ndot')[sid.indexOf(current)]) {
            b.classList.add('on');
        }
    });
});

// UI DYNAMICS
const msgBox = document.getElementById('therapy-content');
const therapyCard = document.getElementById('therapy-card');
const jokes = [
    "Why don't scientists trust atoms? Because they make up everything!",
    "I'm reading a book on anti-gravity. It's impossible to put down!",
    "Parallel lines have so much in common. It's a shame they'll never meet."
];
const affirmations = [
    "I am doing the best I can with what I have right now.",
    "My worth is not defined by my productivity.",
    "I am allowed to take up space and express my needs.",
    "This feeling is only temporary, and I will be okay."
];

function loadMeme() {
    document.querySelector('#meme-c .mt').innerText = "Vibe check";
    document.querySelector('#meme-c .mb').innerText = jokes[Math.floor(Math.random() * jokes.length)];
}

function loadAffirmation() {
    const card = document.getElementById('aff-txt');
    card.style.opacity = '0';
    setTimeout(() => {
        card.innerText = affirmations[Math.floor(Math.random() * affirmations.length)];
        card.style.opacity = '1';
    }, 280);
}

// BOX BREATHING LOGIC
let bInterval = null;
function startBreathing() {
    const ring = document.getElementById('bring');
    const txt = document.getElementById('btxt');
    const btn = document.getElementById('bbtn');
    if(bInterval) {
        clearInterval(bInterval);
        bInterval = null;
        ring.className = 'bring exh';
        txt.innerText = 'Ready';
        btn.innerText = 'Start';
        return;
    }
    btn.innerText = 'Stop';
    const cycle = () => {
        txt.innerText = 'Breathe in...';
        ring.className = 'bring inh';
        setTimeout(() => {
            txt.innerText = 'Hold...';
            setTimeout(() => {
                txt.innerText = 'Breathe out...';
                ring.className = 'bring exh';
            }, 4000); // fold wait
        }, 4000); // file wait
    };
    cycle();
    bInterval = setInterval(cycle, 14000); // 4 in + 4 hold + 6 out
}

function saveGratitude() {
    document.getElementById('gsav').style.display='block';
    setTimeout(() => {
        document.getElementById('gsav').style.display='none';
        document.getElementById('ginp').value='';
    }, 2000);
}

// INITIALIZE WIDGETS
document.addEventListener('DOMContentLoaded', () => {
    loadMeme();
    loadAffirmation();
});

// MULTIMODAL DETECTION ENGINE
const tabText = document.getElementById('tab-text');
const tabVoice = document.getElementById('tab-voice');
const tabVid = document.getElementById('tab-video');
const tabEns = document.getElementById('tab-ensemble');

const uiText = document.getElementById('mode-text-ui');
const uiVoice = document.getElementById('mode-voice-ui');
const uiVideo = document.getElementById('mode-video-ui');
const uiEns = document.getElementById('mode-ensemble-ui');

const micStatus = document.getElementById('mic-active');
const camStatus = document.getElementById('cam-active');
const camWaitStatus = document.getElementById('cam-active-off');
const webcamFeed = document.getElementById('webcam-feed');
const videoPlayback = document.getElementById('video-playback');
const webCamInd = document.getElementById('crec-ind');
const recTimer = document.getElementById('rec-timer');
const analyzeBtn = document.getElementById('analyze-btn');
const loadingOverlay = document.getElementById('loading-overlay');

let currentMode = 'text';
let cameraStream = null;
let mediaRecorder = null;
let vidMediaRecorder = null;
let isRecording = false;

let audioChunks = [];
let videoChunks = [];
let audioBlob = null;
let videoBlob = null;

// The maximum recording limit in ms (2 minutes)
const MAX_RECORDING_MS = 120000; 
let recordingTimerTick = null;
let recordingStartTime = 0;

function resetAllTabs() {
    [tabText, tabVoice, tabVid, tabEns].forEach(t => t.classList.remove('on'));
    [uiText, uiVoice, uiVideo, uiEns].forEach(u => u.style.display = 'none');
    
    // Stop feeds
    if(cameraStream) {
        cameraStream.getTracks().forEach(t => t.stop());
        cameraStream = null;
    }
    webcamFeed.style.display = 'none';
    videoPlayback.style.display = 'none';
    camStatus.style.display = 'none';
    micStatus.style.display = 'none';
    camWaitStatus.innerText = "Mode changed. Sensors offline.";
    camWaitStatus.style.display = 'block';
    
    webCamInd.style.display = 'none';
    clearInterval(recordingTimerTick);
}

async function startCamera(audioEnable=false) {
    try {
        if(cameraStream) {
            cameraStream.getTracks().forEach(t=>t.stop());
        }
        cameraStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: audioEnable });
        webcamFeed.srcObject = cameraStream;
        webcamFeed.style.display = 'block';
        videoPlayback.style.display = 'none';
        
        camStatus.style.display = 'flex';
        if(audioEnable) micStatus.style.display = 'flex';
        camWaitStatus.style.display = 'none';
    } catch(e) {
        console.error("Camera access denied", e);
        alert("Please allow sensor access for SAHAI to evaluate you securely.");
    }
}

// Tab Switching
tabText.addEventListener('click', () => {
    resetAllTabs();
    currentMode = 'text';
    tabText.classList.add('on');
    uiText.style.display = 'block';
    document.getElementById('mode-text').innerText = "Text Journal Mode";
});

tabVoice.addEventListener('click', () => {
    resetAllTabs();
    currentMode = 'voice';
    tabVoice.classList.add('on');
    uiVoice.style.display = 'block';
    document.getElementById('mode-text').innerText = "Acoustic Tuning Mode";
    camWaitStatus.innerText = "Ready to record Microphone.";
});

tabVid.addEventListener('click', async () => {
    resetAllTabs();
    currentMode = 'video';
    tabVid.classList.add('on');
    uiVideo.style.display = 'block';
    document.getElementById('mode-text').innerText = "Facial Micro-Expression Mode";
    await startCamera(false);
});

tabEns.addEventListener('click', async () => {
    resetAllTabs();
    currentMode = 'ensemble';
    tabEns.classList.add('on');
    uiEns.style.display = 'block';
    document.getElementById('mode-text').innerText = "Master Meta-Ensemble";
    await startCamera(true);
});

// Update Timer UI
function updateTimerUI() {
    let now = Date.now();
    let diff = now - recordingStartTime;
    if(diff > MAX_RECORDING_MS) diff = MAX_RECORDING_MS;
    
    let seconds = Math.floor(diff / 1000);
    let mins = Math.floor(seconds / 60);
    let secs = seconds % 60;
    
    recTimer.innerText = `REC ${mins}:${secs.toString().padStart(2,'0')} / 2:00`;
}

// --- Audio Only Recording ---
const authVoiceBtn = document.getElementById('record-audio-btn');
authVoiceBtn.addEventListener('click', async () => {
    if(!isRecording) {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            
            mediaRecorder.ondataavailable = e => { if (e.data.size > 0) audioChunks.push(e.data); };
            mediaRecorder.onstop = async () => {
                const webmBlob = new Blob(audioChunks, { type: 'audio/webm' });
                // Transcode to WAV exactly as we did before to bypass ffmpeg
                const audioContext = new (window.AudioContext || window.webkitAudioContext)({sampleRate: 16000});
                const arrayBuffer = await webmBlob.arrayBuffer();
                const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
                const pcmData = audioBuffer.getChannelData(0);
                const wavBuffer = new ArrayBuffer(44 + pcmData.length * 2);
                const view = new DataView(wavBuffer);
                const writeString = (v, offset, str) => { for (let i = 0; i < str.length; i++) v.setUint8(offset + i, str.charCodeAt(i)); };
                
                writeString(view, 0, 'RIFF'); view.setUint32(4, 36 + pcmData.length * 2, true);
                writeString(view, 8, 'WAVE'); writeString(view, 12, 'fmt '); view.setUint32(16, 16, true);
                view.setUint16(20, 1, true); view.setUint16(22, 1, true);
                view.setUint32(24, 16000, true); view.setUint32(28, 16000 * 2, true);
                view.setUint16(32, 2, true); view.setUint16(34, 16, true);
                writeString(view, 36, 'data'); view.setUint32(40, pcmData.length * 2, true);
                
                let offset = 44;
                for (let i = 0; i < pcmData.length; i++, offset += 2) {
                    let s = Math.max(-1, Math.min(1, pcmData[i]));
                    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
                }
                
                audioBlob = new Blob([view], { type: 'audio/wav' });
                document.getElementById('audio-status').innerText = 'Audio captured! Ready to analyze.';
                micStatus.style.display = 'none';
                camWaitStatus.style.display = 'block';
                camWaitStatus.innerText = "Recording processed.";
                stream.getTracks().forEach(t => t.stop());
            };
            
            audioChunks = [];
            mediaRecorder.start();
            isRecording = true;
            authVoiceBtn.classList.add('on');
            document.getElementById('audio-status').innerText = 'Recording voice... Tap to stop (Max 2 mins)';
            micStatus.style.display = 'flex';
            camWaitStatus.style.display = 'none';
            
            recordingStartTime = Date.now();
            recordingTimerTick = setInterval(() => {
                updateTimerUI();
                if(Date.now() - recordingStartTime >= MAX_RECORDING_MS) {
                    authVoiceBtn.click(); // auto stop
                }
            }, 1000);
            
        } catch(e) { console.error(e); }
    } else {
        mediaRecorder.stop();
        clearInterval(recordingTimerTick);
        isRecording = false;
        authVoiceBtn.classList.remove('on');
    }
});

// --- Video / Ensemble Recording ---
async function handleVidEnsRecord(btn, statusLabelId) {
    if(!isRecording) {
        if(!cameraStream) await startCamera(currentMode === 'ensemble');
        
        vidMediaRecorder = new MediaRecorder(cameraStream, { mimeType: 'video/webm' });
        vidMediaRecorder.ondataavailable = e => { if (e.data.size > 0) videoChunks.push(e.data); };
        
        vidMediaRecorder.onstop = async () => {
            document.getElementById(statusLabelId).innerText = 'Processing blob...';
            videoBlob = new Blob(videoChunks, { type: 'video/webm' });
            
            if(currentMode === 'ensemble') {
                // Dual extract audio for the backend
                try {
                    const audioContext = new (window.AudioContext || window.webkitAudioContext)({sampleRate: 16000});
                    const arrayBuffer = await videoBlob.arrayBuffer();
                    const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
                    const pcmData = audioBuffer.getChannelData(0);
                    const wavBuffer = new ArrayBuffer(44 + pcmData.length * 2);
                    const view = new DataView(wavBuffer);
                    const writeString = (v, offset, str) => { for (let i = 0; i < str.length; i++) v.setUint8(offset + i, str.charCodeAt(i)); };
                    
                    writeString(view, 0, 'RIFF'); view.setUint32(4, 36 + pcmData.length * 2, true);
                    writeString(view, 8, 'WAVE'); writeString(view, 12, 'fmt '); view.setUint32(16, 16, true);
                    view.setUint16(20, 1, true); view.setUint16(22, 1, true);
                    view.setUint32(24, 16000, true); view.setUint32(28, 16000 * 2, true);
                    view.setUint16(32, 2, true); view.setUint16(34, 16, true);
                    writeString(view, 36, 'data'); view.setUint32(40, pcmData.length * 2, true);
                    
                    let offset = 44;
                    for (let i = 0; i < pcmData.length; i++, offset += 2) {
                        let s = Math.max(-1, Math.min(1, pcmData[i]));
                        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
                    }
                    audioBlob = new Blob([view], { type: 'audio/wav' });
                } catch(e) { console.error("Extract failed", e); }
            }
            
            webcamFeed.style.display = 'none';
            videoPlayback.style.display = 'block';
            videoPlayback.src = URL.createObjectURL(videoBlob);
            webCamInd.style.display = 'none';
            document.getElementById(statusLabelId).innerText = 'Footage captured. Ready to analyze.';
            
            if(cameraStream) {
                cameraStream.getTracks().forEach(t=>t.stop());
                cameraStream = null;
            }
        };
        
        videoChunks = [];
        vidMediaRecorder.start();
        isRecording = true;
        btn.classList.add('on');
        document.getElementById(statusLabelId).innerText = 'Recording... Tap to stop (Max 2 mins).';
        webCamInd.style.display = 'flex';
        
        recordingStartTime = Date.now();
        recordingTimerTick = setInterval(() => {
            updateTimerUI();
            if(Date.now() - recordingStartTime >= MAX_RECORDING_MS) {
                btn.click(); // auto stop
            }
        }, 1000);
        
    } else {
        vidMediaRecorder.stop();
        clearInterval(recordingTimerTick);
        isRecording = false;
        btn.classList.remove('on');
    }
}

document.getElementById('record-video-btn').addEventListener('click', function() {
    handleVidEnsRecord(this, 'video-status');
});
document.getElementById('record-ensemble-btn').addEventListener('click', function() {
    handleVidEnsRecord(this, 'ensemble-status');
});

// --- API PROCESSING ARCHITECTURE ---

let currentAnalysisResult = null;

analyzeBtn.addEventListener('click', async () => {
    let fetchUrl;
    let fetchOptions = { method: 'POST' };
    const baseUrl = window.location.origin.includes('localhost') ? window.location.origin : 'http://127.0.0.1:8000';
    const formData = new FormData();
    
    // Safety verification before firing off analysis
    if (currentMode === 'text') {
        const text = document.getElementById('journal-input').value.trim();
        if (!text) { alert("Please type your journal entry."); return; }
        fetchUrl = `${baseUrl}/api/analyze`;
        fetchOptions.headers = { 'Content-Type': 'application/json' };
        fetchOptions.body = JSON.stringify({ text: text });
    } else if (currentMode === 'voice') {
        if (!audioBlob) return alert("Please record an audio passage first.");
        fetchUrl = `${baseUrl}/api/analyze-audio`;
        formData.append("file", audioBlob, "recording.wav");
        fetchOptions.body = formData;
    } else if (currentMode === 'video') {
        if (!videoBlob) return alert("Please record a video passage first.");
        fetchUrl = `${baseUrl}/api/analyze-video`;
        formData.append("file", videoBlob, "video.webm");
        fetchOptions.body = formData;
    } else if (currentMode === 'ensemble') {
        if (!videoBlob || !audioBlob) return alert("Please record the multimodal video tracking.");
        fetchUrl = `${baseUrl}/api/analyze-ensemble`;
        formData.append("text", document.getElementById('ensemble-journal').value);
        formData.append("audio_file", audioBlob, "audio.wav");
        formData.append("video_file", videoBlob, "video.webm");
        fetchOptions.body = formData;
    }
    
    // Start loader
    loadingOverlay.style.display = 'flex';
    
    try {
        const response = await fetch(fetchUrl, fetchOptions);
        if(!response.ok) throw new Error("Backend connection timed out.");
        const data = await response.json();
        if (data.error) throw new Error(data.error);
        
        currentAnalysisResult = data;
        renderResults(data);
    } catch (error) {
        console.error(error);
        alert("SAHAI Error: " + error.message);
    } finally {
        loadingOverlay.style.display = 'none';
    }
});

function renderResults(data) {
    document.getElementById('s-analyze').classList.remove('vis');
    setTimeout(() => {
        document.getElementById('s-analyze').style.display='none';
        document.getElementById('s-res').style.display='flex';
        document.getElementById('s-res').classList.add('vis');
    }, 400); // fade translation
    
    const ring = document.getElementById('result-ring');
    const num = document.getElementById('vnum');
    
    document.getElementById('wls').innerText = data.wellness_label;
    document.getElementById('wlm').innerText = data.supportive_message;
    
    // Tag Activation Map
    ['tag-text', 'tag-audio', 'tag-video'].forEach(id => document.getElementById(id).className = 'mod-tag off');
    if (currentMode === 'text') document.getElementById('tag-text').className = 'mod-tag on';
    if (currentMode === 'voice') document.getElementById('tag-audio').className = 'mod-tag on';
    if (currentMode === 'video') document.getElementById('tag-video').className = 'mod-tag on';
    if (currentMode === 'ensemble') {
        document.getElementById('tag-text').className = 'mod-tag on';
        document.getElementById('tag-audio').className = 'mod-tag on';
        document.getElementById('tag-video').className = 'mod-tag on';
    }
    
    // Animation of the Vibe Score Ring
    setTimeout(() => {
        ring.style.setProperty('--pct', `${data.distress_pct}%`);
        let start = 0;
        let diff = data.distress_pct - start;
        let intv = setInterval(() => {
            start += (diff / 20); // 20 frames
            if(start >= data.distress_pct) { start = data.distress_pct; clearInterval(intv); }
            num.innerText = Math.floor(start);
        }, 30);
    }, 200);

    // Pill Rendering
    const pc = document.getElementById('emotions-pills');
    pc.innerHTML = '';
    
    if (data.ensemble_breakdown) {
        data.ensemble_breakdown.forEach(b => {
            pc.innerHTML += `<div class="btn btn-g btn-sm"><span>${b.modality} Vector:</span> <span style="color:#ef4444; font-weight:700;">${b.score}% Distress</span></div>`;
        });
    }
    
    if (data.top_emotions) {
        data.top_emotions.forEach(emo => {
            pc.innerHTML += `<div class="btn btn-s btn-sm"><span>${emo.emotion}</span> ${emo.score !== undefined ? `<span>${emo.score}%</span>` : ''}</div>`;
        });
    }
    
    // Therapeutics Injection
    if(data.therapeutics && data.therapeutics.action === 'pranayam') {
        therapyCard.style.display = 'flex';
        therapyCard.innerHTML = `<span class="tico">🌬️</span><span>${data.therapeutics.message} Scroll up to Wellness Tools to use Box Breathing!</span>`;
    } else if (data.therapeutics) {
        therapyCard.style.display = 'flex';
        therapyCard.innerHTML = `<span class="tico">🌱</span><span>${data.therapeutics.message}</span>`;
    } else {
        therapyCard.style.display = 'none';
    }
}

function resetApp() {
    audioBlob = null;
    videoBlob = null;
    audioChunks = [];
    videoChunks = [];
    
    document.getElementById('s-res').classList.remove('vis');
    setTimeout(() => {
        document.getElementById('s-res').style.display='none';
        document.getElementById('s-analyze').style.display='flex';
        document.getElementById('s-analyze').classList.add('vis');
        resetAllTabs();
    }, 400);
}

// PDF REPORT GENERATION
document.getElementById('download-report-btn').addEventListener('click', async () => {
    if(!currentAnalysisResult) return alert("System state missing. Reload.");
    
    const baseUrl = window.location.origin.includes('localhost') ? window.location.origin : 'http://127.0.0.1:8000';
    
    const payload = {
        mode: currentMode,
        distress_pct: currentAnalysisResult.distress_pct,
        wellness_label: currentAnalysisResult.wellness_label,
        message: currentAnalysisResult.supportive_message,
        ensemble_breakdown: currentAnalysisResult.ensemble_breakdown || [],
        top_emotions: currentAnalysisResult.top_emotions || []
    };
    
    document.getElementById('download-report-btn').innerText = "Generating PDF...";
    
    try {
        const res = await fetch(`${baseUrl}/api/generate-pdf`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        
        if(!res.ok) throw new Error("Failed to generate PDF on server");
        
        // Fetch as Blob and Download via Virtual URL
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `SAHAI_Report_${Date.now()}.pdf`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        
    } catch(err) {
        console.error(err);
        alert("Report generation failed: " + err.message);
    } finally {
        document.getElementById('download-report-btn').innerText = "Download PDF Report";
    }
});
