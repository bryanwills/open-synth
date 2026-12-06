import './App.css';
import { useReducer, useEffect } from 'react';
import ScriptWriter from './ScriptWriter';

const API = '/api';

interface Template {
  id: string;
  name: string;
  category: string;
  description: string;
  script: string;
  avatar: string;
  voice: string;
  music: string;
  length: string;
}

interface MusicTrack {
  id: string;
  name: string;
  artist: string;
  category: string;
  duration: number;
}

type AppState = {
  script: string;
  step: number;
  avatar: string;
  voice: string;
  music: string;
  musicVolume: number;
  templates: Template[];
  avatars: any[];
  voices: any[];
  musicTracks: MusicTrack[];
  jobs: Record<string, any>;
  activeVideo: string | null;
  selectedTemplate: string | null;
};

type Action =
  | { type: 'SET_SCRIPT'; payload: string }
  | { type: 'SET_STEP'; payload: number }
  | { type: 'SET_AVATAR'; payload: string }
  | { type: 'SET_VOICE'; payload: string }
  | { type: 'SET_MUSIC'; payload: string }
  | { type: 'SET_MUSIC_VOLUME'; payload: number }
  | { type: 'SET_TEMPLATES'; payload: Template[] }
  | { type: 'SET_AVATARS'; payload: any[] }
  | { type: 'SET_VOICES'; payload: any[] }
  | { type: 'SET_MUSIC_TRACKS'; payload: MusicTrack[] }
  | { type: 'SET_JOBS'; payload: Record<string, any> }
  | { type: 'SET_ACTIVE'; payload: string }
  | { type: 'SET_TEMPLATE'; payload: string };

function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case 'SET_SCRIPT': return { ...state, script: action.payload };
    case 'SET_STEP': return { ...state, step: action.payload };
    case 'SET_AVATAR': return { ...state, avatar: action.payload };
    case 'SET_VOICE': return { ...state, voice: action.payload };
    case 'SET_MUSIC': return { ...state, music: action.payload };
    case 'SET_MUSIC_VOLUME': return { ...state, musicVolume: action.payload };
    case 'SET_TEMPLATES': return { ...state, templates: action.payload };
    case 'SET_AVATARS': return { ...state, avatars: action.payload };
    case 'SET_VOICES': return { ...state, voices: action.payload };
    case 'SET_MUSIC_TRACKS': return { ...state, musicTracks: action.payload };
    case 'SET_JOBS': return { ...state, jobs: action.payload };
    case 'SET_ACTIVE': return { ...state, activeVideo: action.payload };
    case 'SET_TEMPLATE': return { ...state, selectedTemplate: action.payload };
    default: return state;
  }
}

// Example scripts that show what's possible
const EXAMPLE_SCRIPTS = [
  {
    title: 'Welcome Video',
    text: 'Welcome to our company! I am excited to have you on our team. As a new employee, you will be part of a dynamic team that is dedicated to innovation and excellence.',
  },
  {
    title: 'Product Demo',
    text: 'Our product offers a simple way to manage your workflow. With just a few clicks, you can organize tasks, track progress, and collaborate with your entire team.',
  },
  {
    title: 'Training Video',
    text: 'In this training, we will cover the fundamentals of effective communication. You will learn how to present ideas clearly, listen actively, and provide constructive feedback.',
  },
  {
    title: 'Onboarding Video',
    text: 'Welcome to our organization. We are committed to helping you succeed. This orientation will get you started with our culture and the tools you will need.',
  },
  {
    title: 'Sales Pitch',
    text: 'Investing in the future means taking bold, measured risks, and we believe our approach demonstrates exactly that.',
  },
];

