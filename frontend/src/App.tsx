import './App.css';
import { useReducer, useEffect, useState } from 'react';
import ScriptWriter from './ScriptWriter';

const API = '/api';

// Dark mode state
let isDarkMode = window.matchMedia('(prefers-color-scheme: dark)').matches;

function setDarkMode(dark: boolean) {
    isDarkMode = dark;
    document.documentElement.style.colorScheme = dark ? 'dark' : 'light';
    document.documentElement.style.backgroundColor = dark ? '#1a1a1a' : '#ffffff';
    document.documentElement.style.color = dark ? '#e5e5e5' : '#1d1d1f';
}

setDarkMode(isDarkMode);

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

interface VideoJob {
  id: string;
  status: string;
  download_url: string | null;
  created_at: string;
  error?: string;
  title?: string;
  script?: string;
  avatar?: string;
  voice?: string;
  music?: string;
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
  jobs: VideoJob[];
  activeVideo: string | null;
  selectedTemplate: string | null;
  page: string;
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
  | { type: 'SET_JOBS'; payload: VideoJob[] }
  | { type: 'ADD_JOB'; payload: Partial<VideoJob> }
  | { type: 'UPDATE_JOB'; payload: Partial<VideoJob> }
  | { type: 'SET_ACTIVE_VIDEO'; payload: string | null }
  | { type: 'SELECT_TEMPLATE'; payload: string | null }
  | { type: 'SET_PAGE'; payload: string };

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
    case 'ADD_JOB': {
      const timestamp = action.payload.created_at || new Date().toISOString();
      const tmpId = action.payload.id || `temp-${Math.random().toString(36).substring(2, 9)}`;
      return { ...state, jobs: [{ id: tmpId as string, status: action.payload.status || 'queued', created_at: timestamp, download_url: action.payload.download_url || null }, ...state.jobs] };
    }
    case 'UPDATE_JOB': {
      if (!action.payload.id) return state;
      return { ...state, jobs: state.jobs.map(i => i.id === action.payload.id ? { ...i, ...action.payload } : i) };
    }
    case 'SET_ACTIVE_VIDEO': return { ...state, activeVideo: action.payload };
    case 'SELECT_TEMPLATE': return { ...state, selectedTemplate: action.payload };
    case 'SET_PAGE': return { ...state, page: action.payload };
    default: return state;
  }
}

const exampleScripts = [
  { name: 'Welcome Video', script: "Welcome to our company! We're excited to have you join our team. Our company has been helping businesses grow for over 50 years, and we're proud of the impact we've made in our community." },
  { name: 'Product Demo', script: "Today I'm going to show you how our product works. Let me walk you through the main features that customers love most. First, let's take a look at the dashboard." },
  { name: 'Marketing Video', script: "Are you ready to take your marketing to the next level? Our solution has helped thousands of businesses increase their conversions by up to 300%. See how we can help yours too." },
  { name: 'Training Introduction', script: "Welcome to today's training session. We'll be covering essential topics that will help you succeed in your role. Let's start with an overview of our policies and procedures." },
  { name: 'Thank You Message', script: "Thank you for choosing our company! We truly appreciate your business and look forward to serving you again. If you have any questions, please don't hesitate to reach out." },
];

type DispatchFn = (action: Action) => void;

