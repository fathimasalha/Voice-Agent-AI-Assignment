import React, { useState, useEffect, useRef } from 'react';
import { Mic, MicOff, Phone, ShieldCheck, Activity, Globe, Play, Square } from 'lucide-react';

interface Message {
  id: string;
  role: 'user' | 'agent';
  content: string;
  timestamp: Date;
  latency?: string;
  breakdown?: Record<string, string>;
  detectedLanguage?: string;
  audioUrl?: string; // Add audioUrl for playing back actual audio
}

const AudioMessage: React.FC<{ msg: Message }> = ({ msg }) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  const togglePlay = () => {
    if (msg.role === 'user' && msg.audioUrl) {
      if (isPlaying) {
        audioRef.current?.pause();
        if (audioRef.current) audioRef.current.currentTime = 0;
        setIsPlaying(false);
      } else {
        if (!audioRef.current) {
          audioRef.current = new Audio(msg.audioUrl);
          audioRef.current.onended = () => setIsPlaying(false);
          audioRef.current.onerror = (e) => {
            console.error("Audio playback error", e);
            setIsPlaying(false);
          };
        }
        audioRef.current.play().then(() => setIsPlaying(true)).catch(e => {
          console.error("Playback failed", e);
          setIsPlaying(false);
        });
      }
    } else if (msg.role === 'agent' && window.speechSynthesis && msg.content) {
      if (isPlaying) {
        if (window.speechSynthesis.speaking) {
          window.speechSynthesis.cancel();
        }
        setIsPlaying(false);
      } else {
        if (window.speechSynthesis.speaking) {
          window.speechSynthesis.cancel();
        }
        const u = new SpeechSynthesisUtterance(msg.content);
        utteranceRef.current = u; // Prevent GC
        // Match language from original message logic if available
        if (msg.detectedLanguage === 'Hindi') {
          u.lang = 'hi-IN';
          const voices = window.speechSynthesis.getVoices();
          const hindiVoice = voices.find(v => v.lang.includes('hi') || v.lang.includes('HI'));
          if (hindiVoice) u.voice = hindiVoice;
        } else if (msg.detectedLanguage === 'Tamil') {
          u.lang = 'ta-IN';
          const voices = window.speechSynthesis.getVoices();
          const tamilVoice = voices.find(v => v.lang.includes('ta') || v.lang.includes('TA'));
          if (tamilVoice) u.voice = tamilVoice;
        } else {
          u.lang = 'en-US';
          const voices = window.speechSynthesis.getVoices();
          const englishVoice = voices.find(v => v.lang.includes('en') || v.lang.includes('EN'));
          if (englishVoice) u.voice = englishVoice;
        }

        u.rate = 0.95;
        u.onend = () => setIsPlaying(false);
        u.onerror = (e) => {
          console.error("TTS playback error", e);
          setIsPlaying(false);
        };
        u.onstart = () => setIsPlaying(true);
        window.speechSynthesis.speak(u);
      }
    }
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
      if (msg.role === 'agent' && isPlaying) {
        if (window.speechSynthesis.speaking) {
          window.speechSynthesis.cancel();
        }
      }
      utteranceRef.current = null;
    };
  }, [msg.role, isPlaying]);

  return (
    <div className="audio-bubble">
      <button className="audio-play-btn" onClick={togglePlay}>
        {isPlaying ? <Square size={14} fill="currentColor" /> : <Play size={16} fill="currentColor" style={{ marginLeft: '2px' }} />}
      </button>
      <div className="audio-waveform-mini">
        {/* Generate a fake static waveform pattern based on message ID length/hash */}
        {Array.from({ length: 30 }).map((_, i) => (
          <div
            key={i}
            className="audio-wave-bar-mini"
            style={{
              height: `${Math.max(4, 20 * Math.abs(Math.sin((i + parseInt(msg.id)) * 0.5)))}px`,
              backgroundColor: msg.role === 'user' ? 'white' : 'var(--accent)',
              opacity: isPlaying ? 1 : 0.5,
              animation: isPlaying ? `waveAnim 0.8s infinite ease-in-out ${i * 0.05}s` : 'none'
            }}
          />
        ))}
      </div>
      <span style={{ fontSize: '0.7rem', opacity: 0.7, paddingLeft: '0.5rem' }}>
        {msg.role === 'user' ? 'Voice Note' : 'Audio Response'}
      </span>
    </div>
  );
};