export default function App() {
  const [state, dispatch] = useReducer(reducer, {
    script: '',
    step: 0,
    avatar: 'business_man',
    voice: 'en-US-GuyNeural',
    music: '',
    musicVolume: 0.5,
    templates: [],
    avatars: [],
    voices: [],
    musicTracks: [],
    jobs: {},
    activeVideo: null,
    selectedTemplate: null,
  });

  useEffect(() => { fetch(`${API}/templates`).then(r => r.json()).then(d => dispatch({ type: 'SET_TEMPLATES', payload: d })); }, []);
  useEffect(() => { fetch(`${API}/avatars`).then(r => r.json()).then(d => dispatch({ type: 'SET_AVATARS', payload: d })); }, []);
  useEffect(() => { fetch(`${API}/voices`).then(r => r.json()).then(d => dispatch({ type: 'SET_VOICES', payload: d })); }, []);
  useEffect(() => { 
    fetch(`${API}/music`).then(r => r.json()).then(d => dispatch({ type: 'SET_MUSIC_TRACKS', payload: d })).catch(err => console.error('Failed to load music tracks:', err));
  }, []);

  useEffect(() => {
    const interval = setInterval(async () => {
      const newJobs = { ...state.jobs };
      for (const [id] of Object.entries(state.jobs)) {
        const r = await fetch(`${API}/videos/${id}`);
        const j = await r.json();
        newJobs[id] = j;
        if (j.status === 'completed') {
          if (!state.activeVideo) dispatch({ type: 'SET_ACTIVE', payload: id });
        }
      }
      dispatch({ type: 'SET_JOBS', payload: newJobs });
    }, 3000);
    return () => clearInterval(interval);
  }, [state.jobs, state.activeVideo]);

  const createVideo = async () => {
    const payload: any = {
      script: state.script,
      avatar: state.avatar,
      voice: state.voice,
    };
    if (state.music) {
      payload.music = state.music;
      payload.music_volume = state.musicVolume;
    }
    const r = await fetch(`${API}/videos/create`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const job = await r.json();
    dispatch({ type: 'SET_JOBS', payload: { ...state.jobs, [job.id]: job } });
    dispatch({ type: 'SET_ACTIVE', payload: job.id });
  };

  const downloadVideo = async (jobId: string) => {
    const response = await fetch(`${API}/videos/${jobId}/download`);
    if (!response.ok) throw new Error('Download failed');
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `video-${jobId}.mp4`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
  };

  const selectTemplate = (t: Template) => {
    dispatch({ type: 'SET_TEMPLATE', payload: t.id });
    dispatch({ type: 'SET_SCRIPT', payload: t.script });
    dispatch({ type: 'SET_AVATAR', payload: t.avatar });
    dispatch({ type: 'SET_MUSIC', payload: t.music });
    dispatch({ type: 'SET_STEP', payload: 2 });
  };

  const stepComplete = (s: number) => {
    switch (s) {
      case 1: return state.selectedTemplate !== null || state.script.length > 10;
      case 2: return state.avatar !== '';
      case 3: return state.voice !== '';
      case 4: return Object.keys(state.jobs).length > 0;
      default: return false;
    }
  };

  return (
    <>
      <header className="app-header">
        <h1 className="app-title">AI Video Studio</h1>
        <p className="app-subtitle">Create professional avatar videos in minutes</p>
      </header>

      <div className="steps">
        {[
          { label: 'Choose Template or Script', num: 1 },
          { label: 'Select Avatar', num: 2 },
          { label: 'Choose Voice', num: 3 },
          { label: 'Preview & Generate', num: 4 },
        ].map((s, i) => (
          <div
            key={s.num}
            className={`step ${state.step >= s.num ? (stepComplete(s.num) ? 'complete' : 'current') : ''}`}
            onClick={() => dispatch({ type: 'SET_STEP', payload: i })}
          >
            <span className="step-num">{s.num}</span>
            <span className="step-label">{s.label}</span>
          </div>
        ))}
      </div>

      <div className="container">
        {state.step === 0 && (
          <div className="templates-section">
            <h2>Start from a template</h2>
            <p className="section-hint">Pick a template to quickly generate a video.</p>
            <div className="templates-grid">
              {state.templates.length === 0 && <div className="empty">Loading templates…</div>}
              {state.templates.map(t => (
                <div key={t.id} className="template-card">
                  <h3>{t.name}</h3>
                  <p className="template-desc">{t.description}</p>
                  <p className="template-length">{t.length}</p>
                  <button
                    className="btn template-btn"
                    onClick={() => selectTemplate(t)}
                  >
                    Use template
                  </button>
                </div>
              ))}
            </div>

            <div className="script-writer-container">
              <h2>Generate a script with AI</h2>
              <p className="section-hint">Describe your topic and let Claude write a professional script for you.</p>
              <ScriptWriter
                onScriptGenerated={(script) => {
                  dispatch({ type: 'SET_SCRIPT', payload: script });
                  dispatch({ type: 'SET_STEP', payload: 1 });
                }}
              />
            </div>

            <h2>Or start from a script</h2>
            <p className="section-hint">Paste your own script or use one of our examples.</p>
            <label className="form-label">Script</label>
            <textarea
              className="form-input"
              rows={8}
              value={state.script}
              onChange={e => dispatch({ type: 'SET_SCRIPT', payload: e.target.value })}
              placeholder="Write your script here…"
            />
            <div className="examples-grid">
              {EXAMPLE_SCRIPTS.map((e, i) => (
                <button
                  key={i}
                  className="btn example-btn"
                  onClick={() => dispatch({ type: 'SET_SCRIPT', payload: e.text })}
                  title={e.title}
                >
                  {e.title}
                </button>
              ))}
            </div>
          </div>
        )}

        {state.step === 1 && (
          <div className="avatar-section">
            <h2>Select an avatar</h2>
            <p className="section-hint">Choose the avatar who will speak in your video.</p>
            <div className="avatar-grid">
              {state.avatars.map(a => (
                <div
                  key={a.id}
                  className={`avatar-card ${state.avatar === a.id ? 'selected' : ''}`}
                  onClick={() => dispatch({ type: 'SET_AVATAR', payload: a.id })}
                >
                  <img src={a.preview} alt={a.name} className="avatar-preview" />
                  <h3>{a.name}</h3>
                </div>
              ))}
            </div>
          </div>
        )}

        {state.step === 2 && (
          <div className="voice-section">
            <h2>Choose a voice</h2>
            <p className="section-hint">Select the voice and language for your avatar.</p>
            <div className="voice-grid">
              {state.voices.map(v => (
                <div
                  key={v.id}
                  className={`voice-card ${state.voice === v.id ? 'selected' : ''}`}
                  onClick={() => {
                    dispatch({ type: 'SET_VOICE', payload: v.id });
                    dispatch({ type: 'SET_STEP', payload: 3 });
                  }}
                >
                  <h3>{v.name}</h3>
                  <p>{v.language}</p>
                  <p>{v.gender}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {state.step === 3 && (
          <div className="preview-section">
            <h2>Preview & Generate</h2>
            <p className="section-hint">Review your settings and generate your video.</p>

            <div className="preview-settings">
              <h3>Your settings</h3>
              <p><span>Script:</span> {state.script?.substring(0, 100)}…</p>
              <p><span>Avatar:</span> {state.avatars?.find(a => a.id === state.avatar)?.name}</p>
              <p><span>Voice:</span> {state.voices?.find(v => v.id === state.voice)?.name}</p>
              {state.music && <p><span>Music:</span> {state.musicTracks?.find(m => m.id === state.music)?.name}</p>}
            </div>
            
            <div className="music-section">
              <p className="section-hint">Add background music to your video.</p>
              
              <div>
                <label>Music volume</label>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={state.musicVolume * 100}
                  onChange={e => dispatch({ type: 'SET_MUSIC_VOLUME', payload: Number(e.target.value) / 100 })}
                  className="form-range"
                />
                <span className="volume-value">{Math.round(state.musicVolume * 100)}%</span>
              </div>

              <div className="music-grid">
                <button
                  className={`btn music-btn ${!state.music ? 'selected' : ''}`}
                  onClick={() => dispatch({ type: 'SET_MUSIC', payload: '' })}
                >
                  No music
                </button>
                {state.musicTracks.map(track => (
                  <button
                    key={track.id}
                    className={`btn music-btn ${state.music === track.id ? 'selected' : ''}`}
                    onClick={() => dispatch({ type: 'SET_MUSIC', payload: track.id })}
                  >
                    <span className="music-name">{track.name}</span>
                    <span className="music-artist">{track.artist}</span>
                  </button>
                ))}
              </div>
            </div>

            <div className="history-section">
              <h3>Your videos</h3>
              {Object.keys(state.jobs).length === 0 && (
                <p className="empty">No videos yet. Generate your first one!</p>
              )}
              {Object.entries(state.jobs).map(([id, job]) => (
                <VideoListItem
                  key={id}
                  id={id}
                  job={job}
                  active={state.activeVideo === id}
                  onSelect={() => {
                    dispatch({ type: 'SET_ACTIVE', payload: id });
                    dispatch({ type: 'SET_STEP', payload: 3 });
                  }}
                />
              ))}
            </div>

            <div className="action-buttons">
              <button
                className="btn primary"
                onClick={createVideo}
                disabled={state.script.length < 5}
              >
                Generate video
              </button>
              {state.activeVideo && state.jobs[state.activeVideo]?.status === 'completed' && (
                <button
                  className="btn primary"
                  onClick={() => downloadVideo(state.activeVideo!)}
                >
                  Download video
                </button>
              )}
            </div>
          </div>
        )}
      </div>

      <footer className="app-footer">
        <p>AI Video Studio — Open Source Synthesia Alternative</p>
      </footer>
    </>
  );
}

function VideoListItem({ id, job, active, onSelect }: any) {
  if (active && job.status === 'processing') {
    return <p className="processing">Generating…</p>;
  }
  if (active && job.status === 'completed') {
    return <p className="done">✅ Your video is ready!</p>;
  }
  return null;
}