async function generateVideo(state: AppState, dispatch: DispatchFn) {
  const jobPayload = {
    script: state.script,
    avatar: state.avatar,
    voice: state.voice,
    music: state.music,
    music_volume: state.musicVolume,
    template_id: state.selectedTemplate
  };
  const resp = await fetch(`${API}/videos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(jobPayload)
  });
  if (resp.ok) {
    const data = await resp.json();
    dispatch({ type: 'ADD_JOB', payload: data });
    dispatch({ type: 'SET_ACTIVE_VIDEO', payload: data.id });
    pollJob(data.id, dispatch);
  }
}

function pollJob(jobId: string, dispatch: DispatchFn) {
  setTimeout(async () => {
    try {
      const resp = await fetch(`${API}/videos/${jobId}`);
      if (resp.ok) {
        const data = await resp.json();
        dispatch({ type: 'UPDATE_JOB', payload: data });
        if (data.status === 'processing' || data.status === 'queued') {
          pollJob(jobId, dispatch);
        }
      }
    } catch {}
  }, 3000);
}

function App() {
  const initialState: AppState = {
    script: 'Welcome to our company! We\'re excited to have you join our team. Our company has been helping businesses grow for over 50 years, and we\'re proud of the impact we\'ve made in our community.',
    step: 1,
    avatar: '',
    voice: '',
    music: '',
    musicVolume: 50,
    templates: [],
    avatars: [],
    voices: [],
    musicTracks: [],
    jobs: [],
    activeVideo: null,
    selectedTemplate: null,
    page: 'editor'
  };

  const [state, dispatch] = useReducer(reducer, initialState);
  const [logoUrl, setLogoUrl] = useState(null);

  useEffect(() => {
    Promise.all([
      fetch(`${API}/templates`).then(r => r.json()).catch(() => []),
      fetch(`${API}/avatars`).then(r => r.json()).catch(() => []),
      fetch(`${API}/voices`).then(r => r.json()).catch(() => []),
      fetch(`${API}/music`).then(r => r.json()).catch(() => []),
      fetch(`${API}/brand-kit`).then(r => r.json()).catch(() => null)
    ]).then(([templates, avatars, voices, music, brand]) => {
      dispatch({ type: 'SET_TEMPLATES', payload: templates });
      dispatch({ type: 'SET_AVATARS', payload: avatars });
      dispatch({ type: 'SET_VOICES', payload: voices });
      dispatch({ type: 'SET_MUSIC_TRACKS', payload: music });
      if (brand && brand.logo) setLogoUrl(brand.logo);
      loadJobs();
    });
  }, []);

  async function loadJobs() {
    try {
      const resp = await fetch(`${API}/jobs`);
      if (resp.ok) {
        const data = await resp.json();
        dispatch({ type: 'SET_JOBS', payload: data });
      }
    } catch {
      try {
        const resp = await fetch(`${API}/videos`);
        if (resp.ok) {
          const data = await resp.json();
          dispatch({ type: 'SET_JOBS', payload: data });
        }
      } catch {}
    }
  }

  function navigate(steps: number) {
    const nextStep = state.step + steps;
    if (nextStep >= 1 && nextStep <= 4) {
      dispatch({ type: 'SET_STEP', payload: nextStep });
    }
  }

  function downloadVideo(jobId: string) {
    window.open(`${API}/videos/${jobId}/download`, '_blank');
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1 className="app-logo">{logoUrl ? <img src={logoUrl} alt="Brand logo" style={{ width: '40px' }} className="brand-logo" /> : 'Synthesia '} Video Studio</h1>
        <nav className="app-nav">
          <button className={state.page === 'editor' ? 'active' : ''} onClick={() => dispatch({ type: 'SET_PAGE', payload: 'editor' })}>
            <span className="icon">✏️</span> Editor
          </button>
          <button className={state.page === 'projects' ? 'active' : ''} onClick={() => dispatch({ type: 'SET_PAGE', payload: 'projects' })}>
            <span className="icon">📁</span> Projects
          </button>
          <button className={state.page === 'brand' ? 'active' : ''} onClick={() => dispatch({ type: 'SET_PAGE', payload: 'brand' })}>
            <span className="icon">🎨</span> Brand Kit
          </button>
        </nav>
        <button
          className="dark-mode-toggle"
          onClick={() => setDarkMode(!isDarkMode)}
          title={`Switch to ${isDarkMode ? 'light' : 'dark'} mode`}
        >
          {isDarkMode ? '☀️' : '🌙'}
        </button>
      </header>

      {state.page === 'editor' && (
        <main className="app-content">
          <Wizard state={state} dispatch={dispatch} navigate={navigate} />
        </main>
      )}

      {state.page === 'projects' && (
        <div className="app-content">
          <ProjectManager jobs={state.jobs} />
        </div>
      )}

      {state.page === 'brand' && (
        <div className="app-content">
          <BrandKit />
        </div>
      )}

      <footer className="app-footer">
        Built with AI for professional video creation
      </footer>
    </div>
  );
}

function Wizard({ state, dispatch, navigate }: { state: AppState, dispatch: DispatchFn, navigate: (steps: number) => void }) {
  const steps = ['Script', 'Avatar', 'Voice', 'Preview'];

  return (
    <div className="wizard">
      <div className="wizard-nav">
        {steps.map((name, i) => (
          <div
            key={name}
            className={`wizard-step ${i + 1 <= state.step ? 'completed' : ''} ${i + 1 === state.step ? 'current' : ''}`}
            onClick={() => dispatch({ type: 'SET_STEP', payload: i + 1 })}
          >
            <span className="step-number">{i + 1}</span>
            <span className="step-name">{name}</span>
          </div>
        ))}
      </div>
      {state.step === 1 && <ScriptStep state={state} dispatch={dispatch} />}
      {state.step === 2 && <AvatarStep state={state} dispatch={dispatch} />}
      {state.step === 3 && <VoiceStep state={state} dispatch={dispatch} />}
      {state.step === 4 && <PreviewStep state={state} dispatch={dispatch} />}
    </div>
  );
}

function ScriptStep({ state, dispatch }: { state: AppState, dispatch: DispatchFn }) {
  return (
    <div className="step-container">
      <h2 className="step-title">Step 1: Choose a Template or Write Your Script</h2>
      <div className="templates">
        <h3>Choose a template</h3>
        <div className="templates-grid">
          {state.templates.map((t) => (
            <div
              key={t.id}
              className={`template-card ${state.selectedTemplate === t.id ? 'selected' : ''}`}
              onClick={() => {
                dispatch({ type: 'SELECT_TEMPLATE', payload: t.id });
                dispatch({ type: 'SET_SCRIPT', payload: t.script });
              }}
            >
              <h4>{t.name}</h4>
              <p>{t.description}</p>
            </div>
          ))}
        </div>
      </div>
      <ScriptWriter onScriptGenerated={(s) => dispatch({ type: 'SET_SCRIPT', payload: s })} />
      <h3>Or write your script directly</h3>
      <textarea
        className="form-control"
        value={state.script}
        onChange={e => dispatch({ type: 'SET_SCRIPT', payload: e.target.value })}
        rows={6}
      />
      <p className="word-count">{state.script.trim().split(/\s+/).length} words · estimated video length: ~{Math.ceil(state.script.trim().split(/\s+/).length / 130 * 60)} seconds</p>
      <div className="step-actions">
        <button className="btn primary" onClick={() => dispatch({ type: 'SET_STEP', payload: 2 })}>Continue</button>
      </div>
    </div>
  );
}

function AvatarStep({ state, dispatch }: { state: AppState, dispatch: DispatchFn }) {
  return (
    <div className="step-container">
      <h2 className="step-title">Step 2: Choose an Avatar</h2>
      <div className="avatars">
        <div className="avatars-grid">
          {state.avatars.map((a) => (
            <div
              key={a.id}
              className={`avatar-card ${state.avatar === a.id ? 'selected' : ''}`}
              onClick={() => dispatch({ type: 'SET_AVATAR', payload: a.id })}
            >
              <img src={a.url} alt={a.name} className="avatar-image" />
              <h4>{a.name}</h4>
              <p>{a.language}</p>
            </div>
          ))}
        </div>
      </div>
      <div className="step-actions">
        <button className="btn secondary" onClick={() => dispatch({ type: 'SET_STEP', payload: 1 })}>Back</button>
        <button className="btn primary" onClick={() => dispatch({ type: 'SET_STEP', payload: 3 })}>Continue</button>
      </div>
    </div>
  );
}

function VoiceStep({ state, dispatch }: { state: AppState, dispatch: DispatchFn }) {
  return (
    <div className="step-container">
      <h2 className="step-title">Step 3: Choose a Voice</h2>
      <div className="voices">
        <div className="voices-grid">
          {state.voices.map((v) => (
            <div
              key={v.id}
              className={`voice-card ${state.voice === v.id ? 'selected' : ''}`}
              onClick={() => dispatch({ type: 'SET_VOICE', payload: v.id })}
            >
              <h4>{v.name}</h4>
              <p>{v.language} · {v.gender}</p>
            </div>
          ))}
        </div>
      </div>
      <h3>Background Music</h3>
      <select
        className="form-control"
        value={state.music}
        onChange={e => dispatch({ type: 'SET_MUSIC', payload: e.target.value })}
      >
        <option value="">No music</option>
        {state.musicTracks.map((m) => (
          <option key={m.id} value={m.id}>{m.name} — {m.artist}</option>
        ))}
      </select>
      {state.music && (
        <div className="form-group">
          <label>Music Volume</label>
          <input
            type="range"
            min="0"
            max="100"
            value={state.musicVolume}
            onChange={e => dispatch({ type: 'SET_MUSIC_VOLUME', payload: parseInt(e.target.value) })}
          />
        </div>
      )}
      <div className="step-actions">
        <button className="btn secondary" onClick={() => dispatch({ type: 'SET_STEP', payload: 2 })}>Back</button>
        <button className="btn primary" onClick={() => dispatch({ type: 'SET_STEP', payload: 4 })}>Preview & Generate</button>
      </div>
    </div>
  );
}

function PreviewStep({ state, dispatch }: { state: AppState, dispatch: DispatchFn }) {
  const [isGenerating, setIsGenerating] = useState(false);
  const activeJob = state.jobs.find(j => j.id === state.activeVideo);

  return (
    <div className="step-container">
      <h2 className="step-title">Step 4: Preview & Generate</h2>
      <div className="preview">
        {activeJob?.status === 'completed' ? (
          <video src={`${API}/videos/${activeJob.id}/download`} controls width="100%" />
        ) : isGenerating ? (
          <div className="loading">
            <div className="spinner" />
            <p>Generating your video... This may take a moment.</p>
          </div>
        ) : (
          <div className="preview-placeholder">
            <p>Click "Generate Video" to create your AI video with:</p>
            <ul>
              <li>Avatar: {state.avatar}</li>
              <li>Voice: {state.voice}</li>
              <li>Music: {state.music}</li>
              <li>Script: {state.script.substring(0, 50)}...</li>
            </ul>
          </div>
        )}
        {!isGenerating && (
          <button
            className="btn generate"
            onClick={() => {
              setIsGenerating(true);
              generateVideo(state, dispatch).then(() => setIsGenerating(false));
            }}
            disabled={!state.script}
          >
            Generate Video
          </button>
        )}
        {activeJob?.status === 'failed' && (
          <div className="error">
            <p>Video generation failed: {activeJob.error}</p>
          </div>
        )}
      </div>
      <div className="step-actions">
        <button className="btn secondary" onClick={() => dispatch({ type: 'SET_STEP', payload: 3 })}>Back</button>
      </div>
    </div>
  );
}

function ProjectManager({ jobs }: { jobs: VideoJob[] }) {
  return (
    <div className="app-section projects-list">
      <h2>My Projects</h2>
      {jobs.map(job => (
        <ProjectItem key={job.id} job={job} />
      ))}
    </div>
  );
}

function ProjectItem({ job }: { job: VideoJob }) {
  function downloadVideo(jobId: string) {
    window.open(`${API}/videos/${jobId}/download`, '_blank');
  }
  return (
    <div className="project-item">
      <h4>{job.title || `Project ${job.id?.substring(0, 8)}`}</h4>
      <p className="project-meta">
        <span className={`project-status ${job.status}`}>{job.status}</span>
        <span className="project-date">{new Date(job.created_at).toLocaleDateString()}</span>
      </p>
      {job.status === 'completed' && (
        <button className="download-btn" onClick={() => downloadVideo(job.id)}>Download</button>
      )}
    </div>
  );
}

function BrandKit() {
  const [themeColor, setThemeColor] = useState('#0066cc');
  const [accentColor, setAccentColor] = useState('#ff9900');
  const [fontFamily, setFontFamily] = useState('Roboto');
  const [companyName, setCompanyName] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetch(`${API}/brand-kit`)
      .then(r => r.json())
      .then((data) => {
        setThemeColor(data.theme_color);
        setAccentColor(data.accent_color);
        setFontFamily(data.font_family);
        setCompanyName(data.company_name);
      })
      .catch(() => {});
  }, []);

  async function saveBrandKit() {
    setSaving(true);
    try {
      await fetch(`${API}/brand-kit`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          theme_color: themeColor,
          accent_color: accentColor,
          font_family: fontFamily,
          company_name: companyName,
        }),
      });
      alert('Brand kit saved!');
    } catch (err) {
      console.error(err);
      alert('Failed to save brand kit');
    }
    setSaving(false);
  }

  return (
    <div className="app-section">
      <h2>Brand Kit</h2>
      <div className="settings-form">
        <div className="form-group">
          <label htmlFor="company">Company Name</label>
          <input
            id="company"
            type="text"
            value={companyName}
            onChange={e => setCompanyName(e.target.value)}
            className="form-control"
            placeholder="Acme Corp"
          />
        </div>
        <div className="form-group">
          <label htmlFor="primary-color">Primary Color</label>
          <input
            id="primary-color"
            type="color"
            value={themeColor}
            onChange={e => setThemeColor(e.target.value)}
            className="form-control"
          />
        </div>
        <div className="form-group">
          <label htmlFor="accent-color">Accent Color</label>
          <input
            id="accent-color"
            type="color"
            value={accentColor}
            onChange={e => setAccentColor(e.target.value)}
            className="form-control"
          />
        </div>
        <div className="form-group">
          <label htmlFor="font">Default Font</label>
          <select
            id="font"
            value={fontFamily}
            onChange={e => setFontFamily(e.target.value)}
            className="form-control"
          >
            <option value="Roboto">Roboto (Default)</option>
            <option value="Open Sans">Open Sans</option>
            <option value="Lato">Lato</option>
            <option value="Montserrat">Montserrat</option>
            <option value="Inter">Inter</option>
          </select>
        </div>
        <button
          className="btn primary"
          onClick={saveBrandKit}
          disabled={saving}
        >
          {saving ? 'Saving...' : 'Save Brand Kit'}
        </button>
      </div>
    </div>
  );
}

export default App;