const App: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    { id: '1', role: 'agent', content: 'Hello! I am your clinical assistant. I can help you book, reschedule, or cancel appointments. How can I assist you today?', timestamp: new Date() }
  ]);
  const [isListening, setIsListening] = useState(false);
  const [language, setLanguage] = useState<'EN' | 'HI' | 'TA'>('EN');
  const [isConnecting, setIsConnecting] = useState(true);
  const [ws, setWs] = useState<WebSocket | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const [lastLatency, setLastLatency] = useState<string | null>(null);
  const [lastBreakdown, setLastBreakdown] = useState<Record<string, string> | null>(null);
  const [showLatencyPanel, setShowLatencyPanel] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);

  const transcriptRef = useRef('');
  const recognitionRef = useRef<any>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const languageRef = useRef(language);

  useEffect(() => {
    languageRef.current = language;
  }, [language]);

  const globalUtteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let socket: WebSocket;
    const connect = () => {
      if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) return;

      const wsUrl = import.meta.env.VITE_AGENT_URL || 'ws://localhost:8000';
      const wsFinalUrl = wsUrl.startsWith('http') ? wsUrl.replace('http', 'ws') : wsUrl.startsWith('ws') ? wsUrl : `ws://${wsUrl}`;
      socket = new WebSocket(`${wsFinalUrl}/ws/voice`);
      socketRef.current = socket;

      socket.onopen = () => {
        console.log('Connected to AI Agent');
        setIsConnecting(false);
      };

      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          const agentMsg: Message = {
            id: Date.now().toString() + Math.random(),
            role: 'agent',
            content: data.content,
            timestamp: new Date(),
            latency: data.latency,
            breakdown: data.breakdown,
            detectedLanguage: data.detected_language,
          };
          setMessages(prev => [...prev, agentMsg]);
          setLastLatency(data.latency);
          if (data.breakdown) setLastBreakdown(data.breakdown);

          if (window.speechSynthesis) {
            if (window.speechSynthesis.speaking) {
              window.speechSynthesis.cancel();
            }
            const utterance = new SpeechSynthesisUtterance(data.content);
            globalUtteranceRef.current = utterance;
            const langCode = data.detected_language === 'Tamil' ? 'ta-IN'
              : data.detected_language === 'Hindi' ? 'hi-IN'
                : 'en-US';
            utterance.lang = langCode;
            utterance.rate = 1.0;
            utterance.onstart = () => setIsProcessing(false);
            utterance.onend = () => setIsProcessing(false);
            utterance.onerror = () => setIsProcessing(false);
            window.speechSynthesis.speak(utterance);
          } else {
            setIsProcessing(false);
          }
        } catch (e) {
          console.error('Failed to parse AI response', e);
          setIsProcessing(false);
        }
      };

      socket.onclose = (e) => {
        if (e.wasClean) {
          console.log('Connection closed cleanly');
        } else {
          console.log('Disconnected from AI Agent. Retrying in 2s...');
          setTimeout(connect, 2000);
        }
        setIsConnecting(true);
      };
      setWs(socket);
    };

    connect();
    return () => {
      if (socket) socket.close();
      socketRef.current = null;
    };
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);



  const toggleListening = () => {
    if (isListening) {
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
        mediaRecorderRef.current.stop();
      }
      setIsListening(false);
    } else {
      const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SpeechRecognition) {
        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = language === 'HI' ? 'hi-IN' : language === 'TA' ? 'ta-IN' : 'en-IN';

        recognition.onstart = () => {
          setIsListening(true);
          transcriptRef.current = '';
        };

        recognition.onresult = (event: any) => {
          let currentTranscript = '';
          for (let i = event.resultIndex; i < event.results.length; i++) {
            if (event.results[i].isFinal) {
              currentTranscript += event.results[i][0].transcript;
            }
          }
          if (currentTranscript.trim()) {
            transcriptRef.current += currentTranscript;

            clearTimeout((window as any).sendTimeout);
            (window as any).sendTimeout = setTimeout(() => {
              if (transcriptRef.current.trim()) {
                if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
                  mediaRecorderRef.current.stop();
                } else {
                  handleUserMessage(transcriptRef.current);
                  transcriptRef.current = '';
                }
                // Removed recognitionRef.current.stop() from here
              }
            }, 1000);
          }
        };

        recognition.onerror = (event: any) => {
          console.error('Speech recognition error', event.error);
          setIsListening(false);
        };

        recognition.onend = () => {
          setIsListening(false);
          if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
            mediaRecorderRef.current.stop();
          }
        };

        recognitionRef.current = recognition;

        // Unlock audio context on iOS/browsers that require user gesture
        if (window.speechSynthesis) {
          const unlock = new SpeechSynthesisUtterance('');
          window.speechSynthesis.speak(unlock);
        }

        // Setup MediaRecorder to capture actual audio
        navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
          const mediaRecorder = new MediaRecorder(stream);
          mediaRecorderRef.current = mediaRecorder;
          audioChunksRef.current = [];

          mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) audioChunksRef.current.push(e.data);
          };

          mediaRecorder.onstop = () => {
            const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });

            // Generate a valid URL object for the audio
            const audioUrl = URL.createObjectURL(audioBlob);

            // If there's text waiting to be sent, send it with the audio URL
            if (transcriptRef.current.trim()) {
              handleUserMessage(transcriptRef.current, audioUrl);
              transcriptRef.current = '';
            }
            // Clear the chunks so the next recording starts fresh
            audioChunksRef.current = [];

            // Stop the tracks to release the mic if we're done
            stream.getTracks().forEach(track => track.stop());
          };

          mediaRecorder.start(250); // Record in 250ms chunks so data isn't lost
          try {
            recognition.start();
          } catch (e) {
            console.error("Could not start recognition", e);
          }
        }).catch(err => {
          console.error("Microphone access denied for recording", err);
          // Fallback to just recognition if MediaRecorder fails
          try {
            recognition.start();
          } catch (e) {
            console.error("Could not start recognition", e);
          }
        });

      } else {
        alert('Speech recognition is not supported in this browser. Please use Chrome.');
      }
    }
  };

  const handleUserMessage = (text: string, audioUrl?: string) => {
    if (!text.trim() && !audioUrl) return;
    setIsProcessing(true);
    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: text,
      timestamp: new Date(),
      audioUrl: audioUrl
    };
    setMessages(prev => [...prev, userMsg]);

    if (ws && ws.readyState === WebSocket.OPEN) {
      const langMap: Record<string, string> = { 'EN': 'English', 'HI': 'Hindi', 'TA': 'Tamil' };
      ws.send(JSON.stringify({ text, language: langMap[language] || 'English' }));
    } else {
      console.error('WebSocket not connected');
    }
    // No text input state to reset
  };

  return (
    <div className="app-container">
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-icon">
            <Activity size={20} />
          </div>
          <div>
            <span className="logo-accent">Voice</span>AI Agent
            <div className="logo-subtitle">Clinical Appointments</div>
          </div>
        </div>

        {/* Language Selector */}
        <div className="settings-group">
          <label className="settings-label">
            <Globe size={12} /> Language Preference
          </label>
          <div className="language-selector">
            {([['EN', 'English'], ['HI', 'हिंदी'], ['TA', 'தமிழ்']] as const).map(([code, label]) => (
              <button
                key={code}
                className={`lang-btn ${language === code ? 'active' : ''}`}
                onClick={() => setLanguage(code as any)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>



        {/* Active Doctors */}
        <div className="settings-group">
          <label className="settings-label">Active Doctors</label>
          <div className="doctors-list">
            {[
              { name: 'Dr. Sharma', specialty: 'Cardiology', color: '#ff6b6b' },
              { name: 'Dr. Patel', specialty: 'Dermatology', color: '#4ecdc4' },
              { name: 'Dr. Krishnan', specialty: 'General', color: '#45b7d1' },
            ].map((doc) => (
              <div key={doc.name} className="doctor-card">
                <div className="doctor-dot" style={{ background: doc.color }}></div>
                <div>
                  <div className="doctor-name">{doc.name}</div>
                  <div className="doctor-specialty">{doc.specialty}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Status Footer */}
        <div className="sidebar-footer">
          {/* Latency Toggle */}
          <button className="latency-toggle" onClick={() => setShowLatencyPanel(!showLatencyPanel)}>
            <Activity size={14} />
            <span>Pipeline Metrics</span>
            {lastLatency && <span className="latency-badge">{lastLatency}</span>}
          </button>

          {showLatencyPanel && lastBreakdown && (
            <div className="latency-panel">
              {Object.entries(lastBreakdown).map(([key, value]) => (
                <div key={key} className="latency-row">
                  <span className="latency-label">{key.toUpperCase()}</span>
                  <span className="latency-value">{value}</span>
                </div>
              ))}
            </div>
          )}

          <div className="status-badge">
            <div className="status-dot" style={{ background: isConnecting ? '#ffcc00' : '#00ff7f' }}></div>
            <span>{isConnecting ? 'RECONNECTING' : 'AGENT READY'}</span>
          </div>

          <div className="compliance-badge">
            <ShieldCheck size={12} /> HIPAA Compliant
          </div>
        </div>
      </aside>

      {/* ── Main Content ── */}
      <main className="main-content">
        <header className="header">
          <div className="header-left">
            <div className="header-icon">
              <Phone size={20} />
            </div>
            <div>
              <h2>Patient Appointment Line</h2>
              <p className="session-id">Session: SESS-{Math.floor(Math.random() * 9000 + 1000)}-BK</p>
            </div>
          </div>
          {lastLatency && (
            <div className="header-latency">
              <Activity size={14} />
              <span>{lastLatency}</span>
            </div>
          )}
        </header>

        {/* Main Chat Area with Audio Messages */}
        <div className="chat-area">
          {messages.slice(1).map((msg) => (
            <div key={msg.id} className={`message ${msg.role}`}>
              <div className="message-label">
                {msg.role === 'agent' ? '🤖 AI Voice' : '🗣️ You'}
                {msg.detectedLanguage && <span className="lang-tag">{msg.detectedLanguage}</span>}
              </div>

              {/* Render message content text */}
              <div className="message-content">
                {msg.content}
              </div>

              {/* Render the extracted AudioMessage component */}
              <AudioMessage msg={msg} />

              {msg.latency && (
                <div className="message-latency">
                  <Activity size={10} /> {msg.latency}
                </div>
              )}
            </div>
          ))}

          {/* Processing Audio State */}
          {isProcessing && (
            <div className="message agent" style={{ opacity: 0.7 }}>
              <div className="message-label">🤖 AI Voice</div>
              <div className="audio-bubble">
                <div className="audio-play-btn" style={{ background: 'var(--bg-tertiary)', border: '1px solid var(--border)', color: 'white' }}>
                  <Activity size={16} className="status-dot" style={{ display: 'inline' }} />
                </div>
                <div className="audio-waveform-mini" style={{ opacity: 0.5 }}>
                  <span style={{ fontSize: '0.8rem', marginLeft: '0.5rem' }}>Generating response...</span>
                </div>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Voice Control */}
        <div className="voice-control-panel">
          {isListening && (
            <div className="wave-container">
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(i => (
                <div key={i} className="wave-bar" style={{ animationDelay: `${i * 0.08}s` }}></div>
              ))}
            </div>
          )}

          <button
            className={`mic-button ${isListening ? 'active' : ''}`}
            onClick={toggleListening}
          >
            {isListening ? <Mic size={28} /> : <MicOff size={28} />}
          </button>

          <div className="voice-status">
            <p className="voice-primary">{isListening ? 'Listening...' : 'Tap to speak'}</p>
            <p className="voice-secondary">
              {isListening ? 'Streaming audio to processing pipeline' : 'Voice recognition ready'}
            </p>
          </div>
        </div>
      </main>
    </div>
  );
};

export default App;
